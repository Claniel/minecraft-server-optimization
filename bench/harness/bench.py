#!/usr/bin/env python3
"""Benchmark harness: real servers, simulated players, repeated runs.

Commands:
  prepare  download a server, start it once, pregenerate the test area with
           Chunky and keep the result as a template
  run      run every variant of a group several times, in rotating order, on
           copies of the template, and write one summary per run
  list     show the groups in groups.json

The server only listens on 127.0.0.1 and the bots only connect there.

Example (what the workflow does):
  python bench/harness/bench.py prepare --software paper --version 26.3 --work .bench/paper
  python bench/harness/bench.py run --work .bench/paper --group simulation-distance --repeats 5 --out out
"""
import argparse
import datetime
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import download  # noqa: E402
import memory  # noqa: E402
import stats  # noqa: E402

HOST = "127.0.0.1"  # never anything else: the harness only talks to the server it started
PORT = 25565
SEED = "8675309"
NATIVE_CLIENT = {"1.21.11": "1.21.11", "26.1": "26.1"}
NEWEST_CLIENT = "26.1"

# Settings every run gets, so the bots can join. None of them change performance.
BASE_PROPERTIES = {
    "online-mode": "false",
    "server-ip": HOST,
    "server-port": str(PORT),
    "level-seed": SEED,
    "spawn-protection": "0",
    "max-players": "100",
    "allow-flight": "true",
    "white-list": "false",
    "enforce-whitelist": "false",
    "enforce-secure-profile": "false",
    "motd": "benchmark",
}
BASE_YAML = {
    "bukkit.yml": {"settings.connection-throttle": -1},
}


def log(msg):
    print(f"[bench {time.strftime('%H:%M:%S')}] {msg}", flush=True)


# Things that must not end up in published logs: kernel versions, paths, thread counts.
SCRUB = [
    (re.compile(r"on Linux [^\s)]+"), "on Linux"),
    (re.compile(r"(?<![\w.:/])/(?:[\w.\-]+/)+[\w.\-]*"), "<path>"),
    (re.compile(r"[A-Za-z]:\\[^\s]+"), "<path>"),
    (re.compile(r"\b\d+ (I/O |worker |io |)threads?\b"), "N threads"),
    (re.compile(r"\b\d+ (CPU|cpu|core|cores|processors?)\b"), "N cpus"),
    (re.compile(r"runner"), "user"),
]


def scrub(line):
    for rx, rep in SCRUB:
        line = rx.sub(rep, line)
    return line


class Proc:
    """A child process whose output lines are collected (and scrubbed into a log file)."""

    def __init__(self, args, cwd, log_path, stdin=True):
        self.lines = []
        self.lock = threading.Lock()
        self.logf = open(log_path, "a", encoding="utf-8")
        self.p = subprocess.Popen(args, cwd=cwd, stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                                  errors="replace", start_new_session=True)
        self.t = threading.Thread(target=self._read, daemon=True)
        self.t.start()

    def _read(self):
        for line in self.p.stdout:
            line = line.rstrip("\n")
            with self.lock:
                self.lines.append(line)
            self.logf.write(scrub(line) + "\n")
        self.logf.flush()

    def mark(self):
        with self.lock:
            return len(self.lines)

    def send(self, cmd):
        if self.p.poll() is None:
            self.p.stdin.write(cmd + "\n")
            self.p.stdin.flush()

    def wait_for(self, regex, timeout, since=0):
        rx = re.compile(regex)
        end = time.time() + timeout
        while time.time() < end:
            with self.lock:
                chunk = self.lines[since:]
            for i, line in enumerate(chunk):
                m = rx.search(line)
                if m:
                    return m, since + i + 1
            if self.p.poll() is not None:
                raise RuntimeError(f"process exited while waiting for {regex!r}")
            time.sleep(0.25)
        raise TimeoutError(f"timed out after {timeout}s waiting for {regex!r}")

    def count(self, regex, since=0):
        rx = re.compile(regex)
        with self.lock:
            return sum(1 for line in self.lines[since:] if rx.search(line))

    def since(self, mark):
        with self.lock:
            return list(self.lines[mark:])

    def stop(self, command="stop", timeout=120):
        if self.p.poll() is None:
            try:
                if command:
                    self.send(command)
                else:
                    self.p.terminate()
                self.p.wait(timeout=timeout)
            except (subprocess.TimeoutExpired, BrokenPipeError, OSError):
                os.killpg(self.p.pid, signal.SIGKILL)
                self.p.wait()
        self.t.join(timeout=10)
        self.logf.close()
        return self.p.returncode


# ---------------------------------------------------------------- config files

def read_properties(path):
    out = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.rstrip("\n").split("=", 1)
                out[k] = v
    return out


def write_properties(path, changes):
    lines = open(path, encoding="utf-8").read().splitlines() if os.path.exists(path) else []
    done = set()
    for i, line in enumerate(lines):
        if "=" in line and not line.lstrip().startswith("#"):
            k = line.split("=", 1)[0]
            if k in changes:
                lines[i] = f"{k}={changes[k]}"
                done.add(k)
    lines += [f"{k}={v}" for k, v in changes.items() if k not in done]
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def yaml_set(path, changes):
    import yaml  # PyYAML, only needed here
    data = {}
    if os.path.exists(path):
        data = yaml.safe_load(open(path, encoding="utf-8")) or {}
    for dotted, value in changes.items():
        keys = dotted.split(".")
        node = data
        for k in keys[:-1]:
            if not isinstance(node.get(k), dict):
                node[k] = {}
            node = node[k]
        node[keys[-1]] = value
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, default_flow_style=False)


def yaml_get(path, dotted):
    import yaml
    if not os.path.exists(path):
        return None
    node = yaml.safe_load(open(path, encoding="utf-8")) or {}
    for k in dotted.split("."):
        if not isinstance(node, dict) or k not in node:
            return None
        node = node[k]
    return node


def apply_settings(server_dir, settings):
    """settings: {"server.properties": {...}, "spigot.yml": {"dotted.path": value}, ...}"""
    for fname, changes in settings.items():
        path = os.path.join(server_dir, fname)
        if fname.endswith(".properties"):
            write_properties(path, {k: str(v).lower() if isinstance(v, bool) else str(v) for k, v in changes.items()})
        elif fname.endswith((".yml", ".yaml")):
            yaml_set(path, changes)
        else:
            raise SystemExit(f"unknown settings file {fname}")


def merge(*dicts):
    out = {}
    for d in dicts:
        for f, changes in (d or {}).items():
            out.setdefault(f, {}).update(changes)
    return out


# ---------------------------------------------------------------- java

def java_bin(version):
    """setup-java exports JAVA_HOME_<v>_X64; fall back to JAVA_<v> or plain java."""
    for key in (f"JAVA_HOME_{version}_X64", f"JAVA_HOME_{version}_ARM64", f"JAVA_{version}_HOME"):
        home = os.environ.get(key)
        if home and os.path.exists(os.path.join(home, "bin", "java")):
            return os.path.join(home, "bin", "java")
    return os.environ.get(f"JAVA_{version}", "java")


def java_version_of(java):
    out = subprocess.run([java, "-version"], capture_output=True, text=True).stderr
    m = re.search(r'version "([^"]+)"', out)
    return m.group(1) if m else "unknown"


FLAG_SETS = {
    # Only -Xms/-Xmx. G1 is the default collector, with its own defaults.
    "java-defaults": [],
    # The list the PaperMC downloads API recommends for this version (Aikar's flags).
    "recommended": None,
    # Aikar's published variant for heaps above 12 GB.
    "aikar-large-heap": ["-XX:+UseG1GC", "-XX:+ParallelRefProcEnabled", "-XX:MaxGCPauseMillis=200",
                         "-XX:+UnlockExperimentalVMOptions", "-XX:+DisableExplicitGC", "-XX:+AlwaysPreTouch",
                         "-XX:G1NewSizePercent=40", "-XX:G1MaxNewSizePercent=50", "-XX:G1HeapRegionSize=16M",
                         "-XX:G1ReservePercent=15", "-XX:G1HeapWastePercent=5", "-XX:G1MixedGCCountTarget=4",
                         "-XX:InitiatingHeapOccupancyPercent=20", "-XX:G1MixedGCLiveThresholdPercent=90",
                         "-XX:G1RSetUpdatingPauseTimePercent=5", "-XX:SurvivorRatio=32", "-XX:+PerfDisableSharedMem",
                         "-XX:MaxTenuringThreshold=1"],
    "zgc": ["-XX:+UseZGC"],
    "compact-headers": ["-XX:+UseCompactObjectHeaders"],
    "always-pre-touch": ["-XX:+AlwaysPreTouch"],
}


def flags_for(label, meta, java_major):
    if label == "recommended":
        flags = list(meta.get("recommended_flags") or [])
    else:
        flags = list(FLAG_SETS[label])
    if label == "zgc" and java_major < 23:
        flags.append("-XX:+ZGenerational")  # generational ZGC is the default (and only mode) from Java 23
    return flags


# ---------------------------------------------------------------- server control

def world_dirs(server_dir):
    out = []
    for name in os.listdir(server_dir):
        p = os.path.join(server_dir, name)
        if os.path.isdir(p) and os.path.exists(os.path.join(p, "level.dat")):
            out.append(p)
    return out


def start_server(server_dir, java, heap, flags, log_path):
    args = [java, f"-Xms{heap}", f"-Xmx{heap}", *flags, "-jar", "server.jar", "--nogui"]
    srv = Proc(args, server_dir, log_path)
    try:
        m, _ = srv.wait_for(r"Done \(([0-9.,]+)s\)!", 420)
    except RuntimeError:
        # Leaf's launcher writes config/leaf-loader.yml on the very first start and exits, asking for a restart.
        if not any("start the server again" in line for line in srv.lines):
            raise
        srv.stop()
        srv = Proc(args, server_dir, log_path)
        m, _ = srv.wait_for(r"Done \(([0-9.,]+)s\)!", 420)
    return srv, float(m.group(1).replace(",", "."))


def start_bots(count, client_version, log_path):
    bots_dir = os.path.join(ROOT, "bench", "bots")
    return Proc(["node", "bots.js", "--count", str(count), "--port", str(PORT), "--version", client_version],
                bots_dir, log_path)


def wait_bots(srv, count, since, timeout=180):
    end = time.time() + timeout
    while time.time() < end:
        if srv.count(r"BENCH-JOIN bot", since) >= count:
            return
        time.sleep(0.5)
    raise TimeoutError(f"only {srv.count(r'BENCH-JOIN bot', since)} of {count} bots joined")


def plugin_for(software, slug, mc_version, dest):
    """Download a plugin from Modrinth. Plain Spigot cannot load a jar that only has a paper-plugin.yml,
    so it gets the Bukkit build when the project has one, else a jar that still carries a plugin.yml."""
    if software != "spigot":
        return download.modrinth_plugin(slug, mc_version, dest)
    try:
        return download.modrinth_plugin(slug, mc_version, dest, ("bukkit", "spigot"))
    except SystemExit:
        pass
    info = download.modrinth_plugin(slug, mc_version, dest)
    path = os.path.join(dest, info["file"])
    with zipfile.ZipFile(path) as z:
        if "plugin.yml" not in z.namelist():
            os.remove(path)
            raise SystemExit(f"{slug}: no build for {mc_version} that plain Spigot can load")
    return info


def client_for(mc_version):
    return NATIVE_CLIENT.get(mc_version, NEWEST_CLIENT)


# ---------------------------------------------------------------- prepare

def cmd_prepare(a):
    work = os.path.abspath(a.work)
    tpl = os.path.join(work, "template")
    if os.path.exists(tpl):
        shutil.rmtree(tpl)
    os.makedirs(os.path.join(tpl, "plugins"))
    logs = os.path.join(work, "logs")
    os.makedirs(logs, exist_ok=True)

    if a.software in ("paper", "folia"):
        meta = download.fill_server(a.software, a.version, tpl)
    elif a.software == "purpur":
        meta = download.purpur_server(a.version, tpl)
    elif a.software == "leaf":
        meta = download.leaf_server(a.version, tpl)
    elif a.software == "spigot":
        if not a.jar:
            raise SystemExit("spigot needs --jar (built with BuildTools)")
        shutil.copy(a.jar, os.path.join(tpl, "server.jar"))
        meta = {"software": "spigot", "version": a.version, "build": "BuildTools"}
    else:
        raise SystemExit(f"unknown software {a.software}")
    if "recommended_flags" not in meta:
        # Same flags as Paper recommends for this version, so software comparisons use one flag set.
        try:
            info = download.get_json(f"{download.FILL}/paper/versions/{meta['version']}")["version"]
            meta["recommended_flags"] = info["java"]["flags"]["recommended"]
            meta["java_minimum"] = info["java"]["version"]["minimum"]
        except Exception:  # noqa: BLE001
            meta["recommended_flags"] = []
    meta["java_minimum"] = meta.get("java_minimum") or (21 if meta["version"].startswith("1.") else 25)
    log(f"server: {meta['software']} {meta['version']} build {meta['build']}")

    shutil.copy(a.probe, os.path.join(tpl, "plugins", "BenchProbe.jar"))
    plugins = []
    plugin_dir = os.path.join(tpl, "plugins")
    client = client_for(meta["version"])
    if client != meta["version"]:
        # ViaBackwards (on top of ViaVersion) lets the older protocol of the bot client join a newer server.
        for slug in ("viaversion", "viabackwards"):
            plugins.append(plugin_for(a.software, slug, meta["version"], plugin_dir))
    chunky = None
    if a.pregen > 0:
        chunky = plugin_for(a.software, "chunky", meta["version"], plugin_dir)
    meta["plugins"] = plugins
    meta["client_version"] = client

    open(os.path.join(tpl, "eula.txt"), "w").write("eula=true\n")  # throwaway test server inside CI
    write_properties(os.path.join(tpl, "server.properties"), BASE_PROPERTIES)
    java_major = int(meta["java_minimum"]) if a.java == "auto" else int(a.java)
    java = java_bin(str(java_major))
    meta["java"] = java_version_of(java)
    flags = flags_for("recommended", meta, java_major)

    srv, startup = start_server(tpl, java, a.heap, flags, os.path.join(logs, "prepare.log"))
    log(f"first start took {startup}s")
    pregen = None
    if a.pregen > 0:
        mark = srv.mark()
        srv.send("bench measure start")
        srv.send("chunky center 0 0")
        srv.send("chunky shape square")
        srv.send(f"chunky radius {a.pregen}")
        t0 = time.time()
        srv.send("chunky start")
        m, _ = srv.wait_for(r"Task finished for .*?Processed: ([\d,]+) chunks.*?Total time: ([\d:]+)", 3600, mark)
        wall = time.time() - t0
        srv.send("bench measure stop pregen.json")
        srv.wait_for(r"BENCH-SAVED pregen.json", 60, mark)
        chunks = int(m.group(1).replace(",", ""))
        probe = json.load(open(os.path.join(tpl, "plugins", "BenchProbe", "pregen.json")))
        pregen = {
            "radius_blocks": a.pregen,
            "chunks": chunks,
            "seconds": round(wall, 1),
            "chunks_per_s": round(chunks / wall, 1),
            "chunky": chunky["version"],
            "chunky_reported_time": m.group(2),
            "mspt_mean_during": round(stats.mean(probe["tick_ms"]), 2) if probe["tick_ms"] else None,
            "process_cpu_cores": round(probe["process_cpu_ms"] / (probe["elapsed_s"] * 1000), 2),
        }
        log(f"pregenerated {chunks} chunks in {wall:.1f}s ({pregen['chunks_per_s']} chunks/s)")
    srv.stop()
    if chunky:
        os.remove(os.path.join(tpl, "plugins", chunky["file"]))
        shutil.rmtree(os.path.join(tpl, "plugins", "Chunky"), ignore_errors=True)
    shutil.rmtree(os.path.join(tpl, "plugins", "BenchProbe"), ignore_errors=True)
    shutil.rmtree(os.path.join(tpl, "logs"), ignore_errors=True)
    meta["pregen"] = pregen
    meta["startup_s"] = startup
    # Keep the untouched default configs for the docs.
    defaults = os.path.join(work, "defaults")
    shutil.rmtree(defaults, ignore_errors=True)
    os.makedirs(defaults)
    for rel in ("server.properties", "bukkit.yml", "spigot.yml", "purpur.yml", "config/paper-global.yml",
                "config/paper-world-defaults.yml", "config/leaf-global.yml", "pufferfish.yml"):
        src = os.path.join(tpl, rel)
        if os.path.exists(src):
            os.makedirs(os.path.dirname(os.path.join(defaults, rel)), exist_ok=True)
            shutil.copy(src, os.path.join(defaults, rel))
    json.dump(meta, open(os.path.join(work, "meta.json"), "w"), indent=2)
    log("template ready")


# ---------------------------------------------------------------- run

def load_groups():
    return json.load(open(os.path.join(HERE, "groups.json"), encoding="utf-8"))


def variant_applies(v, meta):
    only = v.get("only_versions")
    if only and not any(meta["version"].startswith(o) for o in only):
        return False
    java_min = v.get("min_java")
    if java_min and int(v.get("java") or meta.get("java_minimum") or 21) < java_min:
        return False
    return True


def one_run(work_by_sw, group, variant, repeat, order, out, args):
    sw = variant.get("software", args.default_software)
    work = work_by_sw[sw]
    meta = json.load(open(os.path.join(work, "meta.json")))
    tpl = os.path.join(work, "template")
    run_dir = os.path.join(work, "run")
    if os.path.exists(run_dir):
        shutil.rmtree(run_dir)
    shutil.copytree(tpl, run_dir)
    world = variant.get("world", group.get("world", "static"))
    if world == "fresh":
        for d in world_dirs(run_dir):
            shutil.rmtree(d)
    settings = merge(BASE_YAML, {"server.properties": BASE_PROPERTIES}, group.get("settings"), variant.get("settings"))
    apply_settings(run_dir, settings)

    java_v = str(variant.get("java") or meta.get("java_minimum") or 21)
    java = java_bin(java_v)
    java_full = java_version_of(java)
    java_major = int(re.match(r"(\d+)", java_full).group(1)) if re.match(r"(\d+)", java_full) else int(java_v)
    flags_label = variant.get("flags", group.get("flags", "recommended"))
    flags = flags_for(flags_label, meta, java_major)
    heap = variant.get("heap", group.get("heap", args.heap))
    bots = int(variant.get("bots", group.get("bots", 4)))
    scenario = variant.get("scenario", group["scenario"])
    params = dict(group.get("params", {}))
    params.update(variant.get("params", {}))
    warmup = float(args.force_warmup or group.get("warmup_s", args.warmup))
    measure = float(args.force_measure or group.get("measure_s", args.measure))

    tag = f"{group['id']}.{variant['id']}.r{repeat}"
    logs = os.path.join(out, "logs")
    os.makedirs(logs, exist_ok=True)
    log(f"run {tag}: {sw} {meta['version']} java {java_full} flags={flags_label} heap={heap} bots={bots}")
    srv, startup = start_server(run_dir, java, heap, flags, os.path.join(logs, tag + ".server.log"))
    bot_proc = None
    rss_mb = heap_res_mb = None
    try:
        mark = srv.mark()
        bot_proc = start_bots(bots, meta.get("client_version", client_for(meta["version"])),
                              os.path.join(logs, tag + ".bots.log"))
        wait_bots(srv, bots, mark)
        for cmd in variant.get("commands", []) + group.get("commands", []):
            srv.send(cmd)
        time.sleep(2)
        param_str = " ".join(f"{k}={v}" for k, v in params.items())
        srv.send(f"bench workload {scenario} {param_str}".strip())
        srv.wait_for(r"BENCH-WORKLOAD", 60, mark)
        time.sleep(warmup)
        mark = srv.mark()
        srv.send("bench measure start")
        srv.wait_for(r"BENCH-MEASURING", 30, mark)
        time.sleep(measure)
        name = f"{tag}.json"
        srv.send(f"bench measure stop {name}")
        srv.wait_for(r"BENCH-SAVED " + re.escape(name), 120, mark)
        rss_mb, heap_res_mb = memory.sample(srv.p.pid, java)
        cross = srv.mark()
        srv.send("spark tps")
        srv.send("mspt")
        time.sleep(3)
        spark_lines = [scrub(x) for x in srv.since(cross)
                       if ("\u26a1" in x or re.search(r"tick times|\d+(\.\d+)?/\d", x)) and "BENCH" not in x][:16]
        kicked = bot_proc.count(r"BOT-KICKED|BOT-LEFT")
    finally:
        if bot_proc:
            bot_proc.stop(command=None, timeout=20)
        code = srv.stop()
    probe = json.load(open(os.path.join(run_dir, "plugins", "BenchProbe", name)))
    raw_dir = os.path.join(out, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    json.dump(probe, open(os.path.join(raw_dir, name), "w"))
    summary = stats.summarize_run(probe)
    summary.update({
        "group": group["id"], "variant": variant["id"], "repeat": repeat, "order": order,
        "software": meta["software"], "minecraft": meta["version"], "build": str(meta["build"]),
        "java": java_full, "flags": flags_label, "heap": heap, "scenario": scenario, "bots": bots,
        "warmup_s": warmup, "measure_s": measure, "startup_s": startup, "exit_code": code,
        "bots_kicked": kicked, "client_version": meta.get("client_version"),
        "plugins": [p["plugin"] + " " + p["version"] for p in meta.get("plugins", [])],
        "rss_mb": rss_mb,
        # Memory outside the Java heap: resident memory minus the resident pages of the heap mappings
        # (see memory.py). This is what a container limit must leave free above -Xmx.
        "heap_committed_mb": probe.get("heap_committed_mb"),
        "heap_resident_mb": heap_res_mb,
        "rss_over_heap_mb": rss_mb - heap_res_mb if rss_mb is not None and heap_res_mb is not None else None,
        "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "crosscheck": spark_lines,
    })
    with open(os.path.join(out, "runs.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(summary) + "\n")
    log(f"  mspt mean {summary['mspt_mean']} p95 {summary['mspt_p95']} tps {summary['tps']} "
        f"cpu/tick {summary['main_cpu_ms_per_tick']} entities {summary['entities_avg']}")
    return summary


def cmd_run(a):
    groups = {g["id"]: g for g in load_groups()["groups"]}
    group = groups[a.group]
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    work_by_sw = {}
    for item in a.work:
        sw, _, path = item.rpartition("=")
        path = os.path.abspath(path)
        meta = json.load(open(os.path.join(path, "meta.json")))
        work_by_sw[sw or meta["software"]] = path
    a.default_software = next(iter(work_by_sw))
    meta = json.load(open(os.path.join(work_by_sw[a.default_software], "meta.json")))
    variants = [v for v in group["variants"] if variant_applies(v, meta)
                and v.get("software", a.default_software) in work_by_sw]
    if a.only:
        variants = [v for v in variants if v["id"] in a.only.split(",")]
    for k, path in work_by_sw.items():
        m = json.load(open(os.path.join(path, "meta.json")))
        json.dump(m, open(os.path.join(out, f"meta-{k}.json"), "w"), indent=2)
    log(f"group {group['id']}: {len(variants)} variants x {a.repeats} repeats")
    failures = 0
    for r in range(a.repeats):
        shift = r % len(variants)
        order = variants[shift:] + variants[:shift]
        for i, v in enumerate(order):
            for attempt in range(2):
                try:
                    one_run(work_by_sw, group, v, r, i, out, a)
                    break
                except (RuntimeError, TimeoutError, FileNotFoundError, json.JSONDecodeError) as e:
                    log(f"  run failed ({e}), attempt {attempt + 1}")
                    if attempt == 1:
                        failures += 1
    log(f"done, {failures} failed runs")
    return 1 if failures > len(variants) else 0


def cmd_matrix(a):
    """GitHub Actions matrix: one job per group and Minecraft version."""
    wanted = None if a.groups in ("", "all") else set(a.groups.split(","))
    include = []
    for g in load_groups()["groups"]:
        if g.get("smoke_only") or (wanted and g["id"] not in wanted):
            continue
        for ver in a.versions.split(","):
            only = g.get("only_versions")
            label = ver if ver != "latest-stable" else "26"
            if only and not any(label.startswith(o) for o in only):
                continue
            include.append({"group": g["id"], "version": ver,
                            "pregen": g.get("pregen_radius", 416),
                            "software": sorted({v.get("software", "paper") for v in g["variants"]})})
    print(json.dumps({"include": include}))


def cmd_list(_a):
    for g in load_groups()["groups"]:
        print(f"{g['id']:24} {g['scenario']:10} {len(g['variants'])} variants  {g['title']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--software", default="paper")
    p.add_argument("--version", default="latest-stable")
    p.add_argument("--work", required=True)
    p.add_argument("--java", default="auto", help="Java major version for the first start (auto = the minimum the version needs)")
    p.add_argument("--jar", help="server jar for software that has no download API (Spigot)")
    p.add_argument("--probe", default=os.path.join(ROOT, "bench", "probe", "target", "BenchProbe.jar"))
    p.add_argument("--pregen", type=int, default=416, help="pregenerate a square of this radius in blocks (0 = none)")
    p.add_argument("--heap", default="4G")
    p.set_defaults(fn=cmd_prepare)
    r = sub.add_parser("run")
    r.add_argument("--work", action="append", required=True,
                   help="work folder from prepare; repeat as software=path for software comparisons")
    r.add_argument("--group", required=True)
    r.add_argument("--repeats", type=int, default=5)
    r.add_argument("--out", required=True)
    r.add_argument("--only", help="comma separated variant ids")
    r.add_argument("--heap", default="4G")
    r.add_argument("--warmup", type=float, default=40)
    r.add_argument("--measure", type=float, default=75)
    r.add_argument("--force-warmup", type=float, help="override every group's warmup (quick checks)")
    r.add_argument("--force-measure", type=float, help="override every group's measurement time (quick checks)")
    r.set_defaults(fn=cmd_run)
    mx = sub.add_parser("matrix")
    mx.add_argument("--groups", default="all")
    mx.add_argument("--versions", default="latest-stable,1.21.11")
    mx.set_defaults(fn=cmd_matrix)
    li = sub.add_parser("list")
    li.set_defaults(fn=cmd_list)
    a = ap.parse_args()
    sys.exit(a.fn(a) or 0)


if __name__ == "__main__":
    main()

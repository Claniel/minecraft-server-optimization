#!/usr/bin/env python3
"""Combine the runs.jsonl files of all benchmark jobs into one summary.

  python bench/harness/analyze.py --in artifacts --out results/latest

Writes summary.json (everything, machine readable), summary.csv (one row per
variant and metric) and runs.csv (one row per run).
"""
import argparse
import csv
import datetime
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stats  # noqa: E402

RUNNER = "GitHub-hosted ubuntu-latest runner for public repositories (4 vCPU, 16 GB RAM, SSD, per GitHub's docs)"
RUNNER_SOURCE = "https://docs.github.com/en/actions/reference/runners/github-hosted-runners"
DEFAULT_METRICS = ["mspt_mean", "mspt_p95", "main_cpu_ms_per_tick"]
RUN_FIELDS = ["minecraft", "software", "build", "java", "group", "variant", "repeat", "order", "flags", "heap", "bots",
              "mspt_mean", "mspt_p50", "mspt_p95", "mspt_p99", "mspt_max", "ticks_over_50ms_pct", "tps",
              "main_cpu_ms_per_tick", "process_cpu_cores", "entities_avg", "mobs_end", "items_end", "orbs_end",
              "chunks_avg", "new_chunks_per_s", "heap_used_avg_mb", "heap_used_max_mb", "gc_pause_count",
              "gc_pause_total_ms", "gc_pause_max_ms", "rss_mb", "rss_over_heap_mb", "startup_s", "bots_kicked", "date"]


def load(indir):
    runs, metas = [], {}
    for path in glob.glob(os.path.join(indir, "**", "runs.jsonl"), recursive=True):
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if line:
                runs.append(json.loads(line))
    for path in glob.glob(os.path.join(indir, "**", "meta-*.json"), recursive=True):
        m = json.load(open(path, encoding="utf-8"))
        key = (m["software"], m["version"])
        old = metas.get(key)
        # Jobs pregenerate different sizes; keep the largest pregeneration for the speed table.
        if old is None or ((m.get("pregen") or {}).get("chunks", 0) > (old.get("pregen") or {}).get("chunks", 0)):
            metas[key] = m
    return runs, metas


SAME_LOAD_TOLERANCE = 0.3


def check_same_load(group, variants, base_id, vlist):
    """In groups that compare servers or JVMs on one workload, a variant whose players saw a very different
    world (far fewer loaded chunks or entities than the baseline) did not get the same test. Its numbers stay
    in the data, but it gets no verdict."""
    base_runs = variants.get(base_id, [])
    for v in vlist:
        if v["baseline"]:
            continue
        for m in group.get("same_load", []):
            base_vals = [x[m] for x in base_runs if x.get(m) is not None]
            vals = [x[m] for x in variants.get(v["id"], []) if x.get(m) is not None]
            if not base_vals or not vals:
                continue
            bm, vm = stats.mean(base_vals), stats.mean(vals)
            if bm and abs(vm / bm - 1) > SAME_LOAD_TOLERANCE:
                v["not_comparable"] = {"metric": m, "mean": stats.r(vm, 1), "baseline_mean": stats.r(bm, 1)}
                for c in v["vs_baseline"].values():
                    c["verdict"] = "not comparable"
                break


def valid(run):
    # A run where bots fell off or the server could not keep 1 tick per second is not comparable.
    return run.get("players_min", run.get("bots", 0)) >= run.get("bots", 0) and (run.get("tps") or 0) > 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="indir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--replace", action="store_true", help="do not merge with the results already in --out")
    a = ap.parse_args()
    groups = {g["id"]: g for g in json.load(open(os.path.join(HERE, "groups.json")))["groups"]}
    runs, metas = load(a.indir)
    if not runs:
        raise SystemExit("no runs found")
    os.makedirs(a.out, exist_ok=True)
    # Merge with earlier results: a new run of a group replaces that group's old runs, the rest stay.
    old_runs_path = os.path.join(a.out, "runs.jsonl")
    if os.path.exists(old_runs_path) and not a.replace:
        fresh = {(r["minecraft"], r["group"]) for r in runs}
        for line in open(old_runs_path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                if (r["minecraft"], r["group"]) not in fresh:
                    runs.append(r)
    old_meta_path = os.path.join(a.out, "meta.json")
    if os.path.exists(old_meta_path) and not a.replace:
        for m in json.load(open(old_meta_path, encoding="utf-8")):
            metas.setdefault((m["software"], m["version"]), m)
    with open(old_runs_path, "w", encoding="utf-8") as f:
        for r in sorted(runs, key=lambda r: (r["minecraft"], r["group"], r["variant"], r["repeat"])):
            f.write(json.dumps(r, sort_keys=True) + "\n")
    json.dump(list(metas.values()), open(old_meta_path, "w", encoding="utf-8"), indent=1, sort_keys=True)

    dropped = [r for r in runs if not valid(r)]
    runs = [r for r in runs if valid(r)]
    by = {}
    for r in runs:
        # Software comparisons group by the Minecraft version only; the variant is the software.
        by.setdefault((r["minecraft"], r["group"]), {}).setdefault(r["variant"], []).append(r)

    out_groups = []
    csv_rows = []
    for (mc, gid), variants in sorted(by.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        g = groups.get(gid)
        if not g or g.get("smoke_only"):
            continue
        metrics = g.get("metrics", DEFAULT_METRICS)
        base_id = next((v["id"] for v in g["variants"] if v.get("baseline")), g["variants"][0]["id"])
        base_runs = variants.get(base_id, [])
        vlist = []
        for v in g["variants"]:
            vr = variants.get(v["id"])
            if not vr:
                continue
            st, cmp = {}, {}
            for m in metrics:
                vals = [x.get(m) for x in vr if x.get(m) is not None]
                if not vals:
                    continue
                st[m] = {"mean": stats.r(stats.mean(vals), 3), "sd": stats.r(stats.stdev(vals), 3),
                         "min": stats.r(min(vals), 3), "max": stats.r(max(vals), 3), "values": vals}
                if v["id"] != base_id and base_runs:
                    cmp[m] = stats.compare([x.get(m) for x in base_runs], vals)
                csv_rows.append({"minecraft": mc, "group": gid, "variant": v["id"], "label": v["label"],
                                 "runs": len(vr), "metric": m, "mean": st[m]["mean"], "sd": st[m]["sd"],
                                 "vs_baseline_pct": cmp.get(m, {}).get("pct"), "p": cmp.get(m, {}).get("p"),
                                 "verdict": cmp.get(m, {}).get("verdict", "baseline" if v["id"] == base_id else "")})
            first = vr[0]
            vlist.append({
                "id": v["id"], "label": v["label"], "baseline": v["id"] == base_id, "runs": len(vr),
                "settings": v.get("settings", {}), "flags": first.get("flags"), "java": first.get("java"),
                "software": first.get("software"), "build": first.get("build"),
                "java_flags": first.get("java_flags", []),
                "stats": st, "vs_baseline": cmp,
            })
        check_same_load(g, variants, base_id, vlist)
        dates = sorted(x["date"] for vr in variants.values() for x in vr)
        sample = (variants.get(base_id) or next(iter(variants.values())))[0]
        out_groups.append({
            "id": gid, "title": g["title"], "minecraft": mc, "scenario": g["scenario"], "bots": sample.get("bots"),
            "warmup_s": sample.get("warmup_s"), "measure_s": sample.get("measure_s"),
            "software": sample.get("software"), "build": sample.get("build"), "java": sample.get("java"),
            "client_version": sample.get("client_version"), "plugins": sample.get("plugins", []),
            "group_settings": g.get("settings", {}), "note": g.get("note"),
            "primary": g.get("primary", metrics[0]), "metrics": metrics,
            "first_run": dates[0], "last_run": dates[-1], "variants": vlist,
        })

    versions = []
    for (sw, ver), m in sorted(metas.items()):
        versions.append({"software": sw, "minecraft": ver, "build": str(m.get("build")), "java": m.get("java"),
                         "client_version": m.get("client_version"), "plugins": m.get("plugins", []),
                         "pregeneration": m.get("pregen"), "startup_s": m.get("startup_s")})
    summary = {
        "schema_version": 1,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runner": RUNNER,
        "runner_source": RUNNER_SOURCE,
        "method": {
            "runs_per_variant": max((v["runs"] for g in out_groups for v in g["variants"]), default=0),
            "order": "variants rotate every repeat on the same runner, so drift hits all of them",
            "test": "exact permutation test on per run means, two sided; measurable only if p < 0.05 and the difference is larger than twice the standard deviation of the baseline runs",
            "mspt": "duration of every tick from Paper's ServerTickEndEvent, in milliseconds",
            "main_cpu_ms_per_tick": "CPU time of the main server thread divided by the number of ticks (works on Spigot too)",
            "dropped_runs": len(dropped),
        },
        "versions": versions,
        "groups": out_groups,
    }
    json.dump(summary, open(os.path.join(a.out, "summary.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(a.out, "summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()) if csv_rows else ["minecraft"])
        w.writeheader()
        w.writerows(csv_rows)
    with open(os.path.join(a.out, "runs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RUN_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(runs, key=lambda r: (r["minecraft"], r["group"], r["variant"], r["repeat"])):
            w.writerow(r)
    print(f"{len(runs)} runs ({len(dropped)} dropped) in {len(out_groups)} group results -> {a.out}")


if __name__ == "__main__":
    main()

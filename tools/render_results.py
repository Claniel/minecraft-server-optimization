#!/usr/bin/env python3
"""Turn results/latest/summary.json into charts, tables and machine readable data.

  python tools/render_results.py

* results/latest/charts/<group>-<minecraft>.svg  dot plots, one dot per run
* guide/*.md and README.md                         tables between <!-- results:ID --> markers
* guide/config/*.md                                option tables between <!-- settings:FILE --> markers
* data/recommendations.json                        the "measured" and "defaults" fields
* site/generated/hero.html                         the tick budget on the home page

Needs PyYAML (to read the captured default configs).
"""
import glob
import html
import json
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LATEST = os.path.join(ROOT, "results", "latest")
CHARTS = os.path.join(LATEST, "charts")
DEFAULTS = os.path.join(ROOT, "results", "defaults")
RECS = os.path.join(ROOT, "data", "recommendations.json")

LABELS = {
    "mspt_mean": ("MSPT mean", "ms"), "mspt_p50": ("MSPT median", "ms"), "mspt_p95": ("MSPT p95", "ms"),
    "mspt_p99": ("MSPT p99", "ms"), "mspt_max": ("Slowest tick", "ms"),
    "main_cpu_ms_per_tick": ("Main thread CPU per tick", "ms"), "process_cpu_cores": ("CPU cores busy", ""),
    "entities_avg": ("Entities", ""), "items_end": ("Items at end", ""), "orbs_end": ("XP orbs at end", ""),
    "mobs_end": ("Mobs at end", ""), "chunks_avg": ("Loaded chunks", ""), "new_chunks_per_s": ("New chunks per second", ""),
    "heap_used_avg_mb": ("Heap used", "MB"), "gc_pause_total_ms": ("GC pauses, total", "ms"),
    "gc_pause_max_ms": ("Longest GC pause", "ms"), "rss_over_heap_mb": ("Memory above the heap", "MB"), "tps": ("TPS", ""),
}
VERDICT_WORD = {"lower": "lower", "higher": "higher", "within noise": "no measurable change", "not comparable": "not comparable"}


def fmt(x, unit=""):
    if x is None:
        return "n/a"
    if abs(x) >= 100:
        s = f"{x:,.0f}"
    elif abs(x) >= 10:
        s = f"{x:.1f}"
    else:
        s = f"{x:.2f}"
    return f"{s} {unit}".strip()


def load_summary():
    path = os.path.join(LATEST, "summary.json")
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None


def group_results(summary, gid):
    if not summary:
        return []
    out = [g for g in summary["groups"] if g["id"] == gid]
    # newest Minecraft version first
    return sorted(out, key=lambda g: [int(p) if p.isdigit() else 0 for p in re.split(r"[.\-]", g["minecraft"])], reverse=True)


def slug(mc):
    return mc.replace(".", "-")


# ---------------------------------------------------------------- charts

def chart_svg(g):
    metric = g["primary"]
    label, unit = LABELS.get(metric, (metric, ""))
    rows = [v for v in g["variants"] if metric in v["stats"]]
    if not rows:
        return None
    vmax = max(max(v["stats"][metric]["values"]) for v in rows)
    vmax = vmax * 1.12 if vmax > 0 else 1
    W, LEFT, RIGHT, ROW, TOP = 760, 270, 150, 38, 14
    plot = W - LEFT - RIGHT
    H = TOP + ROW * len(rows) + 64

    def x(v):
        return LEFT + plot * v / vmax

    # clean ticks
    raw = vmax / 4
    mag = 10 ** len(str(int(raw))) / 10 if raw >= 1 else 0.1
    step = max(mag * round(raw / mag), mag) if raw >= 1 else round(raw, 2) or 0.1
    ticks = []
    t = 0.0
    while t <= vmax + 1e-9:
        ticks.append(t)
        t += step
    title = f"{g['title']}, {g['software'].title()} {g['minecraft']}: {label.lower()} per run"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t-{g["id"]}-{slug(g["minecraft"])}" font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
           f'<title id="t-{g["id"]}-{slug(g["minecraft"])}">{html.escape(title)}</title>',
           "<style>.s{fill:#ffffff}.i{fill:#1c2230}.i2{fill:#4f5868}.g{stroke:#e3e7ec}.ax{stroke:#c2c7cf}"
           ".base{fill:#8b93a1}.low{fill:#0aac23}.high{fill:#dc3c3d}.noise{fill:none;stroke:#8b93a1;stroke-width:2}"
           ".m{stroke:#1c2230;stroke-width:2.5}.ring{stroke:#ffffff;stroke-width:2}"
           "@media (prefers-color-scheme: dark){.s{fill:#1a1e26}.i{fill:#e7eaf0}.i2{fill:#a2aab8}.g{stroke:#2c323d}.ax{stroke:#474d58}"
           ".m{stroke:#e7eaf0}.ring{stroke:#1a1e26}.base{fill:#8b93a1}.noise{stroke:#8b93a1}}</style>",
           f'<rect class="s" x="0" y="0" width="{W}" height="{H}" rx="8"/>']
    y_axis = TOP + ROW * len(rows)
    for t in ticks:
        out.append(f'<line class="g" x1="{x(t):.1f}" y1="{TOP - 4}" x2="{x(t):.1f}" y2="{y_axis}" stroke-width="1"/>')
        out.append(f'<text class="i2" x="{x(t):.1f}" y="{y_axis + 18}" font-size="12" text-anchor="middle">{fmt(t)}</text>')
    out.append(f'<line class="ax" x1="{LEFT}" y1="{y_axis}" x2="{LEFT + plot}" y2="{y_axis}" stroke-width="1"/>')
    out.append(f'<text class="i2" x="{LEFT + plot / 2:.0f}" y="{y_axis + 38}" font-size="12" text-anchor="middle">{html.escape(label)}{", " + unit if unit else ""} (each dot is one run, the line is the mean)</text>')
    for i, v in enumerate(rows):
        cy = TOP + ROW * i + ROW / 2
        st = v["stats"][metric]
        cmpd = v["vs_baseline"].get(metric, {})
        verdict = "baseline" if v["baseline"] else cmpd.get("verdict", "within noise")
        cls = {"baseline": "base", "lower": "low", "higher": "high"}.get(verdict, "noise")
        name = v["label"] if len(v["label"]) <= 40 else v["label"][:38] + "..."
        out.append(f'<text class="i" x="{LEFT - 12}" y="{cy + 4:.1f}" font-size="13" text-anchor="end">{html.escape(name)}</text>')
        for k, val in enumerate(st["values"]):
            jitter = ((k % 3) - 1) * 5
            out.append(f'<circle class="{cls} ring" cx="{x(val):.1f}" cy="{cy + jitter:.1f}" r="4.5" paint-order="stroke">'
                       f'<title>{html.escape(v["label"])}, run {k + 1}: {fmt(val, unit)}</title></circle>')
        out.append(f'<line class="m" x1="{x(st["mean"]):.1f}" y1="{cy - 11:.1f}" x2="{x(st["mean"]):.1f}" y2="{cy + 11:.1f}"/>')
        right = fmt(st["mean"], unit)
        if not v["baseline"] and cmpd.get("pct") is not None:
            word = {"lower": "lower", "higher": "higher"}.get(verdict, "same")
            if verdict == "not comparable":
                right += "  not comparable"
            else:
                right += f"  {cmpd['pct']:+.0f}% {word}" if word != "same" else "  no change"
        out.append(f'<text class="i2" x="{LEFT + plot + 12}" y="{cy + 4:.1f}" font-size="12.5">{html.escape(right)}</text>')
    ly = H - 14
    lx = LEFT
    for cls, text in (("base", "baseline"), ("low", "measurably lower"), ("high", "measurably higher"), ("noise", "within noise")):
        out.append(f'<circle class="{cls}" cx="{lx + 5}" cy="{ly - 4}" r="4.5"/>')
        out.append(f'<text class="i2" x="{lx + 15}" y="{ly}" font-size="12">{text}</text>')
        lx += 22 + len(text) * 6.6
    out.append("</svg>")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- markdown blocks

def headline_block(summary):
    if not summary:
        return "_The first benchmark run has not finished yet. Until then every recommendation links its primary source._\n"
    rows = []
    for g in summary["groups"]:
        if g["id"] == "server-software":
            continue
        for v in g["variants"]:
            c = v["vs_baseline"].get(g["primary"])
            if c and c["verdict"] in ("lower", "higher"):
                rows.append((g, v, c))
    newest = max((g["minecraft"] for g in summary["groups"]),
                 key=lambda m: [int(p) if p.isdigit() else 0 for p in re.split(r"[.\-]", m)], default=None)
    rows = [r for r in rows if r[0]["minecraft"] == newest]
    rows.sort(key=lambda r: r[2]["pct"])
    if not rows:
        return "_No setting has a measurable effect yet in the latest results._\n"
    out = [f"| Change (Paper {newest}) | Test | Measured | Change |", "|---|---|---|---|"]
    for g, v, c in rows[:10]:
        name, unit = LABELS.get(g["primary"], (g["primary"], ""))
        unit = f" {unit}" if unit else ""
        out.append(f"| {v['label']} | [{g['title']}](benchmarks.md#{g['id']}) "
                   f"| {name}: {fmt(c['base_mean'])} to {fmt(c['mean'])}{unit} | {c['pct']:+.0f}% |")
    out.append("")
    out.append(f"Measured {summary['generated_at'][:10]}. Only changes that beat the run to run noise are listed.\n")
    return "\n".join(out)


def pregen_speed_block(summary):
    rows = [v for v in (summary or {}).get("versions", []) if v.get("pregeneration")]
    if not rows:
        return "_Waiting for the first benchmark run._\n"
    out = ["| Server | Chunks | Time | Chunks per second | Average tick time meanwhile |", "|---|---|---|---|---|"]
    for v in rows:
        p = v["pregeneration"]
        out.append(f"| {v['software'].title()} {v['minecraft']} | {p['chunks']:,} | {p['seconds']:.0f} s | {p['chunks_per_s']} | {fmt(p.get('mspt_mean_during'))} ms |")
    out.append("")
    out.append(f"Chunky {rows[0]['pregeneration'].get('chunky', '')}, square area, measured {summary['generated_at'][:10]} on the runner described in [How we measure](benchmarks.md).\n")
    return "\n".join(out)


def _table_metrics():
    with open(os.path.join(ROOT, "bench", "harness", "groups.json"), encoding="utf-8") as f:
        return {g["id"]: g["table_metrics"] for g in json.load(f)["groups"] if g.get("table_metrics")}


TABLE_METRICS = _table_metrics()


def results_block(summary, gid):
    if gid == "headline":
        return headline_block(summary)
    if gid == "pregeneration-speed":
        return pregen_speed_block(summary)
    gs = group_results(summary, gid)
    if not gs:
        return ("_No benchmark results for this test yet. The weekly run will fill this in; "
                "see [how we measure](benchmarks.md)._\n")
    parts = []
    for g in gs:
        metrics = TABLE_METRICS.get(g["id"], g["metrics"][:4])
        sw = g["software"].title() if g["id"] != "server-software" else "Each server"
        when = g["last_run"][:10]
        parts.append(f"**{sw} {g['minecraft']}** (Paper build {g['build']}, Java {g['java']}, {g['bots']} simulated players, "
                     f"{len(g['variants'][0]['stats'].get(g['primary'], {}).get('values', []))} runs per row, measured {when})\n")
        parts.append(f"![{html.escape(g['title'])}, {g['minecraft']}](RESULTS/charts/{g['id']}-{slug(g['minecraft'])}.svg)\n")
        head = "| Setting | " + " | ".join(f"{LABELS.get(m, (m,))[0]}" + (f" ({LABELS[m][1]})" if LABELS.get(m, ("", ""))[1] else "") for m in metrics) + " | Result |"
        parts.append(head)
        parts.append("|" + "---|" * (len(metrics) + 2))
        for v in g["variants"]:
            cells = []
            for m in metrics:
                st = v["stats"].get(m)
                if not st:
                    cells.append("n/a")
                    continue
                c = v["vs_baseline"].get(m)
                cell = f"{fmt(st['mean'])} ± {fmt(st['sd'])}"
                if c and c.get("pct") is not None and c["verdict"] in ("lower", "higher"):
                    cell += f" ({c['pct']:+.0f}%)"
                cells.append(cell)
            if v["baseline"]:
                result = "baseline"
            else:
                c = v["vs_baseline"].get(g["primary"], {})
                result = VERDICT_WORD.get(c.get("verdict"), c.get("verdict", ""))
                nc = v.get("not_comparable")
                if nc:
                    what = LABELS.get(nc["metric"], (nc["metric"],))[0].lower()
                    result = (f"not comparable: {what} {fmt(nc['mean'])} against {fmt(nc['baseline_mean'])} "
                              f"for the baseline, so the players did not get the same test")
                elif c.get("p") is not None:
                    result += f", p = {c['p']:.3f}"
            parts.append(f"| {v['label']} | " + " | ".join(cells) + f" | {result} |")
        parts.append("")
    parts.append("Numbers are mean ± standard deviation across runs. \"No measurable change\" means the difference was "
                 "smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).\n")
    return "\n".join(parts)


def rel_prefix(md_path, target_dir):
    return os.path.relpath(target_dir, os.path.dirname(md_path)).replace(os.sep, "/")


def replace_blocks(path, render):
    text = open(path, encoding="utf-8").read()
    rx = re.compile(r"(<!-- (results|settings|details|plugins):([\w.\-/]+) -->\n)(.*?)(<!-- /\2 -->)", re.S)

    def sub(m):
        body = render(m.group(2), m.group(3), path)
        return m.group(1) + body.rstrip("\n") + "\n" + m.group(5)

    new = rx.sub(sub, text)
    if new != text:
        open(path, "w", encoding="utf-8").write(new)
        return True
    return False


# ---------------------------------------------------------------- defaults and settings

def default_value(software, version, file, path):
    f = os.path.join(DEFAULTS, f"{software}-{version}", file)
    if not os.path.exists(f):
        return None
    if file.endswith(".properties"):
        for line in open(f, encoding="utf-8"):
            if line.startswith(path + "="):
                return line.split("=", 1)[1].strip()
        return None
    node = yaml.safe_load(open(f, encoding="utf-8")) or {}
    for k in path.split("."):
        if not isinstance(node, dict) or k not in node:
            return None
        node = node[k]
    return node


def default_versions():
    out = {}
    for d in glob.glob(os.path.join(DEFAULTS, "*-*")):
        sw, _, ver = os.path.basename(d).partition("-")
        out.setdefault(sw, []).append(ver)
    for sw in out:
        out[sw].sort(key=lambda v: [int(p) if p.isdigit() else 0 for p in re.split(r"[.\-]", v)], reverse=True)
    return out


def show(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, dict):
        return ", ".join(f"{k}: {show(x)}" for k, x in v.items())
    if v is None:
        return "n/a"
    return str(v)


def update_recommendations(summary):
    recs = json.load(open(RECS, encoding="utf-8"))
    vers = default_versions()
    for s in recs["settings"]:
        sw = "paper" if "paper" in s["software"] else s["software"][0]
        defaults = {}
        for ver in vers.get(sw, []):
            dv = default_value(sw, ver, s["file"], s["path"])
            if dv is not None:
                defaults[f"{sw} {ver}"] = dv
        if defaults:
            s["defaults_captured"] = defaults
        measured = []
        for ref in s.get("measured_by", []):
            for g in group_results(summary, ref["group"]):
                v = next((x for x in g["variants"] if x["id"] == ref["variant"]), None)
                if not v:
                    continue
                for metric in [g["primary"]] + [m for m in ref.get("metrics", []) if m != g["primary"]]:
                    c = v["vs_baseline"].get(metric)
                    if not c:
                        continue
                    measured.append({
                        "minecraft": g["minecraft"], "software": g["software"], "group": g["id"],
                        "variant": v["id"], "label": v["label"], "metric": metric,
                        "baseline_mean": c["base_mean"], "mean": c["mean"], "change_pct": c["pct"],
                        "p": c["p"], "runs": c["n"], "verdict": c["verdict"], "measured": g["last_run"][:10],
                    })
        s["measured"] = measured
    recs["benchmarks_generated_at"] = summary["generated_at"] if summary else None
    with open(RECS, "w", encoding="utf-8") as f:
        json.dump(recs, f, indent=1, ensure_ascii=False)
        f.write("\n")
    return recs


def measured_cell(s, page_path):
    rows = [m for m in s.get("measured", []) if m["metric"].startswith("mspt_mean") or m["metric"] == "main_cpu_ms_per_tick"]
    if not rows:
        return "not measured" if not s.get("measured_by") else "waiting for results"
    bits = []
    link = rel_prefix(page_path, os.path.join(ROOT, "guide")) + "/benchmarks.md#" + rows[0]["group"]
    for m in rows:
        if m["verdict"] in ("lower", "higher"):
            bits.append(f"{m['change_pct']:+.0f}% MSPT on {m['minecraft']}")
        else:
            bits.append(f"no measurable change on {m['minecraft']}")
    return f"[{'; '.join(bits)}]({link})"


def settings_block(recs, file, page_path):
    rows = [s for s in recs["settings"] if s["file"] == file]
    if not rows:
        return "_No settings listed yet._\n"
    out = ["| Option | Default | Try | Measured effect | Changes gameplay? |", "|---|---|---|---|---|"]
    for s in rows:
        d = s.get("defaults_captured") or {}
        default = show(next(iter(d.values()))) if d else show(s.get("default"))
        if d and len({show(v) for v in d.values()}) > 1:
            default = ", ".join(f"{show(v)} ({k.split(' ')[1]})" for k, v in d.items())
        rec = s.get("recommended", {})
        try_ = rec.get("text") or show(rec.get("value"))
        anchor = s["id"]
        out.append(f"| [`{s['path']}`](#{anchor}) | `{default}` | {try_} | {measured_cell(s, page_path)} | {s.get('gameplay_impact', 'unknown')} |")
    out.append("")
    return "\n".join(out)


SOURCE_NAMES = [("docs.papermc.io", "PaperMC docs"), ("minecraft.wiki", "Minecraft Wiki"), ("purpurmc.org", "Purpur docs"),
                ("github.com/PurpurMC", "Purpur source"), ("leafmc.one", "Leaf docs"), ("spigotmc.org", "SpigotMC"),
                ("spark.lucko.me", "spark docs"), ("openjdk.org", "OpenJDK"), ("docs.oracle.com", "Oracle Java docs")]


def source_name(url):
    for key, name in SOURCE_NAMES:
        if key in url:
            return name
    return url.split("/")[2]


def measured_sentence(m):
    label = m["label"]
    if m["verdict"] in ("lower", "higher"):
        return (f"{m['software'].title()} {m['minecraft']}: {label} gave {abs(m['change_pct']):.0f}% {m['verdict']} "
                f"{LABELS.get(m['metric'], (m['metric'],))[0]} ({fmt(m['mean'])} vs {fmt(m['baseline_mean'])} ms, "
                f"{m['runs']} runs each, p = {m['p']:.3f}, measured {m['measured']}).")
    if m["verdict"] == "within noise":
        return (f"{m['software'].title()} {m['minecraft']}: {label} made no measurable difference to "
                f"{LABELS.get(m['metric'], (m['metric'],))[0]} ({fmt(m['mean'])} vs {fmt(m['baseline_mean'])} ms, "
                f"{m['runs']} runs each, measured {m['measured']}).")
    return f"{m['software'].title()} {m['minecraft']}: {label}: {m['verdict']}."


def details_block(recs, file, page_path):
    rows = [s for s in recs["settings"] if s["file"] == file]
    bench = rel_prefix(page_path, os.path.join(ROOT, "guide")) + "/benchmarks.md"
    out = []
    for s in rows:
        out.append(f"### `{s['path']}` {{#{s['id']}}}\n")
        out.append(s["summary"] + "\n")
        d = s.get("defaults_captured") or {}
        if d:
            vals = {}
            for k, v in d.items():
                vals.setdefault(show(v), []).append(k.split(" ", 1)[1])
            default = "; ".join(f"`{v}` ({', '.join(ks)})" for v, ks in vals.items())
            default += ", read from fresh servers"
        else:
            default = f"`{show(s.get('default'))}`"
        rec = s.get("recommended", {})
        lines = [f"- **Default:** {default}",
                 f"- **Try:** {rec.get('text') or show(rec.get('value'))}",
                 f"- **Changes gameplay:** {s['gameplay_impact']}"]
        main_metric = [m for m in s.get("measured", []) if m["metric"] in ("mspt_mean", "main_cpu_ms_per_tick")]
        if main_metric:
            for m in main_metric:
                lines.append(f"- **Measured:** {measured_sentence(m)} [See the runs]({bench}#{m['group']})")
        elif s.get("measured_by"):
            lines.append(f"- **Measured:** waiting for the first benchmark run. [Method]({bench})")
        else:
            lines.append("- **Measured:** not benchmarked; the advice comes from the sources below.")
        lines.append("- **Sources:** " + ", ".join(f"[{source_name(u)}]({u})" for u in s["sources"]))
        out.append("\n".join(lines) + "\n")
    return "\n".join(out)


def plugins_block():
    path = os.path.join(ROOT, "data", "plugin-profiles.json")
    if not os.path.exists(path):
        return "_The plugin profiles are not published yet._\n"
    data = json.load(open(path, encoding="utf-8"))
    out = []
    for p in sorted(data["plugins"], key=lambda p: p["name"].lower()):
        out.append(f"### {p['name']} {{#{p['id']}}}\n")
        status = "maintained" if p["status"] == "maintained" else "not maintained any more"
        bits = [f"Status: {status}"]
        if p.get("latest_mc"):
            bits.append(f"supports up to {p['latest_mc']}")
        if p.get("folia_support") is True:
            bits.append("Folia supported")
        elif p.get("folia_support") is False:
            bits.append("no Folia support")
        src = f" ([source]({p['status_source']}))" if p.get("status_source") else ""
        out.append(", ".join(bits) + f"{src}. [Docs]({p['docs']}).\n")
        if p.get("replaced_by"):
            out.append(f"Replaced by: {p['replaced_by']}.\n")
        if p["lag_sources"]:
            out.append("**What makes it lag**\n")
            out.extend(f"- {x['what']} ([source]({x['source']}))" for x in p["lag_sources"])
            out.append("")
        if p["settings"]:
            out.append("**Settings that help**\n")
            out.append("| File | Option | Default | Try | Why | Gameplay |")
            out.append("|---|---|---|---|---|---|")
            for x in p["settings"]:
                out.append(f"| {x['file']} | [`{x['path']}`]({x['source']}) | `{show(x.get('default'))}` | `{show(x.get('suggest'))}` | {x['why']} | {x['gameplay_impact']} |")
            out.append("")
        if p["tips"]:
            out.append("**Tips**\n")
            out.extend(f"- {x['text']} ([source]({x['source']}))" for x in p["tips"])
            out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------- hero

HERO_GROUPS = [("simulation-distance", "sd6"), ("view-distance", "vd6"), ("redstone", "alternate"),
               ("entity-activation", "moderate"), ("merge-radius", "r25"), ("hoppers", "listener-disable")]


def hero_html(summary):
    rows = []
    newest = None
    for gid, vid in HERO_GROUPS:
        gs = group_results(summary, gid)
        if not gs:
            continue
        g = gs[0]
        newest = newest or g
        base = next((v for v in g["variants"] if v["baseline"]), None)
        v = next((x for x in g["variants"] if x["id"] == vid), None)
        if not base or not v or "mspt_mean" not in v["stats"]:
            continue
        rows.append((g, base, v))
    if not rows:
        return ('<section class="budget"><h1>Minecraft server optimization, measured</h1>'
                '<p class="lead">Every recommendation in this guide is tested on real Paper servers with simulated players. '
                'The first benchmark run is on its way; until then the guide links the primary sources for every claim.</p></section>')
    scale = 50.0
    biggest = max(max(b["stats"]["mspt_mean"]["mean"], v["stats"]["mspt_mean"]["mean"]) for _, b, v in rows)
    while biggest > scale:
        scale *= 2
    items = []
    for i, (g, b, v) in enumerate(rows):
        bm = b["stats"]["mspt_mean"]["mean"]
        vm = v["stats"]["mspt_mean"]["mean"]
        c = v["vs_baseline"].get("mspt_mean", {})
        verdict = c.get("verdict", "within noise")
        cls = "after" if verdict == "lower" else ("worse" if verdict == "higher" else "")
        note = (f"{c['pct']:+.0f}%" if verdict in ("lower", "higher") else "no measurable change")
        items.append(
            f'<div class="tick-row"><a class="tick-name" href="PREFIX/benchmarks/#{g["id"]}">{html.escape(v["label"])}'
            f'<small>{html.escape(g["title"])}</small></a><div class="bars">'
            f'<div class="bar" style="--w:{100 * bm / scale:.1f}%;--d:{0.08 * i:.2f}s"><i></i><b>{fmt(bm)} ms default</b></div>'
            f'<div class="bar {cls}" style="--w:{100 * vm / scale:.1f}%;--d:{0.08 * i + 0.15:.2f}s"><i></i><b>{fmt(vm)} ms, {note}</b></div>'
            f'</div></div>')
    date = newest["last_run"][:10]
    return ('<section class="budget" aria-labelledby="hero-title">'
            '<h1 id="hero-title">Minecraft server optimization, measured</h1>'
            '<p class="lead">Every tick has 50 milliseconds. Each setting below was changed on a real Paper server with simulated '
            'players, run five times, and kept only if the difference beat the noise.</p>'
            f'<div class="tick"><div class="tick-head"><p>Average tick time, default vs changed</p>'
            f'<small>Paper {html.escape(newest["minecraft"])}, measured {date}. Full bar = {scale:.0f} ms.</small></div>'
            + "".join(items) +
            '<p class="tick-key"><span>default</span><span class="k-after">changed setting</span></p></div></section>')


def main():
    summary = load_summary()
    os.makedirs(CHARTS, exist_ok=True)
    if summary:
        for old in glob.glob(os.path.join(CHARTS, "*.svg")):
            os.remove(old)
        for g in summary["groups"]:
            svg = chart_svg(g)
            if svg:
                open(os.path.join(CHARTS, f"{g['id']}-{slug(g['minecraft'])}.svg"), "w", encoding="utf-8").write(svg)
    recs = update_recommendations(summary)

    def render(kind, key, path):
        if kind == "results":
            block = results_block(summary, key)
            block = block.replace("RESULTS/", rel_prefix(path, os.path.join(ROOT, "results", "latest")) + "/")
            if not path.startswith(os.path.join(ROOT, "guide")):
                block = block.replace("](benchmarks.md", "](guide/benchmarks.md")
            elif os.path.dirname(path) != os.path.join(ROOT, "guide"):
                block = block.replace("](benchmarks.md", "](../benchmarks.md")
            return block
        if kind == "settings":
            return settings_block(recs, key, path)
        if kind == "details":
            return details_block(recs, key, path)
        if kind == "plugins":
            return plugins_block()
        return ""

    changed = []
    for path in glob.glob(os.path.join(ROOT, "guide", "**", "*.md"), recursive=True) + [os.path.join(ROOT, "README.md")]:
        if os.path.exists(path) and replace_blocks(path, render):
            changed.append(os.path.relpath(path, ROOT))
    os.makedirs(os.path.join(ROOT, "site", "generated"), exist_ok=True)
    open(os.path.join(ROOT, "site", "generated", "hero.html"), "w", encoding="utf-8").write(hero_html(summary) + "\n")
    print(f"charts: {len(glob.glob(os.path.join(CHARTS, '*.svg')))}, updated: {', '.join(changed) or 'nothing'}")


if __name__ == "__main__":
    main()

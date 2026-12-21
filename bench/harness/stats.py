"""Small statistics helpers, standard library only.

The comparison is deliberately conservative: a variant only counts as a
measurable change when an exact permutation test on the per run means gives
p < 0.05 AND the difference is larger than the noise floor (twice the
standard deviation of the baseline runs). Everything else is reported as
"within noise".
"""
import itertools
import math
import random

PAUSE_COLLECTORS = ("G1 Young Generation", "G1 Old Generation", "Copy", "MarkSweepCompact",
                    "PS Scavenge", "PS MarkSweep", "Shenandoah Pauses")


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def stdev(xs):
    xs = list(xs)
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def percentile(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    if len(xs) == 1:
        return xs[0]
    pos = (len(xs) - 1) * q / 100.0
    lo = math.floor(pos)
    hi = math.ceil(pos)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def r(x, nd=2):
    return None if x is None else round(x, nd)


def is_pause(name):
    return name in PAUSE_COLLECTORS or name.endswith("Pauses")


def summarize_run(probe):
    ticks = probe.get("tick_ms") or []
    samples = probe.get("samples") or []
    elapsed = probe.get("elapsed_s") or 0.0
    sched = probe.get("scheduler_ticks") or 0
    pauses = [e["ms"] for e in probe.get("gc_events", []) if is_pause(e["name"])]
    out = {
        "ticks_n": len(ticks),
        "mspt_mean": r(mean(ticks)),
        "mspt_p50": r(percentile(ticks, 50)),
        "mspt_p95": r(percentile(ticks, 95)),
        "mspt_p99": r(percentile(ticks, 99)),
        "mspt_max": r(max(ticks) if ticks else None),
        "ticks_over_50ms_pct": r(100.0 * sum(1 for t in ticks if t > 50) / len(ticks) if ticks else None),
        "tps": r(probe.get("tps"), 2),
        "main_cpu_ms_per_tick": r(probe.get("main_thread_cpu_ms", 0) / sched if sched else None),
        "process_cpu_cores": r(probe.get("process_cpu_ms", 0) / (elapsed * 1000) if elapsed else None),
        "new_chunks": probe.get("new_chunks"),
        "new_chunks_per_s": r(probe.get("new_chunks", 0) / elapsed if elapsed else None, 1),
        "gc_pause_count": len(pauses),
        "gc_pause_total_ms": r(sum(pauses), 1),
        "gc_pause_max_ms": r(max(pauses) if pauses else 0.0, 1),
        "measured_s": r(elapsed, 1),
        "java_flags": probe.get("jvm_flags", []),
        "server_version": (probe.get("server") or {}).get("version"),
    }
    if samples:
        last = samples[-1]
        out.update({
            "entities_avg": r(mean(s["entities"] for s in samples), 0),
            "entities_end": last["entities"],
            "mobs_end": last["mobs"],
            "items_end": last["items"],
            "orbs_end": last["orbs"],
            "chunks_avg": r(mean(s["chunks"] for s in samples), 0),
            "heap_used_avg_mb": r(mean(s["heap_used_mb"] for s in samples), 0),
            "heap_used_max_mb": r(max(s["heap_used_mb"] for s in samples), 0),
            "players_min": min(s["players"] for s in samples),
        })
    return out


def permutation_p(a, b, max_exact=20000, samples=20000, seed=1):
    """Two sided p value for a difference in means between a and b."""
    a, b = list(a), list(b)
    if len(a) < 2 or len(b) < 2:
        return None
    observed = abs(mean(a) - mean(b))
    pooled = a + b
    n = len(a)
    total = math.comb(len(pooled), n)
    hits = 0
    count = 0
    if total <= max_exact:
        for idx in itertools.combinations(range(len(pooled)), n):
            s = set(idx)
            x = [pooled[i] for i in idx]
            y = [pooled[i] for i in range(len(pooled)) if i not in s]
            if abs(mean(x) - mean(y)) >= observed - 1e-12:
                hits += 1
            count += 1
    else:
        rng = random.Random(seed)
        for _ in range(samples):
            rng.shuffle(pooled)
            if abs(mean(pooled[:n]) - mean(pooled[n:])) >= observed - 1e-12:
                hits += 1
            count += 1
    return hits / count


def compare(base, other):
    """base and other are lists of per run values. Returns a verdict dict."""
    base = [x for x in base if x is not None]
    other = [x for x in other if x is not None]
    if len(base) < 2 or len(other) < 2:
        return {"verdict": "not enough runs", "n_base": len(base), "n": len(other)}
    mb, mo = mean(base), mean(other)
    diff = mo - mb
    pct = 100.0 * diff / mb if mb else None
    p = permutation_p(base, other)
    noise = 2 * stdev(base)
    if p is not None and p < 0.05 and abs(diff) > noise:
        verdict = "lower" if diff < 0 else "higher"
    else:
        verdict = "within noise"
    return {
        "base_mean": r(mb, 3), "mean": r(mo, 3), "base_sd": r(stdev(base), 3), "sd": r(stdev(other), 3),
        "diff": r(diff, 3), "pct": r(pct, 1), "p": r(p, 4), "noise_floor": r(noise, 3),
        "n_base": len(base), "n": len(other), "verdict": verdict,
    }

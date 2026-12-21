import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("bench/harness", "tools"):
    path = os.path.join(ROOT, sub)
    if path not in sys.path:
        sys.path.insert(0, path)


def fake_run(group, variant, repeat, mspt, **extra):
    run = {"minecraft": "26.3", "group": group, "variant": variant, "repeat": repeat, "date": "2026-12-20T03:00:00Z",
           "players_min": 4, "bots": 4, "tps": 20.0, "software": "paper", "build": "277", "java": 25,
           "mspt_mean": mspt, "mspt_p95": mspt * 1.5, "main_cpu_ms_per_tick": mspt * 0.8, "client_version": "26.1"}
    run.update(extra)
    return run

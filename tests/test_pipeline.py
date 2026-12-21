"""analyze.py on synthetic runs, then the renderer's blocks on that summary."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

import helpers
import render_results


def write_runs(folder, runs):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "runs.jsonl"), "w", encoding="utf-8") as f:
        for r in runs:
            f.write(json.dumps(r) + "\n")


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = [12.0, 12.2, 11.9, 12.1, 12.0]
        alt = [7.0, 7.1, 6.9, 7.05, 6.95]
        eigen = [11.9, 12.3, 12.0, 11.8, 12.1]
        runs = [helpers.fake_run("redstone", "vanilla", i, v) for i, v in enumerate(base)]
        runs += [helpers.fake_run("redstone", "alternate", i, v) for i, v in enumerate(alt)]
        runs += [helpers.fake_run("redstone", "eigencraft", i, v) for i, v in enumerate(eigen)]
        # A run where bots dropped out must be ignored.
        runs.append(helpers.fake_run("redstone", "eigencraft", 9, 1.0, players_min=1))
        write_runs(os.path.join(self.tmp.name, "in", "bench-redstone-26"), runs)
        self.out = os.path.join(self.tmp.name, "out")
        subprocess.run([sys.executable, "-I", os.path.join(helpers.ROOT, "bench", "harness", "analyze.py"),
                        "--in", os.path.join(self.tmp.name, "in"), "--out", self.out, "--replace"],
                       check=True, capture_output=True)
        with open(os.path.join(self.out, "summary.json"), encoding="utf-8") as f:
            self.summary = json.load(f)

    def tearDown(self):
        self.tmp.cleanup()

    def variant(self, vid):
        g = next(g for g in self.summary["groups"] if g["id"] == "redstone")
        return next(v for v in g["variants"] if v["id"] == vid)

    def test_verdicts(self):
        self.assertEqual(self.variant("alternate")["vs_baseline"]["mspt_mean"]["verdict"], "lower")
        self.assertEqual(self.variant("eigencraft")["vs_baseline"]["mspt_mean"]["verdict"], "within noise")
        self.assertEqual(self.variant("eigencraft")["runs"], 5)
        self.assertTrue(self.variant("vanilla")["baseline"])

    def test_csv_written(self):
        for name in ("summary.csv", "runs.csv", "runs.jsonl"):
            self.assertTrue(os.path.getsize(os.path.join(self.out, name)) > 0, name)

    def test_results_block(self):
        block = render_results.results_block(self.summary, "redstone")
        self.assertIn("| Setting |", block)
        self.assertIn("lower", block.lower())
        self.assertIn("no measurable change", block.lower())
        self.assertIn("RESULTS/charts/redstone-", block)

    def test_chart(self):
        g = next(g for g in self.summary["groups"] if g["id"] == "redstone")
        svg = render_results.chart_svg(g)
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("<title", svg)

    def test_headline(self):
        block = render_results.headline_block(self.summary)
        self.assertIn("benchmarks.md#redstone", block)

    def test_no_results_yet(self):
        self.assertIn("No benchmark results", render_results.results_block(None, "redstone"))


if __name__ == "__main__":
    unittest.main()

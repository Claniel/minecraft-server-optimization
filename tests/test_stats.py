import unittest

import helpers  # noqa: F401  (sets up the import path)
import stats


class StatsTest(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(stats.mean([1, 2, 3]), 2)
        self.assertIsNone(stats.mean([]))
        self.assertAlmostEqual(stats.stdev([2, 4, 4, 4, 5, 5, 7, 9]), 2.138, places=3)
        self.assertEqual(stats.percentile([1, 2, 3, 4, 5], 50), 3)
        self.assertEqual(stats.percentile([10, 20], 50), 15)

    def test_clear_difference_is_measurable(self):
        base = [10.0, 10.1, 9.9, 10.05, 9.95]
        fast = [8.0, 8.1, 7.9, 8.05, 7.95]
        c = stats.compare(base, fast)
        self.assertEqual(c["verdict"], "lower")
        self.assertLess(c["p"], 0.05)
        self.assertAlmostEqual(c["pct"], -20.0, places=0)

    def test_same_distribution_is_noise(self):
        base = [10.0, 11.0, 9.0, 10.5, 9.5]
        same = [10.2, 9.8, 10.9, 9.1, 10.0]
        self.assertEqual(stats.compare(base, same)["verdict"], "within noise")

    def test_noise_floor_blocks_small_but_consistent_wins(self):
        # Every variant run is lower and p is small, but the gap is below 2 standard deviations of the baseline.
        base = [10.0, 12.0, 8.0, 11.0, 9.0]
        other = [7.0, 7.1, 6.9, 7.0, 7.0]
        c = stats.compare(base, other)
        self.assertLess(c["p"], 0.05)
        self.assertLess(abs(c["diff"]), c["noise_floor"])
        self.assertEqual(c["verdict"], "within noise")

    def test_exact_permutation_minimum(self):
        # With 5 against 5 there are 252 splits; a perfect separation is the most extreme one on each side.
        p = stats.permutation_p([1, 2, 3, 4, 5], [6, 7, 8, 9, 10])
        self.assertAlmostEqual(p, 2 / 252, places=4)

    def test_too_few_runs(self):
        self.assertEqual(stats.compare([1.0], [2.0, 3.0])["verdict"], "not enough runs")

    def test_summarize_run(self):
        probe = {"elapsed_s": 10.0, "scheduler_ticks": 200, "tps": 20.0, "main_thread_cpu_ms": 2000.0,
                 "process_cpu_ms": 15000.0, "new_chunks": 50,
                 "tick_ms": [10.0] * 190 + [60.0] * 10,
                 "gc_events": [{"name": "G1 Young Generation", "action": "end of minor GC", "cause": "x", "ms": 5}],
                 "samples": [{"t": 1, "entities": 100, "mobs": 50, "items": 10, "orbs": 1, "chunks": 400, "players": 4,
                              "heap_used_mb": 900}]}
        s = stats.summarize_run(probe)
        self.assertAlmostEqual(s["mspt_mean"], 12.5)
        self.assertAlmostEqual(s["ticks_over_50ms_pct"], 5.0)
        self.assertAlmostEqual(s["main_cpu_ms_per_tick"], 10.0)
        self.assertEqual(s["players_min"], 4)


if __name__ == "__main__":
    unittest.main()

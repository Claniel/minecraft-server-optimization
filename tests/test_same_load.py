import unittest

import helpers  # noqa: F401
import analyze


def runs(n, chunks, entities):
    return [{"chunks_avg": chunks, "entities_avg": entities} for _ in range(n)]


class SameLoadTest(unittest.TestCase):
    def setUp(self):
        self.group = {"same_load": ["chunks_avg", "entities_avg"]}
        self.vlist = [
            {"id": "paper", "baseline": True, "vs_baseline": {}},
            {"id": "leaf", "baseline": False, "vs_baseline": {"mspt_mean": {"verdict": "lower"}}},
            {"id": "spigot", "baseline": False, "vs_baseline": {"mspt_mean": {"verdict": "lower"}}},
        ]
        self.variants = {"paper": runs(5, 3600, 1350), "leaf": runs(5, 3500, 1340), "spigot": runs(5, 680, 366)}

    def test_far_smaller_load_is_not_comparable(self):
        analyze.check_same_load(self.group, self.variants, "paper", self.vlist)
        spigot = self.vlist[2]
        self.assertEqual(spigot["vs_baseline"]["mspt_mean"]["verdict"], "not comparable")
        self.assertEqual(spigot["not_comparable"]["metric"], "chunks_avg")

    def test_similar_load_keeps_its_verdict(self):
        analyze.check_same_load(self.group, self.variants, "paper", self.vlist)
        self.assertEqual(self.vlist[1]["vs_baseline"]["mspt_mean"]["verdict"], "lower")
        self.assertNotIn("not_comparable", self.vlist[1])

    def test_groups_without_the_rule_are_untouched(self):
        analyze.check_same_load({}, self.variants, "paper", self.vlist)
        self.assertEqual(self.vlist[2]["vs_baseline"]["mspt_mean"]["verdict"], "lower")


if __name__ == "__main__":
    unittest.main()

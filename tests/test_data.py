"""The published JSON files: valid, consistent with the benchmark groups and the guide pages."""
import json
import os
import subprocess
import sys
import unittest

import helpers


def load(path):
    with open(os.path.join(helpers.ROOT, path), encoding="utf-8") as f:
        return json.load(f)


class DataTest(unittest.TestCase):
    def test_validator_passes(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(helpers.ROOT, "tools", "validate_data.py")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_every_setting_has_a_details_anchor(self):
        recs = load("data/recommendations.json")
        for s in recs["settings"]:
            with open(os.path.join(helpers.ROOT, "guide", s["page"] + ".md"), encoding="utf-8") as f:
                page = f.read()
            self.assertIn("{#" + s["id"] + "}", page, f"{s['id']} has no section on {s['page']}")

    def test_recommended_in_range(self):
        for s in load("data/recommendations.json")["settings"]:
            rec = s["recommended"]
            if isinstance(rec.get("value"), (int, float)) and not isinstance(rec.get("value"), bool):
                if "min" in rec:
                    self.assertGreaterEqual(rec["value"], rec["min"], s["id"])
                if "max" in rec:
                    self.assertLessEqual(rec["value"], rec["max"], s["id"])

    def test_plugin_profiles_cover_the_list(self):
        ids = {p["id"] for p in load("data/plugin-profiles.json")["plugins"]}
        wanted = {"worldguard", "coreprotect", "dynmap", "bluemap", "squaremap", "mcmmo", "jobs-reborn", "itemsadder",
                  "oraxen", "modelengine", "mythicmobs", "luckperms", "essentialsx", "citizens", "geyser", "floodgate",
                  "discordsrv", "chunky", "viaversion"}
        self.assertFalse(wanted - ids, f"missing profiles: {sorted(wanted - ids)}")

    def test_bots_only_connect_to_localhost(self):
        with open(os.path.join(helpers.ROOT, "bench", "bots", "bots.js"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn("const HOST = '127.0.0.1'", src)
        self.assertNotIn("--host", src)
        self.assertNotIn("process.env.HOST", src)


if __name__ == "__main__":
    unittest.main()

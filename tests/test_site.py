"""Builds the site into a temporary folder and checks the SEO basics on every page."""
import glob
import html as htmllib
import json
import os
import re
import subprocess
import sys
import unittest

import helpers

OUT = os.path.join(helpers.ROOT, "_site")


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([sys.executable, "-I", os.path.join(helpers.ROOT, "tools", "build_site.py"), "--check"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise AssertionError(r.stdout + r.stderr)
        cls.pages = [p for p in glob.glob(os.path.join(OUT, "**", "index.html"), recursive=True)]

    def test_pages_built(self):
        self.assertGreaterEqual(len(self.pages), 20)

    def test_each_page_has_seo_basics(self):
        for path in self.pages:
            with open(path, encoding="utf-8") as f:
                html = f.read()
            with self.subTest(page=os.path.relpath(path, OUT)):
                self.assertEqual(len(re.findall(r"<h1[\s>]", html)), 1)
                self.assertRegex(html, r'<link rel="canonical" href="https://claniel\.github\.io/minecraft-server-optimization/')
                self.assertIn('property="og:title"', html)
                self.assertIn('name="twitter:card"', html)
                desc = htmllib.unescape(re.search(r'<meta name="description" content="([^"]+)"', html).group(1))
                self.assertTrue(50 <= len(desc) <= 170, desc)
                for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
                    json.loads(block)
                self.assertNotRegex(html, r'<script[^>]+src="https?://')

    def test_sitemap_and_robots(self):
        with open(os.path.join(OUT, "sitemap.xml"), encoding="utf-8") as f:
            sitemap = f.read()
        self.assertEqual(sitemap.count("<loc>"), len(self.pages))
        with open(os.path.join(OUT, "robots.txt"), encoding="utf-8") as f:
            robots = f.read()
        self.assertIn("Sitemap: https://claniel.github.io/minecraft-server-optimization/sitemap.xml", robots)

    def test_data_is_published(self):
        for name in ("data/recommendations.json", "data/plugin-profiles.json",
                     "data/schema/recommendations.schema.json", "data/schema/plugin-profiles.schema.json"):
            self.assertTrue(os.path.exists(os.path.join(OUT, name)), name)


if __name__ == "__main__":
    unittest.main()

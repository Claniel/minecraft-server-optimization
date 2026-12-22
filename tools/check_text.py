#!/usr/bin/env python3
"""Text rules for everything in the repo: no long dashes, no machine paths,
nothing that identifies the computer a benchmark ran on.

  python tools/check_text.py
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DASHES = re.compile("[\u2014\u2013]| -- ")
# Local paths, user names and hardware details must never end up in published files.
# Some patterns are split so this file does not match itself in other tools' checks.
MACHINE = re.compile("|".join([
    r"/home/runner", r"/r" + r"oot/", r"/tmp/" + "cl" + "aude", "scratch" + "pad", r"C:\\\\Users",
    r"Linux \d+\.\d+\.\d+-\d+", r"Intel\(R\)", r"AMD EPYC", r"management-server-secret=[A-Za-z0-9]{20,}",
]))
SKIP_EXT = (".png", ".woff2", ".jar", ".ico")
# Code blocks may need "--" for command line flags; prose may not.
FENCE = re.compile(r"^(```|~~~)")


def tracked_files():
    try:
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-co", "--exclude-standard"],
                             capture_output=True, text=True, check=True).stdout.split("\n")
        return [f for f in out if f]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for d, _, fs in os.walk(ROOT):
            if "/." in d or "node_modules" in d or "_site" in d:
                continue
            files += [os.path.relpath(os.path.join(d, f), ROOT) for f in fs]
        return files


def main():
    problems = []
    for rel in tracked_files():
        if rel.endswith(SKIP_EXT) or rel.startswith(("_site/", "bench/bots/node_modules/", "artifacts/", "artifacts-reused/")) or "OFL" in rel:
            continue
        path = os.path.join(ROOT, rel)
        if not os.path.isfile(path):
            continue
        try:
            lines = open(path, encoding="utf-8").read().split("\n")
        except UnicodeDecodeError:
            continue
        in_code = False
        is_md = rel.endswith(".md")
        for n, line in enumerate(lines, 1):
            if is_md and FENCE.match(line.strip()):
                in_code = not in_code
            if re.search("[\u2014\u2013]", line):
                problems.append(f"{rel}:{n}: long dash")
            elif " -- " in line and is_md and not in_code and "`" not in line:
                problems.append(f"{rel}:{n}: ' -- ' in prose")
            if MACHINE.search(line) and rel != "tools/check_text.py" and "SCRUB" not in line:
                problems.append(f"{rel}:{n}: looks like machine specific text: {MACHINE.search(line).group(0)}")
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("text rules: ok")


if __name__ == "__main__":
    main()

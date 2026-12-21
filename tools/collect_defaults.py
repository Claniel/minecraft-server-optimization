#!/usr/bin/env python3
"""Copy the fresh default config files that the benchmark jobs captured into
results/defaults/<software>-<version>/, with generated secrets removed.

  python tools/collect_defaults.py artifacts results/defaults
"""
import glob
import json
import os
import re
import shutil
import sys

SECRETS = [
    (re.compile(r"^(management-server-secret|rcon\.password)=.*$", re.M), r"\1=<generated per server>"),
    (re.compile(r"^(\s*secret:\s*).+$", re.M), r"\1'<generated per server>'"),
    (re.compile(r"^#\w{3} \w{3} .*\d{4}$", re.M), "#<date>"),
]


def main(src, dest):
    seen = 0
    for meta_path in glob.glob(os.path.join(src, "*", "meta-*.json")):
        meta = json.load(open(meta_path, encoding="utf-8"))
        sw = meta["software"]
        base = os.path.join(os.path.dirname(meta_path), "defaults", sw)
        if not os.path.isdir(base):
            continue
        target = os.path.join(dest, f"{sw}-{meta['version']}")
        if os.path.isdir(target):
            shutil.rmtree(target)
        for f in glob.glob(os.path.join(base, "**", "*"), recursive=True):
            if not os.path.isfile(f):
                continue
            rel = os.path.relpath(f, base)
            out = os.path.join(target, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            text = open(f, encoding="utf-8").read()
            for rx, rep in SECRETS:
                text = rx.sub(rep, text)
            open(out, "w", encoding="utf-8").write(text)
        info = {k: meta.get(k) for k in ("software", "version", "build", "java")}
        json.dump(info, open(os.path.join(target, "about.json"), "w"), indent=1)
        seen += 1
    print(f"default configs for {seen} servers -> {dest}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

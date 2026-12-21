#!/usr/bin/env python3
"""Check data/*.json against data/schema/*.schema.json, plus a few rules a schema cannot express.

  pip install jsonschema && python tools/validate_data.py
"""
import json
import os
import sys

import jsonschema

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = [("data/recommendations.json", "data/schema/recommendations.schema.json"),
         ("data/plugin-profiles.json", "data/schema/plugin-profiles.schema.json")]


def main():
    problems = []
    groups = json.load(open(os.path.join(ROOT, "bench", "harness", "groups.json")))["groups"]
    variants = {(g["id"], v["id"]) for g in groups for v in g["variants"]}
    for data_path, schema_path in PAIRS:
        full = os.path.join(ROOT, data_path)
        if not os.path.exists(full):
            problems.append(f"{data_path} is missing")
            continue
        data = json.load(open(full, encoding="utf-8"))
        schema = json.load(open(os.path.join(ROOT, schema_path), encoding="utf-8"))
        v = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
        for err in sorted(v.iter_errors(data), key=lambda e: list(e.path)):
            problems.append(f"{data_path}: {'/'.join(map(str, err.path))}: {err.message}")
        key = "settings" if "settings" in data else "plugins"
        ids = [x["id"] for x in data.get(key, [])]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            problems.append(f"{data_path}: duplicate ids {sorted(dupes)}")
        if key == "settings":
            for s in data["settings"]:
                for ref in s.get("measured_by", []):
                    if (ref["group"], ref["variant"]) not in variants:
                        problems.append(f"{data_path}: {s['id']} points at unknown benchmark {ref['group']}/{ref['variant']}")
                page = os.path.join(ROOT, "guide", s.get("page", "") + ".md")
                if s.get("page") and not os.path.exists(page):
                    problems.append(f"{data_path}: {s['id']} points at missing page {s['page']}")
        else:
            names = [n.lower() for p in data["plugins"] for n in p["jar_names"]]
            dn = {n for n in names if names.count(n) > 1}
            if dn:
                problems.append(f"{data_path}: plugin name used twice {sorted(dn)}")
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("data files: ok")


if __name__ == "__main__":
    main()

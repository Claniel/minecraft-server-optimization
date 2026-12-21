# Contributing

Thanks for helping. This guide only works if every statement in it can be checked, so the rules are short:

1. **Every claim needs a source.** Link the official docs (PaperMC, Purpur, Leaf, spark, Chunky, the plugin's own wiki or default config, Java documentation) or a benchmark in this repository. "Everyone says so" is not a source.
2. **Write in your own words.** Do not copy text from other guides.
3. **Measured beats assumed.** If you think a setting matters, the best contribution is a benchmark variant that shows it.

## Fix or extend the text

The guide is plain Markdown in [guide/](guide/). Each page starts with a small front matter block (title, description, FAQ). Blocks between `<!-- results:... -->` and `<!-- /results -->`, `<!-- settings:... -->`, `<!-- details:... -->` and `<!-- plugins:... -->` are generated, so edit the data instead (see below).

Build and check the site locally:

```bash
pip install pyyaml markdown jsonschema
python tools/render_results.py
python tools/build_site.py --check
python tools/check_text.py
python -m unittest discover -s tests
node --test tests/js/*.test.js
```

The site is written to `_site/`. Open `_site/index.html` through any static file server.

## Add or change a setting

Edit [data/recommendations.json](data/recommendations.json). The schema is [data/schema/recommendations.schema.json](data/schema/recommendations.schema.json). Each entry needs the file, the YAML path, the default, a suggestion, the gameplay impact, a summary and at least one source. Run `python tools/validate_data.py` and `python tools/render_results.py`; the config page and the config helper pick it up.

## Add a plugin profile

Edit [data/plugin-profiles.json](data/plugin-profiles.json). Use the plugin's name from its `plugin.yml` in `jar_names`, so the config helper can match it in a pasted `/plugins` list. Every lag source, setting and tip needs a `source` link.

## Add a benchmark test

Benchmark groups live in [bench/harness/groups.json](bench/harness/groups.json). A group picks a workload from [the probe plugin](bench/probe/src/main/java/io/github/claniel/benchprobe/Workloads.java), a number of simulated players and a list of variants, each of which changes config values, JVM flags, the Java version or runs console commands. The first variant (or the one with `"baseline": true`) is the baseline.

Try a change on your fork with a short run first:

```bash
gh workflow run benchmark.yml -R YOUR_NAME/minecraft-server-optimization -f groups=YOUR_GROUP -f repeats=1 -f measure=20 -f publish=false
```

The simulated players only connect to `127.0.0.1`. Please keep it that way; pull requests that add a host option will not be merged.

## Pull requests

- One topic per pull request.
- CI must pass: text checks, data validation, unit tests and a real server smoke run.
- Say in the description which sources you used or which benchmark run shows the effect.

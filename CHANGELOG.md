# Changelog

All notable changes to the guide, the data files and the benchmark harness.
The data files follow their own `schema_version`; it only changes when a field changes meaning or is removed.

## Unreleased

- First public version of the guide: server software comparison, hardware, Java and JVM flags, spark, pregeneration, plugins, myths, checklists and FAQ.
- A page for each config file: server.properties, bukkit.yml, spigot.yml, paper-global.yml, paper-world-defaults.yml, purpur.yml and Leaf's leaf-global.yml.
- Config helper and JVM flags calculator, running fully in the browser.
- `data/recommendations.json` (49 settings) and `data/plugin-profiles.json` (21 plugins), with JSON schemas.
- Benchmark harness: real Paper, Purpur, Leaf and Spigot servers in GitHub Actions with simulated players, 14 test groups, permutation tests, weekly runs.

# Changelog

All notable changes to the guide, the data files and the benchmark harness.
The data files follow their own `schema_version`; it only changes when a field changes meaning or is removed.

## 1.0.0 (2026-12-22)

First release with real benchmark results: Paper 26.3 (build 277, Java 25) and Paper 1.21.11 (build 133, Java 21), 13 test groups, 5 runs per variant, 435 runs in total on GitHub Actions runners.

Measured effects (a change counts only if p < 0.05 and it is larger than twice the run to run noise):

- Item and experience merge radius next to a stream of drops: 84 to 90 percent less tick time.
- Redstone: Alternate Current about 81 percent and Eigencraft about 71 percent less tick time on large dust grids.
- Pregenerated world while players explore: 36 percent (26.3) and 20 percent (1.21.11) less CPU, while serving the full view distance.
- Lower spawn limits: 24 percent less tick time on 26.3; within noise on 1.21.11.
- tick-inactive-villagers false: 26 percent less tick time on 1.21.11; within noise on 26.3.
- Leaf: about 12 percent less main thread time than Paper on both versions. Purpur: about 6 percent more on 26.3, the same on 1.21.11. Spigot 1.21.11: about 22 percent more.
- Aikar's flags vs Java defaults: the same average tick, about 30 percent shorter slowest ticks on 26.3. Generational ZGC: no GC pauses, about 10 percent more tick time on 26.3.
- View distance 16 vs 10: about 62 percent more loaded chunks, 9 to 12 percent more heap, 5 to 8 percent more tick time.
- Simulation distance from 10 down to 4 did not lower tick time: within noise on 26.3, about 5 percent higher at 6 and 4 on 1.21.11, with more entities around the players.
- No measurable change: hopper settings, optimize-explosions, entity tracking ranges, spawn tick rate, despawn ranges, collisions, compact object headers, Java 25 vs 21.
- Memory outside a 4 GB heap: about 635 to 720 MB.

Guide and data:

- The guide text follows these results: simulation distance is no longer called the first lever, and its recommendation keeps the default of 10.
- Groups that compare one workload mark a variant as not comparable when its load differs from the baseline by more than 30 percent (Spigot 26.3 behind ViaVersion).

Not measured: Folia, Purpur and Leaf specific options, heaps above 4 GB, plugins.

### Included since the start

- First public version of the guide: server software comparison, hardware, Java and JVM flags, spark, pregeneration, plugins, myths, checklists and FAQ.
- A page for each config file: server.properties, bukkit.yml, spigot.yml, paper-global.yml, paper-world-defaults.yml, purpur.yml and Leaf's leaf-global.yml.
- Config helper and JVM flags calculator, running fully in the browser.
- `data/recommendations.json` (49 settings) and `data/plugin-profiles.json` (21 plugins), with JSON schemas.
- Benchmark harness: real Paper, Purpur, Leaf and Spigot servers in GitHub Actions with simulated players, 13 test groups plus a smoke test, permutation tests, weekly runs.

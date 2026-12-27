# Minecraft Server Optimization Guide, measured

**Fix lag and raise TPS on Paper, Purpur, Spigot and Leaf with settings that were tested on real servers, not copied from a forum.** Every recommendation in this guide links to a benchmark: a real Paper server in GitHub Actions, simulated players, five runs per setting, the variance shown, and a plain "no measurable change" where a popular tip does nothing.

[![License: MIT](https://img.shields.io/github/license/Claniel/minecraft-server-optimization)](LICENSE)
[![Release](https://img.shields.io/github/v/release/Claniel/minecraft-server-optimization?include_prereleases)](https://github.com/Claniel/minecraft-server-optimization/releases)
[![CI](https://github.com/Claniel/minecraft-server-optimization/actions/workflows/ci.yml/badge.svg)](https://github.com/Claniel/minecraft-server-optimization/actions/workflows/ci.yml)
[![Benchmarks](https://github.com/Claniel/minecraft-server-optimization/actions/workflows/benchmark.yml/badge.svg)](https://github.com/Claniel/minecraft-server-optimization/actions/workflows/benchmark.yml)

**Read it as a website: [claniel.github.io/minecraft-server-optimization](https://claniel.github.io/minecraft-server-optimization/)**

[![The guide's home page: how much of the 50 ms tick budget each setting saves](docs/screenshot.png)](https://claniel.github.io/minecraft-server-optimization/)

## Start here

| I want to... | Go to |
|---|---|
| Get config snippets for my server size, playstyle and plugins | [Config helper](https://claniel.github.io/minecraft-server-optimization/config-helper/) |
| Get a start script with the right heap and JVM flags | [JVM flags calculator](https://claniel.github.io/minecraft-server-optimization/jvm-flags/) |
| Fix lag that is happening right now | [Checklists](guide/checklists.md) and [Using spark](guide/spark.md) |
| Choose between Paper, Purpur, Leaf, Spigot and Folia | [Server software](guide/server-software.md) |
| See the raw numbers | [How we measure](guide/benchmarks.md) and [results/latest](results/latest/) |

Or download the data in one command:

```bash
curl -fsSLO https://claniel.github.io/minecraft-server-optimization/data/recommendations.json
```

## What the benchmarks show

The strongest measured effects on the newest Paper version. This table updates itself after every weekly run.

<!-- results:headline -->
| Change (Paper 26.3) | Test | Measured | Change |
|---|---|---|---|
| item 4, exp 6 | [Item and experience orb merge radius under a stream of drops](guide/benchmarks.md#merge-radius) | MSPT mean: 32.5 to 4.76 ms | -85% |
| item 2.5, exp 3 | [Item and experience orb merge radius under a stream of drops](guide/benchmarks.md#merge-radius) | MSPT mean: 32.5 to 5.29 ms | -84% |
| ALTERNATE_CURRENT | [Redstone implementation on large dust grids](guide/benchmarks.md#redstone) | MSPT mean: 14.5 to 3.23 ms | -78% |
| EIGENCRAFT | [Redstone implementation on large dust grids](guide/benchmarks.md#redstone) | MSPT mean: 14.5 to 4.50 ms | -69% |
| world pregenerated with Chunky | [Exploring a fresh world vs a world pregenerated with Chunky](guide/benchmarks.md#pregeneration) | CPU cores busy: 1.68 to 1.10 | -35% |
| the same, plus tick-inactive-villagers false | [Entity activation range around crowded mob pens](guide/benchmarks.md#entity-activation) | MSPT mean: 10.6 to 8.15 ms | -23% |
| view-distance 6 | [view-distance while players fly through a pregenerated world](guide/benchmarks.md#view-distance) | MSPT mean: 16.9 to 15.7 ms | -7% |
| view-distance 16 | [view-distance while players fly through a pregenerated world](guide/benchmarks.md#view-distance) | MSPT mean: 16.9 to 18.0 ms | +7% |

Measured 2026-12-27. Only changes that beat the run to run noise are listed.
<!-- /results -->

## The guide

**Choose**
- [Server software](guide/server-software.md): Paper, Purpur, Leaf, Spigot, Folia, DivineMC, Canvas and which forks are dead (Pufferfish, Airplane)
- [Hardware and hosting](guide/hardware.md): why single core speed matters, how much RAM, what to ask a host
- [Java version and JVM flags](guide/java.md): Aikar's flags vs Java defaults vs generational ZGC, heap vs container memory

**Config files, option by option**, each with the default, a suggested range, how much it changes gameplay and what we measured:
- [server.properties](guide/config/server-properties.md): view-distance, simulation-distance
- [bukkit.yml](guide/config/bukkit-yml.md): spawn-limits, ticks-per
- [spigot.yml](guide/config/spigot-yml.md): entity-activation-range, entity-tracking-range, merge-radius
- [paper-global.yml](guide/config/paper-global-yml.md): chunk loading, chunk system, spark
- [paper-world-defaults.yml](guide/config/paper-world-defaults-yml.md): redstone, hoppers, explosions, despawn ranges
- [purpur.yml](guide/config/purpur-yml.md): villager lobotomize and search radius
- [Leaf](guide/config/leaf-yml.md): leaf-global.yml async options and DAB

**Find the cause**
- [Using spark](guide/spark.md): profiler, lag spikes, memory
- [Plugins that cause lag](guide/plugins.md): WorldGuard, CoreProtect, Dynmap, BlueMap, squaremap, mcMMO, Jobs, ItemsAdder, Oraxen, ModelEngine, MythicMobs, LuckPerms, EssentialsX, Citizens, Geyser, Floodgate, DiscordSRV, Chunky, ViaVersion
- [Pregeneration with Chunky](guide/pregeneration.md)
- [Common myths](guide/myths.md) and the [FAQ](guide/faq.md)

## How the benchmark works

- Downloads the newest stable **Paper 26.x** and **Paper 1.21.11** (plus Purpur, Leaf and Spigot for the software comparison) and starts them in offline mode on `127.0.0.1` inside the runner.
- Connects 2 to 8 simulated players ([bench/bots](bench/bots/)) and builds the same test every time with a small plugin ([bench/probe](bench/probe/)): players flying into new terrain, players on the ground at night, mob pens, item drops, hopper loops, redstone grids, TNT.
- Records every tick's duration, main thread CPU time, entities, chunks, heap and garbage collection pauses, and cross checks with spark.
- Runs every variant **5 times in rotating order** and only reports a difference when a permutation test gives p < 0.05 **and** the gap is larger than twice the baseline's standard deviation.
- Publishes [summary.json](results/latest/summary.json), CSV files and SVG charts with the date and versions, every Sunday and on demand.

Details and limits: [How we measure](guide/benchmarks.md).

### Run it on your own fork

```bash
gh workflow run benchmark.yml -R YOUR_NAME/minecraft-server-optimization -f groups=redstone,hoppers -f repeats=5
```

The bot client has `127.0.0.1` written into its code with no option to change it. It is a measuring tool for a server the workflow starts itself, not something to point at other people's servers.

## Machine readable data

| File | What it holds | Schema |
|---|---|---|
| [data/recommendations.json](data/recommendations.json) | Every setting: file, YAML path, default, suggested value or range, per playstyle and player count values, gameplay impact, sources, measured effect | [recommendations.schema.json](data/schema/recommendations.schema.json) |
| [data/plugin-profiles.json](data/plugin-profiles.json) | 21 popular plugins: lag sources, helpful options, doc links, maintenance and Folia status | [plugin-profiles.schema.json](data/schema/plugin-profiles.schema.json) |
| [results/latest/summary.json](results/latest/summary.json) | Every benchmark group, variant and metric with per run values | |
| [results/defaults/](results/defaults/) | Config files exactly as fresh servers write them | |

They are versioned with `schema_version`, published on the site under `/data/`, and MIT licensed, so plugins and tools can read them directly.

## FAQ

**What is the single most effective setting?**
There is none for every server: run [spark](guide/spark.md) first and fix what it shows. In our benchmarks the big wins were targeted: a larger merge radius next to a drop farm (more than 80 percent less tick time), Alternate Current on large redstone (about 80 percent less) and pregenerating the world (20 to 36 percent less CPU while exploring). Lowering `simulation-distance` from 10 to 4 did not lower tick time in our test. See the [measured results](guide/benchmarks.md#results).

**Do Aikar's flags still help in 2026?**
PaperMC still recommends them. In the [JVM benchmark](guide/benchmarks.md#jvm-flags) they gave the same average tick time as plain Java defaults, with about 30 percent shorter slowest ticks on Paper 26.3. Generational ZGC removed the GC pauses but cost about 10 percent more tick time.

**Is this based on other optimization guides?**
No. Everything here is written from primary sources: the PaperMC, Purpur, Leaf, spark and Chunky documentation, Java documentation, the default config files, and our own measurements.

More in the [FAQ](guide/faq.md).

## Related projects

- [Minecraft Server Agent Skills](https://github.com/Claniel/minecraft-server-agent-skills): skills that teach AI coding agents to set up Paper servers, fix lag with spark and read crash logs. Its lag fix skill points here for measured settings.
- In-server stress test plugin: coming soon. Fake players that walk, build and fight, to load test your own server before launch.
- Auto advisor plugin: coming soon. Reads `data/recommendations.json` and `data/plugin-profiles.json` and checks your configs and plugins against them.

## Contributing

Corrections, new settings, plugin profiles and new benchmark tests are welcome. Every claim needs a primary source or a measurement. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). Not affiliated with Mojang, Microsoft or PaperMC. Minecraft is a trademark of Mojang Synergies AB.

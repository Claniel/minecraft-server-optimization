---
title: "Best Minecraft server software in 2026: Paper vs Purpur vs Spigot vs Leaf vs Folia"
h1: "Choosing server software"
nav: "Server software"
description: "Paper, Purpur, Spigot, Leaf, Folia and other Minecraft server forks compared for 2026: what each changes, plugin support, config files, status and measured CPU."
about: ["Paper vs Purpur", "Paper vs Spigot", "Folia", "Leaf", "Minecraft server software"]
faq:
  - q: "Is Paper better than Spigot?"
    a: "For performance, yes. Paper is a fork of Spigot that runs the same plugins and adds a large set of performance fixes, a faster chunk system and more settings. The PaperMC docs describe it as a drop in replacement. In our [server software benchmark](benchmarks.md#server-software) Spigot 1.21.11 used about 22 percent more main thread time per tick than Paper on the same load."
  - q: "Should I use Purpur instead of Paper?"
    a: "Use Purpur if you want its extra gameplay options or its villager and mob settings. It is built on Paper and runs the same plugins. In our benchmark it used about 6 percent more main thread time than Paper on 26.3 and the same on 1.21.11. If you do not need its options, plain Paper is one less layer to update."
  - q: "Is Pufferfish still maintained?"
    a: "No public builds for current versions. The last commit on its GitHub repository is from December 2025 and its newest branch is for 1.21. There is nothing for 26.x. Leaf and other forks carry many of its ideas forward."
  - q: "Can I use Folia for my survival server?"
    a: "Only if every plugin you need supports Folia and your machine has many cores. Folia splits the world into regions that tick in parallel, which is a different design, not a faster Paper. Most Bukkit plugins do not work on it. The Folia docs suggest at least 16 physical cores."
---

Every popular Minecraft server software for plugins is a fork of the one before it. Each one runs the plugins of its parent and adds more on top:

```
CraftBukkit
  Spigot
    Paper
      Purpur
        Leaf, DivineMC
      Folia (regions tick in parallel, separate plugin rules)
        Canvas
```

The further down the tree you go, the more options and optimizations you get, and the more you depend on a smaller team keeping up with each Minecraft release.

## Quick answer

- **Paper** for almost every server. Big team, fast updates, the reference for this guide.
- **Purpur** if you want extra gameplay and mob settings. Same plugins as Paper.
- **Leaf** if you want more optimization patches and are willing to test them. Same plugins as Paper. In our benchmark it used about 12 percent less main thread time than Paper on both versions.
- **Folia** only for very large servers on many cores with plugins that support it.
- **Spigot** only if a plugin truly requires it. It has fewer settings, and in our benchmark on 1.21.11 it needed about 22 percent more main thread time and half again as much total CPU as Paper.

## Comparison

| Software | Based on | Status (Dec 2026) | Plugins | Extra config files |
|---|---|---|---|---|
| [Spigot](https://www.spigotmc.org/) | CraftBukkit | Maintained, builds to 26.4.1 with BuildTools ([version list](https://hub.spigotmc.org/versions/)) | Bukkit, Spigot | `spigot.yml` |
| [Paper](https://papermc.io/) | Spigot | Maintained. 26.3 is the latest stable, 26.4.1 in alpha ([downloads API](https://fill.papermc.io/v3/projects/paper)) | Bukkit, Spigot, Paper | `config/paper-global.yml`, `config/paper-world-defaults.yml` |
| [Purpur](https://purpurmc.org/) | Paper | Maintained, builds for 26.3 and 26.4.1 ([downloads](https://purpurmc.org/download/purpur)) | Same as Paper | `purpur.yml` |
| [Leaf](https://github.com/Winds-Studio/Leaf) | Paper, with Purpur and Gale patches | Maintained, releases for 26.3 and 1.21.11 ([releases](https://github.com/Winds-Studio/Leaf/releases)) | Same as Paper ([Leaf FAQ](https://www.leafmc.one/en/docs/faq)) | `config/leaf-global.yml`, `config/gale-global.yml`, `config/gale-world-defaults.yml` |
| [DivineMC](https://github.com/BX-Team/DivineMC) | Purpur | Maintained, 26.3 stable | Same as Paper, with caveats for its parallel world ticking ([docs](https://bxteam.org/docs/divinemc/features/parallel-world-ticking)) | its own config |
| [Folia](https://github.com/PaperMC/Folia) | Paper | Maintained by PaperMC, 26.3 stable | Only plugins marked `folia-supported: true` ([README](https://github.com/PaperMC/Folia/blob/ver/26.3.x/README.md)) | Paper's files plus `threaded-regions` options |
| [Canvas](https://github.com/CraftCanvasMC/Canvas) | Folia | Maintained, 26.3 | Folia plugins only ([README](https://github.com/CraftCanvasMC/Canvas/blob/main/README.md)) | its own config |
| [Leaves](https://github.com/LeavesMC/Leaves) | Paper | Maintained, but only 1.21.11 builds so far, marked experimental ([downloads API](https://api.leavesmc.org/v2/projects/leaves)) | Same as Paper | `leaves.yml` |
| [Gale](https://github.com/GaleMC/Gale) | Paper | Behind: last release for 26.2 in July 2026 ([releases](https://github.com/GaleMC/Gale/releases)) | Same as Paper | `gale-global.yml`, `gale-world-defaults.yml` |
| [Pufferfish](https://github.com/pufferfish-gg/Pufferfish) | Paper | **Not maintained for current versions.** Newest branch 1.21, last commit December 2025, nothing for 26.x | Same as Paper | `pufferfish.yml` |
| [Airplane](https://github.com/TECHNOVE/Airplane) | Tuinity | **Dead.** Last commit April 2022 (1.17) | | |
| [Tuinity](https://github.com/Tuinity/Tuinity) | Paper | **Merged into Paper** in 1.17.1 ([PaperMC PR #6413](https://github.com/PaperMC/Paper/pull/6413)) | | |

Status was checked on 2026-12-21 against each project's downloads page or GitHub repository.

## Paper

Paper is a drop in replacement for Spigot and runs Bukkit and Spigot plugins ([PaperMC docs](https://docs.papermc.io/paper/getting-started/)). It rewrote the chunk system so chunk loading and generation run on worker threads, fixes many exploits and bugs, bundles the [spark](spark.md) profiler, and exposes a long list of settings in its two config files. If you are not sure which software to use, use Paper.

Config pages: [paper-global.yml](config/paper-global-yml.md), [paper-world-defaults.yml](config/paper-world-defaults-yml.md).

## Purpur

Purpur adds configurable gameplay on top of Paper: rideable mobs, mob behaviour, villager options and much more. A few of those options save tick time, mostly around villagers. See [purpur.yml](config/purpur-yml.md).

## Leaf

Leaf collects performance patches from Gale and other projects and adds its own, several of which move work such as pathfinding and entity tracking off the main thread. The bolder ones are off by default. See [Leaf configuration](config/leaf-yml.md).

## Folia {#folia}

Folia, by the PaperMC team, splits the loaded world into independent regions and ticks them in parallel on several threads. Players far apart can then use different cores. That design has hard requirements ([Folia FAQ](https://docs.papermc.io/folia/faq/)):

- The docs suggest **at least 16 physical cores**. On small machines Folia gains nothing.
- **Plugins must declare `folia-supported: true`** and use Folia's region, entity and global schedulers. Most Bukkit plugins do not.
- Some vanilla commands are disabled, including scoreboard, team, data, function and tick related commands.

**Not benchmarked here:** Folia has no single main thread, so "milliseconds per tick" means something different on it, and our benchmark plugin uses the Bukkit scheduler, which Folia does not support. A fair Folia comparison needs many players spread far apart on a many core machine, which a 4 core runner cannot show.

## Spigot

Spigot is still maintained and builds for the newest versions through BuildTools. It is the base that Paper improves on. It does not have Paper's tick events, so in our benchmark the common metric for comparing it is main thread CPU time per tick.

## Measured: same load, different software

The same mixed load (four players exploring, four on the ground at night) on each server software with its own default settings.

Spigot on 26.x could not be compared yet. Our bots speak the 26.1 protocol and join 26.x servers through ViaVersion and ViaBackwards. On Spigot 26.3 the players stayed connected, but the server loaded only about a fifth of the chunks it loaded for them on Paper, so that row measures a different, much smaller load and the table marks it as not comparable.

<!-- results:server-software -->
**Each server 26.3** (Paper build 277, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![Paper, Purpur, Leaf and Spigot under the same load, 26.3](../results/latest/charts/server-software-26-3.svg)

| Setting | Main thread CPU per tick (ms) | MSPT mean (ms) | CPU cores busy | TPS | Result |
|---|---|---|---|---|---|
| Paper | 29.2 ± 0.53 | 29.2 ± 0.51 | 1.00 ± 0.02 | 20.0 ± 0.00 | baseline |
| Purpur | 30.9 ± 0.69 (+6%) | 30.9 ± 0.68 (+6%) | 1.07 ± 0.04 (+7%) | 20.0 ± 0.00 | higher, p = 0.008 |
| Leaf | 25.7 ± 0.45 (-12%) | 25.6 ± 0.46 (-12%) | 0.96 ± 0.02 | 20.0 ± 0.01 | lower, p = 0.008 |
| Spigot | 11.1 ± 0.28 | n/a | 0.78 ± 0.02 | 20.0 ± 0.00 | not comparable: loaded chunks 681 against 3,615 for the baseline, so the players did not get the same test |

**Each server 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![Paper, Purpur, Leaf and Spigot under the same load, 1.21.11](../results/latest/charts/server-software-1-21-11.svg)

| Setting | Main thread CPU per tick (ms) | MSPT mean (ms) | CPU cores busy | TPS | Result |
|---|---|---|---|---|---|
| Paper | 23.9 ± 0.45 | 23.8 ± 0.41 | 0.88 ± 0.01 | 20.0 ± 0.00 | baseline |
| Purpur | 24.4 ± 0.34 | 24.4 ± 0.35 | 0.89 ± 0.03 | 20.0 ± 0.00 | no measurable change, p = 0.048 |
| Leaf | 20.9 ± 0.69 (-12%) | 20.8 ± 0.67 (-12%) | 0.79 ± 0.02 (-10%) | 20.0 ± 0.00 | lower, p = 0.008 |
| Spigot | 29.2 ± 1.05 (+22%) | n/a | 1.34 ± 0.03 (+53%) | 20.0 ± 0.00 | higher, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

The comparison uses each server's defaults. That is what most people run, but it is not a test of the best each one can do. A tuned Paper and a tuned Leaf can be closer or further apart than the defaults suggest.

## Proxies

For more than one backend server use [Velocity](https://papermc.io/software/velocity), PaperMC's proxy. Waterfall reached end of life in 2024 ([Waterfall repository](https://github.com/PaperMC/Waterfall)). BungeeCord is still maintained by SpigotMC. Velocity's own [tuning page](https://docs.papermc.io/velocity/tuning/) covers its JVM flags.

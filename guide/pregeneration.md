---
title: "Pregenerate your Minecraft world with Chunky: commands, world border and measured effect"
h1: "Pregenerate the world"
nav: "Pregeneration"
description: "Pregenerate a Minecraft server world with Chunky inside a world border so players never generate chunks during play: commands and the measured effect."
about: ["Chunky", "pregenerate Minecraft world", "world border"]
faq:
  - q: "How big should I pregenerate my world?"
    a: "As big as players will reasonably travel, inside a world border so they cannot go beyond it. A 5000 block radius is a common start for a small SMP. Disk use grows with the square of the radius, so check free space first."
  - q: "Does pregeneration help if players already explored the world?"
    a: "Only for the parts that are not generated yet. Chunks that exist on disk are loaded, not generated, and loading is much cheaper. Pregeneration removes the expensive part, generation, from normal play."
  - q: "Can I pregenerate while players are online?"
    a: "Yes, Chunky runs in the background, but it competes with the server for CPU and disk. Run it before opening the server or at quiet hours, and use chunky pause and chunky continue."
---

Generating a new chunk is the most expensive thing a Minecraft server does: terrain noise, caves, structures, features, lighting. When players explore, that work happens while they play. Pregeneration does it in advance, so during play chunks are only loaded from disk.

## With Chunky

[Chunky](https://modrinth.com/plugin/chunky) is the usual tool. It is available for Paper, Spigot, Folia, Fabric and other platforms ([Modrinth](https://modrinth.com/plugin/chunky), [Hangar](https://hangar.papermc.io/pop4959/Chunky)). The commands come from its [wiki](https://github.com/pop4959/Chunky/wiki/Commands):

```
chunky world world
chunky center 0 0
chunky shape square
chunky radius 5000
chunky start
```

That generates every chunk in a square of 10000 by 10000 blocks around 0,0 in the world named `world`. Other useful commands:

- `chunky pause` and `chunky continue` stop and resume, also across restarts.
- `chunky cancel` stops the task for good.
- `chunky worldborder` uses the world border as center and radius.
- Shapes include `circle`, `square` and more ([shapes](https://github.com/pop4959/Chunky/wiki/Shapes)).

Do the same for `world_nether` (with an eighth of the radius, since Nether travel is scaled) and, if you like, `world_the_end`.

## Add a world border

Pregeneration only helps if players stay inside the pregenerated area. Set a vanilla border that matches:

```
/worldborder center 0 0
/worldborder set 10000
```

`set` takes the full width in blocks, so 10000 matches a radius of 5000. The [ChunkyBorder](https://modrinth.com/plugin/chunkyborder) plugin is an alternative with per world borders and different shapes.

## How long and how much disk

Our benchmark pregenerates a test world before every run and records the speed. On the 4 CPU runner Paper generated these numbers with Chunky:

<!-- results:pregeneration-speed -->
| Server | Chunks | Time | Chunks per second | Average tick time meanwhile |
|---|---|---|---|---|
| Leaf 1.21.11 | 18,769 | 784 s | 24.0 | 0.60 ms |
| Leaf 26.3 | 18,769 | 393 s | 47.8 | 0.66 ms |
| Paper 1.21.11 | 18,769 | 891 s | 21.1 | 0.43 ms |
| Paper 26.3 | 18,769 | 384 s | 48.8 | 0.62 ms |
| Purpur 1.21.11 | 18,769 | 738 s | 25.4 | 0.61 ms |
| Purpur 26.3 | 18,769 | 386 s | 48.6 | 0.71 ms |
| Spigot 1.21.11 | 18,769 | 595 s | 31.5 | n/a ms |
| Spigot 26.3 | 18,769 | 541 s | 34.7 | n/a ms |

Chunky 1.4.40, square area, measured 2026-12-22 on the runner described in [How we measure](benchmarks.md).
<!-- /results -->

Your speed depends on the CPU and disk. Disk use grows with the area: four times the radius squared, in blocks, so doubling the radius takes four times the space.

## Measured: fresh world vs pregenerated

Six players fly outward at about 8 blocks per second, once through a fresh world and once through the same world pregenerated with Chunky. On Paper the generation work runs on worker threads, so look at the CPU column and at how many chunks are loaded around the players, not only at tick time:

<!-- results:pregeneration -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![Exploring a fresh world vs a world pregenerated with Chunky, 26.3](../results/latest/charts/pregeneration-26-3.svg)

| Setting | CPU cores busy | MSPT mean (ms) | Loaded chunks | New chunks per second | Result |
|---|---|---|---|---|---|
| fresh world, chunks generated while playing | 1.80 ± 0.03 | 14.3 ± 0.19 | 1,896 ± 22.1 | 46.0 ± 0.45 | baseline |
| world pregenerated with Chunky | 1.16 ± 0.04 (-36%) | 27.3 ± 0.75 (+91%) | 3,921 ± 12.9 (+107%) | 0.00 ± 0.00 (-100%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![Exploring a fresh world vs a world pregenerated with Chunky, 1.21.11](../results/latest/charts/pregeneration-1-21-11.svg)

| Setting | CPU cores busy | MSPT mean (ms) | Loaded chunks | New chunks per second | Result |
|---|---|---|---|---|---|
| fresh world, chunks generated while playing | 1.29 ± 0.03 | 2.30 ± 0.35 | 993 ± 91.9 | 25.3 ± 2.49 | baseline |
| world pregenerated with Chunky | 1.04 ± 0.04 (-20%) | 24.9 ± 0.51 (+983%) | 3,905 ± 24.9 (+293%) | 0.00 ± 0.00 (-100%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

Paper also limits how fast each player may cause chunks to generate with `chunk-loading-basic.player-max-chunk-generate-rate` in [paper-global.yml](config/paper-global-yml.md). The default is no limit. Capping it protects the tick but makes terrain appear late for fast players. Pregeneration avoids that trade off.

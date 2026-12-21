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
_Waiting for the first benchmark run._
<!-- /results -->

Your speed depends on the CPU and disk. Disk use grows with the area: four times the radius squared, in blocks, so doubling the radius takes four times the space.

## Measured: fresh world vs pregenerated

Six players fly outward at about 8 blocks per second, once through a fresh world and once through the same world pregenerated with Chunky. On Paper the generation work runs on worker threads, so look at the CPU column and at how many chunks are loaded around the players, not only at tick time:

<!-- results:pregeneration -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

Paper also limits how fast each player may cause chunks to generate with `chunk-loading-basic.player-max-chunk-generate-rate` in [paper-global.yml](config/paper-global-yml.md). The default is no limit. Capping it protects the tick but makes terrain appear late for fast players. Pregeneration avoids that trade off.

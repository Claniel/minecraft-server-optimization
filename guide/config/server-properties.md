---
title: "server.properties optimization: view-distance and simulation-distance, measured"
h1: "server.properties"
nav: "server.properties"
description: "The server.properties options that change Minecraft server performance, with defaults, recommended values and measured MSPT for view-distance and simulation-distance."
about: ["server.properties", "view-distance", "simulation-distance"]
faq:
  - q: "What is a good view-distance for a Minecraft server?"
    a: "Between 6 and 10 for most servers. View distance decides how much of the world is loaded and sent to each player; the cost grows with the square of the radius. Our [view distance benchmark](../benchmarks.md#view-distance) shows the measured cost of each step on a real server with players exploring."
  - q: "What is the difference between view-distance and simulation-distance?"
    a: "view-distance is how far players can see: chunks that are loaded and sent to the client. simulation-distance is how far the world is alive: the radius where mobs move, crops grow and redstone runs. A server can show 10 chunks and simulate only 5."
  - q: "Can players see farther than the server view-distance?"
    a: "Not with the vanilla client. Some client mods keep chunks they already received, but the server never sends more than its view distance."
---

`server.properties` sits in the server's root folder. It is the vanilla configuration file, so every server software reads it: vanilla, Spigot, Paper, Purpur, Leaf and Folia ([Minecraft Wiki](https://minecraft.wiki/w/Server.properties), [PaperMC docs](https://docs.papermc.io/paper/reference/server-properties/)). Changes need a restart.

Two lines in this file do more for performance than everything else in it: `view-distance` and `simulation-distance`.

## The two distances

**view-distance** is the radius, in chunks, that the server loads and sends to each player. Each chunk is 16 by 16 blocks, so a view distance of 10 means a square of 21 by 21 chunks (441 chunks) around every player. Going from 10 to 12 adds 184 chunks per player, which is a lot of loading, generating, storing in memory and sending over the network.

**simulation-distance** is the radius in which the world actually does things: entities move and think, crops grow, redstone and hoppers run, random ticks happen ([Minecraft Wiki](https://minecraft.wiki/w/Simulation_distance)). Chunks between the simulation distance and the view distance are visible but frozen.

The two are independent since Minecraft 1.18, which is why the best setup usually looks like this:

```properties
view-distance=8
simulation-distance=5
```

Players still see a decent part of the world, while the part that costs CPU every single tick is much smaller. The catch is gameplay: farms only run when a player is within the simulation distance, and mobs only move there. On a farm heavy SMP you may want 6 to 8 instead of 5.

Spigot, Paper and their forks can also set both distances per world in [spigot.yml](spigot-yml.md): `world-settings.<world>.view-distance` and `simulation-distance`. The default value there is `default`, which means "use server.properties". That lets you, for example, give the Nether a smaller view distance than the overworld.

### What we measured

Simulation distance, with eight players on the ground at night, each with animal pens spread out to 152 blocks:

<!-- results:simulation-distance -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

View distance, with six players flying through a pregenerated world (simulation distance fixed at 5):

<!-- results:view-distance -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## All options in this file that matter

<!-- settings:server.properties -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`view-distance`](#view-distance) | `10` | 8 (6 on small hosts) | waiting for results | medium |
| [`simulation-distance`](#simulation-distance) | `10` | 5 to 6 | waiting for results | medium |
| [`entity-broadcast-range-percentage`](#entity-broadcast-range-percentage) | `100` | 100, lower only if bandwidth is the problem | waiting for results | low |
| [`network-compression-threshold`](#network-compression-threshold) | `256` | 256; -1 on a backend behind a proxy on the same machine | not measured | none |
| [`sync-chunk-writes`](#sync-chunk-writes) | `true` | true (keep) | not measured | none |
<!-- /settings -->

<!-- details:server.properties -->
### `view-distance` {#view-distance}

How many chunks around each player the server loads and sends. Cost grows with the square of the radius, mostly in chunk loading, generation and network.

- **Default:** `10`
- **Try:** 8 (6 on small hosts)
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Server.properties), [PaperMC docs](https://docs.papermc.io/paper/reference/server-properties/)

### `simulation-distance` {#simulation-distance}

Radius in chunks where entities, crops, redstone and random ticks run. Farms outside it stop working while no player is near.

- **Default:** `10`
- **Try:** 5 to 6
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Simulation_distance), [PaperMC docs](https://docs.papermc.io/paper/reference/server-properties/)

### `entity-broadcast-range-percentage` {#entity-broadcast-range-percentage}

Scales how far away entities are sent to players, as a percentage of the normal tracking distance.

- **Default:** `100`
- **Try:** 100, lower only if bandwidth is the problem
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Server.properties)

### `network-compression-threshold` {#network-compression-threshold}

Packets larger than this many bytes are compressed. Compression costs CPU and saves bandwidth.

- **Default:** `256`
- **Try:** 256; -1 on a backend behind a proxy on the same machine
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Server.properties), [PaperMC docs](https://docs.papermc.io/velocity/tuning/)

### `sync-chunk-writes` {#sync-chunk-writes}

Writes region files synchronously. Turning it off saves a little time but risks corrupted chunks after a crash.

- **Default:** `true`
- **Try:** true (keep)
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Server.properties)
<!-- /details -->

## Options people change that do not help

- **`max-tick-time`**: the vanilla watchdog timeout, the number of milliseconds one tick may take before the server stops itself ([Minecraft Wiki](https://minecraft.wiki/w/Server.properties)). It does not make ticks faster. Spigot and Paper use their own watchdog (`settings.timeout-time` in spigot.yml, and the early warning settings in [paper-global.yml](paper-global-yml.md)).
- **`use-native-transport`**: already `true` by default. It lets the server use Linux's faster networking where available.
- **`rate-limit`**: a packet rate limit per player, mostly an anti spam measure. Paper has a more complete packet limiter in paper-global.yml.

## Related

- [bukkit.yml](bukkit-yml.md) for mob caps.
- [spigot.yml](spigot-yml.md) for activation and tracking ranges, which work inside the simulation distance.
- [Pregeneration](../pregeneration.md), the best fix for lag caused by view distance while players explore.

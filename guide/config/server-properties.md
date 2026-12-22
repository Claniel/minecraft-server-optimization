---
title: "server.properties optimization: view-distance and simulation-distance, measured"
h1: "server.properties"
nav: "server.properties"
description: "The server.properties options that change Minecraft server performance, with defaults, recommended values and measured MSPT for view-distance and simulation-distance."
about: ["server.properties", "view-distance", "simulation-distance"]
faq:
  - q: "What is a good view-distance for a Minecraft server?"
    a: "Between 6 and 10 for most servers. View distance decides how much of the world is loaded and sent to each player; the number of chunks grows with the square of the radius. In our [view distance benchmark](../benchmarks.md#view-distance) each step mostly changed loaded chunks and memory, while tick time moved by only a few percent."
  - q: "What is the difference between view-distance and simulation-distance?"
    a: "view-distance is how far players can see: chunks that are loaded and sent to the client. simulation-distance is how far the world is alive: the radius where mobs move, crops grow and redstone runs. A server can show 10 chunks and simulate only 5."
  - q: "Can players see farther than the server view-distance?"
    a: "Not with the vanilla client. Some client mods keep chunks they already received, but the server never sends more than its view distance."
---

`server.properties` sits in the server's root folder. It is the vanilla configuration file, so every server software reads it: vanilla, Spigot, Paper, Purpur, Leaf and Folia ([Minecraft Wiki](https://minecraft.wiki/w/Server.properties), [PaperMC docs](https://docs.papermc.io/paper/reference/server-properties/)). Changes need a restart.

Two lines in this file decide how much of the world the server holds and runs: `view-distance` and `simulation-distance`. They are the first thing most guides tell you to lower. Our measurements say their effect on tick time is smaller than that reputation, see below.

## The two distances

**view-distance** is the radius, in chunks, that the server loads and sends to each player. Each chunk is 16 by 16 blocks, so a view distance of 10 means a square of 21 by 21 chunks (441 chunks) around every player. Going from 10 to 12 adds 184 chunks per player, which is a lot of loading, generating, storing in memory and sending over the network.

**simulation-distance** is the radius in which the world actually does things: entities move and think, crops grow, redstone and hoppers run, random ticks happen ([Minecraft Wiki](https://minecraft.wiki/w/Simulation_distance)). Chunks between the simulation distance and the view distance are visible but frozen.

The two are independent since Minecraft 1.18. What we measured:

- **View distance** mostly decides memory, chunk loading and bandwidth. Going from 10 to 16 loaded about 60 percent more chunks and used about 9 to 12 percent more heap, but tick time rose by only 5 to 8 percent. Going down to 6 cut the loaded chunks by about 40 percent without a measurable change in tick time.
- **Simulation distance** did not lower tick time in our test, from 10 down to 4, on either version. On 1.21.11 the lower settings even came out a few percent higher, and on both versions more entities were around the players. A server whose cost sits in farms and redstone spread far around the players may still save something; [spark](../spark.md) tells you whether that is your case.

So a reasonable start is:

```properties
view-distance=8
simulation-distance=10
```

Lower view distance first if memory or bandwidth is tight. Lower simulation distance only when spark shows entities and block ticking far from the players. The catch is that farms only run when a player is within the simulation distance, and mobs only move there.

Spigot, Paper and their forks can also set both distances per world in [spigot.yml](spigot-yml.md): `world-settings.<world>.view-distance` and `simulation-distance`. The default value there is `default`, which means "use server.properties". That lets you, for example, give the Nether a smaller view distance than the overworld.

### What we measured

Simulation distance, with eight players on the ground at night, each with animal pens spread out to 152 blocks:

<!-- results:simulation-distance -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![simulation-distance with animal pens spread around each player, at night, 26.3](../../results/latest/charts/simulation-distance-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Entities | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| simulation-distance 10 (default) | 17.4 ± 0.73 | 22.1 ± 0.99 | 2,518 ± 7.01 | 17.5 ± 0.74 | baseline |
| simulation-distance 8 | 17.3 ± 0.72 | 21.5 ± 0.71 | 2,752 ± 11.6 (+9%) | 17.4 ± 0.73 | no measurable change, p = 0.841 |
| simulation-distance 6 | 17.6 ± 0.28 | 21.6 ± 0.38 | 2,845 ± 15.1 (+13%) | 17.7 ± 0.27 | no measurable change, p = 0.667 |
| simulation-distance 4 | 17.6 ± 0.29 | 21.3 ± 0.52 | 2,954 ± 6.54 (+17%) | 17.7 ± 0.28 | no measurable change, p = 0.595 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![simulation-distance with animal pens spread around each player, at night, 1.21.11](../../results/latest/charts/simulation-distance-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Entities | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| simulation-distance 10 (default) | 18.2 ± 0.36 | 22.9 ± 0.44 | 2,516 ± 8.62 | 18.3 ± 0.36 | baseline |
| simulation-distance 8 | 18.7 ± 0.46 | 22.7 ± 0.56 | 2,787 ± 11.3 (+11%) | 18.8 ± 0.46 | no measurable change, p = 0.103 |
| simulation-distance 6 | 19.2 ± 0.41 (+6%) | 22.8 ± 0.37 | 2,745 ± 27.6 (+9%) | 19.3 ± 0.43 (+6%) | higher, p = 0.016 |
| simulation-distance 4 | 19.1 ± 0.39 (+5%) | 22.6 ± 0.55 | 2,937 ± 17.9 (+17%) | 19.2 ± 0.38 (+5%) | higher, p = 0.024 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

View distance, with six players flying through a pregenerated world (simulation distance fixed at 5):

<!-- results:view-distance -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![view-distance while players fly through a pregenerated world, 26.3](../../results/latest/charts/view-distance-26-3.svg)

| Setting | MSPT mean (ms) | Loaded chunks | Heap used (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|
| view-distance 10 (default) | 17.8 ± 0.99 | 3,288 ± 14.2 | 1,417 ± 19.9 | 0.81 ± 0.04 | baseline |
| view-distance 6 | 16.9 ± 0.74 | 1,896 ± 10.9 (-42%) | 1,342 ± 12.3 (-5%) | 0.80 ± 0.04 | no measurable change, p = 0.143 |
| view-distance 8 | 17.9 ± 1.26 | 2,586 ± 6.07 (-21%) | 1,401 ± 22.1 | 0.83 ± 0.04 | no measurable change, p = 0.881 |
| view-distance 12 | 18.5 ± 0.64 | 3,991 ± 3.21 (+21%) | 1,473 ± 9.18 (+4%) | 0.82 ± 0.02 | no measurable change, p = 0.254 |
| view-distance 16 | 19.1 ± 0.72 | 5,322 ± 16.1 (+62%) | 1,543 ± 28.9 (+9%) | 0.84 ± 0.03 | no measurable change, p = 0.048 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![view-distance while players fly through a pregenerated world, 1.21.11](../../results/latest/charts/view-distance-1-21-11.svg)

| Setting | MSPT mean (ms) | Loaded chunks | Heap used (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|
| view-distance 10 (default) | 17.8 ± 0.43 | 3,302 ± 9.81 | 1,335 ± 34.4 | 0.83 ± 0.02 | baseline |
| view-distance 6 | 17.3 ± 1.00 | 1,897 ± 11.9 (-43%) | 1,227 ± 35.2 (-8%) | 0.85 ± 0.05 | no measurable change, p = 0.262 |
| view-distance 8 | 17.5 ± 0.54 | 2,590 ± 4.92 (-22%) | 1,291 ± 16.2 | 0.85 ± 0.02 | no measurable change, p = 0.278 |
| view-distance 12 | 18.4 ± 0.51 | 3,993 ± 1.14 (+21%) | 1,400 ± 15.9 | 0.87 ± 0.02 | no measurable change, p = 0.095 |
| view-distance 16 | 18.7 ± 0.63 (+5%) | 5,343 ± 19.2 (+62%) | 1,492 ± 33.7 (+12%) | 0.88 ± 0.04 (+6%) | higher, p = 0.032 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## All options in this file that matter

<!-- settings:server.properties -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`view-distance`](#view-distance) | `10` | 8 (6 on small hosts) | [no measurable change on 26.3; no measurable change on 1.21.11; no measurable change on 26.3; no measurable change on 1.21.11; no measurable change on 26.3; no measurable change on 1.21.11; no measurable change on 26.3; +5% MSPT on 1.21.11](../benchmarks.md#view-distance) | medium |
| [`simulation-distance`](#simulation-distance) | `10` | 10 (the default). Lower values did not lower tick time in our test; lower it only when spark shows entities or block ticking far from players | [no measurable change on 26.3; no measurable change on 1.21.11; no measurable change on 26.3; +6% MSPT on 1.21.11; no measurable change on 26.3; +5% MSPT on 1.21.11](../benchmarks.md#simulation-distance) | medium |
| [`entity-broadcast-range-percentage`](#entity-broadcast-range-percentage) | `100` | 100, lower only if bandwidth is the problem | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-tracking) | low |
| [`network-compression-threshold`](#network-compression-threshold) | `256` | 256; -1 on a backend behind a proxy on the same machine | not measured | none |
| [`sync-chunk-writes`](#sync-chunk-writes) | `true` | true (keep) | not measured | none |
<!-- /settings -->

<!-- details:server.properties -->
### `view-distance` {#view-distance}

How many chunks around each player the server loads and sends. Cost grows with the square of the radius, mostly in chunk loading, generation and network.

- **Default:** `10` (26.3, 1.21.11), read from fresh servers
- **Try:** 8 (6 on small hosts)
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: view-distance 6 made no measurable difference to MSPT mean (16.9 vs 17.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Measured:** Paper 1.21.11: view-distance 6 made no measurable difference to MSPT mean (17.3 vs 17.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Measured:** Paper 26.3: view-distance 8 made no measurable difference to MSPT mean (17.9 vs 17.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Measured:** Paper 1.21.11: view-distance 8 made no measurable difference to MSPT mean (17.5 vs 17.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Measured:** Paper 26.3: view-distance 12 made no measurable difference to MSPT mean (18.5 vs 17.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Measured:** Paper 1.21.11: view-distance 12 made no measurable difference to MSPT mean (18.4 vs 17.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Measured:** Paper 26.3: view-distance 16 made no measurable difference to MSPT mean (19.1 vs 17.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Measured:** Paper 1.21.11: view-distance 16 gave 5% higher MSPT mean (18.7 vs 17.8 ms, 5 runs each, p = 0.032, measured 2026-12-21). [See the runs](../benchmarks.md#view-distance)
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Server.properties), [PaperMC docs](https://docs.papermc.io/paper/reference/server-properties/)

### `simulation-distance` {#simulation-distance}

Radius in chunks where entities, crops, redstone and random ticks run. Farms outside it stop working while no player is near.

- **Default:** `10` (26.3, 1.21.11), read from fresh servers
- **Try:** 10 (the default). Lower values did not lower tick time in our test; lower it only when spark shows entities or block ticking far from players
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: simulation-distance 8 made no measurable difference to MSPT mean (17.3 vs 17.4 ms, 5 runs each, measured 2026-12-22). [See the runs](../benchmarks.md#simulation-distance)
- **Measured:** Paper 1.21.11: simulation-distance 8 made no measurable difference to MSPT mean (18.7 vs 18.2 ms, 5 runs each, measured 2026-12-22). [See the runs](../benchmarks.md#simulation-distance)
- **Measured:** Paper 26.3: simulation-distance 6 made no measurable difference to MSPT mean (17.6 vs 17.4 ms, 5 runs each, measured 2026-12-22). [See the runs](../benchmarks.md#simulation-distance)
- **Measured:** Paper 1.21.11: simulation-distance 6 gave 6% higher MSPT mean (19.2 vs 18.2 ms, 5 runs each, p = 0.016, measured 2026-12-22). [See the runs](../benchmarks.md#simulation-distance)
- **Measured:** Paper 26.3: simulation-distance 4 made no measurable difference to MSPT mean (17.6 vs 17.4 ms, 5 runs each, measured 2026-12-22). [See the runs](../benchmarks.md#simulation-distance)
- **Measured:** Paper 1.21.11: simulation-distance 4 gave 5% higher MSPT mean (19.1 vs 18.2 ms, 5 runs each, p = 0.024, measured 2026-12-22). [See the runs](../benchmarks.md#simulation-distance)
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Simulation_distance), [PaperMC docs](https://docs.papermc.io/paper/reference/server-properties/)

### `entity-broadcast-range-percentage` {#entity-broadcast-range-percentage}

Scales how far away entities are sent to players, as a percentage of the normal tracking distance.

- **Default:** `100` (26.3, 1.21.11), read from fresh servers
- **Try:** 100, lower only if bandwidth is the problem
- **Changes gameplay:** low
- **Measured:** Paper 26.3: entity-broadcast-range-percentage 50 made no measurable difference to MSPT mean (10.1 vs 10.2 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#entity-tracking)
- **Measured:** Paper 1.21.11: entity-broadcast-range-percentage 50 made no measurable difference to MSPT mean (9.07 vs 9.13 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#entity-tracking)
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Server.properties)

### `network-compression-threshold` {#network-compression-threshold}

Packets larger than this many bytes are compressed. Compression costs CPU and saves bandwidth.

- **Default:** `256` (26.3, 1.21.11), read from fresh servers
- **Try:** 256; -1 on a backend behind a proxy on the same machine
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Minecraft Wiki](https://minecraft.wiki/w/Server.properties), [PaperMC docs](https://docs.papermc.io/velocity/tuning/)

### `sync-chunk-writes` {#sync-chunk-writes}

Writes region files synchronously. Turning it off saves a little time but risks corrupted chunks after a crash.

- **Default:** `true` (26.3, 1.21.11), read from fresh servers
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

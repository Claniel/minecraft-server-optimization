---
title: "spigot.yml optimization: entity-activation-range, tracking range and merge radius, measured"
h1: "spigot.yml"
nav: "spigot.yml"
description: "spigot.yml settings that reduce Minecraft server lag: entity activation range, entity tracking range, item merge radius and hoppers, with defaults and measured MSPT."
about: ["spigot.yml", "entity-activation-range", "entity-tracking-range", "merge-radius"]
faq:
  - q: "What does entity-activation-range do?"
    a: "Entities farther than this many blocks from every player become inactive and only tick now and then. Inactive mobs barely move, animals grow and breed slower and villagers stop working. It is one of the oldest Spigot optimizations and still applies on Paper, Purpur and Leaf."
  - q: "Is entity-tracking-range the same as activation range?"
    a: "No. Tracking range decides how far away an entity is sent to players, so they can see it. Activation range decides whether the entity thinks and moves. Lower tracking ranges save network traffic and some CPU; lower activation ranges save tick time."
  - q: "What is a good item merge radius?"
    a: "2.5 blocks for items and 3 for experience orbs is a common choice, and our [merge radius benchmark](../benchmarks.md#merge-radius) measures what it does to entity counts and tick time under a stream of drops."
---

`spigot.yml` comes from Spigot and exists on Spigot, Paper, Purpur and Leaf ([PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)). Almost everything that matters for performance sits under `world-settings.default`, which applies to every world. You can override a single world by adding a section with its name, for example `world-settings.world_nether`.

## Entity activation range

This is Spigot's oldest optimization. Every entity farther from all players than its activation range becomes **inactive**: it skips most ticks and only wakes up now and then (the `wake-up-inactive` section controls how often). The ranges are in blocks and set per kind of entity:

```yaml
world-settings:
  default:
    entity-activation-range:
      animals: 32
      monsters: 32
      raiders: 64
      misc: 16
      water: 16
      villagers: 32
      flying-monsters: 32
      tick-inactive-villagers: true
```

Those are the defaults on a fresh server. Lower ranges mean fewer entities tick fully. The gameplay cost is that things far from players slow down: animals grow and breed slower, mobs stand still, and if `tick-inactive-villagers` is `false`, villagers outside the range stop working, which slows iron farms and breeders when nobody is near.

### Measured: activation range

<!-- results:entity-activation -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity activation range around crowded mob pens, 26.3](../../results/latest/charts/entity-activation-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| Spigot defaults (animals 32, monsters 32, villagers 32) | 10.6 ± 0.37 | 12.5 ± 0.44 | 10.7 ± 0.37 | 1,213 ± 8.59 | baseline |
| animals 16, monsters 24, villagers 16, misc 8, water 8 | 10.2 ± 0.30 | 12.2 ± 0.36 | 10.3 ± 0.31 | 1,214 ± 6.14 | no measurable change, p = 0.151 |
| the same, plus tick-inactive-villagers false | 8.15 ± 0.18 (-23%) | 11.9 ± 0.26 | 8.23 ± 0.19 (-23%) | 1,213 ± 10.9 | lower, p = 0.008 |
| max-entity-collisions 2 (Paper) | 10.6 ± 0.26 | 12.5 ± 0.23 | 10.7 ± 0.27 | 1,207 ± 3.03 | no measurable change, p = 1.000 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity activation range around crowded mob pens, 1.21.11](../../results/latest/charts/entity-activation-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| Spigot defaults (animals 32, monsters 32, villagers 32) | 10.2 ± 0.44 | 12.0 ± 0.30 | 10.3 ± 0.45 | 1,189 ± 2.97 | baseline |
| animals 16, monsters 24, villagers 16, misc 8, water 8 | 9.63 ± 0.32 | 11.4 ± 0.28 (-6%) | 9.73 ± 0.33 | 1,191 ± 4.51 | no measurable change, p = 0.056 |
| the same, plus tick-inactive-villagers false | 7.74 ± 0.36 (-24%) | 11.3 ± 0.62 (-6%) | 7.84 ± 0.36 (-24%) | 1,190 ± 3.11 | lower, p = 0.008 |
| max-entity-collisions 2 (Paper) | 10.0 ± 0.54 | 11.8 ± 0.42 | 10.2 ± 0.56 | 1,191 ± 5.36 | no measurable change, p = 0.611 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Entity tracking range

Tracking range is how far away an entity is sent to players. Beyond it the client does not know the entity exists. Lower values mean fewer entity packets and less work in the tracker. Players notice it as mobs and other players popping into view a little later; on PvP servers keep `players` high.

### Measured: tracking range

<!-- results:entity-tracking -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity tracking range around mob pens, 26.3](../../results/latest/charts/entity-tracking-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | CPU cores busy | Result |
|---|---|---|---|---|---|
| Spigot defaults (players 128, animals 96, monsters 96) | 11.2 ± 0.12 | 12.7 ± 0.20 | 11.3 ± 0.12 | 0.29 ± 0.01 | baseline |
| players 64, animals 48, monsters 48, misc 32, other 32 | 11.0 ± 0.19 | 12.5 ± 0.21 | 11.1 ± 0.20 | 0.28 ± 0.01 | no measurable change, p = 0.222 |
| entity-broadcast-range-percentage 50 | 11.0 ± 0.17 | 12.6 ± 0.24 | 11.2 ± 0.17 | 0.28 ± 0.01 | no measurable change, p = 0.309 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity tracking range around mob pens, 1.21.11](../../results/latest/charts/entity-tracking-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | CPU cores busy | Result |
|---|---|---|---|---|---|
| Spigot defaults (players 128, animals 96, monsters 96) | 9.22 ± 0.31 | 10.9 ± 0.24 | 9.32 ± 0.31 | 0.23 ± 0.01 | baseline |
| players 64, animals 48, monsters 48, misc 32, other 32 | 9.34 ± 0.52 | 11.0 ± 0.41 | 9.43 ± 0.53 | 0.24 ± 0.01 | no measurable change, p = 0.682 |
| entity-broadcast-range-percentage 50 | 9.07 ± 0.53 | 10.7 ± 0.51 | 9.16 ± 0.54 | 0.23 ± 0.01 | no measurable change, p = 0.603 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Merge radius

Dropped items of the same type within `merge-radius.item` blocks combine into one item entity, and experience orbs within `merge-radius.exp` blocks combine when they spawn ([PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)). A fresh server writes `0.5` for items and `-1` for orbs; 0 or less turns Spigot's orb merging off. Larger values keep mob farm collection points and TNT quarries from filling up with thousands of entities.

### Measured: merge radius

<!-- results:merge-radius -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Item and experience orb merge radius under a stream of drops, 26.3](../../results/latest/charts/merge-radius-26-3.svg)

| Setting | MSPT mean (ms) | Main thread CPU per tick (ms) | Items at end | XP orbs at end | Result |
|---|---|---|---|---|---|
| item 0.5, exp -1 (defaults) | 32.5 ± 0.30 | 32.5 ± 0.29 | 5,128 ± 26.4 | 7,879 ± 64.4 | baseline |
| item 2.5, exp 3 | 5.29 ± 0.06 (-84%) | 5.36 ± 0.06 (-84%) | 792 ± 8.23 (-85%) | 29.0 ± 1.73 (-100%) | lower, p = 0.008 |
| item 4, exp 6 | 4.76 ± 0.02 (-85%) | 4.82 ± 0.02 (-85%) | 551 ± 10.1 (-89%) | 8.80 ± 1.30 (-100%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Item and experience orb merge radius under a stream of drops, 1.21.11](../../results/latest/charts/merge-radius-1-21-11.svg)

| Setting | MSPT mean (ms) | Main thread CPU per tick (ms) | Items at end | XP orbs at end | Result |
|---|---|---|---|---|---|
| item 0.5, exp -1 (defaults) | 37.9 ± 1.38 | 37.8 ± 1.39 | 5,081 ± 44.0 | 8,046 ± 125 | baseline |
| item 2.5, exp 3 | 6.81 ± 0.11 (-82%) | 6.91 ± 0.13 (-82%) | 809 ± 10.0 (-84%) | 26.6 ± 3.13 (-100%) | lower, p = 0.008 |
| item 4, exp 6 | 6.09 ± 0.10 (-84%) | 6.20 ± 0.10 (-84%) | 562 ± 6.91 (-89%) | 10.0 ± 1.87 (-100%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Hoppers

`ticks-per.hopper-transfer: 8` is the vanilla hopper speed. Changing it changes how fast hoppers move items, which breaks item sorters, clocks and anything timed, so leave it alone. `ticks-per.hopper-check` is part of the [hopper benchmark](../benchmarks.md#hoppers); the bigger hopper wins are in [paper-world-defaults.yml](paper-world-defaults-yml.md#hopper-disable-move-event).

## All options in this file that matter

<!-- settings:spigot.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`world-settings.default.entity-activation-range.animals`](#activation-range-animals) | `32` | 16 to 24 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-activation) | medium |
| [`world-settings.default.entity-activation-range.monsters`](#activation-range-monsters) | `32` | 24 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-activation) | medium |
| [`world-settings.default.entity-activation-range.villagers`](#activation-range-villagers) | `32` | 16 to 24 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-activation) | medium |
| [`world-settings.default.entity-activation-range.misc`](#activation-range-misc) | `16` | 8 to 12 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-activation) | low |
| [`world-settings.default.entity-activation-range.tick-inactive-villagers`](#tick-inactive-villagers) | `true` | false, unless players rely on far away villager farms | [-23% MSPT on 26.3; -24% MSPT on 1.21.11](../benchmarks.md#entity-activation) | medium |
| [`world-settings.default.entity-tracking-range.players`](#tracking-range-players) | `128` | keep 128 for PvP servers, 64 elsewhere | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-tracking) | low |
| [`world-settings.default.entity-tracking-range.animals`](#tracking-range-animals) | `96` | 48 to 64 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-tracking) | low |
| [`world-settings.default.entity-tracking-range.monsters`](#tracking-range-monsters) | `96` | 48 to 64 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-tracking) | low |
| [`world-settings.default.merge-radius.item`](#merge-radius-item) | `0.5` | 2.5 | [-84% MSPT on 26.3; -82% MSPT on 1.21.11; -85% MSPT on 26.3; -84% MSPT on 1.21.11](../benchmarks.md#merge-radius) | low |
| [`world-settings.default.merge-radius.exp`](#merge-radius-exp) | `-1.0` | 3 | [-84% MSPT on 26.3; -82% MSPT on 1.21.11; -85% MSPT on 26.3; -84% MSPT on 1.21.11](../benchmarks.md#merge-radius) | low |
| [`world-settings.default.mob-spawn-range`](#mob-spawn-range) | `8` | at or below your simulation distance | not measured | low |
| [`world-settings.default.ticks-per.hopper-transfer`](#hopper-transfer) | `8` | keep 8; other values change hopper speed | not measured | high |
| [`world-settings.default.ticks-per.hopper-check`](#hopper-check) | `1` | see the measured effect before changing | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#hoppers) | medium |
| [`world-settings.default.nerf-spawner-mobs`](#nerf-spawner-mobs) | `false` | true only if players abuse spawner farms | not measured | high |
<!-- /settings -->

<!-- details:spigot.yml -->
### `world-settings.default.entity-activation-range.animals` {#activation-range-animals}

Animals farther than this many blocks from any player only tick now and then. Breeding and growing slow down outside the range.

- **Default:** `32` (26.3, 1.21.11), read from fresh servers
- **Try:** 16 to 24
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (10.2 vs 10.6 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Measured:** Paper 1.21.11: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (9.63 vs 10.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.monsters` {#activation-range-monsters}

Same as above for hostile mobs. Mob farms that rely on mobs walking far from the player get slower.

- **Default:** `32` (26.3, 1.21.11), read from fresh servers
- **Try:** 24
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (10.2 vs 10.6 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Measured:** Paper 1.21.11: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (9.63 vs 10.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.villagers` {#activation-range-villagers}

Activation range for villagers, which have the most expensive AI in the game (job sites, beds, gossip, panic).

- **Default:** `32` (26.3, 1.21.11), read from fresh servers
- **Try:** 16 to 24
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (10.2 vs 10.6 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Measured:** Paper 1.21.11: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (9.63 vs 10.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.misc` {#activation-range-misc}

Activation range for miscellaneous entities.

- **Default:** `16` (26.3, 1.21.11), read from fresh servers
- **Try:** 8 to 12
- **Changes gameplay:** low
- **Measured:** Paper 26.3: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (10.2 vs 10.6 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Measured:** Paper 1.21.11: animals 16, monsters 24, villagers 16, misc 8, water 8 made no measurable difference to MSPT mean (9.63 vs 10.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.tick-inactive-villagers` {#tick-inactive-villagers}

Whether villagers outside the activation range keep ticking normally. True keeps iron farms and breeders working when players are far.

- **Default:** `true` (26.3, 1.21.11), read from fresh servers
- **Try:** false, unless players rely on far away villager farms
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: the same, plus tick-inactive-villagers false gave 23% lower MSPT mean (8.15 vs 10.6 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Measured:** Paper 1.21.11: the same, plus tick-inactive-villagers false gave 24% lower MSPT mean (7.74 vs 10.2 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-tracking-range.players` {#tracking-range-players}

Distance in blocks at which other players become visible. PvP players notice short ranges.

- **Default:** `128` (26.3, 1.21.11), read from fresh servers
- **Try:** keep 128 for PvP servers, 64 elsewhere
- **Changes gameplay:** low
- **Measured:** Paper 26.3: players 64, animals 48, monsters 48, misc 32, other 32 made no measurable difference to MSPT mean (11.0 vs 11.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-tracking)
- **Measured:** Paper 1.21.11: players 64, animals 48, monsters 48, misc 32, other 32 made no measurable difference to MSPT mean (9.34 vs 9.22 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-tracking)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-tracking-range.animals` {#tracking-range-animals}

Distance at which animals are sent to players. Shorter ranges send fewer entity packets.

- **Default:** `96` (26.3, 1.21.11), read from fresh servers
- **Try:** 48 to 64
- **Changes gameplay:** low
- **Measured:** Paper 26.3: players 64, animals 48, monsters 48, misc 32, other 32 made no measurable difference to MSPT mean (11.0 vs 11.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-tracking)
- **Measured:** Paper 1.21.11: players 64, animals 48, monsters 48, misc 32, other 32 made no measurable difference to MSPT mean (9.34 vs 9.22 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-tracking)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-tracking-range.monsters` {#tracking-range-monsters}

Distance at which hostile mobs are sent to players.

- **Default:** `96` (26.3, 1.21.11), read from fresh servers
- **Try:** 48 to 64
- **Changes gameplay:** low
- **Measured:** Paper 26.3: players 64, animals 48, monsters 48, misc 32, other 32 made no measurable difference to MSPT mean (11.0 vs 11.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-tracking)
- **Measured:** Paper 1.21.11: players 64, animals 48, monsters 48, misc 32, other 32 made no measurable difference to MSPT mean (9.34 vs 9.22 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-tracking)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.merge-radius.item` {#merge-radius-item}

Dropped items of the same kind within this many blocks merge into one stack entity. Fewer entities on the ground.

- **Default:** `0.5` (26.3, 1.21.11), read from fresh servers
- **Try:** 2.5
- **Changes gameplay:** low
- **Measured:** Paper 26.3: item 2.5, exp 3 gave 84% lower MSPT mean (5.29 vs 32.5 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Measured:** Paper 1.21.11: item 2.5, exp 3 gave 82% lower MSPT mean (6.81 vs 37.9 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Measured:** Paper 26.3: item 4, exp 6 gave 85% lower MSPT mean (4.76 vs 32.5 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Measured:** Paper 1.21.11: item 4, exp 6 gave 84% lower MSPT mean (6.09 vs 37.9 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.merge-radius.exp` {#merge-radius-exp}

Experience orbs within this many blocks combine when they spawn. 0 or less turns this merging off.

- **Default:** `-1.0` (26.3, 1.21.11), read from fresh servers
- **Try:** 3
- **Changes gameplay:** low
- **Measured:** Paper 26.3: item 2.5, exp 3 gave 84% lower MSPT mean (5.29 vs 32.5 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Measured:** Paper 1.21.11: item 2.5, exp 3 gave 82% lower MSPT mean (6.81 vs 37.9 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Measured:** Paper 26.3: item 4, exp 6 gave 85% lower MSPT mean (4.76 vs 32.5 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Measured:** Paper 1.21.11: item 4, exp 6 gave 84% lower MSPT mean (6.09 vs 37.9 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#merge-radius)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.mob-spawn-range` {#mob-spawn-range}

Radius in chunks around players where mobs may spawn. Keep it no larger than the simulation distance so mobs do not spawn where they cannot tick.

- **Default:** `8` (26.3, 1.21.11), read from fresh servers
- **Try:** at or below your simulation distance
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.ticks-per.hopper-transfer` {#hopper-transfer}

Ticks a hopper waits between moving items. 8 is the vanilla speed; changing it breaks item sorters and timed contraptions.

- **Default:** `8` (26.3, 1.21.11), read from fresh servers
- **Try:** keep 8; other values change hopper speed
- **Changes gameplay:** high
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.ticks-per.hopper-check` {#hopper-check}

How often, in ticks, a hopper looks for items above it or in the container above it to pull in.

- **Default:** `1` (26.3, 1.21.11), read from fresh servers
- **Try:** see the measured effect before changing
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: ticks-per hopper-check 8 made no measurable difference to MSPT mean (5.49 vs 5.31 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 1.21.11: ticks-per hopper-check 8 made no measurable difference to MSPT mean (5.34 vs 5.09 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.nerf-spawner-mobs` {#nerf-spawner-mobs}

Mobs from spawners get no AI. Cheap to tick, but they stop moving, which breaks many spawner farms.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true only if players abuse spawner farms
- **Changes gameplay:** high
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)
<!-- /details -->

## Options people change that do not help on Paper

- **`max-tick-time.tile` and `max-tick-time.entity`** under world-settings: old Spigot time limits for ticking block entities and entities. The PaperMC docs say the tile limit is disabled by a Paper patch and the entity limit does not work upstream either ([PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)).
- **`settings.netty-threads`**: network threads. The default is fine unless you run hundreds of players on one server.

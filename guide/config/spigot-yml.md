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
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## Entity tracking range

Tracking range is how far away an entity is sent to players. Beyond it the client does not know the entity exists. Lower values mean fewer entity packets and less work in the tracker. Players notice it as mobs and other players popping into view a little later; on PvP servers keep `players` high.

### Measured: tracking range

<!-- results:entity-tracking -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## Merge radius

Dropped items of the same type within `merge-radius.item` blocks combine into one item entity, and experience orbs within `merge-radius.exp` blocks combine when they spawn ([PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)). A fresh server writes `0.5` for items and `-1` for orbs; 0 or less turns Spigot's orb merging off. Larger values keep mob farm collection points and TNT quarries from filling up with thousands of entities.

### Measured: merge radius

<!-- results:merge-radius -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## Hoppers

`ticks-per.hopper-transfer: 8` is the vanilla hopper speed. Changing it changes how fast hoppers move items, which breaks item sorters, clocks and anything timed, so leave it alone. `ticks-per.hopper-check` is part of the [hopper benchmark](../benchmarks.md#hoppers); the bigger hopper wins are in [paper-world-defaults.yml](paper-world-defaults-yml.md#hopper-disable-move-event).

## All options in this file that matter

<!-- settings:spigot.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`world-settings.default.entity-activation-range.animals`](#activation-range-animals) | `32` | 16 to 24 | waiting for results | medium |
| [`world-settings.default.entity-activation-range.monsters`](#activation-range-monsters) | `32` | 24 | waiting for results | medium |
| [`world-settings.default.entity-activation-range.villagers`](#activation-range-villagers) | `32` | 16 to 24 | waiting for results | medium |
| [`world-settings.default.entity-activation-range.misc`](#activation-range-misc) | `16` | 8 to 12 | waiting for results | low |
| [`world-settings.default.entity-activation-range.tick-inactive-villagers`](#tick-inactive-villagers) | `true` | false, unless players rely on far away villager farms | waiting for results | medium |
| [`world-settings.default.entity-tracking-range.players`](#tracking-range-players) | `128` | keep 128 for PvP servers, 64 elsewhere | waiting for results | low |
| [`world-settings.default.entity-tracking-range.animals`](#tracking-range-animals) | `96` | 48 to 64 | waiting for results | low |
| [`world-settings.default.entity-tracking-range.monsters`](#tracking-range-monsters) | `96` | 48 to 64 | waiting for results | low |
| [`world-settings.default.merge-radius.item`](#merge-radius-item) | `0.5` | 2.5 | waiting for results | low |
| [`world-settings.default.merge-radius.exp`](#merge-radius-exp) | `-1.0` | 3 | waiting for results | low |
| [`world-settings.default.mob-spawn-range`](#mob-spawn-range) | `8` | at or below your simulation distance | not measured | low |
| [`world-settings.default.ticks-per.hopper-transfer`](#hopper-transfer) | `8` | keep 8; other values change hopper speed | not measured | high |
| [`world-settings.default.ticks-per.hopper-check`](#hopper-check) | `1` | see the measured effect before changing | waiting for results | medium |
| [`world-settings.default.nerf-spawner-mobs`](#nerf-spawner-mobs) | `false` | true only if players abuse spawner farms | not measured | high |
<!-- /settings -->

<!-- details:spigot.yml -->
### `world-settings.default.entity-activation-range.animals` {#activation-range-animals}

Animals farther than this many blocks from any player only tick now and then. Breeding and growing slow down outside the range.

- **Default:** `32`
- **Try:** 16 to 24
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.monsters` {#activation-range-monsters}

Same as above for hostile mobs. Mob farms that rely on mobs walking far from the player get slower.

- **Default:** `32`
- **Try:** 24
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.villagers` {#activation-range-villagers}

Activation range for villagers, which have the most expensive AI in the game (job sites, beds, gossip, panic).

- **Default:** `32`
- **Try:** 16 to 24
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.misc` {#activation-range-misc}

Activation range for miscellaneous entities.

- **Default:** `16`
- **Try:** 8 to 12
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-activation-range.tick-inactive-villagers` {#tick-inactive-villagers}

Whether villagers outside the activation range keep ticking normally. True keeps iron farms and breeders working when players are far.

- **Default:** `true`
- **Try:** false, unless players rely on far away villager farms
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-tracking-range.players` {#tracking-range-players}

Distance in blocks at which other players become visible. PvP players notice short ranges.

- **Default:** `128`
- **Try:** keep 128 for PvP servers, 64 elsewhere
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-tracking-range.animals` {#tracking-range-animals}

Distance at which animals are sent to players. Shorter ranges send fewer entity packets.

- **Default:** `96`
- **Try:** 48 to 64
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.entity-tracking-range.monsters` {#tracking-range-monsters}

Distance at which hostile mobs are sent to players.

- **Default:** `96`
- **Try:** 48 to 64
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.merge-radius.item` {#merge-radius-item}

Dropped items of the same kind within this many blocks merge into one stack entity. Fewer entities on the ground.

- **Default:** `0.5`
- **Try:** 2.5
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.merge-radius.exp` {#merge-radius-exp}

Experience orbs within this many blocks combine when they spawn. 0 or less turns this merging off.

- **Default:** `-1.0`
- **Try:** 3
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.mob-spawn-range` {#mob-spawn-range}

Radius in chunks around players where mobs may spawn. Keep it no larger than the simulation distance so mobs do not spawn where they cannot tick.

- **Default:** `8`
- **Try:** at or below your simulation distance
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.ticks-per.hopper-transfer` {#hopper-transfer}

Ticks a hopper waits between moving items. 8 is the vanilla speed; changing it breaks item sorters and timed contraptions.

- **Default:** `8`
- **Try:** keep 8; other values change hopper speed
- **Changes gameplay:** high
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.ticks-per.hopper-check` {#hopper-check}

How often, in ticks, a hopper looks for items above it or in the container above it to pull in.

- **Default:** `1`
- **Try:** see the measured effect before changing
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)

### `world-settings.default.nerf-spawner-mobs` {#nerf-spawner-mobs}

Mobs from spawners get no AI. Cheap to tick, but they stop moving, which breaks many spawner farms.

- **Default:** `false`
- **Try:** true only if players abuse spawner farms
- **Changes gameplay:** high
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)
<!-- /details -->

## Options people change that do not help on Paper

- **`max-tick-time.tile` and `max-tick-time.entity`** under world-settings: old Spigot time limits for ticking block entities and entities. The PaperMC docs say the tile limit is disabled by a Paper patch and the entity limit does not work upstream either ([PaperMC docs](https://docs.papermc.io/paper/reference/spigot-configuration/)).
- **`settings.netty-threads`**: network threads. The default is fine unless you run hundreds of players on one server.

---
title: "paper-world-defaults.yml optimization: redstone, hoppers, explosions and despawn ranges, measured"
h1: "paper-world-defaults.yml"
nav: "paper-world-defaults.yml"
description: "paper-world-defaults.yml options that matter for lag: redstone implementation, hoppers, optimized explosions, despawn ranges and entity save limits, measured."
about: ["paper-world-defaults.yml", "Paper configuration", "redstone-implementation", "alternate current"]
faq:
  - q: "Is ALTERNATE_CURRENT redstone safe to use?"
    a: "For most servers, yes, but test your builds. It is much cheaper on long dust lines because it updates each wire once, but the order in which blocks receive updates differs from vanilla, so a small number of timing sensitive contraptions behave differently. Our [redstone benchmark](../benchmarks.md#redstone) measures the difference."
  - q: "Where are the per world Paper settings?"
    a: "config/paper-world-defaults.yml applies to every world. To change one world, create paper-world.yml in that world's folder and put only the options you want to override in it. The PaperMC docs list where the file goes for each dimension."
  - q: "Should I disable the hopper move event?"
    a: "Only if no plugin needs it. Protection, shop and logging plugins listen to InventoryMoveItemEvent to stop hoppers from pulling items out of locked chests. If you turn the event off, those protections stop working for hoppers."
---

`config/paper-world-defaults.yml` holds Paper's per world settings, and it is read by Paper and every fork of it: Purpur, Leaf, DivineMC and others ([PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)). The values in this file apply to every world. A world can override any of them in its own `paper-world.yml` ([PaperMC configuration overview](https://docs.papermc.io/paper/reference/configuration/)).

Many entries say `default`. That means "use the vanilla value", not "use some Paper value".

## Redstone

`misc.redstone-implementation` picks the algorithm that updates redstone dust:

- `VANILLA`: Mojang's own code. A single change in a long wire can cause a large number of block updates.
- `EIGENCRAFT`: the Eigencraft implementation by theosib.
- `ALTERNATE_CURRENT`: the Alternate Current implementation by Space Walker, also known as a Fabric mod. `misc.alternate-current-update-order` sets the order in which it updates wires and their neighbours.

The PaperMC docs say the alternatives "can greatly reduce the lag caused by redstone dust" and also warn that both "change the behavior of redstone dust" ([PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)). Test the contraptions your players care about before you switch on a live server.

### Measured: redstone

<!-- results:redstone -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## Hoppers

Hoppers are cheap one by one, but busy farms and storage systems have thousands of them, and every item move can fire an event to plugins.

- `hopper.disable-move-event: true` stops Paper from firing `InventoryMoveItemEvent` for hoppers. The docs say it "dramatically improves hopper performance but will break protection plugins". Check that no protection, shop or logging plugin depends on it.
- `hopper.ignore-occluding-blocks: true` makes hoppers ignore containers inside solid blocks, such as a hopper minecart stuck inside a sand block.
- `hopper.cooldown-when-full: true` (the default) lets a full hopper wait instead of retrying every tick.

### Measured: hoppers

<!-- results:hoppers -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## Explosions

`environment.optimize-explosions: true` makes the server cache entity lookups during an explosion instead of recalculating them throughout ([PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)). It matters for TNT cannons, creeper farms and wither fights.

### Measured: explosions

<!-- results:explosions -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## Entities

- `collisions.max-entity-collisions` limits how many collisions one entity checks per tick. Crowded mob farms and animal pens are where it shows.
- `entities.spawning.despawn-ranges` sets per category soft and hard despawn distances in blocks. Vanilla despawns a monster immediately past 128 blocks and gives it a random chance past 32 ([Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)). A smaller hard range removes far away mobs sooner, which frees the mob cap for mobs near players.
- `entities.spawning.per-player-mob-spawns: true` (the default) gives each player a share of the mob cap.
- `chunks.entity-per-chunk-save-limit` caps how many arrows, experience orbs, snowballs and similar projectiles a chunk keeps when it saves. Without a cap a single chunk with thousands of arrows lags every time it loads.
- `entities.armor-stands.tick: false` stops armor stands from ticking. Decoration does not need it; contraptions that move stands do.

### Measured: collisions and despawn ranges

See the [entity activation](../benchmarks.md#entity-activation) and [mob spawning](../benchmarks.md#mob-spawning) results; both include a variant for these settings.

## All options in this file that matter

<!-- settings:config/paper-world-defaults.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`collisions.max-entity-collisions`](#max-entity-collisions) | `8` | 2 to 4 on farm heavy servers | waiting for results | low |
| [`entities.spawning.despawn-ranges.monster`](#despawn-ranges-monster) | `soft: default, hard: default` | soft 28, hard 96 | waiting for results | low |
| [`misc.redstone-implementation`](#redstone-implementation) | `VANILLA` | ALTERNATE_CURRENT, after testing your contraptions | waiting for results | medium |
| [`environment.optimize-explosions`](#optimize-explosions) | `false` | true | waiting for results | none |
| [`hopper.disable-move-event`](#hopper-disable-move-event) | `false` | true only if no plugin needs InventoryMoveItemEvent | waiting for results | none |
| [`hopper.ignore-occluding-blocks`](#hopper-ignore-occluding-blocks) | `false` | see the measured effect | waiting for results | low |
| [`chunks.entity-per-chunk-save-limit`](#entity-per-chunk-save-limit) | `arrow: -1, ender_pearl: -1, experience_orb: -1, fireball: -1, small_fireball: -1, snowball: -1` | arrow 16, experience_orb 16, the others 8 | not measured | low |
| [`environment.treasure-maps.find-already-discovered.villager-trade`](#treasure-maps-villager-trade) | `false` | true (and loot-tables: true) | not measured | low |
| [`entities.armor-stands.tick`](#armor-stands-tick) | `true` | false if you have many decorative armor stands | not measured | low |
| [`misc.update-pathfinding-on-block-update`](#update-pathfinding-on-block-update) | `true` | false; the PaperMC docs say the gameplay effect is barely noticeable | not measured | low |
| [`tick-rates.grass-spread`](#grass-spread) | `1` | 2 to 4 | not measured | low |
<!-- /settings -->

<!-- details:config/paper-world-defaults.yml -->
### `collisions.max-entity-collisions` {#max-entity-collisions}

How many other entities one entity may collide with per tick. Matters in crowded pens and mob grinders.

- **Default:** `8`
- **Try:** 2 to 4 on farm heavy servers
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `entities.spawning.despawn-ranges.monster` {#despawn-ranges-monster}

Monsters farther than the hard range from every player despawn at once; between soft and hard they despawn at random. default means the vanilla 128 and 32.

- **Default:** `soft: default, hard: default`
- **Try:** soft 28, hard 96
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `misc.redstone-implementation` {#redstone-implementation}

Algorithm for redstone dust power updates. The alternatives are much cheaper on big dust lines but update blocks in a different order, which can break timing sensitive builds.

- **Default:** `VANILLA`
- **Try:** ALTERNATE_CURRENT, after testing your contraptions
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `environment.optimize-explosions` {#optimize-explosions}

Caches entity lookups during an explosion instead of recalculating them throughout. Helps TNT cannons, creeper farms and wither fights.

- **Default:** `false`
- **Try:** true
- **Changes gameplay:** none
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `hopper.disable-move-event` {#hopper-disable-move-event}

Stops firing InventoryMoveItemEvent for hoppers. The PaperMC docs say it dramatically improves hopper performance but breaks protection plugins that use the event to stop hoppers pulling from locked chests.

- **Default:** `false`
- **Try:** true only if no plugin needs InventoryMoveItemEvent
- **Changes gameplay:** none
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `hopper.ignore-occluding-blocks` {#hopper-ignore-occluding-blocks}

Hoppers ignore containers inside solid blocks, such as a hopper minecart inside a sand block. Rarely used by builds.

- **Default:** `false`
- **Try:** see the measured effect
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `chunks.entity-per-chunk-save-limit` {#entity-per-chunk-save-limit}

Caps how many entities of a type a chunk saves. Prevents chunks that hold thousands of arrows or orbs and lag every time they load.

- **Default:** `arrow: -1, ender_pearl: -1, experience_orb: -1, fireball: -1, small_fireball: -1, snowball: -1`
- **Try:** arrow 16, experience_orb 16, the others 8
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `environment.treasure-maps.find-already-discovered.villager-trade` {#treasure-maps-villager-trade}

When false, a cartographer trade searches the world for a structure nobody has found yet, which can load and generate many chunks on old worlds.

- **Default:** `false`
- **Try:** true (and loot-tables: true)
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `entities.armor-stands.tick` {#armor-stands-tick}

Whether armor stands tick. Decorative stands do not need to; contraptions that push stands with pistons or water do.

- **Default:** `true`
- **Try:** false if you have many decorative armor stands
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `misc.update-pathfinding-on-block-update` {#update-pathfinding-on-block-update}

Recalculates mob paths when a nearby block changes. The PaperMC docs say turning it off can improve performance significantly with almost no noticeable effect on game mechanics.

- **Default:** `true`
- **Try:** false; the PaperMC docs say the gameplay effect is barely noticeable
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `tick-rates.grass-spread` {#grass-spread}

Ticks between grass and mycelium spread checks. Grass spreads a little slower with higher values.

- **Default:** `1`
- **Try:** 2 to 4
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)
<!-- /details -->

## Anti Xray costs CPU

`anticheat.anti-xray.enabled` hides ores from clients. It is off by default. Engine mode 1 hides ores behind fake stone; modes 2 and 3 add fake ores everywhere, which sends more data and costs more CPU when chunks are sent ([PaperMC anti Xray guide](https://docs.papermc.io/paper/anti-xray/)). If you need it, start with mode 1.

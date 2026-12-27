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
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![Redstone implementation on large dust grids, 26.3](../../results/latest/charts/redstone-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 14.5 ± 0.19 | 18.4 ± 0.20 | 14.6 ± 0.19 | baseline |
| EIGENCRAFT | 4.50 ± 0.32 (-69%) | 5.92 ± 0.32 (-68%) | 4.58 ± 0.32 (-69%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 3.23 ± 0.37 (-78%) | 4.03 ± 0.23 (-78%) | 3.32 ± 0.38 (-77%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![Redstone implementation on large dust grids, 1.21.11](../../results/latest/charts/redstone-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 14.2 ± 0.70 | 18.3 ± 0.53 | 14.3 ± 0.73 | baseline |
| EIGENCRAFT | 4.73 ± 0.87 (-67%) | 6.15 ± 0.64 (-66%) | 4.83 ± 0.91 (-66%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 2.96 ± 0.61 (-79%) | 3.92 ± 0.35 (-78%) | 3.04 ± 0.64 (-79%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Hoppers

Hoppers are cheap one by one, but busy farms and storage systems have thousands of them, and every item move can fire an event to plugins.

- `hopper.disable-move-event: true` stops Paper from firing `InventoryMoveItemEvent` for hoppers. The docs say it "dramatically improves hopper performance but will break protection plugins". Check that no protection, shop or logging plugin depends on it.
- `hopper.ignore-occluding-blocks: true` makes hoppers ignore containers inside solid blocks, such as a hopper minecart stuck inside a sand block.
- `hopper.cooldown-when-full: true` (the default) lets a full hopper wait instead of retrying every tick.

### Measured: hoppers

<!-- results:hoppers -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Hopper loops, with and without a plugin listening to hopper moves, 26.3](../../results/latest/charts/hoppers-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 5.31 ± 0.45 | 6.85 ± 0.60 | 5.39 ± 0.46 | baseline |
| a plugin listens to InventoryMoveItemEvent | 5.59 ± 0.69 | 7.17 ± 0.96 | 5.65 ± 0.71 | no measurable change, p = 0.595 |
| listener present, hopper.disable-move-event true | 5.53 ± 0.32 | 7.16 ± 0.54 | 5.61 ± 0.32 | no measurable change, p = 0.405 |
| hopper.ignore-occluding-blocks true | 5.35 ± 0.43 | 6.87 ± 0.57 | 5.42 ± 0.43 | no measurable change, p = 0.881 |
| ticks-per hopper-check 8 | 5.49 ± 0.37 | 7.15 ± 0.75 | 5.56 ± 0.38 | no measurable change, p = 0.508 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Hopper loops, with and without a plugin listening to hopper moves, 1.21.11](../../results/latest/charts/hoppers-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 5.09 ± 0.92 | 6.43 ± 0.72 | 5.16 ± 0.94 | baseline |
| a plugin listens to InventoryMoveItemEvent | 5.65 ± 0.53 | 6.90 ± 0.55 | 5.74 ± 0.53 | no measurable change, p = 0.294 |
| listener present, hopper.disable-move-event true | 5.46 ± 0.67 | 6.72 ± 0.49 | 5.54 ± 0.68 | no measurable change, p = 0.516 |
| hopper.ignore-occluding-blocks true | 5.49 ± 0.37 | 6.68 ± 0.33 | 5.57 ± 0.37 | no measurable change, p = 0.444 |
| ticks-per hopper-check 8 | 5.34 ± 0.61 | 6.71 ± 0.47 | 5.41 ± 0.64 | no measurable change, p = 0.675 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Explosions

`environment.optimize-explosions: true` makes the server cache entity lookups during an explosion instead of recalculating them throughout ([PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)). It matters for TNT cannons, creeper farms and wither fights.

### Measured: explosions

<!-- results:explosions -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![TNT clusters on real terrain, 26.3](../../results/latest/charts/explosions-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 3.77 ± 0.30 | 5.12 ± 0.25 | 22.5 ± 0.89 | 3.86 ± 0.31 | baseline |
| optimize-explosions true | 3.56 ± 0.26 | 4.85 ± 0.22 | 22.3 ± 10.0 | 3.63 ± 0.27 | no measurable change, p = 0.286 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![TNT clusters on real terrain, 1.21.11](../../results/latest/charts/explosions-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 2.43 ± 0.67 | 3.91 ± 0.39 | 6.74 ± 1.74 | 2.50 ± 0.69 | baseline |
| optimize-explosions true | 2.78 ± 0.80 | 4.02 ± 0.55 | 18.7 ± 15.9 (+178%) | 2.85 ± 0.82 | no measurable change, p = 0.492 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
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
| [`collisions.max-entity-collisions`](#max-entity-collisions) | `8` | 2 to 4 on farm heavy servers | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#entity-activation) | low |
| [`entities.spawning.despawn-ranges.monster`](#despawn-ranges-monster) | `hard: default, soft: default` | soft 28, hard 96 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#mob-spawning) | low |
| [`misc.redstone-implementation`](#redstone-implementation) | `VANILLA` | ALTERNATE_CURRENT, after testing your contraptions | [-69% MSPT on 26.3; -67% MSPT on 1.21.11; -78% MSPT on 26.3; -79% MSPT on 1.21.11](../benchmarks.md#redstone) | medium |
| [`environment.optimize-explosions`](#optimize-explosions) | `false` | true | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#explosions) | none |
| [`hopper.disable-move-event`](#hopper-disable-move-event) | `false` | true only if no plugin needs InventoryMoveItemEvent | [no measurable change on 26.3; no measurable change on 1.21.11; no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#hoppers) | none |
| [`hopper.ignore-occluding-blocks`](#hopper-ignore-occluding-blocks) | `false` | see the measured effect | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#hoppers) | low |
| [`chunks.entity-per-chunk-save-limit`](#entity-per-chunk-save-limit) | `arrow: -1, ender_pearl: -1, experience_orb: -1, fireball: -1, small_fireball: -1, snowball: -1` | arrow 16, experience_orb 16, the others 8 | not measured | low |
| [`environment.treasure-maps.find-already-discovered.villager-trade`](#treasure-maps-villager-trade) | `false` | true (and loot-tables: true) | not measured | low |
| [`entities.armor-stands.tick`](#armor-stands-tick) | `true` | false if you have many decorative armor stands | not measured | low |
| [`misc.update-pathfinding-on-block-update`](#update-pathfinding-on-block-update) | `true` | false; the PaperMC docs say the gameplay effect is barely noticeable | not measured | low |
| [`tick-rates.grass-spread`](#grass-spread) | `1` | 2 to 4 | not measured | low |
<!-- /settings -->

<!-- details:config/paper-world-defaults.yml -->
### `collisions.max-entity-collisions` {#max-entity-collisions}

How many other entities one entity may collide with per tick. Matters in crowded pens and mob grinders.

- **Default:** `8` (26.3, 1.21.11), read from fresh servers
- **Try:** 2 to 4 on farm heavy servers
- **Changes gameplay:** low
- **Measured:** Paper 26.3: max-entity-collisions 2 (Paper) made no measurable difference to MSPT mean (10.6 vs 10.6 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Measured:** Paper 1.21.11: max-entity-collisions 2 (Paper) made no measurable difference to MSPT mean (10.0 vs 10.2 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#entity-activation)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `entities.spawning.despawn-ranges.monster` {#despawn-ranges-monster}

Monsters farther than the hard range from every player despawn at once; between soft and hard they despawn at random. default means the vanilla 128 and 32.

- **Default:** `hard: default, soft: default` (26.3, 1.21.11), read from fresh servers
- **Try:** soft 28, hard 96
- **Changes gameplay:** low
- **Measured:** Paper 26.3: monster despawn soft 28, hard 96 (Paper) made no measurable difference to MSPT mean (13.7 vs 12.5 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Measured:** Paper 1.21.11: monster despawn soft 28, hard 96 (Paper) made no measurable difference to MSPT mean (8.61 vs 8.97 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `misc.redstone-implementation` {#redstone-implementation}

Algorithm for redstone dust power updates. The alternatives are much cheaper on big dust lines but update blocks in a different order, which can break timing sensitive builds.

- **Default:** `VANILLA` (26.3, 1.21.11), read from fresh servers
- **Try:** ALTERNATE_CURRENT, after testing your contraptions
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: EIGENCRAFT gave 69% lower MSPT mean (4.50 vs 14.5 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#redstone)
- **Measured:** Paper 1.21.11: EIGENCRAFT gave 67% lower MSPT mean (4.73 vs 14.2 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#redstone)
- **Measured:** Paper 26.3: ALTERNATE_CURRENT gave 78% lower MSPT mean (3.23 vs 14.5 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#redstone)
- **Measured:** Paper 1.21.11: ALTERNATE_CURRENT gave 79% lower MSPT mean (2.96 vs 14.2 ms, 5 runs each, p = 0.008, measured 2026-12-27). [See the runs](../benchmarks.md#redstone)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `environment.optimize-explosions` {#optimize-explosions}

Caches entity lookups during an explosion instead of recalculating them throughout. It does not change gameplay; in our TNT test it made no measurable difference.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true
- **Changes gameplay:** none
- **Measured:** Paper 26.3: optimize-explosions true made no measurable difference to MSPT mean (3.56 vs 3.77 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#explosions)
- **Measured:** Paper 1.21.11: optimize-explosions true made no measurable difference to MSPT mean (2.78 vs 2.43 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#explosions)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `hopper.disable-move-event` {#hopper-disable-move-event}

Stops firing InventoryMoveItemEvent for hoppers. The PaperMC docs say it dramatically improves hopper performance but breaks protection plugins that use the event to stop hoppers pulling from locked chests. Our hopper test did not show a measurable difference.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true only if no plugin needs InventoryMoveItemEvent
- **Changes gameplay:** none
- **Measured:** Paper 26.3: a plugin listens to InventoryMoveItemEvent made no measurable difference to MSPT mean (5.59 vs 5.31 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 1.21.11: a plugin listens to InventoryMoveItemEvent made no measurable difference to MSPT mean (5.65 vs 5.09 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 26.3: listener present, hopper.disable-move-event true made no measurable difference to MSPT mean (5.53 vs 5.31 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 1.21.11: listener present, hopper.disable-move-event true made no measurable difference to MSPT mean (5.46 vs 5.09 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `hopper.ignore-occluding-blocks` {#hopper-ignore-occluding-blocks}

Hoppers ignore containers inside solid blocks, such as a hopper minecart inside a sand block. Rarely used by builds.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** see the measured effect
- **Changes gameplay:** low
- **Measured:** Paper 26.3: hopper.ignore-occluding-blocks true made no measurable difference to MSPT mean (5.35 vs 5.31 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 1.21.11: hopper.ignore-occluding-blocks true made no measurable difference to MSPT mean (5.49 vs 5.09 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#hoppers)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `chunks.entity-per-chunk-save-limit` {#entity-per-chunk-save-limit}

Caps how many entities of a type a chunk saves. Prevents chunks that hold thousands of arrows or orbs and lag every time they load.

- **Default:** `arrow: -1, ender_pearl: -1, experience_orb: -1, fireball: -1, small_fireball: -1, snowball: -1` (26.3, 1.21.11), read from fresh servers
- **Try:** arrow 16, experience_orb 16, the others 8
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `environment.treasure-maps.find-already-discovered.villager-trade` {#treasure-maps-villager-trade}

When false, a cartographer trade searches the world for a structure nobody has found yet, which can load and generate many chunks on old worlds.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true (and loot-tables: true)
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `entities.armor-stands.tick` {#armor-stands-tick}

Whether armor stands tick. Decorative stands do not need to; contraptions that push stands with pistons or water do.

- **Default:** `true` (26.3, 1.21.11), read from fresh servers
- **Try:** false if you have many decorative armor stands
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `misc.update-pathfinding-on-block-update` {#update-pathfinding-on-block-update}

Recalculates mob paths when a nearby block changes. The PaperMC docs say turning it off can improve performance significantly with almost no noticeable effect on game mechanics.

- **Default:** `true` (26.3, 1.21.11), read from fresh servers
- **Try:** false; the PaperMC docs say the gameplay effect is barely noticeable
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `tick-rates.grass-spread` {#grass-spread}

Ticks between grass and mycelium spread checks. Grass spreads a little slower with higher values.

- **Default:** `1` (26.3, 1.21.11), read from fresh servers
- **Try:** 2 to 4
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)
<!-- /details -->

## Anti Xray costs CPU

`anticheat.anti-xray.enabled` hides ores from clients. It is off by default. Engine mode 1 hides ores behind fake stone; modes 2 and 3 add fake ores everywhere, which sends more data and costs more CPU when chunks are sent ([PaperMC anti Xray guide](https://docs.papermc.io/paper/anti-xray/)). If you need it, start with mode 1.

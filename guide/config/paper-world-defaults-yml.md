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
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![Redstone implementation on large dust grids, 26.3](../../results/latest/charts/redstone-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 18.7 ± 0.39 | 23.8 ± 0.52 | 18.8 ± 0.41 | baseline |
| EIGENCRAFT | 5.45 ± 0.25 (-71%) | 7.10 ± 0.18 (-70%) | 5.53 ± 0.26 (-71%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 3.61 ± 0.15 (-81%) | 4.35 ± 0.12 (-82%) | 3.69 ± 0.16 (-80%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![Redstone implementation on large dust grids, 1.21.11](../../results/latest/charts/redstone-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 22.0 ± 0.22 | 27.9 ± 0.38 | 22.1 ± 0.22 | baseline |
| EIGENCRAFT | 6.54 ± 0.19 (-70%) | 8.38 ± 0.14 (-70%) | 6.61 ± 0.19 (-70%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 3.92 ± 0.23 (-82%) | 4.80 ± 0.24 (-83%) | 3.98 ± 0.24 (-82%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Hoppers

Hoppers are cheap one by one, but busy farms and storage systems have thousands of them, and every item move can fire an event to plugins.

- `hopper.disable-move-event: true` stops Paper from firing `InventoryMoveItemEvent` for hoppers. The docs say it "dramatically improves hopper performance but will break protection plugins". Check that no protection, shop or logging plugin depends on it.
- `hopper.ignore-occluding-blocks: true` makes hoppers ignore containers inside solid blocks, such as a hopper minecart stuck inside a sand block.
- `hopper.cooldown-when-full: true` (the default) lets a full hopper wait instead of retrying every tick.

### Measured: hoppers

<!-- results:hoppers -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Hopper loops, with and without a plugin listening to hopper moves, 26.3](../../results/latest/charts/hoppers-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 5.97 ± 0.16 | 7.01 ± 0.14 | 6.10 ± 0.16 | baseline |
| a plugin listens to InventoryMoveItemEvent | 5.98 ± 0.04 | 7.06 ± 0.12 | 6.10 ± 0.04 | no measurable change, p = 1.000 |
| listener present, hopper.disable-move-event true | 6.00 ± 0.14 | 7.02 ± 0.19 | 6.13 ± 0.15 | no measurable change, p = 0.786 |
| hopper.ignore-occluding-blocks true | 6.02 ± 0.15 | 7.02 ± 0.15 | 6.14 ± 0.16 | no measurable change, p = 0.682 |
| ticks-per hopper-check 8 | 6.02 ± 0.10 | 6.97 ± 0.12 | 6.14 ± 0.10 | no measurable change, p = 0.619 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Hopper loops, with and without a plugin listening to hopper moves, 1.21.11](../../results/latest/charts/hoppers-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 3.22 ± 0.58 | 4.84 ± 1.12 | 3.31 ± 0.59 | baseline |
| a plugin listens to InventoryMoveItemEvent | 3.54 ± 0.88 | 5.13 ± 0.95 | 3.62 ± 0.91 | no measurable change, p = 0.500 |
| listener present, hopper.disable-move-event true | 2.98 ± 0.79 | 4.14 ± 1.18 | 3.06 ± 0.80 | no measurable change, p = 0.611 |
| hopper.ignore-occluding-blocks true | 3.87 ± 0.70 | 5.97 ± 0.57 | 3.96 ± 0.72 | no measurable change, p = 0.159 |
| ticks-per hopper-check 8 | 3.48 ± 0.49 | 4.96 ± 0.94 | 3.56 ± 0.52 | no measurable change, p = 0.452 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Explosions

`environment.optimize-explosions: true` makes the server cache entity lookups during an explosion instead of recalculating them throughout ([PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)). It matters for TNT cannons, creeper farms and wither fights.

### Measured: explosions

<!-- results:explosions -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![TNT clusters on real terrain, 26.3](../../results/latest/charts/explosions-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 2.79 ± 0.47 | 3.96 ± 0.61 | 21.1 ± 1.58 | 2.86 ± 0.49 | baseline |
| optimize-explosions true | 2.81 ± 0.77 | 3.95 ± 0.90 | 19.4 ± 1.73 | 2.88 ± 0.78 | no measurable change, p = 0.984 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![TNT clusters on real terrain, 1.21.11](../../results/latest/charts/explosions-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 2.82 ± 0.78 | 3.88 ± 0.83 | 6.82 ± 1.79 | 2.91 ± 0.81 | baseline |
| optimize-explosions true | 2.56 ± 0.71 | 3.64 ± 0.83 | 7.11 ± 1.14 | 2.64 ± 0.73 | no measurable change, p = 0.579 |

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
| [`misc.redstone-implementation`](#redstone-implementation) | `VANILLA` | ALTERNATE_CURRENT, after testing your contraptions | [-71% MSPT on 26.3; -70% MSPT on 1.21.11; -81% MSPT on 26.3; -82% MSPT on 1.21.11](../benchmarks.md#redstone) | medium |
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
- **Measured:** Paper 26.3: max-entity-collisions 2 (Paper) made no measurable difference to MSPT mean (9.67 vs 9.16 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#entity-activation)
- **Measured:** Paper 1.21.11: max-entity-collisions 2 (Paper) made no measurable difference to MSPT mean (11.4 vs 11.8 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#entity-activation)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `entities.spawning.despawn-ranges.monster` {#despawn-ranges-monster}

Monsters farther than the hard range from every player despawn at once; between soft and hard they despawn at random. default means the vanilla 128 and 32.

- **Default:** `hard: default, soft: default` (26.3, 1.21.11), read from fresh servers
- **Try:** soft 28, hard 96
- **Changes gameplay:** low
- **Measured:** Paper 26.3: monster despawn soft 28, hard 96 (Paper) made no measurable difference to MSPT mean (15.5 vs 16.1 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#mob-spawning)
- **Measured:** Paper 1.21.11: monster despawn soft 28, hard 96 (Paper) made no measurable difference to MSPT mean (10.8 vs 9.64 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#mob-spawning)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `misc.redstone-implementation` {#redstone-implementation}

Algorithm for redstone dust power updates. The alternatives are much cheaper on big dust lines but update blocks in a different order, which can break timing sensitive builds.

- **Default:** `VANILLA` (26.3, 1.21.11), read from fresh servers
- **Try:** ALTERNATE_CURRENT, after testing your contraptions
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: EIGENCRAFT gave 71% lower MSPT mean (5.45 vs 18.7 ms, 5 runs each, p = 0.008, measured 2026-12-21). [See the runs](../benchmarks.md#redstone)
- **Measured:** Paper 1.21.11: EIGENCRAFT gave 70% lower MSPT mean (6.54 vs 22.0 ms, 5 runs each, p = 0.008, measured 2026-12-21). [See the runs](../benchmarks.md#redstone)
- **Measured:** Paper 26.3: ALTERNATE_CURRENT gave 81% lower MSPT mean (3.61 vs 18.7 ms, 5 runs each, p = 0.008, measured 2026-12-21). [See the runs](../benchmarks.md#redstone)
- **Measured:** Paper 1.21.11: ALTERNATE_CURRENT gave 82% lower MSPT mean (3.92 vs 22.0 ms, 5 runs each, p = 0.008, measured 2026-12-21). [See the runs](../benchmarks.md#redstone)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `environment.optimize-explosions` {#optimize-explosions}

Caches entity lookups during an explosion instead of recalculating them throughout. It does not change gameplay; in our TNT test it made no measurable difference.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true
- **Changes gameplay:** none
- **Measured:** Paper 26.3: optimize-explosions true made no measurable difference to MSPT mean (2.81 vs 2.79 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#explosions)
- **Measured:** Paper 1.21.11: optimize-explosions true made no measurable difference to MSPT mean (2.56 vs 2.82 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#explosions)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `hopper.disable-move-event` {#hopper-disable-move-event}

Stops firing InventoryMoveItemEvent for hoppers. The PaperMC docs say it dramatically improves hopper performance but breaks protection plugins that use the event to stop hoppers pulling from locked chests. Our hopper test did not show a measurable difference.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true only if no plugin needs InventoryMoveItemEvent
- **Changes gameplay:** none
- **Measured:** Paper 26.3: a plugin listens to InventoryMoveItemEvent made no measurable difference to MSPT mean (5.98 vs 5.97 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 1.21.11: a plugin listens to InventoryMoveItemEvent made no measurable difference to MSPT mean (3.54 vs 3.22 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 26.3: listener present, hopper.disable-move-event true made no measurable difference to MSPT mean (6.00 vs 5.97 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 1.21.11: listener present, hopper.disable-move-event true made no measurable difference to MSPT mean (2.98 vs 3.22 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#hoppers)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/world-configuration/)

### `hopper.ignore-occluding-blocks` {#hopper-ignore-occluding-blocks}

Hoppers ignore containers inside solid blocks, such as a hopper minecart inside a sand block. Rarely used by builds.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** see the measured effect
- **Changes gameplay:** low
- **Measured:** Paper 26.3: hopper.ignore-occluding-blocks true made no measurable difference to MSPT mean (6.02 vs 5.97 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#hoppers)
- **Measured:** Paper 1.21.11: hopper.ignore-occluding-blocks true made no measurable difference to MSPT mean (3.87 vs 3.22 ms, 5 runs each, measured 2026-12-21). [See the runs](../benchmarks.md#hoppers)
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

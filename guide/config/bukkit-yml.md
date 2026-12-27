---
title: "bukkit.yml optimization: spawn-limits and ticks-per, measured"
h1: "bukkit.yml"
nav: "bukkit.yml"
description: "bukkit.yml options that affect Minecraft server lag: mob spawn limits, spawn tick rates, chunk unloading and connection throttle, with defaults and measured effects."
about: ["bukkit.yml", "spawn-limits", "mob cap"]
faq:
  - q: "What do spawn-limits in bukkit.yml do?"
    a: "They are the mob caps: how many naturally spawned mobs of each category may exist around the players. The defaults match vanilla (70 monsters, 10 animals, 15 ambient, 5 water animals, 20 water ambient). Lower caps mean fewer mobs to tick, but also fewer drops from mob farms."
  - q: "Do spawn-limits in bukkit.yml still work on Paper?"
    a: "Yes. Paper also has spawn-limits in paper-world-defaults.yml, but those are -1 by default, which means use the bukkit.yml values. Set them in one place only so you do not wonder later which one wins."
---

`bukkit.yml` comes from CraftBukkit, so it exists on Spigot, Paper, Purpur and Leaf ([PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/)). For performance it has one important section, the mob caps under `spawn-limits`, and the spawn timers under `ticks-per`.

## How mob caps work

Vanilla Minecraft counts naturally spawned mobs per category and stops spawning a category when it reaches its cap. The cap scales with the number of chunks around players: the [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning) gives the global cap as the category's value times the number of spawnable chunks divided by 289 (one player's 17 by 17 chunk area). Paper also counts mobs per player by default (`per-player-mob-spawns` in paper-world-defaults.yml), so one player's mob farm does not use up the cap for everyone.

The defaults in `bukkit.yml` are the vanilla values:

```yaml
spawn-limits:
  monsters: 70
  animals: 10
  water-animals: 5
  water-ambient: 20
  water-underground-creature: 5
  axolotls: 5
  ambient: 15
```

Lowering `monsters` from 70 to around 50 is the usual change. Players still meet mobs everywhere; mob farms produce a bit less. `ambient` is bats, which nobody misses, and `water-ambient` is fish.

`ticks-per` sets how often the server tries to spawn each category. `monster-spawns: 1` tries every tick. Raising it to a few ticks means fewer spawn attempts, so mobs refill more slowly after players kill them.

### What we measured

<!-- results:mob-spawning -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Mob caps, spawn rate and despawn ranges with natural spawning, 26.3](../../results/latest/charts/mob-spawning-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| defaults (monsters 70, animals 10) | 12.5 ± 1.19 | 15.0 ± 0.95 | 12.6 ± 1.20 | 921 ± 6.29 | baseline |
| spawn-limits monsters 50, animals 8, water 3, ambient 1 | 10.3 ± 1.29 | 12.4 ± 1.10 (-17%) | 10.4 ± 1.32 | 744 ± 10.6 (-19%) | no measurable change, p = 0.024 |
| ticks-per monster-spawns 10 | 12.7 ± 0.34 | 15.3 ± 0.24 | 12.8 ± 0.35 | 900 ± 3.35 (-2%) | no measurable change, p = 0.802 |
| monster despawn soft 28, hard 96 (Paper) | 13.7 ± 0.60 | 16.2 ± 0.62 | 13.7 ± 0.62 | 905 ± 9.15 (-2%) | no measurable change, p = 0.071 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Mob caps, spawn rate and despawn ranges with natural spawning, 1.21.11](../../results/latest/charts/mob-spawning-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| defaults (monsters 70, animals 10) | 8.97 ± 1.42 | 11.0 ± 1.74 | 9.04 ± 1.43 | 893 ± 3.85 | baseline |
| spawn-limits monsters 50, animals 8, water 3, ambient 1 | 6.49 ± 0.90 | 8.26 ± 1.15 | 6.56 ± 0.91 | 724 ± 9.26 (-19%) | no measurable change, p = 0.024 |
| ticks-per monster-spawns 10 | 8.40 ± 1.83 | 10.3 ± 2.11 | 8.47 ± 1.84 | 880 ± 12.5 | no measurable change, p = 0.579 |
| monster despawn soft 28, hard 96 (Paper) | 8.61 ± 1.31 | 10.8 ± 1.71 | 8.67 ± 1.32 | 883 ± 7.80 | no measurable change, p = 0.667 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](../benchmarks.md#how-a-result-counts)).
<!-- /results -->

## All options in this file that matter

<!-- settings:bukkit.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`spawn-limits.monsters`](#spawn-limits-monsters) | `70` | 50 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#mob-spawning) | medium |
| [`spawn-limits.animals`](#spawn-limits-animals) | `10` | 8 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#mob-spawning) | low |
| [`spawn-limits.ambient`](#spawn-limits-ambient) | `15` | 1 to 5 (bats) | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#mob-spawning) | none |
| [`spawn-limits.water-ambient`](#spawn-limits-water-ambient) | `20` | 3 to 5 (fish) | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#mob-spawning) | low |
| [`ticks-per.monster-spawns`](#ticks-per-monster-spawns) | `1` | 2 to 10 | [no measurable change on 26.3; no measurable change on 1.21.11](../benchmarks.md#mob-spawning) | medium |
| [`chunk-gc.period-in-ticks`](#chunk-gc-period) | `600` | keep the default | not measured | none |
| [`settings.connection-throttle`](#connection-throttle) | `4000` | 4000, or -1 behind a proxy (the proxy throttles) | not measured | none |
<!-- /settings -->

<!-- details:bukkit.yml -->
### `spawn-limits.monsters` {#spawn-limits-monsters}

Mob cap for hostile mobs. Lower means fewer mobs to tick and path find, and fewer drops from mob farms.

- **Default:** `70` (26.3, 1.21.11), read from fresh servers
- **Try:** 50
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (10.3 vs 12.5 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Measured:** Paper 1.21.11: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (6.49 vs 8.97 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `spawn-limits.animals` {#spawn-limits-animals}

Mob cap for passive animals that spawn naturally.

- **Default:** `10` (26.3, 1.21.11), read from fresh servers
- **Try:** 8
- **Changes gameplay:** low
- **Measured:** Paper 26.3: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (10.3 vs 12.5 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Measured:** Paper 1.21.11: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (6.49 vs 8.97 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `spawn-limits.ambient` {#spawn-limits-ambient}

Mob cap for bats. They have no gameplay use but still tick and fly around in caves.

- **Default:** `15` (26.3, 1.21.11), read from fresh servers
- **Try:** 1 to 5 (bats)
- **Changes gameplay:** none
- **Measured:** Paper 26.3: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (10.3 vs 12.5 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Measured:** Paper 1.21.11: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (6.49 vs 8.97 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `spawn-limits.water-ambient` {#spawn-limits-water-ambient}

Mob cap for fish. Oceans fill up with fish that nobody looks at.

- **Default:** `20` (26.3, 1.21.11), read from fresh servers
- **Try:** 3 to 5 (fish)
- **Changes gameplay:** low
- **Measured:** Paper 26.3: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (10.3 vs 12.5 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Measured:** Paper 1.21.11: spawn-limits monsters 50, animals 8, water 3, ambient 1 made no measurable difference to MSPT mean (6.49 vs 8.97 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `ticks-per.monster-spawns` {#ticks-per-monster-spawns}

How often (in ticks) the server tries to spawn hostile mobs. Higher numbers mean fewer spawn attempts per second.

- **Default:** `1` (26.3, 1.21.11), read from fresh servers
- **Try:** 2 to 10
- **Changes gameplay:** medium
- **Measured:** Paper 26.3: ticks-per monster-spawns 10 made no measurable difference to MSPT mean (12.7 vs 12.5 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Measured:** Paper 1.21.11: ticks-per monster-spawns 10 made no measurable difference to MSPT mean (8.40 vs 8.97 ms, 5 runs each, measured 2026-12-27). [See the runs](../benchmarks.md#mob-spawning)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/)

### `chunk-gc.period-in-ticks` {#chunk-gc-period}

How often unused chunks are unloaded. The default is fine; very low values cause chunks to load and unload over and over.

- **Default:** `600` (26.3, 1.21.11), read from fresh servers
- **Try:** keep the default
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/)

### `settings.connection-throttle` {#connection-throttle}

Milliseconds a single address must wait between connection attempts. Behind Velocity every player comes from the proxy address.

- **Default:** `4000` (26.3, 1.21.11), read from fresh servers
- **Try:** 4000, or -1 behind a proxy (the proxy throttles)
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/)
<!-- /details -->

## A starting point

```yaml
spawn-limits:
  monsters: 50
  animals: 8
  water-animals: 3
  water-ambient: 3
  water-underground-creature: 3
  axolotls: 3
  ambient: 1
ticks-per:
  monster-spawns: 4
```

Check the measured effect above before you copy it: if spark does not show mob spawning or entity ticking in your profile, mob caps are not your problem.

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
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](../benchmarks.md)._
<!-- /results -->

## All options in this file that matter

<!-- settings:bukkit.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`spawn-limits.monsters`](#spawn-limits-monsters) | `70` | 50 | waiting for results | medium |
| [`spawn-limits.animals`](#spawn-limits-animals) | `10` | 8 | waiting for results | low |
| [`spawn-limits.ambient`](#spawn-limits-ambient) | `15` | 1 to 5 (bats) | waiting for results | none |
| [`spawn-limits.water-ambient`](#spawn-limits-water-ambient) | `20` | 3 to 5 (fish) | waiting for results | low |
| [`ticks-per.monster-spawns`](#ticks-per-monster-spawns) | `1` | 2 to 10 | waiting for results | medium |
| [`chunk-gc.period-in-ticks`](#chunk-gc-period) | `600` | keep the default | not measured | none |
| [`settings.connection-throttle`](#connection-throttle) | `4000` | 4000, or -1 behind a proxy (the proxy throttles) | not measured | none |
<!-- /settings -->

<!-- details:bukkit.yml -->
### `spawn-limits.monsters` {#spawn-limits-monsters}

Mob cap for hostile mobs. Lower means fewer mobs to tick and path find, and fewer drops from mob farms.

- **Default:** `70`
- **Try:** 50
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `spawn-limits.animals` {#spawn-limits-animals}

Mob cap for passive animals that spawn naturally.

- **Default:** `10`
- **Try:** 8
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `spawn-limits.ambient` {#spawn-limits-ambient}

Mob cap for bats. They have no gameplay use but still tick and fly around in caves.

- **Default:** `15`
- **Try:** 1 to 5 (bats)
- **Changes gameplay:** none
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `spawn-limits.water-ambient` {#spawn-limits-water-ambient}

Mob cap for fish. Oceans fill up with fish that nobody looks at.

- **Default:** `20`
- **Try:** 3 to 5 (fish)
- **Changes gameplay:** low
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/), [Minecraft Wiki](https://minecraft.wiki/w/Mob_spawning)

### `ticks-per.monster-spawns` {#ticks-per-monster-spawns}

How often (in ticks) the server tries to spawn hostile mobs. Higher numbers mean fewer spawn attempts per second.

- **Default:** `1`
- **Try:** 2 to 10
- **Changes gameplay:** medium
- **Measured:** waiting for the first benchmark run. [Method](../benchmarks.md)
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/)

### `chunk-gc.period-in-ticks` {#chunk-gc-period}

How often unused chunks are unloaded. The default is fine; very low values cause chunks to load and unload over and over.

- **Default:** `600`
- **Try:** keep the default
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/bukkit-configuration/)

### `settings.connection-throttle` {#connection-throttle}

Milliseconds a single address must wait between connection attempts. Behind Velocity every player comes from the proxy address.

- **Default:** `4000`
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

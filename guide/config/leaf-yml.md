---
title: "Leaf config: leaf-global.yml async pathfinding, async entity tracker and DAB"
h1: "Leaf configuration"
nav: "Leaf (leaf-global.yml)"
description: "Leaf server config explained: leaf-global.yml async pathfinding, async mob spawning, async entity tracker, parallel world ticking and DAB, plus the gale config files."
about: ["Leaf", "leaf-global.yml", "async pathfinding"]
faq:
  - q: "Is Leaf compatible with Paper plugins?"
    a: "Leaf's FAQ says it has exactly the same plugin compatibility as Paper. It is built on Paper and Purpur. Options that move work to other threads are the exception to watch: a plugin that expects that work on the main thread can misbehave, which is why several of them are off by default."
  - q: "Which Leaf options should I turn on first?"
    a: "Start with the defaults and a spark profile. If mob pathfinding is high in the profile, try async pathfinding. Treat options marked experimental, such as the async entity tracker and parallel world ticking, as something to test on a copy of your server first."
---

[Leaf](https://github.com/Winds-Studio/Leaf) is a fork of Paper that includes Purpur's and Gale's patches and adds its own performance work. Leaf releases builds for 26.3 and 1.21.11 on [GitHub](https://github.com/Winds-Studio/Leaf/releases). It reads every Paper config file and `purpur.yml`, and adds:

- `config/leaf-global.yml`, reloadable with `/leaf reload` ([Leaf docs](https://www.leafmc.one/en/docs/config/leaf-global))
- `config/gale-global.yml` and `config/gale-world-defaults.yml`, the options inherited from Gale ([Leaf docs](https://www.leafmc.one/en/docs/config/gale-global))

## The main switches in leaf-global.yml

| Option | Default | What it does |
|---|---|---|
| `async.async-mob-spawning.enabled` | `true` | Does part of the mob spawning work off the main thread. |
| `async.async-pathfinding.enabled` | `false` | Runs mob path searches on other threads. `max-threads: 0` picks a quarter of the cores. |
| `async.async-entity-tracker.enabled` | `false` | Works out which players see which entities off the main thread. Marked experimental. |
| `async.parallel-world-ticking.enabled` | `false` | Ticks worlds (overworld, Nether, End) at the same time on several threads. |
| `performance.dab.enabled` | `false` | Dynamic activation of brain: mobs far from players run their AI less often. |

The defaults come from Leaf's documentation ([leaf-global](https://www.leafmc.one/en/docs/config/leaf-global)) and from the `leaf-global.yml` that a fresh Leaf server writes in our benchmark runs, which is published in [results/defaults](https://github.com/Claniel/minecraft-server-optimization/tree/main/results/defaults).

Anything that moves game logic to other threads has the same risk: plugins written for Paper expect that logic on the main thread. Test with your own plugin list before you enable these on a live server.

## All options in this file that matter

<!-- settings:config/leaf-global.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`async.async-pathfinding.enabled`](#leaf-async-pathfinding) | `false` | worth testing on mob heavy servers; off by default | not measured | low |
| [`async.async-entity-tracker.enabled`](#leaf-async-entity-tracker) | `false` | Leaf marks it experimental; test before enabling | not measured | low |
| [`performance.dab.enabled`](#leaf-dab) | `false` | try it on mob heavy servers, watch mob behaviour | not measured | medium |
<!-- /settings -->

<!-- details:config/leaf-global.yml -->
### `async.async-pathfinding.enabled` {#leaf-async-pathfinding}

Runs mob path searches on other threads.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** worth testing on mob heavy servers; off by default
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Leaf docs](https://www.leafmc.one/en/docs/config/leaf-global)

### `async.async-entity-tracker.enabled` {#leaf-async-entity-tracker}

Moves entity tracking work (who sees which entity) off the main thread.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** Leaf marks it experimental; test before enabling
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Leaf docs](https://www.leafmc.one/en/docs/config/leaf-global)

### `performance.dab.enabled` {#leaf-dab}

Dynamic activation of brain: mobs far from players think less often. Mobs at a distance react more slowly.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** try it on mob heavy servers, watch mob behaviour
- **Changes gameplay:** medium
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Leaf docs](https://www.leafmc.one/en/docs/config/leaf-global)
<!-- /details -->

## JVM flags

Leaf publishes its own [JVM flags page](https://www.leafmc.one/en/docs/config/jvm-flags). Our [JVM flags calculator](../jvm-flags.md) and the [JVM benchmark](../benchmarks.md#jvm-flags) apply to Leaf the same way as to Paper, because the garbage collector does not care which fork runs on top.

## Measured

Leaf with its default settings is part of the [server software comparison](../benchmarks.md#server-software). Its optional async settings are not benchmarked yet.

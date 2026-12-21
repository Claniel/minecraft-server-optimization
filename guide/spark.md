---
title: "How to use spark to find Minecraft server lag: profiler, tick monitor and reading the viewer"
h1: "Find the cause with spark"
nav: "Using spark"
description: "Use the spark profiler to find what causes lag on a Minecraft server: which commands to run, reading the viewer, catching lag spikes and checking memory and GC."
about: ["spark profiler", "Minecraft server lag", "MSPT"]
faq:
  - q: "Does Paper include spark?"
    a: "Yes. Paper bundles spark since 1.21, so /spark works without installing anything. If you install the spark plugin jar, Paper uses that one instead only when you ask it to with the paper.preferSparkPlugin system property."
  - q: "Are Timings still useful?"
    a: "No. Paper deprecated Timings in favour of spark. spark samples what the server actually does, including plugin code, and its viewer shows the result as a call tree."
  - q: "How long should I run the spark profiler?"
    a: "Long enough to cover normal play, at least a few minutes during busy hours. For lag spikes, use --only-ticks-over so the profile only contains the slow ticks."
---

[spark](https://spark.lucko.me/) is a profiler for Minecraft servers. It is the tool that tells you **why** a server lags, and it is built into Paper since 1.21, which deprecated the old Timings system in its favour ([PaperMC profiling docs](https://docs.papermc.io/paper/profiling/)). Before you change any setting from this guide, run spark. Settings cannot fix a plugin that does something slow on every tick.

## Step 1: is the server actually lagging?

```
/spark tps
```

This shows TPS and MSPT for the last few seconds, minute and longer, plus CPU use ([spark commands](https://spark.lucko.me/docs/Command-Usage)). Read the MSPT line first:

- **Median well below 50 ms, max occasionally above:** the server is healthy, with occasional spikes. Go to step 3.
- **Median close to or above 50 ms:** the server is overloaded. Go to step 2.
- **TPS 20 and low MSPT, but players still complain:** the problem is probably network or the client, not the server. Check `/spark ping`.

spark's guide explains how TPS and MSPT relate ([TPS and MSPT](https://spark.lucko.me/docs/guides/TPS-and-MSPT)).

## Step 2: profile the server

```
/spark profiler start --timeout 300
```

After five minutes spark uploads the result and prints a link to its viewer. Run it while the server is busy, not at 4 in the morning.

In the viewer ([viewer guide](https://spark.lucko.me/docs/Using-the-viewer)):

1. Open the **Server thread**. That is the main thread whose time is your MSPT.
2. Expand the tree along the biggest percentages. Under the tick you usually find world ticking (entities, block entities, chunks), plugin tasks and event handlers.
3. Look for **plugin names** in the package names, for example `com.example.someplugin`. A single plugin listener taking 20 percent of the tick is a clear answer.
4. Use the search box in the viewer to find a plugin or method by name when the tree is deep.

Typical findings and where to look next:

| What spark shows | Where to look |
|---|---|
| Entity ticking, mob AI, pathfinding | [Entity activation range](config/spigot-yml.md#entity-activation-range), [mob caps](config/bukkit-yml.md), villagers in [purpur.yml](config/purpur-yml.md) |
| Hopper code, `InventoryMoveItemEvent` handlers | [Hoppers](config/paper-world-defaults-yml.md#hoppers) |
| Redstone wire updates | [Redstone implementation](config/paper-world-defaults-yml.md#redstone) |
| Chunk generation or loading on the main thread | [Pregeneration](pregeneration.md), [view distance](config/server-properties.md) |
| A plugin's scheduler task or listener | That plugin's settings, see [plugins that cause lag](plugins.md) |
| Long garbage collection pauses | [JVM flags and heap size](java.md) |

## Step 3: catch lag spikes

Average profiles hide short spikes. Record only slow ticks:

```
/spark profiler start --only-ticks-over 100 --timeout 600
```

Every tick that takes longer than 100 ms ends up in the profile, and the rest is ignored. spark has a guide for exactly this ([Finding lag spikes](https://spark.lucko.me/docs/guides/Finding-lag-spikes)). To see spikes as they happen, use the tick monitor:

```
/spark tickmonitor --threshold-tick 75
```

## Step 4: memory and garbage collection

```
/spark gc
/spark heapsummary
```

`/spark gc` lists garbage collections since start and how long they took. Frequent old generation collections or long pauses mean the heap is too small or something holds on to memory. `/spark heapsummary` shows which classes take the most memory, which points to the plugin that keeps too much data.

## What we use it for

Our benchmark asks Paper for `/spark tps` and `/mspt` at the end of every run and stores the output next to our own measurements as a cross check. The numbers in this guide come from our own per tick recorder, which you can read in [the benchmark plugin](https://github.com/Claniel/minecraft-server-optimization/tree/main/bench/probe).

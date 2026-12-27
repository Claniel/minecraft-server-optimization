---
title: "Minecraft Server Optimization Guide (2026): measured settings to fix lag and raise TPS"
h1: "Minecraft server optimization, measured"
nav: "Overview"
hero: true
toc: false
description: "Minecraft server optimization guide for Paper, Purpur, Spigot and Leaf where every setting is measured on real servers: lower MSPT, fix lag, raise TPS."
about: ["Minecraft server optimization", "Minecraft server lag", "PaperMC", "Aikar's flags"]
faq:
  - q: "What is the single best setting to reduce lag on a Minecraft server?"
    a: "There is no single one, because it depends on what your server spends its tick on, so run a spark profile first. In our benchmarks the big wins were targeted: a larger item and experience merge radius cut tick time by more than 80 percent next to a busy drop farm, Alternate Current cut it by about 80 percent on large redstone, and a pregenerated world used 20 to 36 percent less CPU while players explored. Lowering simulation distance from 10 to 4 did not lower tick time in our test. See the [results](benchmarks.md#results)."
  - q: "Does more RAM fix lag?"
    a: "Usually not. Lag is tick time on one CPU core. More memory only helps when the garbage collector is running out of room. Give the server what it needs, keep a gap for the operating system, and check spark's memory and GC numbers before adding more. See [Java and JVM flags](java.md)."
  - q: "Should I still use Aikar's flags in 2026?"
    a: "They are still what the PaperMC downloads API recommends for every current version. In our benchmark they gave the same average tick time as plain Java defaults, but on Paper 26.3 the slowest ticks were about 30 percent shorter. ZGC removed the garbage collection pauses but cost about 10 percent more tick time on 26.3. See the [JVM flags results](benchmarks.md#jvm-flags)."
  - q: "Which server software is fastest?"
    a: "Paper is the safe default. Purpur and Leaf build on Paper and add more options. Spigot is slower and has fewer knobs. In our benchmark Leaf used about 12 percent less main thread time per tick than Paper, and Spigot 1.21.11 about 22 percent more. Folia is a different design for very large servers with many cores. The [server software page](server-software.md) has the details."
---

This guide is for anyone who runs a Minecraft Java server and wants it to stop lagging: a survival server for friends, a public SMP, a minigame network. It covers [server software](server-software.md), [hardware](hardware.md), [Java and JVM flags](java.md), [pregeneration](pregeneration.md), every important option in the config files, [plugins that lag](plugins.md) and how to find the real cause with [spark](spark.md).

What makes it different: **we measure.** Each recommendation links to a benchmark that ran on a real Paper server with simulated players, five times per setting, with the variance shown. If a popular tip makes no measurable difference, the guide says so. You can [read how we measure](benchmarks.md), download the raw data and run the benchmark yourself.

## Start here

<div class="cards" markdown="0">
<a href="config-helper.md"><strong>Config helper</strong><span>Pick your player count, RAM and playstyle, get config snippets with reasons.</span></a>
<a href="jvm-flags.md"><strong>JVM flags calculator</strong><span>A ready start line for 2 to 64 GB, with Aikar's flags, plain defaults or ZGC.</span></a>
<a href="checklists.md"><strong>Checklists</strong><span>New server, lag right now, before you open to the public.</span></a>
<a href="spark.md"><strong>Find the cause with spark</strong><span>Read a profile and see which plugin or farm is eating the tick.</span></a>
</div>

## The order that works

1. **Find out what is slow.** Run `/spark tps` and `/spark profiler start`, wait a few minutes during normal play, then `/spark profiler stop`. The [spark page](spark.md) shows how to read it. Most lag has one cause, and settings will not fix a broken plugin.
2. **Use Paper or a fork of it.** Paper is a drop in replacement for Spigot and runs the same plugins ([PaperMC docs](https://docs.papermc.io/paper/getting-started/)). See [server software](server-software.md).
3. **Pregenerate the world** inside a world border with Chunky, so players do not generate terrain while they play. [Pregeneration](pregeneration.md).
4. **Fix what spark showed you, with the settings that measurably help.** Item and experience farms: a larger [merge radius](config/spigot-yml.md#merge-radius-item). Big redstone: [Alternate Current](config/paper-world-defaults-yml.md#redstone-implementation). Many mobs: lower [spawn limits](config/bukkit-yml.md#spawn-limits-monsters) and [inactive villager ticking](config/spigot-yml.md#tick-inactive-villagers). Each link shows what we measured.
5. **Pick view distance for your memory and players, and simulation distance for your farms.** In our tests they changed tick time much less than their reputation suggests. View distance mostly decides how many chunks sit in memory and go over the network. [server.properties](config/server-properties.md).
6. **Set memory and flags once, correctly**, then leave them alone. [Java and JVM flags](java.md).

## What the numbers say so far

The table below lists the strongest measured effects on the newest Paper version. It updates itself after every benchmark run.

<!-- results:headline -->
| Change (Paper 26.3) | Test | Measured | Change |
|---|---|---|---|
| item 4, exp 6 | [Item and experience orb merge radius under a stream of drops](benchmarks.md#merge-radius) | MSPT mean: 32.5 to 4.76 ms | -85% |
| item 2.5, exp 3 | [Item and experience orb merge radius under a stream of drops](benchmarks.md#merge-radius) | MSPT mean: 32.5 to 5.29 ms | -84% |
| ALTERNATE_CURRENT | [Redstone implementation on large dust grids](benchmarks.md#redstone) | MSPT mean: 14.5 to 3.23 ms | -78% |
| EIGENCRAFT | [Redstone implementation on large dust grids](benchmarks.md#redstone) | MSPT mean: 14.5 to 4.50 ms | -69% |
| world pregenerated with Chunky | [Exploring a fresh world vs a world pregenerated with Chunky](benchmarks.md#pregeneration) | CPU cores busy: 1.68 to 1.10 | -35% |
| the same, plus tick-inactive-villagers false | [Entity activation range around crowded mob pens](benchmarks.md#entity-activation) | MSPT mean: 10.6 to 8.15 ms | -23% |
| view-distance 6 | [view-distance while players fly through a pregenerated world](benchmarks.md#view-distance) | MSPT mean: 16.9 to 15.7 ms | -7% |
| view-distance 16 | [view-distance while players fly through a pregenerated world](benchmarks.md#view-distance) | MSPT mean: 16.9 to 18.0 ms | +7% |

Measured 2026-12-27. Only changes that beat the run to run noise are listed.
<!-- /results -->

## Related projects

- [Minecraft Server Agent Skills](https://github.com/Claniel/minecraft-server-agent-skills): tested skills that teach AI coding agents to set up Paper servers, fix lag with spark and read crash logs. Its `server-lag-fix` skill links here for measured settings.
- In-server stress test plugin: coming soon. It will add fake players that walk, build and fight, to load test your own server before launch.
- Auto advisor plugin: coming soon. It will read [data/recommendations.json](../data/recommendations.json) and [data/plugin-profiles.json](../data/plugin-profiles.json) and check your server's configs and plugins against them.

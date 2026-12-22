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
    a: "Start with simulation-distance in server.properties. It decides how much of the world ticks around each player: mobs, crops, redstone and random block ticks. Our benchmark measures what it saves on a real server, see the [simulation distance results](benchmarks.md#simulation-distance). Then use spark to find what else is expensive on your server."
  - q: "Does more RAM fix lag?"
    a: "Usually not. Lag is tick time on one CPU core. More memory only helps when the garbage collector is running out of room. Give the server what it needs, keep a gap for the operating system, and check spark's memory and GC numbers before adding more. See [Java and JVM flags](java.md)."
  - q: "Should I still use Aikar's flags in 2026?"
    a: "They are still what the PaperMC downloads API recommends for every current version. Our benchmark compares them with plain Java defaults and with ZGC on the same load, and the [JVM flags results](benchmarks.md#jvm-flags) show how big the difference really is."
  - q: "Which server software is fastest?"
    a: "Paper is the safe default. Purpur and Leaf build on Paper and add more options. Spigot is slower and has fewer knobs. Folia is a different design for very large servers with many cores. The [server software page](server-software.md) has the details and our measurements."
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
4. **Lower simulation distance first, view distance second.** These two numbers decide how much of the world ticks and loads. [server.properties](config/server-properties.md).
5. **Tune the rest by what spark showed you:** mobs in [bukkit.yml](config/bukkit-yml.md) and [spigot.yml](config/spigot-yml.md), hoppers, redstone and explosions in [paper-world-defaults.yml](config/paper-world-defaults-yml.md).
6. **Set memory and flags once, correctly**, then leave them alone. [Java and JVM flags](java.md).

## What the numbers say so far

The table below lists the strongest measured effects on the newest Paper version. It updates itself after every benchmark run.

<!-- results:headline -->
| Change (Paper 26.3) | Test | Measured | Change |
|---|---|---|---|
| item 4, exp 6 | [Item and experience orb merge radius under a stream of drops](benchmarks.md#merge-radius) | MSPT mean: 30.6 to 4.37 ms | -86% |
| item 2.5, exp 3 | [Item and experience orb merge radius under a stream of drops](benchmarks.md#merge-radius) | MSPT mean: 30.6 to 4.88 ms | -84% |
| ALTERNATE_CURRENT | [Redstone implementation on large dust grids](benchmarks.md#redstone) | MSPT mean: 18.7 to 3.61 ms | -81% |
| EIGENCRAFT | [Redstone implementation on large dust grids](benchmarks.md#redstone) | MSPT mean: 18.7 to 5.45 ms | -71% |
| world pregenerated with Chunky | [Exploring a fresh world vs a world pregenerated with Chunky](benchmarks.md#pregeneration) | CPU cores busy: 1.80 to 1.16 | -36% |
| spawn-limits monsters 50, animals 8, water 3, ambient 1 | [Mob caps, spawn rate and despawn ranges with natural spawning](benchmarks.md#mob-spawning) | MSPT mean: 16.1 to 12.1 ms | -24% |
| Generational ZGC (-XX:+UseZGC) | [JVM flags with a 4 GB heap under mixed load](benchmarks.md#jvm-flags) | MSPT mean: 23.0 to 25.2 ms | +10% |

Measured 2026-12-22. Only changes that beat the run to run noise are listed.
<!-- /results -->

## Related projects

- [Minecraft Server Agent Skills](https://github.com/Claniel/minecraft-server-agent-skills): tested skills that teach AI coding agents to set up Paper servers, fix lag with spark and read crash logs. Its `server-lag-fix` skill links here for measured settings.
- In-server stress test plugin: coming soon. It will add fake players that walk, build and fight, to load test your own server before launch.
- Auto advisor plugin: coming soon. It will read [data/recommendations.json](../data/recommendations.json) and [data/plugin-profiles.json](../data/plugin-profiles.json) and check your server's configs and plugins against them.

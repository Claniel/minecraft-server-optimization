---
title: "Minecraft server lag myths: RAM, clear lag plugins, flags and view distance"
h1: "Common myths"
nav: "Myths"
description: "Common Minecraft server optimization myths checked against measurements and primary sources: more RAM, clear lag plugins, JVM flag lists, view distance and TPS."
about: ["Minecraft server lag myths", "ClearLag"]
---

Advice about Minecraft servers is copied from forum to forum, and some of it was never true or stopped being true years ago. Here is what holds up.

## "More RAM fixes lag"

Lag is the main thread taking longer than 50 ms per tick. That thread runs on one CPU core. Memory only helps when the garbage collector runs out of room, which shows up as frequent or long garbage collection in `/spark gc`. Past that point, more heap does nothing for tick time. Give the server enough, keep room for the operating system and for the JVM's memory outside the heap, and look at [spark](spark.md) for the real cause. See [hardware](hardware.md#ram-enough-not-maximum).

## "A clear lag plugin fixes lag"

Plugins that delete all dropped items and mobs every few minutes treat a symptom. Between two clears the entities pile up again, and the clear itself can delete items players wanted. The settings that limit entities all the time are better: [item and XP merge radius](config/spigot-yml.md#merge-radius), [entity save limits per chunk](config/paper-world-defaults-yml.md#entities), [mob caps](config/bukkit-yml.md) and despawn ranges. Our [merge radius benchmark](benchmarks.md#merge-radius) measures how much a larger merge radius cuts the item count under a constant stream of drops.

## "Copy this long list of JVM flags"

Many flag lists online contain options that do nothing on current Java versions, or options that make things worse. The flags PaperMC ships with every build are Aikar's G1 tuning ([PaperMC docs](https://docs.papermc.io/paper/aikars-flags/)), and plain Java defaults are a reasonable alternative ([Oracle G1 tuning](https://docs.oracle.com/en/java/javase/25/gctuning/garbage-first-garbage-collector-tuning.html)). We [measure both](benchmarks.md#jvm-flags), along with ZGC. Use the [calculator](jvm-flags.md) and skip the rest.

## "View distance is the main lag setting"

View distance decides how many chunks are loaded and sent. Since Minecraft 1.18 the radius where the world actually ticks is a separate setting, simulation distance ([Minecraft Wiki](https://minecraft.wiki/w/Simulation_distance)). In our benchmarks neither one moved tick time much. Going from view distance 10 to 16 loaded about 60 percent more chunks but changed tick time by only 5 to 8 percent, and lowering simulation distance from 10 to 4 did not lower it at all (on 1.21.11 it came out a few percent higher, with more entities around the players). View distance matters most for memory, chunk loading and bandwidth. See the [view distance](benchmarks.md#view-distance) and [simulation distance](benchmarks.md#simulation-distance) results, and find out with [spark](spark.md) what your tick really spends its time on.

## "20 TPS means the server is fine"

TPS stays at 20 until MSPT goes above 50 ms, then it drops. A server at 45 ms is at 20 TPS and one farm away from lag. Watch MSPT, not TPS ([spark: TPS and MSPT](https://spark.lucko.me/docs/guides/TPS-and-MSPT)). And if TPS is 20 with low MSPT but players still feel lag, look at ping and the client.

## "Raise hopper-transfer to fix hopper lag"

`ticks-per.hopper-transfer` in spigot.yml changes how fast hoppers move items, which breaks item sorters and timed builds. Paper's hopper options attack the cost instead of the speed. See [hoppers](config/paper-world-defaults-yml.md#hoppers) and the [hopper benchmark](benchmarks.md#hoppers).

## "max-tick-time stops lag"

`max-tick-time` in server.properties is the watchdog timeout: how long a single tick may take before the server shuts itself down ([Minecraft Wiki](https://minecraft.wiki/w/Server.properties)). It does not make ticks shorter.

## "Timings will show you the problem"

Timings is deprecated in Paper, which bundles spark instead ([PaperMC profiling docs](https://docs.papermc.io/paper/profiling/)). spark samples what the server is really doing, including inside plugins.

## "The fork with the most async patches is always fastest"

Moving work off the main thread helps when that work is what is slow. Under our load, the [server software comparison](benchmarks.md#server-software) shows how far apart Paper, Purpur, Leaf and Spigot really are with their defaults. The bolder options of some forks are off by default because they can break plugins; test them with your own plugins.

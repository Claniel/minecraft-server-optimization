---
title: "Minecraft server optimization checklist: new server, lag right now, before launch"
h1: "Checklists"
nav: "Checklists"
description: "Step by step Minecraft server optimization checklists: setting up a new Paper server, fixing lag that is happening right now, and preparing a public server for launch."
about: ["Minecraft server optimization checklist", "Minecraft server lag fix"]
faq:
  - q: "What should I do first when my Minecraft server lags?"
    a: "Run /spark tps to see whether the server is really behind (MSPT above 50 ms), then /spark profiler start --timeout 300 during the lag and open the link. The profile shows what takes the time. Change settings only after you know the cause."
---

## New server

1. [ ] Install **Paper** (or Purpur or Leaf) for your Minecraft version. [Server software](server-software.md)
2. [ ] Install the **Java version** your Minecraft version needs: Java 25 for 26.x, Java 21 for 1.20.5 to 1.21.11. [Java](java.md)
3. [ ] Pick a **heap size** and start flags with the [JVM flags calculator](jvm-flags.md). Leave memory for the system.
4. [ ] Set **view-distance** (6 to 10, lower on small hosts) in [server.properties](config/server-properties.md). Leave **simulation-distance** at 10 unless your farms need less; lowering it did not lower tick time in our test.
5. [ ] Set a **world border** and **pregenerate** the area inside it with Chunky. [Pregeneration](pregeneration.md)
6. [ ] Lower **mob caps** a little in [bukkit.yml](config/bukkit-yml.md) and the **activation ranges** in [spigot.yml](config/spigot-yml.md) if you expect many players.
7. [ ] Turn on **optimize-explosions** and set **entity per chunk save limits** in [paper-world-defaults.yml](config/paper-world-defaults-yml.md).
8. [ ] Get the whole set as snippets for your server size from the [config helper](config-helper.md).
9. [ ] Set up **backups** to another disk or machine before anyone builds anything.

## Lag right now

1. [ ] `/spark tps`: is MSPT really above 50 ms, or is it ping? [Using spark](spark.md)
2. [ ] `/spark profiler start --timeout 300`, then open the link and expand the Server thread.
3. [ ] One plugin at the top? Check its entry in [plugins that cause lag](plugins.md), update it or replace it.
4. [ ] Entities at the top? Count them: `/paper entity list` lists every entity type with how many are ticking ([PaperMC commands](https://docs.papermc.io/paper/reference/commands/)), and `/paper mobcaps` shows the mob caps. Look for mob farms, item piles and villager halls.
5. [ ] Chunk generation at the top? Players are exploring new land. [Pregenerate](pregeneration.md) and add a border.
6. [ ] Short spikes only? `/spark profiler start --only-ticks-over 100` to catch them, and `/spark gc` for garbage collection pauses.
7. [ ] After the fix, run another profile to confirm the difference.

## Before you open to the public

1. [ ] Test with as many players as you expect, or with a load test tool on a copy of the server.
2. [ ] Check the **memory limit**: the container or panel limit must be higher than `-Xmx` plus the JVM's own overhead. [Heap vs container](java.md#heap-vs-container)
3. [ ] Pregenerate the full border area, including the Nether.
4. [ ] Check that each protection and logging plugin does what you expect after any hopper or entity setting change.
5. [ ] Put the server behind **Velocity** if you will run more than one backend. [Proxies](server-software.md#proxies)
6. [ ] Keep spark: it ships with Paper and costs nothing until you profile.

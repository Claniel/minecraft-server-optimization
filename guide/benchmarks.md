---
title: "Minecraft server benchmarks: MSPT, TPS and memory for every setting"
h1: "How we measure"
nav: "Benchmarks and method"
description: "How the Minecraft server benchmarks behind this guide work: real Paper servers, simulated players, repeated runs, permutation tests, raw data you can download."
lead: "Every number in this guide comes from a real server running in GitHub Actions with simulated players. This page explains the setup, shows every result and links the raw data."
about: ["Minecraft server benchmark", "MSPT", "PaperMC"]
level: "Expert"
faq:
  - q: "Can I trust benchmarks from a GitHub Actions runner?"
    a: "For comparisons, yes, within limits. Runners are shared virtual machines, so absolute numbers are noisier and slower than a dedicated server. We only compare variants that ran on the same runner in the same job, rotate their order, repeat each one five times and only call a difference real when it beats the noise. Treat the percentages as the result, not the milliseconds."
  - q: "Why do you use bots instead of real players?"
    a: "Real players are not repeatable. The bots are plain protocol clients that log in, receive chunks and stay connected, while a small plugin moves them along fixed paths. Every run sees the same movements, the same mob pens and the same item drops."
  - q: "Can I run the benchmark myself?"
    a: "Yes. Fork the repository and start the Benchmarks workflow from the Actions tab. The harness only connects to the server it started on 127.0.0.1 inside the runner, on purpose."
---

## The short version

- **Server:** the newest stable Paper build and the newest Paper 1.21.11 build, downloaded from the [PaperMC downloads API](https://fill.papermc.io/v3/projects/paper), in offline mode, bound to `127.0.0.1`.
- **Players:** 2 to 8 simulated players ([bench/bots](../bench/bots/bots.js)). They are real network clients: they log in, confirm teleports, acknowledge every chunk batch the way the vanilla client does, and stay online for the whole run.
- **Workload:** a small plugin, [BenchProbe](../bench/probe/src/main/java/io/github/claniel/benchprobe/Workloads.java), places the players and builds the same test every time: players flying across the world, players standing on the ground at night next to animal pens, crowded mob pens, a stream of item drops, hopper loops, redstone dust grids or TNT.
- **Measurement:** BenchProbe records the duration of every single tick through Paper's tick end event, the CPU time of the main thread, the CPU used by the whole process, entities, loaded chunks, heap use and every garbage collection pause. As a cross check the harness also asks [spark](https://spark.lucko.me/docs/Command-Usage) (`/spark tps`) and Paper's `/mspt` at the end of each run and stores what they print.
- **Repeats:** every variant runs 5 times in each job, in rotating order on the same runner, each time on a fresh copy of the same world.
- **Verdict:** a change counts only if an exact permutation test on the 5 run averages gives p < 0.05 **and** the difference is larger than twice the standard deviation of the baseline runs. Everything else is reported as "no measurable change".

The whole harness is in [bench/](../bench/). The workflow is [benchmark.yml](../.github/workflows/benchmark.yml). It runs every Sunday and whenever someone starts it.

## What MSPT and TPS mean

A Minecraft server tries to run 20 ticks per second, so each tick has a budget of 50 milliseconds ([Minecraft Wiki](https://minecraft.wiki/w/Tick)). **MSPT** (milliseconds per tick) is how long a tick really took. As long as MSPT stays under 50, TPS stays at 20 and nobody notices anything; the spare time is simply idle. When MSPT goes above 50 the server falls behind and TPS drops. spark's guide explains the same idea: [TPS and MSPT](https://spark.lucko.me/docs/guides/TPS-and-MSPT).

That is why this guide reports MSPT and not TPS. TPS only moves once you are already over budget. MSPT tells you how much room you have left before players feel lag.

## The test machine

All runs happen on the standard GitHub-hosted `ubuntu-latest` runner for public repositories, which GitHub documents as 4 CPUs, 16 GB of RAM and an SSD ([GitHub docs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)). These are shared virtual machines. A real dedicated server with a fast desktop CPU will show lower absolute MSPT. The relative differences between settings are what this guide uses.

The bots run on the same runner as the server. They are light (no physics, no world model), but they do use some CPU, and they use the same amount in every variant of a test.

## How a result counts {#how-a-result-counts}

For each variant we take the average MSPT of each run, so we get 5 numbers for the baseline and 5 for the variant. Then:

1. **Permutation test.** We check all 252 ways to split those 10 numbers into two groups of 5 and count how often a split gives a difference at least as large as the real one. That fraction is the p value. It makes no assumption about the shape of the data, which matters with only five runs.
2. **Noise floor.** The difference must also be larger than twice the standard deviation of the baseline runs. This stops tiny but consistent differences from being sold as wins.

If either check fails the table says **no measurable change**. That is a real result too: it means you can leave the setting at its default and spend your effort elsewhere.

Every run starts a fresh server process on a fresh copy of the world and waits 20 to 40 seconds after the workload starts before it measures, so start up, JIT compilation and the first chunk loads stay out of the numbers.

## Limits we know about

- **Five runs** catch large and medium effects. Effects below a few percent are usually reported as no measurable change, even if they exist.
- **Simulated players are not real players.** They do not open inventories, chat, fight or build. Plugins that react to player actions are not part of these tests.
- **Bots for 26.x use the 26.1 protocol through ViaVersion and ViaBackwards**, because the bot library does not speak 26.3 yet. The translation runs on the network threads, not on the main thread, and it is the same in every variant. Paper 1.21.11 runs get a native client.
- **Folia is not benchmarked.** It has no single main thread, so tick time per region is not comparable with the other servers. See [server software](server-software.md#folia).
- **Spigot has no tick event**, so for the server software comparison the common metric is main thread CPU time per tick.
- **Heaps above 4 GB are not tested.** The runner has 16 GB, but large heap behaviour (and the G1 settings Aikar suggested for more than 12 GB) needs a bigger machine. The [JVM page](java.md) says what that means for you.

## Results

The sections below update themselves after every benchmark run.

### View distance {#view-distance}

Six players fly outwards in straight lines at about 6 blocks per second through a world that was pregenerated beforehand, so the server keeps loading and sending chunks from disk. The bots ask for a render distance of 32, so the server's view distance is what decides how much they get. Simulation distance is fixed at 5 for every variant so only the view distance changes. Generating new terrain is a separate question, answered by the [pregeneration test](#pregeneration).

<!-- results:view-distance -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Simulation distance {#simulation-distance}

Eight players stand on the ground at night with natural mob spawning on. Around each of them sit 20 small animal pens with 10 animals each, at 24, 56, 88, 120 and 152 blocks in four directions, like the farms and builds of a settled survival world. Pens outside the simulation distance stop ticking.

<!-- results:simulation-distance -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Entity activation range {#entity-activation}

Four players, each next to four glass pens at 12, 28, 48 and 72 blocks: cows and sheep, villagers, zombies and husks, pigs and chickens. About 185 mobs per player, which is a busy survival base.

<!-- results:entity-activation -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Entity tracking range {#entity-tracking}

The same mob pens. Tracking decides which entities are sent to which players.

<!-- results:entity-tracking -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Mob spawning and despawning {#mob-spawning}

Eight players on the ground at night with natural spawning, like the simulation distance test.

<!-- results:mob-spawning -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Item and XP merge radius {#merge-radius}

Each of four players stands next to a closed glass box where 2 random items and 1 experience orb drop every tick, like the output of a big mob farm.

<!-- results:merge-radius -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Hoppers {#hoppers}

Each of four players stands next to 100 loops of four hoppers that pass items around forever, covered with stone. One variant adds a plugin that listens to the hopper move event, as protection and shop plugins do.

<!-- results:hoppers -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Redstone {#redstone}

Each of two players stands next to eight 16 by 16 grids of redstone dust that a power block switches on and off every 4 ticks.

<!-- results:redstone -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Explosions {#explosions}

Clusters of 16 primed TNT go off on real terrain near each of two players every 3 seconds.

<!-- results:explosions -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Pregeneration {#pregeneration}

Six players fly outwards at about 8 blocks per second, once through a fresh world and once through a world that [Chunky](https://modrinth.com/plugin/chunky) pregenerated beforehand, large enough to cover every path. Paper generates chunks on worker threads, so the main metric here is the CPU the whole server uses, next to tick time and how many chunks are loaded around the players.

Read the tick time in this test with care. In the fresh world the players outrun generation, so they fly through terrain that is only partly there: fewer chunks are loaded around them and fewer mobs spawn, which makes the main thread look less busy. In the pregenerated world every player gets the full view distance, so the server loads and ticks much more, and still uses less CPU in total. The loaded chunks column shows the difference.

<!-- results:pregeneration -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### JVM flags {#jvm-flags}

A mixed load in a pregenerated world: four players flying outwards and four standing on the ground at night, 4 GB heap.

Look past the average. Garbage collectors differ most in the longest pause and the slowest tick, which is the stutter players notice, so the table shows those next to the average tick time.

<!-- results:jvm-flags -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Java version {#java-version}

The same mixed load in a pregenerated world on Paper 1.21.11, once on Java 21 and once on Java 25.

<!-- results:java-version -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

### Server software {#server-software}

The same mixed load on Paper, Purpur, Leaf and Spigot, each with its own default settings and its own copy of the world, pregenerated with Chunky on that server. The main metric here is main thread CPU time per tick, because Spigot does not expose tick durations.

<!-- results:server-software -->
_No benchmark results for this test yet. The weekly run will fill this in; see [how we measure](benchmarks.md)._
<!-- /results -->

## Raw data

- [results/latest/summary.json](../results/latest/summary.json): every group, variant and metric, with the per run values.
- [results/latest/summary.csv](../results/latest/summary.csv): one row per variant and metric.
- [results/latest/runs.csv](../results/latest/runs.csv): one row per run.
- [data/recommendations.json](../data/recommendations.json): every setting with its default, a suggested value, the sources and what we measured. Schema: [recommendations.schema.json](../data/schema/recommendations.schema.json).
- [results/defaults/](../results/defaults/): the config files exactly as a fresh server writes them, per version.

The full tick by tick recordings of each run are kept as workflow artifacts for 90 days on the [Actions tab](https://github.com/Claniel/minecraft-server-optimization/actions/workflows/benchmark.yml).

## Why the bots only connect to localhost

The bot client has the address `127.0.0.1` written into its code with no option to change it, and the harness binds the server to the same address. The tool exists to measure a server you start yourself inside a throwaway runner. Pointing simulated players at someone else's server would be an attack, so the harness cannot do that by design.

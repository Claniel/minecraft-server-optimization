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
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 6 simulated players, 5 runs per row, measured 2026-12-27)

![view-distance while players fly through a pregenerated world, 26.3](../results/latest/charts/view-distance-26-3.svg)

| Setting | MSPT mean (ms) | Loaded chunks | Heap used (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|
| view-distance 10 (default) | 16.9 ± 0.14 | 3,294 ± 15.7 | 1,409 ± 13.4 | 0.78 ± 0.01 | baseline |
| view-distance 6 | 15.7 ± 0.26 (-7%) | 1,901 ± 1.64 (-42%) | 1,332 ± 10.5 (-6%) | 0.75 ± 0.02 | lower, p = 0.008 |
| view-distance 8 | 16.6 ± 0.14 | 2,590 ± 2.19 (-21%) | 1,416 ± 9.48 | 0.79 ± 0.01 | no measurable change, p = 0.048 |
| view-distance 12 | 17.1 ± 0.32 | 3,985 ± 14.6 (+21%) | 1,464 ± 8.64 (+4%) | 0.78 ± 0.03 | no measurable change, p = 0.175 |
| view-distance 16 | 18.0 ± 0.20 (+7%) | 5,329 ± 0.00 (+62%) | 1,544 ± 15.1 (+10%) | 0.84 ± 0.02 (+8%) | higher, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 6 simulated players, 5 runs per row, measured 2026-12-27)

![view-distance while players fly through a pregenerated world, 1.21.11](../results/latest/charts/view-distance-1-21-11.svg)

| Setting | MSPT mean (ms) | Loaded chunks | Heap used (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|
| view-distance 10 (default) | 17.3 ± 0.56 | 3,293 ± 6.30 | 1,333 ± 27.4 | 0.82 ± 0.02 | baseline |
| view-distance 6 | 16.6 ± 0.29 | 1,898 ± 9.02 (-42%) | 1,225 ± 23.7 (-8%) | 0.82 ± 0.03 | no measurable change, p = 0.016 |
| view-distance 8 | 17.2 ± 0.47 | 2,589 ± 8.44 (-21%) | 1,269 ± 14.4 (-5%) | 0.83 ± 0.02 | no measurable change, p = 0.698 |
| view-distance 12 | 17.6 ± 0.37 | 3,985 ± 17.2 (+21%) | 1,402 ± 21.6 (+5%) | 0.85 ± 0.03 | no measurable change, p = 0.333 |
| view-distance 16 | 18.7 ± 0.46 (+8%) | 5,338 ± 32.4 (+62%) | 1,498 ± 25.6 (+12%) | 0.90 ± 0.03 (+10%) | higher, p = 0.016 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Simulation distance {#simulation-distance}

Eight players stand on the ground at night with natural mob spawning on. Around each of them sit 20 small animal pens with 10 animals each, at 24, 56, 88, 120 and 152 blocks in four directions, like the farms and builds of a settled survival world. Pens outside the simulation distance stop ticking.

The result surprised us: lower simulation distances did not lower tick time here, and the server held more entities around the players at lower settings. We report it as measured. A server whose cost sits in redstone, hoppers or crops spread far around the players may behave differently, so check with [spark](spark.md) before you change it.

<!-- results:simulation-distance -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![simulation-distance with animal pens spread around each player, at night, 26.3](../results/latest/charts/simulation-distance-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Entities | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| simulation-distance 10 (default) | 15.8 ± 2.08 | 19.9 ± 2.02 | 2,526 ± 5.77 | 15.9 ± 2.10 | baseline |
| simulation-distance 8 | 16.6 ± 1.70 | 20.5 ± 1.66 | 2,751 ± 9.91 (+9%) | 16.6 ± 1.70 | no measurable change, p = 0.556 |
| simulation-distance 6 | 16.9 ± 1.04 | 20.5 ± 1.13 | 2,841 ± 17.2 (+12%) | 17.0 ± 1.06 | no measurable change, p = 0.365 |
| simulation-distance 4 | 16.7 ± 3.00 | 19.7 ± 2.90 | 2,958 ± 27.0 (+17%) | 16.8 ± 3.02 | no measurable change, p = 0.595 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![simulation-distance with animal pens spread around each player, at night, 1.21.11](../results/latest/charts/simulation-distance-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Entities | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| simulation-distance 10 (default) | 11.4 ± 1.27 | 15.2 ± 1.64 | 2,491 ± 4.28 | 11.5 ± 1.28 | baseline |
| simulation-distance 8 | 11.2 ± 0.85 | 14.7 ± 1.31 | 2,785 ± 5.61 (+12%) | 11.3 ± 0.85 | no measurable change, p = 0.730 |
| simulation-distance 6 | 12.1 ± 0.93 | 15.7 ± 1.24 | 2,775 ± 5.93 (+11%) | 12.2 ± 0.93 | no measurable change, p = 0.333 |
| simulation-distance 4 | 11.7 ± 1.15 | 14.8 ± 1.66 | 2,934 ± 8.23 (+18%) | 11.8 ± 1.15 | no measurable change, p = 0.643 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Entity activation range {#entity-activation}

Four players, each next to four glass pens at 12, 28, 48 and 72 blocks: cows and sheep, villagers, zombies and husks, pigs and chickens. About 185 mobs per player, which is a busy survival base.

<!-- results:entity-activation -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity activation range around crowded mob pens, 26.3](../results/latest/charts/entity-activation-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| Spigot defaults (animals 32, monsters 32, villagers 32) | 10.6 ± 0.37 | 12.5 ± 0.44 | 10.7 ± 0.37 | 1,213 ± 8.59 | baseline |
| animals 16, monsters 24, villagers 16, misc 8, water 8 | 10.2 ± 0.30 | 12.2 ± 0.36 | 10.3 ± 0.31 | 1,214 ± 6.14 | no measurable change, p = 0.151 |
| the same, plus tick-inactive-villagers false | 8.15 ± 0.18 (-23%) | 11.9 ± 0.26 | 8.23 ± 0.19 (-23%) | 1,213 ± 10.9 | lower, p = 0.008 |
| max-entity-collisions 2 (Paper) | 10.6 ± 0.26 | 12.5 ± 0.23 | 10.7 ± 0.27 | 1,207 ± 3.03 | no measurable change, p = 1.000 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity activation range around crowded mob pens, 1.21.11](../results/latest/charts/entity-activation-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| Spigot defaults (animals 32, monsters 32, villagers 32) | 10.2 ± 0.44 | 12.0 ± 0.30 | 10.3 ± 0.45 | 1,189 ± 2.97 | baseline |
| animals 16, monsters 24, villagers 16, misc 8, water 8 | 9.63 ± 0.32 | 11.4 ± 0.28 (-6%) | 9.73 ± 0.33 | 1,191 ± 4.51 | no measurable change, p = 0.056 |
| the same, plus tick-inactive-villagers false | 7.74 ± 0.36 (-24%) | 11.3 ± 0.62 (-6%) | 7.84 ± 0.36 (-24%) | 1,190 ± 3.11 | lower, p = 0.008 |
| max-entity-collisions 2 (Paper) | 10.0 ± 0.54 | 11.8 ± 0.42 | 10.2 ± 0.56 | 1,191 ± 5.36 | no measurable change, p = 0.611 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Entity tracking range {#entity-tracking}

The same mob pens. Tracking decides which entities are sent to which players.

<!-- results:entity-tracking -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity tracking range around mob pens, 26.3](../results/latest/charts/entity-tracking-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | CPU cores busy | Result |
|---|---|---|---|---|---|
| Spigot defaults (players 128, animals 96, monsters 96) | 11.2 ± 0.12 | 12.7 ± 0.20 | 11.3 ± 0.12 | 0.29 ± 0.01 | baseline |
| players 64, animals 48, monsters 48, misc 32, other 32 | 11.0 ± 0.19 | 12.5 ± 0.21 | 11.1 ± 0.20 | 0.28 ± 0.01 | no measurable change, p = 0.222 |
| entity-broadcast-range-percentage 50 | 11.0 ± 0.17 | 12.6 ± 0.24 | 11.2 ± 0.17 | 0.28 ± 0.01 | no measurable change, p = 0.309 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Entity tracking range around mob pens, 1.21.11](../results/latest/charts/entity-tracking-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | CPU cores busy | Result |
|---|---|---|---|---|---|
| Spigot defaults (players 128, animals 96, monsters 96) | 9.22 ± 0.31 | 10.9 ± 0.24 | 9.32 ± 0.31 | 0.23 ± 0.01 | baseline |
| players 64, animals 48, monsters 48, misc 32, other 32 | 9.34 ± 0.52 | 11.0 ± 0.41 | 9.43 ± 0.53 | 0.24 ± 0.01 | no measurable change, p = 0.682 |
| entity-broadcast-range-percentage 50 | 9.07 ± 0.53 | 10.7 ± 0.51 | 9.16 ± 0.54 | 0.23 ± 0.01 | no measurable change, p = 0.603 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Mob spawning and despawning {#mob-spawning}

Eight players on the ground at night with natural spawning, like the simulation distance test.

<!-- results:mob-spawning -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Mob caps, spawn rate and despawn ranges with natural spawning, 26.3](../results/latest/charts/mob-spawning-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| defaults (monsters 70, animals 10) | 12.5 ± 1.19 | 15.0 ± 0.95 | 12.6 ± 1.20 | 921 ± 6.29 | baseline |
| spawn-limits monsters 50, animals 8, water 3, ambient 1 | 10.3 ± 1.29 | 12.4 ± 1.10 (-17%) | 10.4 ± 1.32 | 744 ± 10.6 (-19%) | no measurable change, p = 0.024 |
| ticks-per monster-spawns 10 | 12.7 ± 0.34 | 15.3 ± 0.24 | 12.8 ± 0.35 | 900 ± 3.35 (-2%) | no measurable change, p = 0.802 |
| monster despawn soft 28, hard 96 (Paper) | 13.7 ± 0.60 | 16.2 ± 0.62 | 13.7 ± 0.62 | 905 ± 9.15 (-2%) | no measurable change, p = 0.071 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Mob caps, spawn rate and despawn ranges with natural spawning, 1.21.11](../results/latest/charts/mob-spawning-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| defaults (monsters 70, animals 10) | 8.97 ± 1.42 | 11.0 ± 1.74 | 9.04 ± 1.43 | 893 ± 3.85 | baseline |
| spawn-limits monsters 50, animals 8, water 3, ambient 1 | 6.49 ± 0.90 | 8.26 ± 1.15 | 6.56 ± 0.91 | 724 ± 9.26 (-19%) | no measurable change, p = 0.024 |
| ticks-per monster-spawns 10 | 8.40 ± 1.83 | 10.3 ± 2.11 | 8.47 ± 1.84 | 880 ± 12.5 | no measurable change, p = 0.579 |
| monster despawn soft 28, hard 96 (Paper) | 8.61 ± 1.31 | 10.8 ± 1.71 | 8.67 ± 1.32 | 883 ± 7.80 | no measurable change, p = 0.667 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Item and XP merge radius {#merge-radius}

Each of four players stands next to a closed glass box where 2 random items and 1 experience orb drop every tick, like the output of a big mob farm.

<!-- results:merge-radius -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Item and experience orb merge radius under a stream of drops, 26.3](../results/latest/charts/merge-radius-26-3.svg)

| Setting | MSPT mean (ms) | Main thread CPU per tick (ms) | Items at end | XP orbs at end | Result |
|---|---|---|---|---|---|
| item 0.5, exp -1 (defaults) | 32.5 ± 0.30 | 32.5 ± 0.29 | 5,128 ± 26.4 | 7,879 ± 64.4 | baseline |
| item 2.5, exp 3 | 5.29 ± 0.06 (-84%) | 5.36 ± 0.06 (-84%) | 792 ± 8.23 (-85%) | 29.0 ± 1.73 (-100%) | lower, p = 0.008 |
| item 4, exp 6 | 4.76 ± 0.02 (-85%) | 4.82 ± 0.02 (-85%) | 551 ± 10.1 (-89%) | 8.80 ± 1.30 (-100%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Item and experience orb merge radius under a stream of drops, 1.21.11](../results/latest/charts/merge-radius-1-21-11.svg)

| Setting | MSPT mean (ms) | Main thread CPU per tick (ms) | Items at end | XP orbs at end | Result |
|---|---|---|---|---|---|
| item 0.5, exp -1 (defaults) | 37.9 ± 1.38 | 37.8 ± 1.39 | 5,081 ± 44.0 | 8,046 ± 125 | baseline |
| item 2.5, exp 3 | 6.81 ± 0.11 (-82%) | 6.91 ± 0.13 (-82%) | 809 ± 10.0 (-84%) | 26.6 ± 3.13 (-100%) | lower, p = 0.008 |
| item 4, exp 6 | 6.09 ± 0.10 (-84%) | 6.20 ± 0.10 (-84%) | 562 ± 6.91 (-89%) | 10.0 ± 1.87 (-100%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Hoppers {#hoppers}

Each of four players stands next to 100 loops of four hoppers that pass items around forever, covered with stone. One variant adds a plugin that listens to the hopper move event, as protection and shop plugins do.

<!-- results:hoppers -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Hopper loops, with and without a plugin listening to hopper moves, 26.3](../results/latest/charts/hoppers-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 5.31 ± 0.45 | 6.85 ± 0.60 | 5.39 ± 0.46 | baseline |
| a plugin listens to InventoryMoveItemEvent | 5.59 ± 0.69 | 7.17 ± 0.96 | 5.65 ± 0.71 | no measurable change, p = 0.595 |
| listener present, hopper.disable-move-event true | 5.53 ± 0.32 | 7.16 ± 0.54 | 5.61 ± 0.32 | no measurable change, p = 0.405 |
| hopper.ignore-occluding-blocks true | 5.35 ± 0.43 | 6.87 ± 0.57 | 5.42 ± 0.43 | no measurable change, p = 0.881 |
| ticks-per hopper-check 8 | 5.49 ± 0.37 | 7.15 ± 0.75 | 5.56 ± 0.38 | no measurable change, p = 0.508 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-27)

![Hopper loops, with and without a plugin listening to hopper moves, 1.21.11](../results/latest/charts/hoppers-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 5.09 ± 0.92 | 6.43 ± 0.72 | 5.16 ± 0.94 | baseline |
| a plugin listens to InventoryMoveItemEvent | 5.65 ± 0.53 | 6.90 ± 0.55 | 5.74 ± 0.53 | no measurable change, p = 0.294 |
| listener present, hopper.disable-move-event true | 5.46 ± 0.67 | 6.72 ± 0.49 | 5.54 ± 0.68 | no measurable change, p = 0.516 |
| hopper.ignore-occluding-blocks true | 5.49 ± 0.37 | 6.68 ± 0.33 | 5.57 ± 0.37 | no measurable change, p = 0.444 |
| ticks-per hopper-check 8 | 5.34 ± 0.61 | 6.71 ± 0.47 | 5.41 ± 0.64 | no measurable change, p = 0.675 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Redstone {#redstone}

Each of two players stands next to eight 16 by 16 grids of redstone dust that a power block switches on and off every 4 ticks.

<!-- results:redstone -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![Redstone implementation on large dust grids, 26.3](../results/latest/charts/redstone-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 14.5 ± 0.19 | 18.4 ± 0.20 | 14.6 ± 0.19 | baseline |
| EIGENCRAFT | 4.50 ± 0.32 (-69%) | 5.92 ± 0.32 (-68%) | 4.58 ± 0.32 (-69%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 3.23 ± 0.37 (-78%) | 4.03 ± 0.23 (-78%) | 3.32 ± 0.38 (-77%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![Redstone implementation on large dust grids, 1.21.11](../results/latest/charts/redstone-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 14.2 ± 0.70 | 18.3 ± 0.53 | 14.3 ± 0.73 | baseline |
| EIGENCRAFT | 4.73 ± 0.87 (-67%) | 6.15 ± 0.64 (-66%) | 4.83 ± 0.91 (-66%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 2.96 ± 0.61 (-79%) | 3.92 ± 0.35 (-78%) | 3.04 ± 0.64 (-79%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Explosions {#explosions}

Clusters of 16 primed TNT go off on real terrain near each of two players every 3 seconds.

<!-- results:explosions -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![TNT clusters on real terrain, 26.3](../results/latest/charts/explosions-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 3.77 ± 0.30 | 5.12 ± 0.25 | 22.5 ± 0.89 | 3.86 ± 0.31 | baseline |
| optimize-explosions true | 3.56 ± 0.26 | 4.85 ± 0.22 | 22.3 ± 10.0 | 3.63 ± 0.27 | no measurable change, p = 0.286 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-27)

![TNT clusters on real terrain, 1.21.11](../results/latest/charts/explosions-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 2.43 ± 0.67 | 3.91 ± 0.39 | 6.74 ± 1.74 | 2.50 ± 0.69 | baseline |
| optimize-explosions true | 2.78 ± 0.80 | 4.02 ± 0.55 | 18.7 ± 15.9 (+178%) | 2.85 ± 0.82 | no measurable change, p = 0.492 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Pregeneration {#pregeneration}

Six players fly outwards at about 8 blocks per second, once through a fresh world and once through a world that [Chunky](https://modrinth.com/plugin/chunky) pregenerated beforehand, large enough to cover every path. Paper generates chunks on worker threads, so the main metric here is the CPU the whole server uses, next to tick time and how many chunks are loaded around the players.

Read the tick time in this test with care. In the fresh world the players outrun generation, so they fly through terrain that is only partly there: fewer chunks are loaded around them and fewer mobs spawn, which makes the main thread look less busy. In the pregenerated world every player gets the full view distance, so the server loads and ticks much more, and still uses less CPU in total. The loaded chunks column shows the difference.

<!-- results:pregeneration -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 6 simulated players, 5 runs per row, measured 2026-12-27)

![Exploring a fresh world vs a world pregenerated with Chunky, 26.3](../results/latest/charts/pregeneration-26-3.svg)

| Setting | CPU cores busy | MSPT mean (ms) | Loaded chunks | New chunks per second | Result |
|---|---|---|---|---|---|
| fresh world, chunks generated while playing | 1.68 ± 0.01 | 10.1 ± 0.21 | 1,628 ± 18.2 | 40.0 ± 0.37 | baseline |
| world pregenerated with Chunky | 1.10 ± 0.04 (-35%) | 25.6 ± 0.44 (+153%) | 3,913 ± 9.61 (+140%) | 0.00 ± 0.00 (-100%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 6 simulated players, 5 runs per row, measured 2026-12-27)

![Exploring a fresh world vs a world pregenerated with Chunky, 1.21.11](../results/latest/charts/pregeneration-1-21-11.svg)

| Setting | CPU cores busy | MSPT mean (ms) | Loaded chunks | New chunks per second | Result |
|---|---|---|---|---|---|
| fresh world, chunks generated while playing | 1.29 ± 0.03 | 1.88 ± 0.21 | 724 ± 95.8 | 18.2 ± 2.54 | baseline |
| world pregenerated with Chunky | 1.07 ± 0.01 (-17%) | 25.3 ± 0.30 (+1246%) | 3,915 ± 15.7 (+441%) | 0.00 ± 0.00 (-100%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### JVM flags {#jvm-flags}

A mixed load in a pregenerated world: four players flying outwards and four standing on the ground at night, 4 GB heap.

Look past the average. Garbage collectors differ most in the longest pause and the slowest tick, which is the stutter players notice, so the table shows those next to the average tick time.

<!-- results:jvm-flags -->
**Paper 26.3** (Paper build 278, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![JVM flags with a 4 GB heap under mixed load, 26.3](../results/latest/charts/jvm-flags-26-3.svg)

| Setting | MSPT mean (ms) | Slowest tick (ms) | Longest GC pause (ms) | Memory above the heap (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|---|
| Aikar's flags (what the PaperMC API recommends) | 21.8 ± 1.55 | 68.2 ± 10.4 | 44.6 ± 6.19 | 641 ± 33.8 | 0.71 ± 0.03 | baseline |
| Java defaults (G1, only -Xms and -Xmx) | 23.7 ± 1.50 | 117 ± 13.9 (+72%) | 80.8 ± 8.04 (+81%) | 642 ± 17.6 | 0.75 ± 0.04 | no measurable change, p = 0.095 |
| Generational ZGC (-XX:+UseZGC) | 23.8 ± 2.04 | 63.0 ± 3.87 | 0.00 ± 0.00 (-100%) | 695 ± 17.8 | 0.76 ± 0.05 | no measurable change, p = 0.151 |
| Java defaults plus compact object headers | 22.2 ± 1.35 | 124 ± 24.0 (+82%) | 81.4 ± 14.4 (+82%) | 646 ± 4.72 | 0.74 ± 0.05 | no measurable change, p = 0.714 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![JVM flags with a 4 GB heap under mixed load, 1.21.11](../results/latest/charts/jvm-flags-1-21-11.svg)

| Setting | MSPT mean (ms) | Slowest tick (ms) | Longest GC pause (ms) | Memory above the heap (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|---|
| Aikar's flags (what the PaperMC API recommends) | 23.1 ± 0.83 | 85.6 ± 10.9 | 55.6 ± 14.7 | 654 ± 22.5 | 0.85 ± 0.02 | baseline |
| Java defaults (G1, only -Xms and -Xmx) | 23.5 ± 0.25 | 94.7 ± 5.37 | 60.8 ± 8.14 | 637 ± 6.54 | 0.87 ± 0.04 | no measurable change, p = 0.341 |
| Generational ZGC (-XX:+UseZGC) | 24.8 ± 0.58 (+7%) | 73.9 ± 10.9 | 0.00 ± 0.00 (-100%) | 705 ± 22.7 (+8%) | 0.86 ± 0.02 | higher, p = 0.016 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Java version {#java-version}

The same mixed load in a pregenerated world on Paper 1.21.11, once on Java 21 and once on Java 25.

<!-- results:java-version -->
**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Java 21 vs Java 25 on Paper 1.21.11, 1.21.11](../results/latest/charts/java-version-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | MSPT p99 (ms) | GC pauses, total (ms) | Result |
|---|---|---|---|---|---|
| Java 21 | 20.6 ± 1.57 | 28.4 ± 1.64 | 38.6 ± 1.63 | 186 ± 16.2 | baseline |
| Java 25 | 20.8 ± 2.06 | 29.1 ± 2.17 | 38.4 ± 3.33 | 183 ± 9.66 | no measurable change, p = 0.905 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Server software {#server-software}

The same mixed load on Paper, Purpur, Leaf and Spigot, each with its own default settings and its own copy of the world, pregenerated with Chunky on that server. The main metric here is main thread CPU time per tick, because Spigot does not expose tick durations.

<!-- results:server-software -->
**Each server 26.3** (Paper build 278, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Paper, Purpur, Leaf and Spigot under the same load, 26.3](../results/latest/charts/server-software-26-3.svg)

| Setting | Main thread CPU per tick (ms) | MSPT mean (ms) | CPU cores busy | TPS | Result |
|---|---|---|---|---|---|
| Paper | 15.1 ± 0.19 | 15.0 ± 0.22 | 0.57 ± 0.01 | 20.0 ± 0.00 | baseline |
| Purpur | 16.0 ± 0.27 (+6%) | 15.9 ± 0.26 (+6%) | 0.61 ± 0.01 (+7%) | 20.0 ± 0.00 | higher, p = 0.008 |
| Leaf | 13.2 ± 0.12 (-12%) | 13.1 ± 0.13 (-12%) | 0.55 ± 0.01 (-4%) | 20.0 ± 0.00 | lower, p = 0.008 |
| Spigot | 7.52 ± 0.09 | n/a | 0.59 ± 0.01 | 20.0 ± 0.00 | not comparable: loaded chunks 682 against 3,776 for the baseline, so the players did not get the same test |

**Each server 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Paper, Purpur, Leaf and Spigot under the same load, 1.21.11](../results/latest/charts/server-software-1-21-11.svg)

| Setting | Main thread CPU per tick (ms) | MSPT mean (ms) | CPU cores busy | TPS | Result |
|---|---|---|---|---|---|
| Paper | 24.0 ± 1.38 | 23.9 ± 1.34 | 0.86 ± 0.08 | 20.0 ± 0.00 | baseline |
| Purpur | 24.8 ± 1.58 | 24.7 ± 1.55 | 0.90 ± 0.05 | 20.0 ± 0.00 | no measurable change, p = 0.373 |
| Leaf | 20.6 ± 1.00 (-14%) | 20.5 ± 0.96 (-14%) | 0.78 ± 0.03 | 20.0 ± 0.01 | lower, p = 0.008 |
| Spigot | 29.8 ± 1.23 (+24%) | n/a | 1.34 ± 0.04 (+56%) | 20.0 ± 0.00 | higher, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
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

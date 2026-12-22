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
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![view-distance while players fly through a pregenerated world, 26.3](../results/latest/charts/view-distance-26-3.svg)

| Setting | MSPT mean (ms) | Loaded chunks | Heap used (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|
| view-distance 10 (default) | 17.8 ± 0.99 | 3,288 ± 14.2 | 1,417 ± 19.9 | 0.81 ± 0.04 | baseline |
| view-distance 6 | 16.9 ± 0.74 | 1,896 ± 10.9 (-42%) | 1,342 ± 12.3 (-5%) | 0.80 ± 0.04 | no measurable change, p = 0.143 |
| view-distance 8 | 17.9 ± 1.26 | 2,586 ± 6.07 (-21%) | 1,401 ± 22.1 | 0.83 ± 0.04 | no measurable change, p = 0.881 |
| view-distance 12 | 18.5 ± 0.64 | 3,991 ± 3.21 (+21%) | 1,473 ± 9.18 (+4%) | 0.82 ± 0.02 | no measurable change, p = 0.254 |
| view-distance 16 | 19.1 ± 0.72 | 5,322 ± 16.1 (+62%) | 1,543 ± 28.9 (+9%) | 0.84 ± 0.03 | no measurable change, p = 0.048 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![view-distance while players fly through a pregenerated world, 1.21.11](../results/latest/charts/view-distance-1-21-11.svg)

| Setting | MSPT mean (ms) | Loaded chunks | Heap used (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|
| view-distance 10 (default) | 17.8 ± 0.43 | 3,302 ± 9.81 | 1,335 ± 34.4 | 0.83 ± 0.02 | baseline |
| view-distance 6 | 17.3 ± 1.00 | 1,897 ± 11.9 (-43%) | 1,227 ± 35.2 (-8%) | 0.85 ± 0.05 | no measurable change, p = 0.262 |
| view-distance 8 | 17.5 ± 0.54 | 2,590 ± 4.92 (-22%) | 1,291 ± 16.2 | 0.85 ± 0.02 | no measurable change, p = 0.278 |
| view-distance 12 | 18.4 ± 0.51 | 3,993 ± 1.14 (+21%) | 1,400 ± 15.9 | 0.87 ± 0.02 | no measurable change, p = 0.095 |
| view-distance 16 | 18.7 ± 0.63 (+5%) | 5,343 ± 19.2 (+62%) | 1,492 ± 33.7 (+12%) | 0.88 ± 0.04 (+6%) | higher, p = 0.032 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Simulation distance {#simulation-distance}

Eight players stand on the ground at night with natural mob spawning on. Around each of them sit 20 small animal pens with 10 animals each, at 24, 56, 88, 120 and 152 blocks in four directions, like the farms and builds of a settled survival world. Pens outside the simulation distance stop ticking.

The result surprised us: lower simulation distances did not lower tick time here, and the server held more entities around the players at lower settings. We report it as measured. A server whose cost sits in redstone, hoppers or crops spread far around the players may behave differently, so check with [spark](spark.md) before you change it.

<!-- results:simulation-distance -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![simulation-distance with animal pens spread around each player, at night, 26.3](../results/latest/charts/simulation-distance-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Entities | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| simulation-distance 10 (default) | 17.4 ± 0.73 | 22.1 ± 0.99 | 2,518 ± 7.01 | 17.5 ± 0.74 | baseline |
| simulation-distance 8 | 17.3 ± 0.72 | 21.5 ± 0.71 | 2,752 ± 11.6 (+9%) | 17.4 ± 0.73 | no measurable change, p = 0.841 |
| simulation-distance 6 | 17.6 ± 0.28 | 21.6 ± 0.38 | 2,845 ± 15.1 (+13%) | 17.7 ± 0.27 | no measurable change, p = 0.667 |
| simulation-distance 4 | 17.6 ± 0.29 | 21.3 ± 0.52 | 2,954 ± 6.54 (+17%) | 17.7 ± 0.28 | no measurable change, p = 0.595 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![simulation-distance with animal pens spread around each player, at night, 1.21.11](../results/latest/charts/simulation-distance-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Entities | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| simulation-distance 10 (default) | 18.2 ± 0.36 | 22.9 ± 0.44 | 2,516 ± 8.62 | 18.3 ± 0.36 | baseline |
| simulation-distance 8 | 18.7 ± 0.46 | 22.7 ± 0.56 | 2,787 ± 11.3 (+11%) | 18.8 ± 0.46 | no measurable change, p = 0.103 |
| simulation-distance 6 | 19.2 ± 0.41 (+6%) | 22.8 ± 0.37 | 2,745 ± 27.6 (+9%) | 19.3 ± 0.43 (+6%) | higher, p = 0.016 |
| simulation-distance 4 | 19.1 ± 0.39 (+5%) | 22.6 ± 0.55 | 2,937 ± 17.9 (+17%) | 19.2 ± 0.38 (+5%) | higher, p = 0.024 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Entity activation range {#entity-activation}

Four players, each next to four glass pens at 12, 28, 48 and 72 blocks: cows and sheep, villagers, zombies and husks, pigs and chickens. About 185 mobs per player, which is a busy survival base.

<!-- results:entity-activation -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Entity activation range around crowded mob pens, 26.3](../results/latest/charts/entity-activation-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| Spigot defaults (animals 32, monsters 32, villagers 32) | 9.16 ± 1.03 | 11.2 ± 0.68 | 9.23 ± 1.05 | 1,216 ± 5.21 | baseline |
| animals 16, monsters 24, villagers 16, misc 8, water 8 | 8.66 ± 1.34 | 10.8 ± 0.78 | 8.73 ± 1.36 | 1,212 ± 6.54 | no measurable change, p = 0.556 |
| the same, plus tick-inactive-villagers false | 7.39 ± 0.89 | 10.7 ± 0.86 | 7.47 ± 0.91 | 1,217 ± 7.70 | no measurable change, p = 0.032 |
| max-entity-collisions 2 (Paper) | 9.67 ± 0.56 | 11.6 ± 0.34 | 9.74 ± 0.56 | 1,214 ± 3.70 | no measurable change, p = 0.421 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Entity activation range around crowded mob pens, 1.21.11](../results/latest/charts/entity-activation-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| Spigot defaults (animals 32, monsters 32, villagers 32) | 11.8 ± 0.69 | 16.7 ± 1.68 | 11.9 ± 0.70 | 1,194 ± 5.85 | baseline |
| animals 16, monsters 24, villagers 16, misc 8, water 8 | 10.9 ± 0.27 | 15.4 ± 0.69 | 11.0 ± 0.27 | 1,193 ± 5.03 | no measurable change, p = 0.048 |
| the same, plus tick-inactive-villagers false | 8.68 ± 0.23 (-26%) | 13.4 ± 0.66 | 8.81 ± 0.23 (-26%) | 1,194 ± 3.54 | lower, p = 0.008 |
| max-entity-collisions 2 (Paper) | 11.4 ± 0.61 | 15.7 ± 1.78 | 11.5 ± 0.63 | 1,194 ± 3.98 | no measurable change, p = 0.373 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Entity tracking range {#entity-tracking}

The same mob pens. Tracking decides which entities are sent to which players.

<!-- results:entity-tracking -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Entity tracking range around mob pens, 26.3](../results/latest/charts/entity-tracking-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | CPU cores busy | Result |
|---|---|---|---|---|---|
| Spigot defaults (players 128, animals 96, monsters 96) | 10.2 ± 0.55 | 12.3 ± 0.73 | 10.2 ± 0.56 | 0.26 ± 0.01 | baseline |
| players 64, animals 48, monsters 48, misc 32, other 32 | 10.7 ± 0.19 | 12.7 ± 0.51 | 10.8 ± 0.20 | 0.27 ± 0.01 | no measurable change, p = 0.071 |
| entity-broadcast-range-percentage 50 | 10.1 ± 0.58 | 12.2 ± 0.66 | 10.2 ± 0.59 | 0.26 ± 0.02 | no measurable change, p = 0.921 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Entity tracking range around mob pens, 1.21.11](../results/latest/charts/entity-tracking-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | CPU cores busy | Result |
|---|---|---|---|---|---|
| Spigot defaults (players 128, animals 96, monsters 96) | 9.13 ± 0.30 | 10.9 ± 0.35 | 9.21 ± 0.30 | 0.23 ± 0.01 | baseline |
| players 64, animals 48, monsters 48, misc 32, other 32 | 9.09 ± 0.26 | 10.7 ± 0.33 | 9.17 ± 0.27 | 0.24 ± 0.01 | no measurable change, p = 0.809 |
| entity-broadcast-range-percentage 50 | 9.07 ± 0.37 | 10.7 ± 0.33 | 9.14 ± 0.38 | 0.23 ± 0.01 | no measurable change, p = 0.794 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Mob spawning and despawning {#mob-spawning}

Eight players on the ground at night with natural spawning, like the simulation distance test.

<!-- results:mob-spawning -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-21)

![Mob caps, spawn rate and despawn ranges with natural spawning, 26.3](../results/latest/charts/mob-spawning-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| defaults (monsters 70, animals 10) | 16.1 ± 1.93 | 19.1 ± 2.56 | 16.2 ± 1.94 | 919 ± 12.6 | baseline |
| spawn-limits monsters 50, animals 8, water 3, ambient 1 | 12.1 ± 1.43 (-24%) | 14.6 ± 1.91 | 12.2 ± 1.43 (-24%) | 753 ± 4.32 (-18%) | lower, p = 0.016 |
| ticks-per monster-spawns 10 | 15.2 ± 1.41 | 18.2 ± 2.03 | 15.3 ± 1.41 | 910 ± 15.2 | no measurable change, p = 0.429 |
| monster despawn soft 28, hard 96 (Paper) | 15.5 ± 2.35 | 18.3 ± 2.84 | 15.5 ± 2.35 | 910 ± 8.84 | no measurable change, p = 0.659 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-21)

![Mob caps, spawn rate and despawn ranges with natural spawning, 1.21.11](../results/latest/charts/mob-spawning-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Entities | Result |
|---|---|---|---|---|---|
| defaults (monsters 70, animals 10) | 9.64 ± 1.03 | 12.4 ± 0.72 | 9.69 ± 1.06 | 918 ± 7.63 | baseline |
| spawn-limits monsters 50, animals 8, water 3, ambient 1 | 8.67 ± 1.00 | 10.7 ± 0.60 (-14%) | 8.75 ± 1.01 | 748 ± 4.66 (-18%) | no measurable change, p = 0.167 |
| ticks-per monster-spawns 10 | 9.97 ± 1.12 | 12.3 ± 0.71 | 10.0 ± 1.13 | 905 ± 8.47 | no measurable change, p = 0.643 |
| monster despawn soft 28, hard 96 (Paper) | 10.8 ± 0.78 | 13.4 ± 0.49 | 10.9 ± 0.79 | 913 ± 7.29 | no measurable change, p = 0.087 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Item and XP merge radius {#merge-radius}

Each of four players stands next to a closed glass box where 2 random items and 1 experience orb drop every tick, like the output of a big mob farm.

<!-- results:merge-radius -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Item and experience orb merge radius under a stream of drops, 26.3](../results/latest/charts/merge-radius-26-3.svg)

| Setting | MSPT mean (ms) | Main thread CPU per tick (ms) | Items at end | XP orbs at end | Result |
|---|---|---|---|---|---|
| item 0.5, exp -1 (defaults) | 30.6 ± 2.11 | 30.6 ± 2.12 | 5,135 ± 30.2 | 8,015 ± 176 | baseline |
| item 2.5, exp 3 | 4.88 ± 0.76 (-84%) | 4.93 ± 0.78 (-84%) | 789 ± 13.0 (-85%) | 28.6 ± 3.58 (-100%) | lower, p = 0.008 |
| item 4, exp 6 | 4.37 ± 0.63 (-86%) | 4.42 ± 0.64 (-86%) | 552 ± 7.99 (-89%) | 10.4 ± 0.89 (-100%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Item and experience orb merge radius under a stream of drops, 1.21.11](../results/latest/charts/merge-radius-1-21-11.svg)

| Setting | MSPT mean (ms) | Main thread CPU per tick (ms) | Items at end | XP orbs at end | Result |
|---|---|---|---|---|---|
| item 0.5, exp -1 (defaults) | 24.7 ± 0.47 | 24.7 ± 0.48 | 5,086 ± 26.9 | 8,185 ± 287 | baseline |
| item 2.5, exp 3 | 2.83 ± 0.03 (-88%) | 2.86 ± 0.04 (-88%) | 794 ± 6.61 (-84%) | 27.0 ± 3.08 (-100%) | lower, p = 0.008 |
| item 4, exp 6 | 2.45 ± 0.04 (-90%) | 2.48 ± 0.03 (-90%) | 559 ± 4.72 (-89%) | 10.2 ± 1.09 (-100%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Hoppers {#hoppers}

Each of four players stands next to 100 loops of four hoppers that pass items around forever, covered with stone. One variant adds a plugin that listens to the hopper move event, as protection and shop plugins do.

<!-- results:hoppers -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Hopper loops, with and without a plugin listening to hopper moves, 26.3](../results/latest/charts/hoppers-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 5.97 ± 0.16 | 7.01 ± 0.14 | 6.10 ± 0.16 | baseline |
| a plugin listens to InventoryMoveItemEvent | 5.98 ± 0.04 | 7.06 ± 0.12 | 6.10 ± 0.04 | no measurable change, p = 1.000 |
| listener present, hopper.disable-move-event true | 6.00 ± 0.14 | 7.02 ± 0.19 | 6.13 ± 0.15 | no measurable change, p = 0.786 |
| hopper.ignore-occluding-blocks true | 6.02 ± 0.15 | 7.02 ± 0.15 | 6.14 ± 0.16 | no measurable change, p = 0.682 |
| ticks-per hopper-check 8 | 6.02 ± 0.10 | 6.97 ± 0.12 | 6.14 ± 0.10 | no measurable change, p = 0.619 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 4 simulated players, 5 runs per row, measured 2026-12-21)

![Hopper loops, with and without a plugin listening to hopper moves, 1.21.11](../results/latest/charts/hoppers-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| defaults, no plugin listening | 3.22 ± 0.58 | 4.84 ± 1.12 | 3.31 ± 0.59 | baseline |
| a plugin listens to InventoryMoveItemEvent | 3.54 ± 0.88 | 5.13 ± 0.95 | 3.62 ± 0.91 | no measurable change, p = 0.500 |
| listener present, hopper.disable-move-event true | 2.98 ± 0.79 | 4.14 ± 1.18 | 3.06 ± 0.80 | no measurable change, p = 0.611 |
| hopper.ignore-occluding-blocks true | 3.87 ± 0.70 | 5.97 ± 0.57 | 3.96 ± 0.72 | no measurable change, p = 0.159 |
| ticks-per hopper-check 8 | 3.48 ± 0.49 | 4.96 ± 0.94 | 3.56 ± 0.52 | no measurable change, p = 0.452 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Redstone {#redstone}

Each of two players stands next to eight 16 by 16 grids of redstone dust that a power block switches on and off every 4 ticks.

<!-- results:redstone -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![Redstone implementation on large dust grids, 26.3](../results/latest/charts/redstone-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 18.7 ± 0.39 | 23.8 ± 0.52 | 18.8 ± 0.41 | baseline |
| EIGENCRAFT | 5.45 ± 0.25 (-71%) | 7.10 ± 0.18 (-70%) | 5.53 ± 0.26 (-71%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 3.61 ± 0.15 (-81%) | 4.35 ± 0.12 (-82%) | 3.69 ± 0.16 (-80%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![Redstone implementation on large dust grids, 1.21.11](../results/latest/charts/redstone-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|
| VANILLA (default) | 22.0 ± 0.22 | 27.9 ± 0.38 | 22.1 ± 0.22 | baseline |
| EIGENCRAFT | 6.54 ± 0.19 (-70%) | 8.38 ± 0.14 (-70%) | 6.61 ± 0.19 (-70%) | lower, p = 0.008 |
| ALTERNATE_CURRENT | 3.92 ± 0.23 (-82%) | 4.80 ± 0.24 (-83%) | 3.98 ± 0.24 (-82%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Explosions {#explosions}

Clusters of 16 primed TNT go off on real terrain near each of two players every 3 seconds.

<!-- results:explosions -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![TNT clusters on real terrain, 26.3](../results/latest/charts/explosions-26-3.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 2.79 ± 0.47 | 3.96 ± 0.61 | 21.1 ± 1.58 | 2.86 ± 0.49 | baseline |
| optimize-explosions true | 2.81 ± 0.77 | 3.95 ± 0.90 | 19.4 ± 1.73 | 2.88 ± 0.78 | no measurable change, p = 0.984 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 2 simulated players, 5 runs per row, measured 2026-12-21)

![TNT clusters on real terrain, 1.21.11](../results/latest/charts/explosions-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | Slowest tick (ms) | Main thread CPU per tick (ms) | Result |
|---|---|---|---|---|---|
| optimize-explosions false (default) | 2.82 ± 0.78 | 3.88 ± 0.83 | 6.82 ± 1.79 | 2.91 ± 0.81 | baseline |
| optimize-explosions true | 2.56 ± 0.71 | 3.64 ± 0.83 | 7.11 ± 1.14 | 2.64 ± 0.73 | no measurable change, p = 0.579 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Pregeneration {#pregeneration}

Six players fly outwards at about 8 blocks per second, once through a fresh world and once through a world that [Chunky](https://modrinth.com/plugin/chunky) pregenerated beforehand, large enough to cover every path. Paper generates chunks on worker threads, so the main metric here is the CPU the whole server uses, next to tick time and how many chunks are loaded around the players.

Read the tick time in this test with care. In the fresh world the players outrun generation, so they fly through terrain that is only partly there: fewer chunks are loaded around them and fewer mobs spawn, which makes the main thread look less busy. In the pregenerated world every player gets the full view distance, so the server loads and ticks much more, and still uses less CPU in total. The loaded chunks column shows the difference.

<!-- results:pregeneration -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![Exploring a fresh world vs a world pregenerated with Chunky, 26.3](../results/latest/charts/pregeneration-26-3.svg)

| Setting | CPU cores busy | MSPT mean (ms) | Loaded chunks | New chunks per second | Result |
|---|---|---|---|---|---|
| fresh world, chunks generated while playing | 1.80 ± 0.03 | 14.3 ± 0.19 | 1,896 ± 22.1 | 46.0 ± 0.45 | baseline |
| world pregenerated with Chunky | 1.16 ± 0.04 (-36%) | 27.3 ± 0.75 (+91%) | 3,921 ± 12.9 (+107%) | 0.00 ± 0.00 (-100%) | lower, p = 0.008 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 6 simulated players, 5 runs per row, measured 2026-12-21)

![Exploring a fresh world vs a world pregenerated with Chunky, 1.21.11](../results/latest/charts/pregeneration-1-21-11.svg)

| Setting | CPU cores busy | MSPT mean (ms) | Loaded chunks | New chunks per second | Result |
|---|---|---|---|---|---|
| fresh world, chunks generated while playing | 1.29 ± 0.03 | 2.30 ± 0.35 | 993 ± 91.9 | 25.3 ± 2.49 | baseline |
| world pregenerated with Chunky | 1.04 ± 0.04 (-20%) | 24.9 ± 0.51 (+983%) | 3,905 ± 24.9 (+293%) | 0.00 ± 0.00 (-100%) | lower, p = 0.008 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### JVM flags {#jvm-flags}

A mixed load in a pregenerated world: four players flying outwards and four standing on the ground at night, 4 GB heap.

Look past the average. Garbage collectors differ most in the longest pause and the slowest tick, which is the stutter players notice, so the table shows those next to the average tick time.

<!-- results:jvm-flags -->
**Paper 26.3** (Paper build 277, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-21)

![JVM flags with a 4 GB heap under mixed load, 26.3](../results/latest/charts/jvm-flags-26-3.svg)

| Setting | MSPT mean (ms) | Slowest tick (ms) | Longest GC pause (ms) | Memory above the heap (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|---|
| Aikar's flags (what the PaperMC API recommends) | 23.0 ± 0.38 | 79.8 ± 13.2 | 53.4 ± 15.9 | 652 ± 48.5 | 0.75 ± 0.02 | baseline |
| Java defaults (G1, only -Xms and -Xmx) | 23.2 ± 0.39 | 115 ± 6.10 (+44%) | 83.0 ± 4.74 | 635 ± 13.5 | 0.76 ± 0.02 | no measurable change, p = 0.492 |
| Generational ZGC (-XX:+UseZGC) | 25.2 ± 1.11 (+10%) | 67.8 ± 6.94 | 0.00 ± 0.00 (-100%) | 720 ± 17.1 | 0.79 ± 0.03 (+6%) | higher, p = 0.008 |
| Java defaults plus compact object headers | 22.9 ± 0.58 | 107 ± 7.37 (+35%) | 79.6 ± 11.7 | 639 ± 20.0 | 0.74 ± 0.01 | no measurable change, p = 0.794 |

**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-21)

![JVM flags with a 4 GB heap under mixed load, 1.21.11](../results/latest/charts/jvm-flags-1-21-11.svg)

| Setting | MSPT mean (ms) | Slowest tick (ms) | Longest GC pause (ms) | Memory above the heap (MB) | CPU cores busy | Result |
|---|---|---|---|---|---|---|
| Aikar's flags (what the PaperMC API recommends) | 24.4 ± 1.26 | 82.1 ± 9.14 | 55.0 ± 12.2 | 647 ± 30.8 | 0.89 ± 0.02 | baseline |
| Java defaults (G1, only -Xms and -Xmx) | 24.5 ± 1.56 | 99.5 ± 5.07 | 64.2 ± 6.18 | 640 ± 11.6 | 0.89 ± 0.05 | no measurable change, p = 0.905 |
| Generational ZGC (-XX:+UseZGC) | 25.8 ± 1.33 | 81.0 ± 12.2 | 0.20 ± 0.45 (-100%) | 705 ± 21.5 | 0.88 ± 0.04 | no measurable change, p = 0.175 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Java version {#java-version}

The same mixed load in a pregenerated world on Paper 1.21.11, once on Java 21 and once on Java 25.

<!-- results:java-version -->
**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-21)

![Java 21 vs Java 25 on Paper 1.21.11, 1.21.11](../results/latest/charts/java-version-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | MSPT p99 (ms) | GC pauses, total (ms) | Result |
|---|---|---|---|---|---|
| Java 21 | 21.9 ± 1.33 | 30.5 ± 1.81 | 40.1 ± 4.65 | 214 ± 9.79 | baseline |
| Java 25 | 21.3 ± 1.40 | 29.2 ± 1.08 | 36.4 ± 1.46 | 221 ± 17.4 | no measurable change, p = 0.460 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

### Server software {#server-software}

The same mixed load on Paper, Purpur, Leaf and Spigot, each with its own default settings and its own copy of the world, pregenerated with Chunky on that server. The main metric here is main thread CPU time per tick, because Spigot does not expose tick durations.

<!-- results:server-software -->
**Each server 26.3** (Paper build 277, Java 25.0.5.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![Paper, Purpur, Leaf and Spigot under the same load, 26.3](../results/latest/charts/server-software-26-3.svg)

| Setting | Main thread CPU per tick (ms) | MSPT mean (ms) | CPU cores busy | TPS | Result |
|---|---|---|---|---|---|
| Paper | 29.2 ± 0.53 | 29.2 ± 0.51 | 1.00 ± 0.02 | 20.0 ± 0.00 | baseline |
| Purpur | 30.9 ± 0.69 (+6%) | 30.9 ± 0.68 (+6%) | 1.07 ± 0.04 (+7%) | 20.0 ± 0.00 | higher, p = 0.008 |
| Leaf | 25.7 ± 0.45 (-12%) | 25.6 ± 0.46 (-12%) | 0.96 ± 0.02 | 20.0 ± 0.01 | lower, p = 0.008 |
| Spigot | 11.1 ± 0.28 | n/a | 0.78 ± 0.02 | 20.0 ± 0.00 | not comparable: loaded chunks 681 against 3,615 for the baseline, so the players did not get the same test |

**Each server 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-22)

![Paper, Purpur, Leaf and Spigot under the same load, 1.21.11](../results/latest/charts/server-software-1-21-11.svg)

| Setting | Main thread CPU per tick (ms) | MSPT mean (ms) | CPU cores busy | TPS | Result |
|---|---|---|---|---|---|
| Paper | 23.9 ± 0.45 | 23.8 ± 0.41 | 0.88 ± 0.01 | 20.0 ± 0.00 | baseline |
| Purpur | 24.4 ± 0.34 | 24.4 ± 0.35 | 0.89 ± 0.03 | 20.0 ± 0.00 | no measurable change, p = 0.048 |
| Leaf | 20.9 ± 0.69 (-12%) | 20.8 ± 0.67 (-12%) | 0.79 ± 0.02 (-10%) | 20.0 ± 0.00 | lower, p = 0.008 |
| Spigot | 29.2 ± 1.05 (+22%) | n/a | 1.34 ± 0.03 (+53%) | 20.0 ± 0.00 | higher, p = 0.008 |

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

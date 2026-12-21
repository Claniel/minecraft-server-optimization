---
title: "Minecraft server hardware and hosting: CPU, RAM and disk that actually matter"
h1: "Hardware and hosting"
nav: "Hardware and hosting"
description: "What hardware a Minecraft server needs: why single core CPU speed matters most, how much RAM to give it, disk, network and what to ask a host before you buy."
about: ["Minecraft server hardware", "Minecraft server hosting", "Minecraft server RAM"]
faq:
  - q: "How many CPU cores does a Minecraft server need?"
    a: "The main game logic runs on one thread, so single core speed matters most. Paper still uses other threads for chunk loading, generation, networking and garbage collection, so the PaperMC docs recommend at least 4 threads. More cores help with many players and heavy exploring, not with one busy farm."
  - q: "How much RAM does a Minecraft server need?"
    a: "As a rough start: 2 to 4 GB of heap for a few friends, 6 to 10 GB for a public server with 20 to 60 players, more for big modpacks or many worlds. The PaperMC docs suggest at least 6 to 10 GB when you use Aikar's flags. Always leave memory for the operating system and the JVM outside the heap, which our benchmarks measure."
---

## The CPU decides your tick time

Minecraft runs the game world on one main thread. Each tick that thread moves every entity, runs redstone and hoppers, grows crops and handles player actions, and it must finish within 50 ms. Paper moves chunk loading, chunk generation, lighting and networking to other threads, but the tick itself stays single threaded. The PaperMC docs say it plainly: the server is mostly single threaded, so high single core speed matters, and it needs at least 4 threads for everything around the main thread ([PaperMC troubleshooting](https://docs.papermc.io/paper/basic-troubleshooting/)).

What that means when you choose hardware:

- **Prefer a modern desktop class CPU with a high clock** over a server CPU with many slow cores.
- **"vCPU" on a cheap VPS often means a shared thread.** Ask the host whether cores are dedicated. A noisy neighbour shows up as lag spikes that no setting can fix.
- **Panel hosts** that run many servers on one machine can pin your server to specific cores. Pinning helps more than any thread count setting ([PaperMC troubleshooting](https://docs.papermc.io/paper/basic-troubleshooting/)).
- More cores only help with the work Paper already spreads out: many players exploring at once, pregeneration, compression. [Folia](server-software.md#folia) is the exception, and it needs plugins written for it.

## RAM: enough, not maximum

The heap needs room for loaded chunks, entities and plugin data, plus headroom so the garbage collector does not run all the time. Past that point, extra heap does not make ticks faster.

Our benchmark measures the whole process memory (resident set) next to the heap, because the JVM uses memory outside `-Xmx` for metaspace, code cache, thread stacks, direct buffers and native libraries. See [Java and JVM flags](java.md#heap-vs-container) for the measured overhead and how to size a container or a panel limit.

A rough starting point, to adjust with spark's memory view:

| Server | Heap (`-Xmx`) |
|---|---|
| Up to 10 players, vanilla like survival | 2 to 4 GB |
| 10 to 40 players, some plugins | 4 to 8 GB |
| 40 to 100 players, many plugins, several worlds | 8 to 12 GB |
| Big networks, map renderers, custom items | 12 GB and up, measured, not guessed |

## Disk and network

- **SSD or NVMe** for the world. Chunk loading and saving read and write region files constantly; a hard disk shows up as slow chunk loading.
- **Backups somewhere else.** A backup on the same disk does not survive the disk.
- **Upload bandwidth** grows with players and view distance. Each new chunk sent to a player is data. Lower view distance and keep compression on (`network-compression-threshold` in [server.properties](config/server-properties.md)).
- **Location:** put the server close to your players. Latency is not lag in the TPS sense, but players feel both.

## What to ask a host

1. Which CPU model, and are the cores dedicated or shared?
2. Is the memory limit the heap, or the whole container? (If it is the container, the heap must be smaller. See [heap vs container](java.md#heap-vs-container).)
3. SSD or NVMe for the server files?
4. Can I choose the Java version and the start flags?
5. Can I install spark and download its reports? (Paper already includes it.)

## Measured on our runner

The benchmarks in this guide run on a standard GitHub Actions runner with 4 CPUs and 16 GB of RAM ([GitHub docs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)). That is about the size of a mid range VPS. A faster CPU lowers the absolute milliseconds; the relative effect of each setting stays similar, which is why this guide reports percentages.

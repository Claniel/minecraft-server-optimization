---
title: "Best JVM flags for a Minecraft server in 2026: Aikar's flags, ZGC and Java 25, measured"
h1: "Java version and JVM flags"
nav: "Java and JVM flags"
description: "Which Java version a Minecraft server needs, and Aikar's flags vs Java defaults vs generational ZGC measured on Paper, plus how much memory the JVM really uses."
about: ["Aikar's flags", "Minecraft JVM flags", "Java 25", "ZGC", "G1GC"]
faq:
  - q: "Which Java version do I need for a Minecraft server?"
    a: "Minecraft 26.1 and newer need Java 25. Minecraft 1.20.5 to 1.21.11 need Java 21. 1.18 to 1.20.4 need Java 17. These minimums come from Mojang's version manifest, and Paper's downloads API lists the same."
  - q: "Are Aikar's flags still good in 2026?"
    a: "They are what Paper recommends for every current version, and they tune the G1 garbage collector for Minecraft's pattern of many short lived objects. Whether they beat plain Java defaults on your server is a question our [JVM flags benchmark](benchmarks.md#jvm-flags) measures instead of assuming."
  - q: "Should I set -Xms equal to -Xmx?"
    a: "With Aikar's flags, yes: they include AlwaysPreTouch, which touches the whole heap at start so the memory is really reserved. That is good on a dedicated machine and bad on a shared host that overcommits memory, where the server then holds all of it from the first second."
  - q: "Why is my server using more memory than -Xmx?"
    a: "-Xmx limits only the Java heap. The JVM also needs memory for class metadata, compiled code, thread stacks, direct buffers used by networking and native libraries. Our benchmark measures that overhead on a real Paper server; see the heap vs container section."
---

## Java version

Minecraft itself sets the minimum Java version ([Mojang version manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json), [PaperMC docs](https://docs.papermc.io/paper/getting-started/)):

| Minecraft | Java |
|---|---|
| 26.1 and newer | 25 |
| 1.20.5 to 1.21.11 | 21 |
| 1.18 to 1.20.4 | 17 |

Use the newest long term support release your version allows, from any OpenJDK build such as Eclipse Temurin. Newer Java versions keep improving the garbage collectors and the JIT compiler. Our [Java version benchmark](benchmarks.md#java-version) runs Paper 1.21.11 on Java 21 and Java 25 to see whether the upgrade shows up in tick times.

<!-- results:java-version -->
**Paper 1.21.11** (Paper build 133, Java 21.0.13.1, 8 simulated players, 5 runs per row, measured 2026-12-27)

![Java 21 vs Java 25 on Paper 1.21.11, 1.21.11](../results/latest/charts/java-version-1-21-11.svg)

| Setting | MSPT mean (ms) | MSPT p95 (ms) | MSPT p99 (ms) | GC pauses, total (ms) | Result |
|---|---|---|---|---|---|
| Java 21 | 20.6 ± 1.57 | 28.4 ± 1.64 | 38.6 ± 1.63 | 186 ± 16.2 | baseline |
| Java 25 | 20.8 ± 2.06 | 29.1 ± 2.17 | 38.4 ± 3.33 | 183 ± 9.66 | no measurable change, p = 0.905 |

Numbers are mean ± standard deviation across runs. "No measurable change" means the difference was smaller than the run to run noise or not statistically clear (see [method](benchmarks.md#how-a-result-counts)).
<!-- /results -->

## Three ways to start the JVM

### 1. Plain Java defaults

```bash
java -Xms4G -Xmx4G -jar server.jar --nogui
```

Java 25 picks the G1 garbage collector on what it calls a server class machine, at least 2 processors and 1792 MB of memory, and the Serial collector otherwise ([Oracle ergonomics](https://docs.oracle.com/en/java/javase/25/gctuning/ergonomics.html)), and G1 tunes itself toward a 200 ms pause goal ([Oracle G1 guide](https://docs.oracle.com/en/java/javase/25/gctuning/garbage-first-g1-garbage-collector1.html)). Oracle's own advice for G1 is to set the heap size and the pause goal and leave the rest alone ([Oracle G1 tuning](https://docs.oracle.com/en/java/javase/25/gctuning/garbage-first-garbage-collector-tuning.html)). PaperMC's start script generator also says to try no flags first on a modern JVM ([PaperMC docs](https://docs.papermc.io/misc/tools/start-script-gen/)).

### 2. Aikar's flags

In 2018 Aikar published a G1 tuning for Minecraft ([original article, archived](https://web.archive.org/web/20260106002603/https://aikar.co/2018/07/02/tuning-the-jvm-g1gc-garbage-collector-flags-for-minecraft/)). The idea: Minecraft makes a huge number of short lived objects every tick, so give the young generation much more room (30 to 40 percent of the heap instead of G1's 5 to 60), start background marking early, and promote objects to the old generation quickly so it does not fill with garbage. Paper's downloads API ships the current version of these flags with every build. For 26.x it is:

```bash
java -Xms10G -Xmx10G \
  -XX:+UseG1GC -XX:+UnlockExperimentalVMOptions -XX:+DisableExplicitGC -XX:+AlwaysPreTouch \
  -XX:G1NewSizePercent=30 -XX:G1MaxNewSizePercent=40 -XX:G1HeapRegionSize=8M \
  -XX:G1ReservePercent=20 -XX:G1MixedGCCountTarget=4 -XX:InitiatingHeapOccupancyPercent=15 \
  -XX:G1MixedGCLiveThresholdPercent=90 -XX:G1RSetUpdatingPauseTimePercent=5 \
  -XX:SurvivorRatio=32 -XX:+PerfDisableSharedMem -XX:MaxTenuringThreshold=1 \
  -XX:+UseCompactObjectHeaders \
  -jar server.jar --nogui
```

For 1.21.11 (Java 21) the list is the same without `UseCompactObjectHeaders` and with `-XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200 -XX:G1HeapWastePercent=5` added ([downloads API](https://fill.papermc.io/v3/projects/paper/versions/1.21.11)).

Aikar's original article also gives different values for heaps **above 12 GB**: `G1NewSizePercent=40`, `G1MaxNewSizePercent=50`, `G1HeapRegionSize=16M`, `G1ReservePercent=15` and `InitiatingHeapOccupancyPercent=20`. PaperMC's current page on the flags does not repeat that advice ([PaperMC docs](https://docs.papermc.io/paper/aikars-flags/)). Our runner is too small to test heaps that large, so we show the variant in the calculator and say that it is untested.

### 3. Generational ZGC

ZGC is Java's low pause collector. Since Java 23 it is generational by default ([JEP 474](https://openjdk.org/jeps/474)), and the old non generational mode was removed in Java 24 ([JEP 490](https://openjdk.org/jeps/490)). It does most of its work while the application keeps running, so pauses stay very short. In exchange it generally needs more CPU time and some extra memory.

```bash
java -Xms8G -Xmx8G -XX:+UseZGC -XX:+AlwaysPreTouch -jar server.jar --nogui
```

On Java 21 add `-XX:+ZGenerational`, otherwise you get the old mode. ZGC makes the most sense with larger heaps and spare cores. On a small VPS the extra CPU it needs competes with the server's own threads.

## Measured: G1 with Aikar's flags vs defaults vs ZGC {#measured}

The same mixed load with a 4 GB heap on Paper. The table shows tick times, garbage collection pauses and the memory the process used on top of the heap.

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

## Compact object headers

`-XX:+UseCompactObjectHeaders` shrinks the header that every Java object carries from 12 or 16 bytes to 8. It became a product feature in Java 25 ([JEP 519](https://openjdk.org/jeps/519)) and Paper's recommended flags for 26.x include it. Minecraft creates many small objects, so the heap holds the same data in less space. Its effect is part of the JVM benchmark above as its own variant.

## Heap vs container {#heap-vs-container}

`-Xmx` limits the Java heap. The process needs more than that ([java command reference](https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html), [Native Memory Tracking](https://docs.oracle.com/en/java/javase/25/vm/native-memory-tracking.html)):

- **Metaspace**: the classes of Minecraft and every plugin.
- **Code cache**: code the JIT compiler produced.
- **Thread stacks**: about 1 MB of address space per thread by default.
- **Direct buffers**: memory Netty uses for networking.
- **GC data structures** and native libraries.

Our benchmark records the resident memory of the server process in every run and subtracts only the pages of the heap itself (it finds the heap mappings in `/proc/PID/smaps`), so the result stays honest even when the heap is not pre-touched. It reports this as "memory above the heap" in the JVM table above. Use that number when you size a container or a panel limit:

```
container or panel limit  >=  -Xmx  +  measured overhead  +  a safety margin
```

If your host's limit is the container and not the heap, set `-Xmx` below it. PaperMC's Aikar page says to stay 1000 to 1500 MB under the host's limit ([PaperMC docs](https://docs.papermc.io/paper/aikars-flags/)). The [JVM flags calculator](jvm-flags.md) does this math for you. Java also has `-XX:MaxRAMPercentage`, which sizes the heap from the container limit; its default of 25 percent is far too low for a game server, so set the heap explicitly.

## GC logs, when you need to dig

If spark shows long garbage collection pauses, turn on GC logging with the line PaperMC suggests ([PaperMC docs](https://docs.papermc.io/paper/aikars-flags/)):

```bash
-Xlog:gc*:logs/gc.log:time,uptime:filecount=5,filesize=1M
```

## Related

- [JVM flags calculator](jvm-flags.md)
- [Hardware and hosting](hardware.md)
- [Using spark](spark.md): `/spark gc` and `/spark heapsummary`

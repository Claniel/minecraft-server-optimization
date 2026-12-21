---
title: "Minecraft JVM flags calculator: Aikar's flags, Java defaults or ZGC for 2 to 64 GB"
h1: "JVM flags calculator"
nav: "JVM flags calculator"
description: "Generate a Minecraft server start script: a heap that fits your RAM or container limit, with Aikar's flags, plain Java defaults or ZGC, for Java 21 and 25."
schema: ["WebApplication"]
scripts: ["advice.js", "jvm.js"]
toc: false
about: ["Aikar's flags", "Minecraft JVM flags", "Minecraft server start script"]
faq:
  - q: "How much RAM should I give my Minecraft server?"
    a: "Enough for your world, players and plugins, and never all of the machine. The calculator subtracts a reserve for the operating system (or a margin under a container limit) and the JVM's own memory outside the heap, which our benchmark measures."
  - q: "My host only lets me set the memory. Which number do I enter?"
    a: "Enter the plan's memory and choose container or panel limit. If the host sets -Xmx itself from that number, the calculator's heap is what you would want it to use, and the flags line is what to paste into a custom start field if there is one."
---

<form class="tool" id="jvm" autocomplete="off" markdown="0">
  <fieldset>
    <legend>Memory available</legend>
    <div class="chips" id="j-presets" role="radiogroup" aria-label="Memory in GB">
      <label><input type="radio" name="gb" value="2"> 2 GB</label>
      <label><input type="radio" name="gb" value="4"> 4 GB</label>
      <label><input type="radio" name="gb" value="6"> 6 GB</label>
      <label><input type="radio" name="gb" value="8" checked> 8 GB</label>
      <label><input type="radio" name="gb" value="12"> 12 GB</label>
      <label><input type="radio" name="gb" value="16"> 16 GB</label>
      <label><input type="radio" name="gb" value="24"> 24 GB</label>
      <label><input type="radio" name="gb" value="32"> 32 GB</label>
      <label><input type="radio" name="gb" value="48"> 48 GB</label>
      <label><input type="radio" name="gb" value="64"> 64 GB</label>
    </div>
  </fieldset>
  <div class="row">
    <div>
      <label for="j-where">That memory is</label>
      <select id="j-where" name="where">
        <option value="container" selected>a container, panel or hosting plan limit</option>
        <option value="machine">the whole machine or VPS, only for this server</option>
      </select>
    </div>
    <div>
      <label for="j-java">Java version</label>
      <select id="j-java" name="java">
        <option value="25" selected>Java 25 (Minecraft 26.x)</option>
        <option value="21">Java 21 (Minecraft 1.20.5 to 1.21.11)</option>
      </select>
    </div>
    <div>
      <label for="j-cpus">CPU cores</label>
      <input id="j-cpus" name="cpus" type="number" min="1" max="256" value="4">
    </div>
    <div>
      <label for="j-jar">Server jar file</label>
      <input id="j-jar" name="jar" type="text" value="server.jar" spellcheck="false">
    </div>
  </div>
  <fieldset>
    <legend>Flags</legend>
    <div class="chips" role="radiogroup">
      <label><input type="radio" name="style" value="aikar" checked> Aikar's flags (Paper's recommendation)</label>
      <label><input type="radio" name="style" value="defaults"> Plain Java defaults</label>
      <label><input type="radio" name="style" value="zgc"> Generational ZGC</label>
    </div>
  </fieldset>
  <fieldset>
    <legend>Host</legend>
    <div class="chips">
      <label><input type="checkbox" name="shared"> Shared host that overcommits memory</label>
    </div>
  </fieldset>
  <fieldset>
    <legend>Output</legend>
    <div class="chips" role="radiogroup">
      <label><input type="radio" name="format" value="sh" checked> start.sh (Linux, macOS)</label>
      <label><input type="radio" name="format" value="bat"> start.bat (Windows)</label>
      <label><input type="radio" name="format" value="line"> One line</label>
    </div>
  </fieldset>
  <div class="output" id="j-out" aria-live="polite"></div>
</form>

## How the heap is calculated

```
heap = memory  -  JVM memory outside the heap  -  reserve
```

- **JVM memory outside the heap** is the resident memory our benchmark measured above a 4 GB heap on Paper, per flag set. Until the first benchmark has run, the calculator uses an estimate of 800 MB and says so. The garbage collector's bookkeeping grows with the heap, so with heaps far above 4 GB leave some extra margin.
- **Reserve** is 5 percent (at least 256 MB) under a container or panel limit, and 10 percent (at least 1 GB) of a whole machine, for the operating system, file cache and tools.
- PaperMC's own rule of thumb is 1000 to 1500 MB below the host limit ([PaperMC docs](https://docs.papermc.io/paper/aikars-flags/)). The calculator shows that number next to its own.

## What each option does

- **Aikar's flags** are the G1 tuning PaperMC recommends and ships with every build. For heaps above 12 GB the calculator switches to the larger young generation and 16 MB regions from Aikar's original article. **That large heap variant is not covered by our benchmark**, because the runner has 16 GB in total.
- **Plain Java defaults** are only `-Xms` and `-Xmx`. G1 picks its own sizes. On a machine with fewer than 2 CPUs Java would choose the Serial collector, so the calculator adds `-XX:+UseG1GC` there ([Oracle ergonomics](https://docs.oracle.com/en/java/javase/25/gctuning/ergonomics.html)).
- **Generational ZGC** keeps pauses very short and needs more CPU. On Java 21 it needs `-XX:+ZGenerational`; from Java 23 that is the only mode ([JEP 474](https://openjdk.org/jeps/474)).
- **Shared host** removes `AlwaysPreTouch`, so the JVM does not claim the whole heap at start, and lets the heap start smaller when you are not using Aikar's flags.

The [JVM flags benchmark](benchmarks.md#jvm-flags) shows how the three compare on the same load, and the [Java page](java.md) explains the background.

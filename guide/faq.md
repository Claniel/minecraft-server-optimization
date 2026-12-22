---
title: "Minecraft server optimization FAQ: lag, TPS, RAM, view distance and flags"
h1: "Frequently asked questions"
nav: "FAQ"
description: "Answers to common Minecraft server performance questions: why the server lags, how much RAM, best view distance, Aikar's flags, Paper vs Purpur, pregeneration and spark."
about: ["Minecraft server lag", "Minecraft server TPS", "Minecraft server optimization"]
faq:
  - q: "Why is my Minecraft server lagging?"
    a: "Either the main thread needs more than 50 ms per tick (check MSPT with /spark tps), or the players' connection is slow (check /spark ping). For the first, a spark profile shows the cause: usually one plugin, too many entities, chunk generation while exploring, or redstone and hoppers. See [Using spark](spark.md)."
  - q: "What is a good MSPT?"
    a: "Below 50 ms keeps the server at 20 TPS. A healthy server has a comfortable margin: under about 30 to 35 ms on average during busy hours leaves room for spikes. MSPT matters more than TPS because TPS only drops after MSPT is already over budget."
  - q: "What is the best view distance for a Minecraft server?"
    a: "8 is a good default for most servers, 6 on small hosts or with many players, 10 when you have the memory and bandwidth. In our benchmark each step mostly changed how many chunks were loaded and how much memory they used; tick time moved by only a few percent. Lowering simulation distance did not lower tick time in our test, so set it by how far from players your farms should keep running. See [server.properties](config/server-properties.md) for the measured cost of each step."
  - q: "How much RAM does my Minecraft server need?"
    a: "4 to 8 GB of heap covers most small and medium servers; large ones need 10 to 16 GB. More than needed does not reduce lag. The [JVM flags calculator](jvm-flags.md) works out a heap that fits your machine or container."
  - q: "Should I use Paper, Purpur or Spigot?"
    a: "Paper for most servers, Purpur if you want its extra options, Spigot only if a plugin requires it. Paper and Purpur run Spigot plugins. See [server software](server-software.md)."
  - q: "Do Aikar's flags still help?"
    a: "They are still what PaperMC recommends. Our [benchmark](benchmarks.md#jvm-flags) compares them with plain Java defaults and ZGC on the same load, so you can see the real size of the difference."
  - q: "Is it worth pregenerating the world?"
    a: "Yes, for any server where players explore. Generating new chunks is the most expensive thing a server does. Pregenerate inside a world border with Chunky before players join. See [Pregeneration](pregeneration.md)."
  - q: "How do I find which plugin causes lag?"
    a: "Run /spark profiler start --timeout 300 during normal play and open the link. In the viewer, expand the Server thread and look for plugin package names with large percentages. See [Using spark](spark.md) and [plugins that cause lag](plugins.md)."
  - q: "Does a Minecraft server use more than one CPU core?"
    a: "The game tick runs on one main thread, but Paper uses other threads for chunk loading and generation, lighting, networking and garbage collection. That is why single core speed matters most, and why PaperMC still recommends at least 4 threads."
  - q: "Can I use this data in my own plugin or tool?"
    a: "Yes. data/recommendations.json, data/plugin-profiles.json and the benchmark results are published under the MIT license with JSON schemas. See [How we measure](benchmarks.md#raw-data)."
---

Short answers to the questions people ask most. Each one links to the page with the details and the measurements.

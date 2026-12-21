---
title: "Minecraft plugins that cause lag and how to configure them: CoreProtect, Dynmap, mcMMO and more"
h1: "Plugins that cause lag"
nav: "Plugins"
description: "Lag sources and helpful settings for popular Minecraft plugins: WorldGuard, CoreProtect, Dynmap, BlueMap, mcMMO, MythicMobs, Geyser and more, with doc links."
about: ["Minecraft plugins lag", "CoreProtect", "Dynmap", "BlueMap", "mcMMO"]
faq:
  - q: "How do I know which plugin is causing lag?"
    a: "Run a spark profile during normal play and look at the main thread in the viewer. Plugin code shows up under its package name, usually with the plugin's name in it. See [Using spark](spark.md)."
  - q: "Do more plugins always mean more lag?"
    a: "No. A plugin that only reacts to commands costs nothing between commands. What matters is work done every tick or on frequent events: block changes, movement, hopper moves, entity spawning. Twenty small plugins can cost less than one map renderer at full speed."
  - q: "Can I check my plugin list automatically?"
    a: "Yes. Paste the output of /plugins into the [config helper](config-helper.md). It matches the names against the profiles on this page and adds their advice to your result."
---

Most lag on a plugin server is not caused by Minecraft. It is one plugin doing too much on every tick or every event. This page collects what each popular plugin's own documentation and default config say about its cost, and which of its options help. Every line links to the source.

Use it together with [spark](spark.md): the profile tells you which plugin is expensive, this page tells you what to change in it.

The same data is published as [data/plugin-profiles.json](https://github.com/Claniel/minecraft-server-optimization/blob/main/data/plugin-profiles.json) ([schema](https://github.com/Claniel/minecraft-server-optimization/blob/main/data/schema/plugin-profiles.schema.json)) for tools that want to check a server automatically, and the [config helper](config-helper.md) reads it when you paste your `/plugins` list.

## General rules

- **Map renderers** (Dynmap, BlueMap, squaremap) render tiles on other threads, but they still load chunks and use CPU and disk. Limit their render threads, pause full renders during busy hours and pregenerate first so they do not trigger chunk generation.
- **Logging plugins** (CoreProtect) write a database row for every logged action. Turn off what you never roll back, such as water flow or leaf decay, and purge old data.
- **Custom item and model plugins** (ItemsAdder, Oraxen, ModelEngine) send extra packets and resource packs, and some tick their models. Watch them in spark when many players are near custom entities.
- **NPC and mob plugins** (Citizens, MythicMobs) tick their own entities. Many idle NPCs or skill heavy mobs show up as entity ticking.
- **Protection plugins** (WorldGuard) and anything that listens to `InventoryMoveItemEvent` make hoppers more expensive. See [hoppers](config/paper-world-defaults-yml.md#hoppers).

## Plugin profiles

<!-- plugins:all -->
### BlueMap {#bluemap}

Status: maintained, supports up to 26.4.1, Folia supported ([source](https://modrinth.com/plugin/bluemap/versions)). [Docs](https://bluemap.bluecolored.de/wiki/).

**What makes it lag**

- The first render converts the whole world into 3D models and keeps the CPU busy for a while; after that only changed chunks are redone. ([source](https://bluemap.bluecolored.de/wiki/FAQ.html))
- Rendering runs off the server thread, so it only hurts TPS when the CPU is fully used; render-thread-count decides how many cores it takes. ([source](https://bluemap.bluecolored.de/wiki/FAQ.html))
- On huge worlds (over 10,000 region files) the periodic region-file check adds CPU and disk reads. ([source](https://raw.githubusercontent.com/BlueMap-Minecraft/BlueMap/master/common/src/main/resources/de/bluecolored/bluemap/config/core.conf))
- The built-in web server is light but can be overwhelmed by many viewers at once. ([source](https://bluemap.bluecolored.de/wiki/webserver/ExternalWebserversFile.html))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| core.conf | [`render-thread-count`](https://raw.githubusercontent.com/BlueMap-Minecraft/BlueMap/master/common/src/main/resources/de/bluecolored/bluemap/config/core.conf) | `1` | `n/a` | Raise it only if the machine has spare cores; the file warns more threads can slow the host, and 0 or negative values mean 'all cores minus N'. | none |
| core.conf | [`region-file-check-interval`](https://raw.githubusercontent.com/BlueMap-Minecraft/BlueMap/master/common/src/main/resources/de/bluecolored/bluemap/config/core.conf) | `5` | `30` | Checks region files for changes less often; the file suggests raising it (or 0 to disable) for huge worlds. | none |
| plugin.conf | [`player-render-limit`](https://raw.githubusercontent.com/BlueMap-Minecraft/BlueMap/master/common/src/main/resources/de/bluecolored/bluemap/config/plugin.conf) | `-1` | `10` | Pauses map updates while this many players or more are online and resumes when it gets quieter. | none |
| maps/<map>.conf | [`min-inhabited-time`](https://raw.githubusercontent.com/BlueMap-Minecraft/BlueMap/master/common/src/main/resources/de/bluecolored/bluemap/config/maps/map.conf) | `0` | `1200` | Renders only chunks players have spent time near, skipping untouched pregenerated land. | none |
| maps/<map>.conf | [`enable-perspective-view`](https://raw.githubusercontent.com/BlueMap-Minecraft/BlueMap/master/common/src/main/resources/de/bluecolored/bluemap/config/maps/map.conf) | `true` | `false` | With only the flat view enabled (perspective and free-flight off), renders are faster and the map takes less storage. | none |
| maps/<map>.conf | [`enable-free-flight-view`](https://raw.githubusercontent.com/BlueMap-Minecraft/BlueMap/master/common/src/main/resources/de/bluecolored/bluemap/config/maps/map.conf) | `true` | `false` | Turn off together with perspective view to get the faster flat-only render. | none |

**Tips**

- For a bigger audience, serve the web app with NGINX or Apache straight from the map storage instead of the internal web server. ([source](https://bluemap.bluecolored.de/wiki/webserver/ExternalWebserversFile.html))
- BlueMap also runs as a standalone CLI app that renders a world without a Minecraft server, so heavy renders can happen on a copy of the world. ([source](https://bluemap.bluecolored.de/wiki/getting-started/Installation.html))
- Pregenerate the world first, then start a full render so new chunks show up on the map. ([source](https://github.com/pop4959/Chunky/wiki/Map-rendering))

### Chunky {#chunky}

Status: maintained, supports up to 26.4.1, Folia supported ([source](https://modrinth.com/plugin/chunky/versions)). [Docs](https://github.com/pop4959/Chunky/wiki).

**What makes it lag**

- Pregeneration rapidly loads, generates and unloads chunks, so heavy CPU and memory use during a run is expected. ([source](https://github.com/pop4959/Chunky/wiki/FAQ))
- Slowdowns, crashes and deadlocks while pregenerating are often caused by other plugins, mods or data packs, such as a map plugin rendering at the same time. ([source](https://github.com/pop4959/Chunky/wiki/FAQ))
- Letting generated chunks tick (chunky.tickingLoadDuration) can slow the server to a crawl or crash it. ([source](https://github.com/pop4959/Chunky/wiki/System-Properties))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`update-interval`](https://raw.githubusercontent.com/pop4959/Chunky/master/bukkit/src/main/resources/config.yml) | `1` | `10` | Prints progress every 10 seconds instead of every second, keeping the console readable. | none |
| config.yml | [`continue-on-restart`](https://raw.githubusercontent.com/pop4959/Chunky/master/bukkit/src/main/resources/config.yml) | `false` | `true` | Resumes saved tasks after a restart, handy for long runs split over several nights. | none |

**Tips**

- Pregenerate before players join; it is usually faster and has no gameplay impact. ([source](https://github.com/pop4959/Chunky/wiki/Pregeneration))
- Start with a smaller radius such as 5000 and grow it later, because world size and generation time rise quickly with radius. ([source](https://github.com/pop4959/Chunky/wiki/Pregeneration))
- Give the server at least 4 GB of RAM and use Aikar's flags, since pregeneration churns through memory. ([source](https://github.com/pop4959/Chunky/wiki/FAQ))
- On Paper, raise the world generation worker threads while pregenerating (-DPaper.WorkerThreadCount=X or worker-threads in paper-global.yml), then set it back when done. ([source](https://github.com/pop4959/Chunky/wiki/FAQ))
- Leave chunky.maxWorkingCount at 50 unless you know why; raising it can make generation unstable or crash the server. ([source](https://github.com/pop4959/Chunky/wiki/System-Properties))
- For clean map edges, pregenerate a bit past the world border (border radius plus view distance in blocks). ([source](https://github.com/pop4959/Chunky/wiki/Map-rendering))

### Citizens {#citizens}

Status: maintained, supports up to 26.4, Folia supported ([source](https://www.spigotmc.org/resources/citizens.13811/updates)). [Docs](https://wiki.citizensnpcs.co/).

**What makes it lag**

- NPCs that walk around use more CPU than ones standing still, and NPCs that keep chunks loaded use more RAM. ([source](https://wiki.citizensnpcs.co/Frequently_Asked_Questions))
- Long pathfinding ranges are expensive; the config says not to set the range too high and to path in shorter segments. ([source](https://raw.githubusercontent.com/CitizensDev/Citizens2/master/main/src/main/java/net/citizensnpcs/Settings.java))
- Simulated jumping in the Citizens pathfinder increases pathfinding CPU cost. ([source](https://raw.githubusercontent.com/CitizensDev/Citizens2/master/main/src/main/java/net/citizensnpcs/Settings.java))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`npc.pathfinding.pathfinder-type`](https://raw.githubusercontent.com/CitizensDev/Citizens2/master/main/src/main/java/net/citizensnpcs/Settings.java) | `MINECRAFT` | `CITIZENS_ASYNC` | The async pathfinder is faster but needs more than one CPU core and more memory. | low |
| config.yml | [`npc.pathfinding.default-range-blocks`](https://raw.githubusercontent.com/CitizensDev/Citizens2/master/main/src/main/java/net/citizensnpcs/Settings.java) | `100.0` | `n/a` | Don't raise it; long paths should be split into shorter segments instead. | none |
| config.yml | [`npc.packets.update-delay`](https://wiki.citizensnpcs.co/Configuration) | `30` | `60` | The wiki calls it a performance option: higher means slower equipment updates but less work. | low |
| config.yml | [`npc.hologram.update-rate`](https://raw.githubusercontent.com/CitizensDev/Citizens2/master/main/src/main/java/net/citizensnpcs/Settings.java) | `1s` | `5s` | Refreshes hologram names and placeholders less often. | low |
| config.yml | [`npc.pathfinding.citizens.experimental-jumps`](https://raw.githubusercontent.com/CitizensDev/Citizens2/master/main/src/main/java/net/citizensnpcs/Settings.java) | `false` | `false` | Keep it off; jump simulation raises pathfinding CPU cost. | none |

**Tips**

- Measure NPC cost with a sampler such as spark; the Citizens FAQ says not to use the Spigot/Paper timings system. ([source](https://wiki.citizensnpcs.co/Frequently_Asked_Questions))
- NPCs far from players are rarely spawned or processed, so the real cost sits in always-loaded places like a hub. ([source](https://wiki.citizensnpcs.co/Frequently_Asked_Questions))

### CoreProtect {#coreprotect}

Status: maintained, supports up to 26.3, Folia supported ([source](https://modrinth.com/plugin/coreprotect/versions)). [Docs](https://docs.coreprotect.net/).

**What makes it lag**

- Logged actions are queued and written to the database in batches by a consumer, so heavy logging means more writes and a faster-growing database. ([source](https://docs.coreprotect.net/config/))
- Hopper logging records every item a hopper moves, which on busy hopper chains is a constant stream of rows. ([source](https://raw.githubusercontent.com/PlayPro/CoreProtect/master/src/main/java/net/coreprotect/config/Config.java))
- Data is kept until you purge it (automatic purging is off by default), so the database grows forever on an active server. ([source](https://docs.coreprotect.net/auto-purge/))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`hopper-transactions`](https://raw.githubusercontent.com/PlayPro/CoreProtect/master/src/main/java/net/coreprotect/config/Config.java) | `true` | `false` | Stops logging every hopper transfer, usually the largest source of rows on farm-heavy servers. | low |
| config.yml | [`water-flow`](https://raw.githubusercontent.com/PlayPro/CoreProtect/master/src/main/java/net/coreprotect/config/Config.java) | `true` | `false` | Stops logging water spread; you lose clean rollback of things water washed away. | low |
| config.yml | [`leaf-decay`](https://raw.githubusercontent.com/PlayPro/CoreProtect/master/src/main/java/net/coreprotect/config/Config.java) | `true` | `false` | Natural leaf decay creates many rows that are rarely needed for grief rollback. | low |
| config.yml | [`auto-purge`](https://docs.coreprotect.net/auto-purge/) | `false` | `180d` | Deletes data older than the set age every day so the database stops growing; per the docs this needs a CoreProtect 24.0+ Patreon build. | low |
| config.yml | [`database-type`](https://docs.coreprotect.net/config/) | `duckdb` | `n/a` | Embedded DuckDB is the default for new installs and suits most servers; external mysql or clickhouse is for setups that need a separate database server. | none |

**Tips**

- For worlds that don't need history (a resource or event world), copy config.yml to <world>.yml and turn logging off there. ([source](https://docs.coreprotect.net/config/))
- blacklist.txt can skip logging for chosen users, blocks or entities, for example #tnt or a farm mob. ([source](https://docs.coreprotect.net/config/))
- Run /co purge t:30d (or another age) to drop old data; #optimize also reclaims space on MySQL but can make the purge much slower. ([source](https://docs.coreprotect.net/commands/))
- DuckDB's memory limit (duckdb-memory-limit, 512MB by default) covers only its buffer manager and lives outside the Java heap, so leave RAM headroom beyond -Xmx. ([source](https://docs.coreprotect.net/config/))
- Since 25.0, new installs use DuckDB; upgraded installs stay on SQLite or MySQL unless you change database-type yourself. ([source](https://docs.coreprotect.net/config/))

### DiscordSRV {#discordsrv}

Status: maintained, supports up to 26.3, Folia supported ([source](https://modrinth.com/plugin/discordsrv/versions)). [Docs](https://docs.discordsrv.com/).

**What makes it lag**

- The console channel forwards server console lines to Discord; refresh rates under 1.5 seconds get the bot rate limited. ([source](https://docs.discordsrv.com/config/))
- Timed group-role sync can be set to process every member of the bot's Discord servers instead of only online players. ([source](https://raw.githubusercontent.com/DiscordSRV/DiscordSRV/master/src/main/resources/synchronization/en.yml))
- Discord rate limits channel topic edits, so the topic updater has a 10 minute minimum. ([source](https://docs.discordsrv.com/config/))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`DiscordConsoleChannelLevels`](https://raw.githubusercontent.com/DiscordSRV/DiscordSRV/master/src/main/resources/config/en.yml) | `['info', 'warn', 'error']` | `['warn', 'error']` | Sends only warnings and errors to the console channel, cutting most of the traffic. | none |
| config.yml | [`DiscordConsoleChannelLogRefreshRateInSeconds`](https://docs.discordsrv.com/config/) | `5` | `5` | Keep the default; below 1.5 seconds the bot gets rate limited. | none |
| config.yml | [`ChannelTopicUpdaterRateInMinutes`](https://docs.discordsrv.com/config/) | `10` | `10` | 10 minutes is the minimum Discord's rate limit allows. | none |
| synchronization.yml | [`GroupRoleSynchronizationCycleCompletely`](https://raw.githubusercontent.com/DiscordSRV/DiscordSRV/master/src/main/resources/synchronization/en.yml) | `false` | `false` | Keep it off so timed syncs only handle online players, not every Discord member. | none |
| synchronization.yml | [`GroupRoleSynchronizationCycleTime`](https://raw.githubusercontent.com/DiscordSRV/DiscordSRV/master/src/main/resources/synchronization/en.yml) | `5` | `10` | Runs the timed role sync less often; role changes show up a bit later. | low |

**Tips**

- There has been no DiscordSRV 1.x release since 2026-04-24; the team is building the next major version (Ascension) in a separate repository that is still in testing. ([source](https://raw.githubusercontent.com/DiscordSRV/Ascension/main/README.md))

### Dynmap (Community Edition) {#dynmap}

Status: maintained, supports up to 26.4, no Folia support ([source](https://github.com/webbukkit/dynmap/releases/tag/ce-3.10.0)). [Docs](https://github.com/webbukkit/dynmap/wiki).

**What makes it lag**

- Rendering loads chunks through the server thread; maxchunkspertick and per-tick-time-limit are the caps on how much of each tick it may take. ([source](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt))
- The default hi-res templates can take a very long time for the first full render. ([source](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt))
- Block-change triggers queue re-renders for areas that change all the time, such as farms, pistons and other machines. ([source](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt))
- Rendering while you pregenerate with Chunky causes performance problems. ([source](https://github.com/pop4959/Chunky/wiki/FAQ))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| configuration.txt | [`maxchunkspertick`](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt) | `200` | `100` | Fewer chunk loads per tick lighten the server thread; the file notes that going below 90 slows rendering noticeably. | none |
| configuration.txt | [`per-tick-time-limit`](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt) | `50` | `20` | Caps how many milliseconds per tick Dynmap may use on the server thread; 50 ms is a whole tick, so a lower cap leaves room for the game. | none |
| configuration.txt | [`fullrenderplayerlimit`](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt) | `0` | `1` | Pauses full and radius renders while this many players are online, so big renders only run on an empty server. | none |
| configuration.txt | [`tileupdatedelay`](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt) | `30` | `60` | Waits longer before re-rendering tiles that keep changing, which cuts repeat work around farms and machines. | none |
| configuration.txt | [`deftemplatesuffix`](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt) | `hires` | `lowres` | Low-res templates render much faster than the hi-res default; existing maps need a fresh full render after the switch. | none |

**Tips**

- Pregenerate first, keep Dynmap from rendering during pregeneration, then run one dynmap fullrender per world. ([source](https://github.com/pop4959/Chunky/wiki/FAQ))
- For many map viewers, Dynmap can be served by a standalone web server reading MySQL or SQLite storage; the wiki warns that switching storage starts the tiles from scratch. ([source](https://github.com/webbukkit/dynmap/wiki/%5BTutorial%5D-Setting-up-a-standalone-web-server-with-MySQL-SQLite))
- The sqlite storage option keeps every tile in one database file, which the config warns can get very big. ([source](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/configuration.txt))
- Dynmap is now maintained as the Community Edition (ce-* releases in the webbukkit/dynmap GitHub repo), set up with the original author's agreement; get new builds there. ([source](https://github.com/webbukkit/dynmap/wiki/Community-Edition))
- Dynmap does not declare Folia support in its plugin.yml, so it will not load on Folia; use BlueMap or squaremap there. ([source](https://raw.githubusercontent.com/webbukkit/dynmap/v3.0-community-edition/spigot/src/main/resources/plugin.yml))

### EssentialsX {#essentialsx}

Status: maintained, supports up to 26.4.1, no Folia support ([source](https://modrinth.com/plugin/essentialsx/versions)). [Docs](https://essentialsx.net/wiki/Home.html).

**What makes it lag**

- Essentials signs can be clicked rapidly; sign-use-per-second is the built-in lag guard for that. ([source](https://raw.githubusercontent.com/EssentialsX/Essentials/2.x/Essentials/src/main/resources/config.yml))
- economy-log-update-enabled logs every Vault transaction from other plugins and fills the log quickly. ([source](https://raw.githubusercontent.com/EssentialsX/Essentials/2.x/Essentials/src/main/resources/config.yml))
- Without baltop-entry-limit the balance-top cache holds every player, which costs memory on servers with many players. ([source](https://raw.githubusercontent.com/EssentialsX/Essentials/2.x/Essentials/src/main/resources/config.yml))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`sign-use-per-second`](https://raw.githubusercontent.com/EssentialsX/Essentials/2.x/Essentials/src/main/resources/config.yml) | `4` | `4` | Keep the click limit low (1 to 20); lower values reduce lag at the cost of annoying fast clickers. | low |
| config.yml | [`baltop-entry-limit`](https://raw.githubusercontent.com/EssentialsX/Essentials/2.x/Essentials/src/main/resources/config.yml) | `-1` | `100` | Caps cached balance-top entries; the config recommends a limit for servers with many players. | low |
| config.yml | [`economy-log-update-enabled`](https://raw.githubusercontent.com/EssentialsX/Essentials/2.x/Essentials/src/main/resources/config.yml) | `false` | `false` | Leave it off outside of testing; it logs every Vault transaction. | none |

**Tips**

- EssentialsX does not declare Folia support in its plugin.yml, so it will not load on Folia. ([source](https://raw.githubusercontent.com/EssentialsX/Essentials/2.x/Essentials/src/main/resources/plugin.yml))

### Floodgate {#floodgate}

Status: maintained, supports up to 26.4, Folia supported ([source](https://download.geysermc.org/v2/projects/floodgate/versions/2.2.5/builds)). [Docs](https://geysermc.org/wiki/floodgate/).

**Tips**

- Floodgate has no performance settings; behind BungeeCord or Velocity it only needs to be on the proxy unless backend plugins use the Floodgate API. ([source](https://geysermc.org/wiki/floodgate/setup/))
- When Geyser runs as a plugin on the same server, it picks up Floodgate's key automatically. ([source](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java))

### Geyser {#geyser}

Status: maintained, supports up to 26.3, Folia supported ([source](https://download.geysermc.org/v2/projects/geyser/versions/2.12.2/builds)). [Docs](https://geysermc.org/wiki/geyser/).

**What makes it lag**

- Geyser rebuilds the Bedrock scoreboard after every scoreboard packet, which the config says can cause serious lag when a plugin sends many per second. ([source](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java))
- Many custom player skulls slow down weaker Bedrock devices. ([source](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java))
- Without direct connection Geyser talks to the server over a TCP connection, and the config warns that costs performance and adds latency. ([source](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java))
- Higher Bedrock compression levels use more CPU in exchange for less bandwidth. ([source](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`advanced.scoreboard-packet-threshold`](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java) | `20` | `10` | Limits Bedrock scoreboard updates to four per second sooner when a plugin spams scoreboard packets. | low |
| config.yml | [`advanced.java.use-direct-connection`](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java) | `true` | `true` | Keep it on; disabling it reduces performance and increases latency. | none |
| config.yml | [`advanced.java.disable-compression`](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java) | `true` | `true` | Keep it on; there is no point compressing packets that never leave the machine (needs direct connection). | none |
| config.yml | [`advanced.add-team-suggestions`](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java) | `true` | `false` | Turn off on servers with many scoreboard teams you don't need in command suggestions. | low |
| config.yml | [`gameplay.max-visible-custom-skulls`](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java) | `128` | `64` | Fewer custom skulls per Bedrock player helps weaker phones and consoles (0 disables them). | low |
| config.yml | [`advanced.bedrock.compression-level`](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java) | `6` | `n/a` | Lower means less CPU but more bandwidth, higher the opposite; -1 disables compression. | none |

**Tips**

- Run Geyser as a plugin on your server or proxy rather than standalone, so it can use direct connection. ([source](https://raw.githubusercontent.com/GeyserMC/Geyser/master/core/src/main/java/org/geysermc/geyser/configuration/GeyserConfig.java))
- Add Floodgate if Bedrock players should be able to join without a Java account. ([source](https://geysermc.org/wiki/geyser/setup/))

### ItemsAdder {#itemsadder}

Status: maintained, supports up to 26.2 ([source](https://www.spigotmc.org/resources/73355/updates)). [Docs](https://wiki.itemsadder.com/).

**What makes it lag**

- Animated custom entities send packets nonstop; the docs' own test of 25 idle animated models measured roughly 160 to 300 KiB/s of network traffic. ([source](https://wiki.itemsadder.com/faq/modelengine-vs-itemsadder))
- Furniture, furniture vehicles and custom entities are limited per chunk in config.yml, which keeps them from piling up in one spot. ([source](https://wiki.itemsadder.com/adding-content/entities/advanced-settings))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`entities.max_furniture_per_chunk`](https://wiki.itemsadder.com/adding-content/entities/advanced-settings) | `20` | `n/a` | Lower it if furniture-heavy builds cause lag in a chunk; the limit caps how much furniture one chunk can hold. | low |
| config.yml | [`entities.max-furniture-vehicles-per-chunk`](https://wiki.itemsadder.com/adding-content/entities/advanced-settings) | `30` | `n/a` | Same idea for furniture vehicles. | low |
| config.yml | [`entities.custom_entities.max_per_chunk`](https://wiki.itemsadder.com/adding-content/entities/advanced-settings) | `5` | `n/a` | Maximum custom entities per chunk; keep it low on busy servers. | low |
| config.yml | [`entities.custom_entities.expert_users.delay_packets`](https://wiki.itemsadder.com/adding-content/entities/advanced-settings) | `false` | `n/a` | Delaying packets lowers CPU use but can make animations stutter, so the docs say not to enable it without knowing the side effects. | low |

**Tips**

- Host the resource pack with one of the recommended methods (Simple Self Host, LobFile, self hosting); Dropbox, Google Drive and OneDrive are listed as not recommended. ([source](https://wiki.itemsadder.com/plugin-usage/plugin-configuration/resourcepack-hosting))

### Jobs Reborn {#jobs-reborn}

Status: maintained, supports up to 26.2, Folia supported ([source](https://www.spigotmc.org/resources/jobs-reborn.4216/updates)). [Docs](https://www.zrips.net/jobs/).

**What makes it lag**

- Payouts are sent in batches, and the config warns that a too-short batch delay can cause tick lag. ([source](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java))
- Saving explored-chunk data to the database uses more memory and slows server startup. ([source](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java))
- Logging.Use writes every job action of every player to the database. ([source](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| generalConfig.yml | [`economy-batch-delay`](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java) | `5` | `10` | Pays players less often in bigger batches; the config says raising it improves economy performance at the cost of later payments. | low |
| generalConfig.yml | [`economy-async`](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java) | `true` | `true` | Keep economy calls async; only disable it if your economy plugin is not thread safe. | none |
| generalConfig.yml | [`Optimizations.Explore.SaveIntoDatabase`](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java) | `false` | `false` | Keep it off so exploration data resets on restart, which frees memory and speeds up startup. | low |
| generalConfig.yml | [`Optimizations.Explore.Compact`](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java) | `true` | `true` | Keep it on; fully explored chunks stop storing the list of players who explored them, saving memory. | none |
| generalConfig.yml | [`Logging.Use`](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java) | `false` | `false` | Leave job-action logging off unless you need the statistics. | none |

**Tips**

- Optimizations.DBCleaning can drop low-level jobs and long-inactive users to keep the database small; back up the database before turning it on. ([source](https://raw.githubusercontent.com/Zrips/Jobs/master/src/main/java/com/gamingmesh/jobs/config/GeneralConfigManager.java))

### LuckPerms {#luckperms}

Status: maintained, supports up to 26.4, Folia supported ([source](https://modrinth.com/plugin/luckperms/versions)). [Docs](https://luckperms.net/wiki).

**Tips**

- LuckPerms has no performance tuning knobs worth changing; the options that matter are storage and syncing. ([source](https://raw.githubusercontent.com/lucko/LuckPerms/master/bukkit/src/main/resources/config.yml))
- The default H2 file database is fine for one server; for a network, use MariaDB (the config prefers it over MySQL) together with a messaging service. ([source](https://raw.githubusercontent.com/lucko/LuckPerms/master/bukkit/src/main/resources/config.yml))
- When a messaging service is set up, keep sync-minutes at -1 so LuckPerms does not poll the database. ([source](https://raw.githubusercontent.com/lucko/LuckPerms/master/bukkit/src/main/resources/config.yml))
- On remote storage without a messaging service, the config suggests a sync-minutes value around 3. ([source](https://raw.githubusercontent.com/lucko/LuckPerms/master/bukkit/src/main/resources/config.yml))

### mcMMO {#mcmmo}

Status: maintained, supports up to 26.4, Folia supported ([source](https://www.spigotmc.org/resources/64348/updates)). [Docs](https://wiki.mcmmo.org/).

**What makes it lag**

- Refreshing chunks after Super Breaker, Giga Drill Breaker and Berserk is resource intensive on larger servers (off by default). ([source](https://raw.githubusercontent.com/mcMMO-Dev/mcMMO/master/src/main/resources/config.yml))
- One Tree Feller activation can break up to Tree_Feller_Threshold blocks (1000 by default) at once. ([source](https://raw.githubusercontent.com/mcMMO-Dev/mcMMO/master/src/main/resources/config.yml))
- A larger PlaceholderAPI leaderboard cache uses more memory and reads more database rows on every refresh. ([source](https://raw.githubusercontent.com/mcMMO-Dev/mcMMO/master/src/main/resources/config.yml))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`General.Refresh_Chunks`](https://raw.githubusercontent.com/mcMMO-Dev/mcMMO/master/src/main/resources/config.yml) | `false` | `false` | Keep it off; the config calls it resource intensive for larger servers. | none |
| config.yml | [`Abilities.Limits.Tree_Feller_Threshold`](https://raw.githubusercontent.com/mcMMO-Dev/mcMMO/master/src/main/resources/config.yml) | `1000` | `500` | Smaller cap on blocks broken by a single Tree Feller use, so huge custom trees don't spike one tick. | low |
| config.yml | [`General.PlaceholderAPI.Leaderboards.Max_Tracked_Rank`](https://raw.githubusercontent.com/mcMMO-Dev/mcMMO/master/src/main/resources/config.yml) | `100` | `100` | Keep it near the default; higher values cost memory and database reads on each cache refresh (allowed range 10 to 1000). | none |

**Tips**

- mcMMO uses a flatfile by default; MySQL.Enabled switches to MySQL/MariaDB, and the MaxConnections pools must be large enough for bursts of logins. ([source](https://raw.githubusercontent.com/mcMMO-Dev/mcMMO/master/src/main/resources/config.yml))

### ModelEngine 4 {#modelengine}

Status: maintained, supports up to 26.3, Folia supported ([source](https://mythiccraft.io/index.php?resources/model-engine%E2%80%94ultimate-entity-model-manager-1-19-4-26-2.1213/updates)). [Docs](https://wiki.mythiccraft.io/modelengine).

**What makes it lag**

- Animated models generate a lot of entity packets; the wiki says ModelEngine's network optimizations greatly reduce that load and should all stay enabled. ([source](https://wiki.mythiccraft.io/modelengine/Configuration))
- Packets in one bundle are processed in the same client tick, so an oversized bundle can lag the client. ([source](https://wiki.mythiccraft.io/modelengine/Configuration))
- Culling is calculated on worker threads, and a smaller cull interval means more frequent checks and more work. ([source](https://wiki.mythiccraft.io/modelengine/Configuration))

**Tips**

- Keep every Network Optimization option on (Bundle Everything, the culling methods, Reduce Update When Far); the wiki strongly recommends it. ([source](https://wiki.mythiccraft.io/modelengine/Configuration))
- Engine Threads / Max Engine Threads control animation worker threads, and Culling Threads / Max Culling Threads control culling threads, so these are the knobs to check on a CPU-bound host. ([source](https://wiki.mythiccraft.io/modelengine/Configuration))
- Reduce Update When Far sends fewer animation updates to distant players (full rate only within 8 blocks by default). ([source](https://wiki.mythiccraft.io/modelengine/Configuration))
- The wiki names options by title, not by exact YAML key, so look the keys up in your generated config.yml before editing; no settings are listed here for that reason. ([source](https://wiki.mythiccraft.io/modelengine/Configuration))

### MythicMobs {#mythicmobs}

Status: maintained, supports up to 26.3, Folia supported ([source](https://modrinth.com/plugin/mythicmobs/versions)). [Docs](https://wiki.mythiccraft.io/mythicmobs).

**What makes it lag**

- Random spawning searches for spawn points every tick within a time budget (MaxGenerationTime, 5 ms by default). ([source](https://wiki.mythiccraft.io/mythicmobs/Config/config-spawning))
- Spawners that don't wait for nearby players stay active everywhere; the wiki marks CheckForPlayers: true as recommended for performance. ([source](https://wiki.mythiccraft.io/mythicmobs/Spawners))
- Mobs set to Despawn NEVER or PERSISTENT do not despawn on their own, so they stay around until killed. ([source](https://wiki.mythiccraft.io/mythicmobs/Mobs/Options))
- Very large Size values for slimes, magma cubes and phantoms can cause server lag and even crashes. ([source](https://wiki.mythiccraft.io/mythicmobs/Mobs/Options))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config/config-spawning.yml | [`Configuration.RandomSpawning.MaxGenerationTime`](https://wiki.mythiccraft.io/mythicmobs/Config/config-spawning) | `5` | `2` | Gives random spawning fewer milliseconds per tick; spawns slow down a little when the server is busy. | low |
| config/config-general.yml | [`Configuration.Features.RandomSpawning`](https://wiki.mythiccraft.io/mythicmobs/Config/config-general) | `true` | `false` | If you define no RandomSpawns, switch the whole feature off. | none |
| config/config-general.yml | [`Configuration.Packet.RespectClientParticleVisibility`](https://wiki.mythiccraft.io/mythicmobs/Config/config-general) | `false` | `true` | Sends fewer particles to players who chose Decreased (50%) or Minimal (10%) particles in their video settings. | low |
| config/config-general.yml | [`Configuration.Packet.ParticleTickBatchEnabled`](https://wiki.mythiccraft.io/mythicmobs/Config/config-general) | `true` | `true` | Keep it on; it bundles each player's particle packets for a tick into one bundle. | none |
| config/config-mobs.yml | [`Configuration.DefaultMobOptions.Despawn`](https://wiki.mythiccraft.io/mythicmobs/Config/config-mobs) | `true` | `true` | Keep mobs despawnable by default so they don't accumulate. | none |

**Tips**

- Leave the Clock values in config-general.yml alone; the file itself says changing them isn't recommended. ([source](https://wiki.mythiccraft.io/mythicmobs/Config/config-general))
- Give spawners CheckForPlayers: true (the default) and a sensible ActivationRange (40 blocks by default) so they idle when nobody is near. ([source](https://wiki.mythiccraft.io/mythicmobs/Spawners))

### Oraxen {#oraxen}

Status: maintained, supports up to 26.4, Folia supported ([source](https://github.com/oraxen/oraxen/releases)). [Docs](https://docs.oraxen.com/).

**What makes it lag**

- Custom blocks reuse vanilla backing blocks (types FULL, STRING, CHORUS and others), and Oraxen relies on switching off Paper block updates for them in paper-global.yml. ([source](https://docs.oraxen.com/usage/settings))
- Mechanics you don't use stay active until you disable them, and big textures or many model variations make the resource pack heavier; the FAQ lists both under performance. ([source](https://docs.oraxen.com/faq))
- Re-sending the resource pack in game can cause lag, as Oraxen's own default retry message warns. ([source](https://raw.githubusercontent.com/oraxen/oraxen/master/src/main/resources/settings.yml))
- Furniture that grows (evolution) is checked on a timer, every 200 ticks by default. ([source](https://raw.githubusercontent.com/oraxen/oraxen/master/src/main/resources/mechanics.yml))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| settings.yml | [`general.auto-update.paper-config`](https://docs.oraxen.com/usage/settings) | `true` | `true` | Keep it on so Oraxen keeps block updates for custom blocks disabled in paper-global.yml. | none |
| mechanics.yml | [`furniture.evolution_check_delay`](https://raw.githubusercontent.com/oraxen/oraxen/master/src/main/resources/mechanics.yml) | `200` | `400` | Checks growing furniture half as often; plants just grow in coarser steps. | low |
| settings.yml | [`pack.compression`](https://raw.githubusercontent.com/oraxen/oraxen/master/src/main/resources/settings.yml) | `BEST_COMPRESSION` | `BEST_COMPRESSION` | Keep the strongest zip compression so players download a smaller pack. | none |

**Tips**

- Disable every mechanic you don't use in settings.yml and mechanics.yml (each has an enabled flag), use texture atlases and sensible texture sizes, and limit model variations per item. ([source](https://docs.oraxen.com/faq))
- Oraxen is still actively released and supports Paper (and forks) and Folia from 1.20.1 to 26.4. ([source](https://raw.githubusercontent.com/oraxen/oraxen/master/README.md))

### squaremap {#squaremap}

Status: maintained, supports up to 26.3, Folia supported ([source](https://modrinth.com/plugin/squaremap/versions)). [Docs](https://github.com/jpenilla/squaremap/wiki).

**What makes it lag**

- Background rendering re-renders queued chunks on a timer, and worker counts default to a share of your CPU threads. ([source](https://github.com/jpenilla/squaremap/wiki/Default-config.yml))
- Some update triggers (block physics, chunk loads, player movement) fire extremely often and are off by default because they can be heavy. ([source](https://github.com/jpenilla/squaremap/wiki/Default-advanced.yml))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`world-settings.default.map.render.background.interval-seconds`](https://github.com/jpenilla/squaremap/wiki/Default-config.yml) | `15` | `30` | Checks the update queue half as often, spreading background render work out. | none |
| config.yml | [`world-settings.default.map.render.background.max-chunks-per-interval`](https://github.com/jpenilla/squaremap/wiki/Default-config.yml) | `2048` | `1024` | Caps how many queued chunks one background pass renders. | none |
| config.yml | [`world-settings.default.map.render.full.workers`](https://github.com/jpenilla/squaremap/wiki/Default-config.yml) | `default` | `2` | A fixed small worker count keeps full renders from competing with the server on small or shared hosts; 'default' uses about a quarter of the CPU threads. | none |
| advanced.yml | [`settings.event-listeners.BlockPhysicsEvent`](https://github.com/jpenilla/squaremap/wiki/Default-advanced.yml) | `false` | `false` | Keep it off; the file warns this event can fire thousands of times per second on a busy server. | none |

**Tips**

- Pregenerate the world first, then do a full render so the new chunks appear. ([source](https://github.com/pop4959/Chunky/wiki/Map-rendering))
- You can switch off the internal web server and host the web folder yourself, for example when you need SSL. ([source](https://github.com/jpenilla/squaremap/wiki/Internal-vs-External-Web-Server))

### ViaBackwards {#viabackwards}

Status: maintained, supports up to 26.4.1, Folia supported ([source](https://modrinth.com/plugin/viabackwards/versions)). [Docs](https://docs.viaversion.com/).

**Tips**

- ViaBackwards lets older clients join a newer server and needs ViaVersion; it has no performance settings, so only install it if you need older clients. ([source](https://raw.githubusercontent.com/ViaVersion/ViaBackwards/master/README.md))

### ViaRewind {#viarewind}

Status: maintained, supports up to 26.4, Folia supported ([source](https://modrinth.com/plugin/viarewind/versions)). [Docs](https://docs.viaversion.com/).

**Tips**

- ViaRewind adds 1.7 and 1.8 clients on top of ViaVersion and ViaBackwards (both required); it has no performance settings, so skip it if you don't need those clients. ([source](https://raw.githubusercontent.com/ViaVersion/ViaRewind/master/README.md))

### ViaVersion {#viaversion}

Status: maintained, supports up to 26.4, Folia supported ([source](https://modrinth.com/plugin/viaversion/versions)). [Docs](https://docs.viaversion.com/).

**What makes it lag**

- chunk-border-fix (off by default) raises network usage and lowers client FPS slightly. ([source](https://raw.githubusercontent.com/ViaVersion/ViaVersion/master/common/src/main/resources/assets/viaversion/config.yml))
- item-cache (on by default) runs a constant caching task so item handling doesn't lag the server out. ([source](https://raw.githubusercontent.com/ViaVersion/ViaVersion/master/common/src/main/resources/assets/viaversion/config.yml))

**Tips**

- ViaVersion has no real performance settings; nearly every option fixes a compatibility detail, so leave the defaults unless something looks wrong. ([source](https://raw.githubusercontent.com/ViaVersion/ViaVersion/master/common/src/main/resources/assets/viaversion/config.yml))
- The README says ViaVersion has its best performance and state accuracy on Paper servers. ([source](https://raw.githubusercontent.com/ViaVersion/ViaVersion/master/README.md))
- Install ViaBackwards only if clients older than the server must join, and ViaRewind only for 1.7 to 1.8 clients. ([source](https://raw.githubusercontent.com/ViaVersion/ViaVersion/master/README.md))
- The packet limiter is on by default (kicks above 800 packets/s, or above 200/s for 4 of 7 seconds); keep it as cheap spam protection. ([source](https://raw.githubusercontent.com/ViaVersion/ViaVersion/master/common/src/main/resources/assets/viaversion/config.yml))

### WorldGuard {#worldguard}

Status: maintained, supports up to 26.4.1, Folia supported ([source](https://modrinth.com/plugin/worldguard/versions)). [Docs](https://worldguard.enginehub.org/en/latest/).

**What makes it lag**

- Region flags that depend on movement (greeting, farewell, heal, feed and a few others) make WorldGuard follow every player move, which costs a little CPU per moving player. ([source](https://worldguard.enginehub.org/en/latest/config/))
- With regions.high-frequency-flags on, WorldGuard runs region checks for very frequent events like fire spread and liquid flow, which the docs say can hurt with many players and many regions. ([source](https://worldguard.enginehub.org/en/latest/config/))
- By default every hopper item transfer goes through region protection, which adds up on hopper-heavy servers. ([source](https://worldguard.enginehub.org/en/latest/config/))
- Region storage in MySQL is deprecated and the docs say it has major issues. ([source](https://worldguard.enginehub.org/en/latest/regions/storage/))

**Settings that help**

| File | Option | Default | Try | Why | Gameplay |
|---|---|---|---|---|---|
| config.yml | [`regions.high-frequency-flags`](https://worldguard.enginehub.org/en/latest/config/) | `false` | `false` | Leave it off unless you really need the fire-spread, water-flow or lava-flow flags, because it adds region checks to very frequent events. | none |
| config.yml | [`event-handling.ignore-hopper-item-move-events`](https://worldguard.enginehub.org/en/latest/config/) | `false` | `true` | Skips protection checks on hopper transfers for a small gain on hopper-heavy servers; the trade-off is that hoppers right next to a region border can pull items out of it. | low |
| config.yml | [`use-player-move-event`](https://worldguard.enginehub.org/en/latest/config/) | `true` | `false` | Turn it off only if you use none of the movement-based flags (greeting, farewell, heal, feed and similar), since they stop working without it. | high |
| config.yml | [`summary-on-start`](https://worldguard.enginehub.org/en/latest/config/) | `true` | `false` | Only removes a noisy per-world summary at startup; the docs suggest disabling it when you have many worlds. | none |

**Tips**

- Keep regions in the default YAML storage; WorldGuard's own docs advise never using SQL for regions and say SQL support will be removed. ([source](https://worldguard.enginehub.org/en/latest/regions/storage/))
- WorldGuard depends on the Bukkit version of WorldEdit, so a WorldEdit-compatible plugin must be installed alongside it. ([source](https://worldguard.enginehub.org/en/latest/install/))
- FastAsyncWorldEdit can take WorldEdit's place, because its plugin.yml declares that it provides WorldEdit. ([source](https://raw.githubusercontent.com/IntellectualSites/FastAsyncWorldEdit/main/worldedit-bukkit/src/main/resources/plugin.yml))
- FAWE is a WorldEdit fork that its authors describe as much faster and lighter on memory, and other plugins that use the WorldEdit API benefit from it too. ([source](https://raw.githubusercontent.com/IntellectualSites/FastAsyncWorldEdit/main/README.md))
- Plain WorldEdit ships with no cap on blocks changed per edit (limits.max-blocks-changed.default is -1), so consider setting a limit for non-admin players. ([source](https://raw.githubusercontent.com/EngineHub/WorldEdit/master/worldedit-bukkit/src/main/resources/defaults/config.yml))
<!-- /plugins -->

## Not on the list?

Open an [issue](https://github.com/Claniel/minecraft-server-optimization/issues/new/choose) with the plugin name and a link to its docs or default config, or send a pull request that edits `data/plugin-profiles.json`. Every entry needs a source link.

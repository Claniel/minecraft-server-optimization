---
title: "paper-global.yml optimization: chunk loading, chunk system threads and spark"
h1: "paper-global.yml"
nav: "paper-global.yml"
description: "paper-global.yml options for Minecraft server performance: chunk send and generate rates, chunk system threads, packet limiter, watchdog and the built in spark profiler."
about: ["paper-global.yml", "Paper configuration", "chunk loading"]
faq:
  - q: "Should I change chunk-system worker-threads?"
    a: "Usually not. The default of -1 lets Paper pick a number based on your CPU. Raise it only if you pregenerate with spare cores and nothing else runs on the machine, and lower it if Paper shares the CPU with other servers."
  - q: "Is spark already included in Paper?"
    a: "Yes. Paper bundles spark since 1.21, and spark.enabled in paper-global.yml is true by default. You do not need to install the spark plugin to run /spark profiler."
---

`config/paper-global.yml` holds the settings that apply to the whole Paper server instead of a single world ([PaperMC docs](https://docs.papermc.io/paper/reference/global-configuration/)). Purpur, Leaf and other Paper forks read it too. Most of the file is about networking, security and fixes. Only a few options change performance, and the defaults are good for nearly everyone.

## Chunk loading

```yaml
chunk-loading-basic:
  player-max-chunk-generate-rate: -1.0
  player-max-chunk-load-rate: 100.0
  player-max-chunk-send-rate: 75.0
```

These are per player limits in chunks per second. `-1` means no limit. They matter when players explore: every new chunk a player walks into has to be generated, which is the most expensive thing a server does. A low generate rate protects the server but makes the world appear slowly in front of fast players with elytra. The better fix is to [pregenerate](../pregeneration.md) the area players use, so generation never happens during play.

## Chunk system threads

```yaml
chunk-system:
  io-threads: -1
  worker-threads: -1
```

Paper loads and generates chunks on worker threads, not on the main thread. `-1` lets Paper choose. If the server shares its CPU with other servers in a panel, pinning cores in the panel does more than changing these numbers ([PaperMC troubleshooting](https://docs.papermc.io/paper/basic-troubleshooting/)).

## spark

```yaml
spark:
  enabled: true
  enable-immediately: false
```

Paper ships spark built in ([PaperMC profiling docs](https://docs.papermc.io/paper/profiling/)). Keep it enabled; it costs nothing until you start a profile, and it is how you find out what is actually slow. See [Using spark](../spark.md).

## Watchdog and packet limiter

- `watchdog.early-warning-every` and `early-warning-delay` control when Paper starts printing thread dumps for a stuck tick. They do not make the server faster, but the dumps tell you where the main thread hangs.
- `packet-limiter` kicks clients that send too many packets. The default protects the server against simple packet spam; leave it on.

## All options in this file that matter

<!-- settings:config/paper-global.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`chunk-loading-basic.player-max-chunk-send-rate`](#chunk-send-rate) | `75.0` | keep the default; lower only to save upload bandwidth | not measured | low |
| [`chunk-loading-basic.player-max-chunk-generate-rate`](#chunk-generate-rate) | `-1.0` | -1; pregenerate the world instead of capping | not measured | medium |
| [`chunk-system.worker-threads`](#chunk-system-worker-threads) | `-1` | -1 (automatic) | not measured | none |
<!-- /settings -->

<!-- details:config/paper-global.yml -->
### `chunk-loading-basic.player-max-chunk-send-rate` {#chunk-send-rate}

Chunks per second sent to each player.

- **Default:** `75.0` (26.3, 1.21.11), read from fresh servers
- **Try:** keep the default; lower only to save upload bandwidth
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/global-configuration/)

### `chunk-loading-basic.player-max-chunk-generate-rate` {#chunk-generate-rate}

Caps how many new chunks per second each player may cause to generate. A cap makes exploring players see missing terrain.

- **Default:** `-1.0` (26.3, 1.21.11), read from fresh servers
- **Try:** -1; pregenerate the world instead of capping
- **Changes gameplay:** medium
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/global-configuration/)

### `chunk-system.worker-threads` {#chunk-system-worker-threads}

Threads for chunk generation and loading. Automatic sizing is right for almost everyone.

- **Default:** `-1` (26.3, 1.21.11), read from fresh servers
- **Try:** -1 (automatic)
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [PaperMC docs](https://docs.papermc.io/paper/reference/global-configuration/)
<!-- /details -->

## Per player chunk settings in practice

Paper's docs describe `chunk-loading-advanced.auto-config-send-distance: true` as the option that respects the client's own view distance when sending chunks, so players with a small client view distance get fewer chunks. Leave it on.

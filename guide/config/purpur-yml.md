---
title: "purpur.yml optimization: villager lobotomize, search radius and lag settings"
h1: "purpur.yml"
nav: "purpur.yml"
description: "purpur.yml options that reduce Minecraft server lag on Purpur and Leaf: villager lobotomize, villager search radius, dolphin treasure search and AFK entity ticking."
about: ["purpur.yml", "Purpur", "villager lobotomize"]
faq:
  - q: "What does villager lobotomize do in Purpur?"
    a: "Villagers that cannot move, for example in a one block trading cell, stop running most of their AI. They keep their trades. It is off by default and is set under world-settings.default.mobs.villager.lobotomize."
  - q: "Do I still need the Paper settings when I use Purpur?"
    a: "Yes. Purpur is a fork of Paper, so it reads paper-global.yml, paper-world-defaults.yml, spigot.yml and bukkit.yml exactly like Paper does. purpur.yml only adds extra options on top."
---

[Purpur](https://purpurmc.org/) is a fork of Paper that adds hundreds of gameplay options. It keeps every Paper config file, and adds `purpur.yml` in the server root ([Purpur docs](https://purpurmc.org/docs/purpur/configuration/)). [Leaf](leaf-yml.md) is built on Purpur, so this page applies to Leaf too.

Most of `purpur.yml` is gameplay (rideable mobs, custom mechanics). A few options exist mainly to save tick time. The paths and defaults below were read from Purpur's own source for 26.3 ([PurpurWorldConfig.java](https://github.com/PurpurMC/Purpur/blob/ver/26.3/purpur-server/src/main/java/org/purpurmc/purpur/PurpurWorldConfig.java)) and from fresh servers in our benchmark runs.

## Villagers

Villagers are often the most expensive entity on a survival server. They look for beds and job sites, plan paths, gossip and panic. Purpur gives you two direct levers:

```yaml
world-settings:
  default:
    mobs:
      villager:
        lobotomize:
          enabled: true
          check-interval: 100
        search-radius:
          acquire-poi: 16
          nearest-bed-sensor: 16
```

**Lobotomize** stops most AI for villagers that cannot move, which is exactly what trading halls are made of. Trading keeps working. The villager is checked again every `check-interval` ticks, so if you free it, it comes back to life. `wait-until-trade-locked: true` only lobotomizes villagers whose trades are locked in.

**Search radius** shrinks how far villagers look for points of interest (job sites) and beds. The default is 48 blocks. A smaller radius means cheaper searches, but villagers in sprawling villages may fail to find a bed.

## Other lag related options

- `mobs.dolphin.disable-treasure-searching: true` stops dolphins from looking for buried treasure for the player.
- `mobs.zombie.aggressive-towards-villager-when-lagging: false` stops zombies from hunting villagers while the server is under `settings.lagging-threshold` TPS (19.0 by default).
- `gameplay-mechanics.player.idle-timeout.tick-nearby-entities: false` stops ticking entities near players who are AFK. This kills AFK farms, so it is a rules decision for your server, not a free win.
- `settings.use-alternate-keepalive: true` helps players on bad connections avoid time out kicks. It does nothing for tick time.

## All options in this file that matter

<!-- settings:purpur.yml -->
| Option | Default | Try | Measured effect | Changes gameplay? |
|---|---|---|---|---|
| [`world-settings.default.mobs.villager.lobotomize.enabled`](#purpur-villager-lobotomize) | `false` | true on servers with trading halls | not measured | low |
| [`world-settings.default.mobs.villager.search-radius.acquire-poi`](#purpur-villager-search-radius) | `48` | 16 to 32 | not measured | low |
| [`world-settings.default.mobs.dolphin.disable-treasure-searching`](#purpur-dolphin-treasure) | `false` | true | not measured | low |
| [`world-settings.default.mobs.zombie.aggressive-towards-villager-when-lagging`](#purpur-zombie-aggressive-lagging) | `true` | false | not measured | low |
| [`world-settings.default.gameplay-mechanics.player.idle-timeout.tick-nearby-entities`](#purpur-idle-tick-nearby) | `true` | false only if AFK farming is not allowed | not measured | high |
| [`settings.use-alternate-keepalive`](#purpur-alternate-keepalive) | `false` | true if players with unstable connections time out | not measured | none |
<!-- /settings -->

<!-- details:purpur.yml -->
### `world-settings.default.mobs.villager.lobotomize.enabled` {#purpur-villager-lobotomize}

Villagers that cannot move (stuck in a trading cell) stop running most of their AI. Trading still works.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true on servers with trading halls
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Purpur docs](https://purpurmc.org/docs/purpur/configuration/), [Purpur source](https://github.com/PurpurMC/Purpur/blob/ver/26.3/purpur-server/src/main/java/org/purpurmc/purpur/PurpurWorldConfig.java)

### `world-settings.default.mobs.villager.search-radius.acquire-poi` {#purpur-villager-search-radius}

How far villagers search for job sites and beds. Smaller radius, cheaper searches.

- **Default:** `48` (26.3, 1.21.11), read from fresh servers
- **Try:** 16 to 32
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Purpur docs](https://purpurmc.org/docs/purpur/configuration/), [Purpur source](https://github.com/PurpurMC/Purpur/blob/ver/26.3/purpur-server/src/main/java/org/purpurmc/purpur/PurpurWorldConfig.java)

### `world-settings.default.mobs.dolphin.disable-treasure-searching` {#purpur-dolphin-treasure}

Dolphins stop leading players to treasure, a search that can hit unloaded chunks.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Purpur docs](https://purpurmc.org/docs/purpur/configuration/)

### `world-settings.default.mobs.zombie.aggressive-towards-villager-when-lagging` {#purpur-zombie-aggressive-lagging}

When the server is below the lagging threshold, zombies stop hunting villagers (a long path search).

- **Default:** `true` (26.3, 1.21.11), read from fresh servers
- **Try:** false
- **Changes gameplay:** low
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Purpur docs](https://purpurmc.org/docs/purpur/configuration/)

### `world-settings.default.gameplay-mechanics.player.idle-timeout.tick-nearby-entities` {#purpur-idle-tick-nearby}

When false, entities near AFK players do not tick. Stops AFK farms, which is a rule decision more than a tuning one.

- **Default:** `true` (26.3, 1.21.11), read from fresh servers
- **Try:** false only if AFK farming is not allowed
- **Changes gameplay:** high
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Purpur docs](https://purpurmc.org/docs/purpur/configuration/)

### `settings.use-alternate-keepalive` {#purpur-alternate-keepalive}

Sends a keepalive every second and only kicks after 30 seconds without any answer. Helps players on bad connections, not the tick time.

- **Default:** `false` (26.3, 1.21.11), read from fresh servers
- **Try:** true if players with unstable connections time out
- **Changes gameplay:** none
- **Measured:** not benchmarked; the advice comes from the sources below.
- **Sources:** [Purpur docs](https://purpurmc.org/docs/purpur/configuration/)
<!-- /details -->

## Measured

Purpur as a whole is part of the [server software comparison](../benchmarks.md#server-software), run with its default settings. The Purpur only options on this page are not benchmarked separately yet; our villager pens are where a lobotomize test would go, and that is planned.

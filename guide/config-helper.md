---
title: "Minecraft server config generator: Paper, Purpur, Spigot and Leaf settings for your server"
h1: "Config helper"
nav: "Config helper"
description: "Free Minecraft server config generator: pick software, version, players and playstyle, paste /plugins, get bukkit.yml, spigot.yml and Paper snippets with reasons."
schema: ["WebApplication"]
scripts: ["advice.js", "helper.js"]
toc: false
about: ["Minecraft server config generator", "paper-world-defaults.yml", "spigot.yml"]
faq:
  - q: "Does the config helper send my plugin list anywhere?"
    a: "No. Everything runs in your browser. The page loads two JSON files from this site and nothing else: no trackers, no analytics, no third party scripts."
  - q: "Can I paste the snippets over my existing config files?"
    a: "Merge them by hand. Each snippet contains only the keys to change, nested the way the file nests them. Find each key in your file and change its value; do not replace the whole file, or you lose every other setting."
---

Pick your server below. The helper picks values from [our recommendations](https://github.com/Claniel/minecraft-server-optimization/blob/main/data/recommendations.json), shows only the keys that differ from the defaults, and tells you why and what our benchmarks measured for each one. Everything runs in your browser.

<form class="tool" id="helper" autocomplete="off" markdown="0">
  <div class="row">
    <div>
      <label for="h-software">Server software</label>
      <select id="h-software" name="software">
        <option value="paper" selected>Paper</option>
        <option value="purpur">Purpur</option>
        <option value="leaf">Leaf</option>
        <option value="spigot">Spigot</option>
      </select>
    </div>
    <div>
      <label for="h-version">Minecraft version</label>
      <select id="h-version" name="version">
        <option value="26" selected>26.x (Java 25)</option>
        <option value="1.21">1.21.x (Java 21)</option>
      </select>
    </div>
    <div>
      <label for="h-players">Players online at peak</label>
      <input id="h-players" name="players" type="number" min="1" max="1000" value="20">
    </div>
    <div>
      <label for="h-ram">Memory for the server (GB)</label>
      <input id="h-ram" name="ram" type="number" min="1" max="512" step="1" value="8">
      <span class="hint">Used for the JVM flags link below.</span>
    </div>
  </div>
  <fieldset>
    <legend>Playstyle</legend>
    <div class="chips" role="radiogroup">
      <label><input type="radio" name="playstyle" value="survival" checked> Survival with friends</label>
      <label><input type="radio" name="playstyle" value="smp"> Public SMP</label>
      <label><input type="radio" name="playstyle" value="minigames"> Minigames or lobby</label>
      <label><input type="radio" name="playstyle" value="farms"> Technical, farm heavy</label>
    </div>
  </fieldset>
  <div>
    <label for="h-plugins">Your plugins <span class="hint">Paste the output of /plugins, or one name per line. Optional.</span></label>
    <textarea id="h-plugins" name="plugins" placeholder="Paper Plugins (2): LuckPerms, WorldGuard&#10;Bukkit Plugins (3): CoreProtect, EssentialsX, Dynmap"></textarea>
  </div>
  <div class="output" id="h-out" aria-live="polite"><p>Loading the recommendations...</p></div>
</form>

## How the values are chosen

- Settings with a **players** rule (such as view distance) use your player count.
- Settings with a **playstyle** rule use your choice above. A farm heavy server keeps villagers working at a distance, keeps vanilla redstone and keeps the collision limit low for crowded pens.
- Settings that **change gameplay a lot**, such as hopper speed or spawner mob AI, are never suggested here. Read their pages and decide yourself.
- Each line shows the **measured effect** once the benchmark has run, with a link to the full results.

The helper uses the same data that tools can download: [recommendations.json](https://github.com/Claniel/minecraft-server-optimization/blob/main/data/recommendations.json) and [plugin-profiles.json](https://github.com/Claniel/minecraft-server-optimization/blob/main/data/plugin-profiles.json).

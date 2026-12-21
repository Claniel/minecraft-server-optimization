/* Pure logic for the config helper and the JVM flags calculator.
   No DOM access here, so the same file runs in the browser and in node tests. */
(function (root) {
  "use strict";

  var SOFTWARE_FILES = {
    spigot: ["server.properties", "bukkit.yml", "spigot.yml"],
    paper: ["server.properties", "bukkit.yml", "spigot.yml", "config/paper-global.yml", "config/paper-world-defaults.yml"],
    purpur: ["server.properties", "bukkit.yml", "spigot.yml", "config/paper-global.yml", "config/paper-world-defaults.yml", "purpur.yml"],
    leaf: ["server.properties", "bukkit.yml", "spigot.yml", "config/paper-global.yml", "config/paper-world-defaults.yml", "purpur.yml", "config/leaf-global.yml"]
  };

  function same(a, b) {
    return JSON.stringify(a) === JSON.stringify(b);
  }

  /* Pick the value for one setting from the inputs: players first, then playstyle, then the general suggestion. */
  function pickValue(setting, input) {
    if (setting.by_players && typeof input.players === "number") {
      for (var i = 0; i < setting.by_players.length; i++) {
        if (input.players <= setting.by_players[i].max) return setting.by_players[i].value;
      }
    }
    if (setting.by_playstyle && Object.prototype.hasOwnProperty.call(setting.by_playstyle, input.playstyle)) {
      return setting.by_playstyle[input.playstyle];
    }
    return setting.recommended ? setting.recommended.value : undefined;
  }

  function headline(setting, version) {
    var best = null;
    (setting.measured || []).forEach(function (m) {
      if (m.metric !== "mspt_mean" && m.metric !== "main_cpu_ms_per_tick") return;
      if (version && m.minecraft.indexOf(version) !== 0) return;
      if (!best || (m.verdict !== "within noise" && best.verdict === "within noise")) best = m;
    });
    return best;
  }

  /* Build the list of changes for a server. Only settings whose suggested value differs from the default are listed. */
  function buildChanges(recs, input) {
    var files = SOFTWARE_FILES[input.software] || SOFTWARE_FILES.paper;
    var out = [];
    recs.settings.forEach(function (s) {
      if (files.indexOf(s.file) < 0 || s.software.indexOf(input.software) < 0) return;
      if (s.gameplay_impact === "high") return;
      var value = pickValue(s, input);
      if (value === undefined || value === null || same(value, s["default"])) return;
      if (input.skip && input.skip.indexOf(s.id) >= 0) return;
      out.push({ id: s.id, file: s.file, path: s.path, value: value, from: s["default"], setting: s,
                 measured: headline(s, input.version) });
    });
    return out;
  }

  function scalar(v) {
    if (typeof v === "boolean") return v ? "true" : "false";
    if (typeof v === "number") return String(v);
    var str = String(v);
    return /^[A-Za-z0-9_.\-]+$/.test(str) ? str : JSON.stringify(str);
  }

  /* Render the changes for one YAML file as nested YAML with a comment above each changed key. */
  function toYaml(changes) {
    var tree = {};
    changes.forEach(function (c) {
      var parts = c.path.split(".");
      var node = tree;
      for (var i = 0; i < parts.length - 1; i++) {
        node[parts[i]] = node[parts[i]] || { __kids: {} };
        node = node[parts[i]].__kids;
      }
      node[parts[parts.length - 1]] = { __leaf: c };
    });
    var lines = [];
    function walk(node, depth) {
      Object.keys(node).forEach(function (key) {
        var pad = new Array(depth + 1).join("  ");
        var entry = node[key];
        if (entry.__leaf) {
          var c = entry.__leaf;
          lines.push(pad + "# " + c.setting.summary.split(". ")[0].replace(/\.$/, "") + " (default " + describe(c.from) + ")");
          if (c.value && typeof c.value === "object") {
            lines.push(pad + key + ":");
            Object.keys(c.value).forEach(function (k) {
              lines.push(pad + "  " + k + ": " + scalar(c.value[k]));
            });
          } else {
            lines.push(pad + key + ": " + scalar(c.value));
          }
        } else {
          lines.push(pad + key + ":");
          walk(entry.__kids, depth + 1);
        }
      });
    }
    walk(tree, 0);
    return lines.join("\n");
  }

  function toProperties(changes) {
    return changes.map(function (c) {
      return "# " + c.setting.summary.split(". ")[0].replace(/\.$/, "") + " (default " + describe(c.from) + ")\n" +
        c.path + "=" + scalar(c.value);
    }).join("\n");
  }

  function describe(v) {
    if (v && typeof v === "object") {
      return Object.keys(v).map(function (k) { return k + " " + scalar(v[k]); }).join(", ");
    }
    return scalar(v);
  }

  function snippets(changes) {
    var byFile = {};
    changes.forEach(function (c) { (byFile[c.file] = byFile[c.file] || []).push(c); });
    return Object.keys(byFile).map(function (file) {
      var list = byFile[file];
      return { file: file, changes: list, text: file === "server.properties" ? toProperties(list) : toYaml(list) };
    });
  }

  /* Match a pasted /plugins list (or one plugin name per line) against the plugin profiles. */
  function parsePluginList(text) {
    var names = [];
    String(text || "").replace(/\u00a7./g, "").split(/\r?\n/).forEach(function (line) {
      // "Server Plugins (5):", "Bukkit Plugins:", "Paper Plugins (2): A, B" lose their header.
      line = line.replace(/^.*plugins\s*(\(\d+\))?\s*:/i, "");
      line.split(",").forEach(function (name) {
        name = name.replace(/^[\s\-*>\u2022]+/, "").replace(/[\s*]+$/, "").replace(/\s+\(?v?\d[\w.\-+]*\)?$/, "").trim();
        if (name) names.push(name);
      });
    });
    return names;
  }

  function matchPlugins(text, profiles) {
    var names = parsePluginList(text);
    var index = {};
    profiles.plugins.forEach(function (p) {
      p.jar_names.forEach(function (n) { index[n.toLowerCase()] = p; });
    });
    var found = [], unknown = [], seen = {};
    names.forEach(function (n) {
      var p = index[n.toLowerCase()];
      if (p) {
        if (!seen[p.id]) { seen[p.id] = true; found.push(p); }
      } else if (unknown.indexOf(n) < 0) {
        unknown.push(n);
      }
    });
    return { found: found, unknown: unknown };
  }

  /* ---------------------------------------------------------------- JVM flags */

  var AIKAR_26 = ["-XX:+UseG1GC", "-XX:+UnlockExperimentalVMOptions", "-XX:+DisableExplicitGC", "-XX:+AlwaysPreTouch",
    "-XX:G1NewSizePercent=30", "-XX:G1MaxNewSizePercent=40", "-XX:G1HeapRegionSize=8M", "-XX:G1ReservePercent=20",
    "-XX:G1MixedGCCountTarget=4", "-XX:InitiatingHeapOccupancyPercent=15", "-XX:G1MixedGCLiveThresholdPercent=90",
    "-XX:G1RSetUpdatingPauseTimePercent=5", "-XX:SurvivorRatio=32", "-XX:+PerfDisableSharedMem",
    "-XX:MaxTenuringThreshold=1", "-XX:+UseCompactObjectHeaders"];
  var AIKAR_21 = ["-XX:+UseG1GC", "-XX:+ParallelRefProcEnabled", "-XX:MaxGCPauseMillis=200", "-XX:+UnlockExperimentalVMOptions",
    "-XX:+DisableExplicitGC", "-XX:+AlwaysPreTouch", "-XX:G1NewSizePercent=30", "-XX:G1MaxNewSizePercent=40",
    "-XX:G1HeapRegionSize=8M", "-XX:G1ReservePercent=20", "-XX:G1HeapWastePercent=5", "-XX:G1MixedGCCountTarget=4",
    "-XX:InitiatingHeapOccupancyPercent=15", "-XX:G1MixedGCLiveThresholdPercent=90", "-XX:G1RSetUpdatingPauseTimePercent=5",
    "-XX:SurvivorRatio=32", "-XX:+PerfDisableSharedMem", "-XX:MaxTenuringThreshold=1"];
  var LARGE_HEAP = { "G1NewSizePercent": "40", "G1MaxNewSizePercent": "50", "G1HeapRegionSize": "16M",
    "G1ReservePercent": "15", "InitiatingHeapOccupancyPercent": "20" };

  /* Fallback until the benchmark has measured it: resident memory above the heap, in MB. */
  var DEFAULT_OVERHEAD_MB = 800;

  function heapPlan(opts) {
    var totalMb = Math.round(opts.memoryGb * 1024);
    var overhead = opts.overheadMb || DEFAULT_OVERHEAD_MB;
    var reserve;
    if (opts.where === "machine") {
      reserve = Math.max(1024, Math.round(totalMb * 0.1));
    } else {
      reserve = Math.max(256, Math.round(totalMb * 0.05));
    }
    var heap = totalMb - overhead - reserve;
    heap = Math.floor(heap / 256) * 256;
    var notes = [];
    if (heap < 1024) {
      heap = Math.max(512, Math.floor((totalMb * 0.5) / 256) * 256);
      notes.push("tiny");
    }
    return { heapMb: heap, overheadMb: overhead, reserveMb: reserve, totalMb: totalMb, notes: notes,
             paperRuleMb: totalMb - (totalMb <= 4096 ? 1000 : 1500) };
  }

  function heapArg(mb) {
    return mb % 1024 === 0 ? (mb / 1024) + "G" : mb + "M";
  }

  function jvmFlags(opts) {
    var plan = heapPlan(opts);
    var flags = [];
    var notes = plan.notes.slice();
    var h = heapArg(plan.heapMb);
    var java = opts.java || 25;
    if (opts.style === "aikar") {
      flags = (java >= 25 ? AIKAR_26 : AIKAR_21).slice();
      if (plan.heapMb > 12 * 1024) {
        flags = flags.map(function (f) {
          var m = /^-XX:([A-Za-z0-9]+)=(.*)$/.exec(f);
          return m && LARGE_HEAP[m[1]] ? "-XX:" + m[1] + "=" + LARGE_HEAP[m[1]] : f;
        });
        notes.push("large-heap");
      }
    } else if (opts.style === "zgc") {
      flags = ["-XX:+UseZGC", "-XX:+AlwaysPreTouch"];
      if (java < 23) flags.splice(1, 0, "-XX:+ZGenerational");
      if (java >= 25) flags.push("-XX:+UseCompactObjectHeaders");
      if ((opts.cpus || 4) < 4) notes.push("zgc-few-cores");
    } else {
      if ((opts.cpus || 4) < 2) {
        flags = ["-XX:+UseG1GC"];
        notes.push("serial");
      }
    }
    if (opts.shared) {
      flags = flags.filter(function (f) { return f !== "-XX:+AlwaysPreTouch"; });
      notes.push("shared");
    }
    var xms = opts.shared && opts.style !== "aikar" ? heapArg(Math.max(512, Math.floor(plan.heapMb / 2 / 256) * 256)) : h;
    var args = ["-Xms" + xms, "-Xmx" + h].concat(flags);
    var jar = opts.jar || "server.jar";
    var line = "java " + args.join(" ") + " -jar " + jar + " --nogui";
    function wrapped(cont, nl) {
      var rows = [], i;
      for (i = 0; i < args.length; i += 3) rows.push("  " + args.slice(i, i + 3).join(" ") + " " + cont);
      return "java " + cont + nl + rows.join(nl) + nl + "  -jar " + jar + " --nogui";
    }
    return { plan: plan, args: args, line: line, notes: notes,
             sh: "#!/bin/sh\n# Start script for a Minecraft server. Heap " + h + ".\ncd \"$(dirname \"$0\")\"\nexec " + wrapped("\\", "\n") + "\n",
             bat: "@echo off\r\nrem Start script for a Minecraft server. Heap " + h + ".\r\n" + wrapped("^", "\r\n") + "\r\npause\r\n" };
  }

  var api = { buildChanges: buildChanges, snippets: snippets, pickValue: pickValue, parsePluginList: parsePluginList,
              matchPlugins: matchPlugins, heapPlan: heapPlan, jvmFlags: jvmFlags, heapArg: heapArg,
              SOFTWARE_FILES: SOFTWARE_FILES, DEFAULT_OVERHEAD_MB: DEFAULT_OVERHEAD_MB };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.McoptAdvice = api;
})(this);

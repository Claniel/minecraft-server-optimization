"use strict";
const test = require("node:test");
const assert = require("node:assert");
const path = require("node:path");
const fs = require("node:fs");
const A = require("../../site/assets/advice.js");

const root = path.join(__dirname, "..", "..");
const recs = JSON.parse(fs.readFileSync(path.join(root, "data", "recommendations.json"), "utf8"));
const profiles = JSON.parse(fs.readFileSync(path.join(root, "data", "plugin-profiles.json"), "utf8"));

test("only settings that differ from the default are suggested", () => {
  const changes = A.buildChanges(recs, { software: "paper", version: "26", players: 20, playstyle: "survival" });
  assert.ok(changes.length > 5);
  for (const c of changes) assert.notDeepStrictEqual(c.value, c.from, c.id);
  assert.ok(changes.some((c) => c.id === "spawn-limits-monsters" && c.value === 50));
  assert.ok(!changes.some((c) => c.id === "simulation-distance"), "the measured advice keeps the default");
});

test("player count rule picks the view distance", () => {
  const few = A.buildChanges(recs, { software: "paper", players: 10, playstyle: "survival" });
  const many = A.buildChanges(recs, { software: "paper", players: 200, playstyle: "survival" });
  assert.ok(!few.some((c) => c.id === "view-distance"), "10 is already the default for small servers");
  assert.strictEqual(many.find((c) => c.id === "view-distance").value, 6);
});

test("spigot gets no paper or purpur files", () => {
  const files = new Set(A.buildChanges(recs, { software: "spigot", players: 50, playstyle: "smp" }).map((c) => c.file));
  assert.deepStrictEqual([...files].sort(), ["bukkit.yml", "server.properties", "spigot.yml"]);
});

test("high gameplay impact settings are never suggested", () => {
  for (const sw of ["paper", "purpur", "leaf"]) {
    for (const ps of ["survival", "smp", "minigames", "farms"]) {
      const ids = A.buildChanges(recs, { software: sw, players: 50, playstyle: ps }).map((c) => c.setting.gameplay_impact);
      assert.ok(!ids.includes("high"));
    }
  }
});

test("farm servers keep vanilla redstone", () => {
  const changes = A.buildChanges(recs, { software: "paper", players: 20, playstyle: "farms" });
  assert.ok(!changes.some((c) => c.id === "redstone-implementation"));
});

test("yaml snippets nest by path", () => {
  const groups = A.snippets(A.buildChanges(recs, { software: "paper", players: 50, playstyle: "survival" }));
  const spigot = groups.find((g) => g.file === "spigot.yml");
  assert.match(spigot.text, /^world-settings:\n  default:\n    entity-activation-range:\n/m);
  const props = groups.find((g) => g.file === "server.properties");
  assert.match(props.text, /^view-distance=8$/m);
  const world = groups.find((g) => g.file === "config/paper-world-defaults.yml");
  assert.match(world.text, /^  # Caps how many entities .*\n  entity-per-chunk-save-limit:\n    arrow: 16$/m);
});

test("plugin list from /plugins output", () => {
  const text = "\u00a7fServer Plugins (5):\n\u00a76Bukkit Plugins:\n - CoreProtect, Essentials, dynmap\n\u00a76Paper Plugins:\n - LuckPerms, SomethingElse";
  const r = A.matchPlugins(text, profiles);
  assert.deepStrictEqual(r.found.map((p) => p.id).sort(), ["coreprotect", "dynmap", "essentialsx", "luckperms"]);
  assert.deepStrictEqual(r.unknown, ["SomethingElse"]);
});

test("plugin list one per line, case does not matter", () => {
  const r = A.matchPlugins("worldguard\nCHUNKY 1.5.123\n- BlueMap\n", profiles);
  assert.deepStrictEqual(r.found.map((p) => p.id).sort(), ["bluemap", "chunky", "worldguard"]);
  assert.deepStrictEqual(r.unknown, []);
});

test("heap leaves room for the JVM and the system", () => {
  for (const gb of [2, 4, 6, 8, 12, 16, 24, 32, 48, 64]) {
    for (const where of ["container", "machine"]) {
      const p = A.heapPlan({ memoryGb: gb, where, overheadMb: 700 });
      assert.ok(p.heapMb >= 512, `${gb} ${where}`);
      assert.ok(p.heapMb + 700 <= gb * 1024 || p.notes.includes("tiny"), `${gb} ${where}`);
      assert.strictEqual(p.heapMb % 256, 0);
    }
  }
});

test("aikar flags match paper's list and switch for large heaps", () => {
  const small = A.jvmFlags({ memoryGb: 8, where: "container", java: 25, style: "aikar" });
  assert.ok(small.args.includes("-XX:G1HeapRegionSize=8M"));
  assert.ok(small.args.includes("-XX:+UseCompactObjectHeaders"));
  assert.strictEqual(small.args[0].replace("-Xms", ""), small.args[1].replace("-Xmx", ""));
  const big = A.jvmFlags({ memoryGb: 32, where: "machine", java: 25, style: "aikar" });
  assert.ok(big.args.includes("-XX:G1HeapRegionSize=16M"));
  assert.ok(big.args.includes("-XX:G1NewSizePercent=40"));
  assert.ok(big.notes.includes("large-heap"));
  const j21 = A.jvmFlags({ memoryGb: 8, where: "container", java: 21, style: "aikar" });
  assert.ok(!j21.args.includes("-XX:+UseCompactObjectHeaders"));
  assert.ok(j21.args.includes("-XX:MaxGCPauseMillis=200"));
});

test("zgc and defaults", () => {
  const z21 = A.jvmFlags({ memoryGb: 16, where: "machine", java: 21, style: "zgc" });
  assert.ok(z21.args.includes("-XX:+ZGenerational"));
  const z25 = A.jvmFlags({ memoryGb: 16, where: "machine", java: 25, style: "zgc" });
  assert.ok(!z25.args.includes("-XX:+ZGenerational"));
  const d = A.jvmFlags({ memoryGb: 4, where: "container", java: 25, style: "defaults", cpus: 1 });
  assert.ok(d.args.includes("-XX:+UseG1GC"));
  assert.ok(d.notes.includes("serial"));
});

test("shared hosts drop AlwaysPreTouch and scripts are well formed", () => {
  const r = A.jvmFlags({ memoryGb: 6, where: "container", java: 25, style: "aikar", shared: true, jar: "paper.jar" });
  assert.ok(!r.args.includes("-XX:+AlwaysPreTouch"));
  assert.match(r.sh, /^#!\/bin\/sh\n/);
  assert.match(r.sh, /exec java \\\n(  .* \\\n)+  -jar paper\.jar --nogui\n$/);
  assert.ok(!/AlwaysPreTouch/.test(r.sh));
  assert.match(r.line, /^java -Xms\S+ -Xmx\S+ .* -jar paper\.jar --nogui$/);
  assert.match(r.bat, /\r\npause\r\n$/);
});

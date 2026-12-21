/* JVM flags calculator UI. Logic lives in advice.js. */
(function () {
  "use strict";
  var form = document.getElementById("jvm");
  if (!form || !window.McoptAdvice) return;
  var A = window.McoptAdvice;
  var base = new URL("..", document.currentScript ? document.currentScript.src : location.href).href;
  var out = document.getElementById("j-out");
  var measured = {};
  var measuredDate = null;
  var VARIANT = { aikar: "recommended", defaults: "defaults", zgc: "zgc" };

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function mb(x) {
    return x >= 1024 ? (Math.round(x / 102.4) / 10) + " GB" : Math.round(x) + " MB";
  }

  function fromHash() {
    var h = new URLSearchParams(location.hash.slice(1));
    if (h.get("gb")) {
      var gb = h.get("gb");
      var radio = form.querySelector('input[name="gb"][value="' + gb + '"]');
      if (radio) radio.checked = true;
    }
    if (h.get("java")) form.java.value = h.get("java");
  }

  var NOTES = {
    "tiny": "This is very little memory for a Minecraft server. The heap was set to half of it; expect lag with more than a few players.",
    "large-heap": "Heap above 12 GB: using the G1 values Aikar published for large heaps. Our benchmark does not test heaps this large.",
    "zgc-few-cores": "ZGC uses extra threads. With fewer than 4 cores it competes with the server for CPU; G1 is usually the better choice here.",
    "serial": "With 1 CPU Java would pick the Serial collector, so -XX:+UseG1GC is added.",
    "shared": "AlwaysPreTouch is left out, so the JVM only takes memory from the host as the heap grows."
  };

  function render() {
    var data = new FormData(form);
    var style = data.get("style");
    var key = VARIANT[style];
    var opts = {
      memoryGb: parseFloat(data.get("gb")) || 8, where: data.get("where"), java: parseInt(data.get("java"), 10),
      cpus: parseInt(data.get("cpus"), 10) || 4, style: style, shared: !!data.get("shared"),
      jar: (data.get("jar") || "server.jar").replace(/[^\w.\-]/g, "") || "server.jar",
      overheadMb: measured[key]
    };
    var r = A.jvmFlags(opts);
    var format = data.get("format");
    out.textContent = "";
    var summary = el("p");
    summary.appendChild(el("strong", {}, "Heap " + A.heapArg(r.plan.heapMb)));
    summary.appendChild(document.createTextNode(
      " out of " + mb(r.plan.totalMb) + ": " + mb(r.plan.overheadMb) + " for the JVM outside the heap " +
      (measured[key] ? "(measured " + measuredDate + ")" : "(estimate, not measured yet)") + " and " + mb(r.plan.reserveMb) +
      " reserve. PaperMC's rule of thumb would give " + mb(Math.max(512, r.plan.paperRuleMb)) + "."));
    out.appendChild(summary);
    var text = format === "bat" ? r.bat : format === "line" ? r.line : r.sh;
    var pre = el("pre", { "class": "changed" });
    pre.appendChild(el("code", {}, text));
    out.appendChild(pre);
    if (window.addCopyButton) window.addCopyButton(pre);
    r.notes.forEach(function (n) {
      if (NOTES[n]) out.appendChild(el("p", { "class": "note" }, NOTES[n]));
    });
    if (opts.where === "container") {
      out.appendChild(el("p", { "class": "why" }, "Keep the container or panel limit at " + mb(r.plan.totalMb) +
        " or more. If the host kills the server without an error in the log, the limit is too close to the heap."));
    }
  }

  fromHash();
  form.addEventListener("input", render);
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  render();
  fetch(base + "results/latest/summary.json").then(function (r) { return r.ok ? r.json() : null; }).then(function (s) {
    if (!s) return;
    var groups = s.groups.filter(function (g) { return g.id === "jvm-flags"; });
    groups.sort(function (a, b) { return a.minecraft < b.minecraft ? 1 : -1; });
    var g = groups[0];
    if (!g) return;
    g.variants.forEach(function (v) {
      var st = v.stats && v.stats.rss_over_heap_mb;
      if (st && st.mean > 0) measured[v.id] = Math.ceil(st.mean / 32) * 32;
    });
    measuredDate = g.last_run.slice(0, 10) + " on Paper " + g.minecraft;
    render();
  }).catch(function () {});
})();

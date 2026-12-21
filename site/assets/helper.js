/* Config helper UI. Logic lives in advice.js. */
(function () {
  "use strict";
  var form = document.getElementById("helper");
  if (!form || !window.McoptAdvice) return;
  var A = window.McoptAdvice;
  var base = new URL("..", document.currentScript ? document.currentScript.src : location.href).href;
  var out = document.getElementById("h-out");
  var recs = null, profiles = null;

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function pageLink(s) {
    return base + s.page + "/#" + s.id;
  }

  function measuredText(m) {
    if (!m) return "";
    if (m.verdict === "lower" || m.verdict === "higher") {
      return "Measured on " + m.software + " " + m.minecraft + ": " + Math.abs(Math.round(m.change_pct)) + "% " + m.verdict +
        (m.metric === "mspt_mean" ? " tick time" : " main thread CPU") + ".";
    }
    if (m.verdict === "within noise") return "Measured on " + m.software + " " + m.minecraft + ": no measurable change.";
    return "";
  }

  function read() {
    var data = new FormData(form);
    return {
      software: data.get("software"), version: data.get("version"),
      players: parseInt(data.get("players"), 10) || 1, ram: parseFloat(data.get("ram")) || 4,
      playstyle: data.get("playstyle"), plugins: data.get("plugins") || ""
    };
  }

  function render() {
    if (!recs) return;
    var input = read();
    var plugins = profiles ? A.matchPlugins(input.plugins, profiles) : { found: [], unknown: [] };
    var hasProtection = plugins.found.some(function (p) { return p.category === "protection" || p.category === "logging"; });
    input.skip = hasProtection ? ["hopper-disable-move-event"] : [];
    var groups = A.snippets(A.buildChanges(recs, input));
    out.textContent = "";
    if (!groups.length) {
      out.appendChild(el("p", {}, "With these choices the defaults are already what we would suggest."));
    }
    groups.forEach(function (g) {
      out.appendChild(el("h3", {}, g.file));
      var pre = el("pre", { "class": "changed" });
      pre.appendChild(el("code", {}, g.text));
      out.appendChild(pre);
      if (window.addCopyButton) window.addCopyButton(pre);
      var ul = el("ul", { "class": "why" });
      g.changes.forEach(function (c) {
        var li = el("li");
        var a = el("a", { href: pageLink(c.setting) }, c.path);
        li.appendChild(a);
        li.appendChild(document.createTextNode(": " + c.setting.summary + " Changes gameplay: " + c.setting.gameplay_impact + ". "));
        var mt = measuredText(c.measured);
        if (mt) li.appendChild(el("strong", {}, mt));
        ul.appendChild(li);
      });
      out.appendChild(ul);
    });
    var jvm = el("p");
    jvm.appendChild(document.createTextNode("Next: start flags for " + input.ram + " GB. "));
    jvm.appendChild(el("a", { href: base + "jvm-flags/#gb=" + input.ram + "&java=" + (input.version === "26" ? 25 : 21) }, "Open the JVM flags calculator"));
    out.appendChild(jvm);
    if (plugins.found.length || plugins.unknown.length) {
      out.appendChild(el("h3", {}, "Your plugins"));
      plugins.found.forEach(function (p) {
        var box = el("div", { "class": "note" });
        var h = el("p");
        h.appendChild(el("strong", {}, p.name));
        h.appendChild(document.createTextNode(" "));
        h.appendChild(el("a", { href: base + "plugins/#" + p.id }, "full profile"));
        box.appendChild(h);
        var ul = el("ul");
        p.settings.slice(0, 4).forEach(function (s) {
          ul.appendChild(el("li", {}, s.file + ": " + s.path + " = " + JSON.stringify(s.suggest) + ". " + s.why));
        });
        if (!p.settings.length) p.tips.slice(0, 2).forEach(function (t) { ul.appendChild(el("li", {}, t.text)); });
        box.appendChild(ul);
        out.appendChild(box);
      });
      if (hasProtection) {
        out.appendChild(el("p", {}, "You run a protection or logging plugin, so the helper does not suggest disabling the hopper move event."));
      }
      if (plugins.unknown.length) {
        out.appendChild(el("p", { "class": "hint" }, "No profile yet for: " + plugins.unknown.join(", ") + "."));
      }
    }
  }

  form.addEventListener("input", render);
  form.addEventListener("submit", function (e) { e.preventDefault(); });
  Promise.all([
    fetch(base + "data/recommendations.json").then(function (r) { return r.json(); }),
    fetch(base + "data/plugin-profiles.json").then(function (r) { return r.json(); }).catch(function () { return null; })
  ]).then(function (res) {
    recs = res[0]; profiles = res[1];
    render();
  }).catch(function () {
    out.textContent = "Could not load the recommendations. Reload the page, or read them on GitHub.";
  });
})();

(function () {
  "use strict";
  var AR = ["٠", "١", "٢", "٣", "٤", "٥", "٦", "٧", "٨", "٩"];
  function ar(n) { return String(n).replace(/[0-9]/g, function (d) { return AR[Number(d)]; }); }
  function load(k, d) { try { var v = localStorage.getItem("lillah:" + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } }
  function save(k, v) { try { localStorage.setItem("lillah:" + k, JSON.stringify(v)); } catch (e) {} }
  function one(s, r) { return (r || document).querySelector(s); }
  var sessionCircle = one("[data-session-counter]");
  if (sessionCircle) {
    var sessionLabel = one("[data-session-count]", sessionCircle);
    var sessionLive = one("[data-build-live]");
    var buildSection = one("[data-build-page]");
    var onBuildPage = !!buildSection;
    var buildMeta = null;
    if (onBuildPage) {
      var buildNode = one("[data-build-json]");
      if (buildNode) {
        try { buildMeta = JSON.parse(buildNode.textContent); } catch (error) { buildMeta = null; }
      }
    }
    var pressSelector = onBuildPage
      ? "[data-build-add]"
      : "[data-ist-btn], [data-qd-btn], [data-luqya-btn], [data-fatiha-add]";
    var sessionTally = 0;
    var sessionSaved = 0;
    var paintTally = function () {
      if (sessionLabel) sessionLabel.textContent = ar(sessionTally);
      if (sessionLive) sessionLive.textContent = sessionTally > 0 ? "احتسبت " + ar(sessionTally) + " في هذه الجلسة." : "";
    };
    var readTallyKey = function (key) {
      var raw = null;
      try { raw = localStorage.getItem(key); } catch (error) { raw = null; }
      if (raw === null) return 0;
      var stored = Number(raw);
      if (!isFinite(stored) || stored < 0) return 0;
      return Math.round(stored);
    };
    var addToKey = function (key, delta) {
      try { localStorage.setItem(key, String(readTallyKey(key) + delta)); } catch (error) {}
    };
    var commitTally = function () {
      var delta = sessionTally - sessionSaved;
      sessionTally = 0;
      sessionSaved = 0;
      paintTally();
      if (delta <= 0) return;
      if (onBuildPage) {
        addToKey("lillah:zayanTotal", delta);
        if (!buildMeta || !buildMeta.id) return;
        var state = load("jannah", null);
        if (!state || typeof state !== "object" || Array.isArray(state)) state = { total: 0, presses: 0, deeds: {}, log: [] };
        state.total = Number(state.total) || 0;
        state.deeds = state.deeds && typeof state.deeds === "object" && !Array.isArray(state.deeds) ? state.deeds : {};
        state.log = Array.isArray(state.log) ? state.log : [];
        state.deeds[buildMeta.id] = (Number(state.deeds[buildMeta.id]) || 0) + delta;
        state.total += delta * (Number(buildMeta.points) || 1);
        state.log.push("أضفت إلى جنتك «" + String(buildMeta.label || "العمل") + "» — " + ar(delta) + " مرة");
        if (state.log.length > 60) state.log = state.log.slice(-60);
        save("jannah", state);
        return;
      }
      addToKey("lillah:abniTotal", delta);
    };
    document.addEventListener("click", function (event) {
      var target = event.target;
      if (!target || !target.closest) return;
      if (target.closest("[data-build-up], a.build-up")) return;
      if (onBuildPage && target.closest("a[href]")) return;
      var press = target.closest(pressSelector);
      if (!press) return;
      sessionTally += 1;
      paintTally();
    });
    document.addEventListener("click", function (event) {
      var link = event.target && event.target.closest ? event.target.closest("a[href]") : null;
      if (!link || link.hasAttribute("download")) return;
      commitTally();
    }, true);
    window.addEventListener("pagehide", commitTally);
    window.addEventListener("beforeunload", commitTally);
    window.addEventListener("popstate", commitTally);
    document.addEventListener("visibilitychange", function () { if (document.hidden) commitTally(); });
    window.addEventListener("pageshow", function () {
      sessionTally = 0;
      sessionSaved = 0;
      paintTally();
    });
    paintTally();
  }
})();

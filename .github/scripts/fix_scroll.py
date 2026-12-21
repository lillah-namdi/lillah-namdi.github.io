import io

# 1) replace the scroll-keep block in i18n.js (from its marker to EOF)
p = "i18n.js"
s = open(p, encoding="utf-8").read()
marker = "/* lillah:scroll-keep v1"
i = s.find(marker)
assert i >= 0, "old scroll-keep block not found"
new_block = r'''/* lillah:scroll-keep v2 — one scroll manager for the app.
   Keeps each route's scroll position for this session (sessionStorage) and
   restores it once when returning (in-page back link, browser / Android back).
   In route mode (the library app) every hash route change is decided here and
   only here: a route with a saved position is restored once with no
   scrollTo(0,0) before it, and a new route starts at the top once. Routers
   must not call window.scrollTo themselves.
   The Mushaf page keeps its own last-read scroll logic and is left untouched. */
(function () {
  if (typeof window === "undefined" || typeof document === "undefined") return;
  var here = "";
  try { here = String(window.location.pathname || "/"); } catch (e) { here = "/"; }
  if (here === "/mushaf" || here.indexOf("/mushaf/") !== -1) return;
  try { if (window.history && "scrollRestoration" in window.history) window.history.scrollRestoration = "manual"; } catch (e) {}

  var PREFIX = "lillah:scroll:";
  var saveTimer = 0;
  var guardedUntil = 0;
  var guardKey = "";
  var cancelled = false;
  var wanted = null;
  var routeMode = false;
  var settleTimers = [];
  var settleObserver = null;
  var settleKey = "";
  var navPending = false;
  var navRaf = 0;
  var navFallback = 0;
  var handledKey = "";
  var handledAt = 0;
  var lastRouteHash = null;
  var lastPoint = null;

  function normPath(p) {
    p = String(p || "/");
    try { p = p.replace(/\/index\.html?$/i, "/"); } catch (e2) {}
    while (p.length > 1 && p.charAt(p.length - 1) === "/") p = p.slice(0, -1);
    return p || "/";
  }
  function makeKey(pathname, search, hash) {
    var h = hash || "";
    if (h === "#" || h === "#library-list") h = "";
    return PREFIX + normPath(pathname) + (search || "") + h;
  }
  function currentKey() {
    try { return makeKey(window.location.pathname, window.location.search, window.location.hash); }
    catch (e) { return PREFIX + "/"; }
  }
  function currentHashRaw() {
    try { return String(window.location.hash || ""); } catch (e) { return ""; }
  }
  function readY(k) {
    try {
      var v = window.sessionStorage.getItem(k);
      if (v === null || v === "") return null;
      var n = parseInt(v, 10);
      return isFinite(n) && n > 0 ? n : null;
    } catch (e) { return null; }
  }
  function writeY(k, y) {
    try { window.sessionStorage.setItem(k, String(Math.max(0, Math.round(y || 0)))); } catch (e) {}
  }
  function getY() {
    try {
      return window.pageYOffset || document.documentElement.scrollTop ||
        (document.body ? document.body.scrollTop : 0) || 0;
    } catch (e) { return 0; }
  }
  function maxY() {
    try {
      var d = document.documentElement;
      var b = document.body;
      var h = Math.max(d ? (d.scrollHeight || 0) : 0, b ? (b.scrollHeight || 0) : 0);
      var vh = window.innerHeight || (d && d.clientHeight) || 0;
      return Math.max(0, h - vh);
    } catch (e) { return 0; }
  }
  function apply(y) {
    y = Math.max(0, Math.round(y || 0));
    if (Math.abs(getY() - y) < 1) return false;
    try { window.scrollTo(0, y); }
    catch (e) {
      try { document.documentElement.scrollTop = y; } catch (e2) {}
    }
    return true;
  }
  function isGuarded(k) {
    return !!k && k === guardKey && Date.now() < guardedUntil;
  }
  function clearSettle() {
    for (var i = 0; i < settleTimers.length; i += 1) {
      try { clearTimeout(settleTimers[i]); } catch (e) {}
    }
    settleTimers = [];
    settleKey = "";
    if (settleObserver) {
      try { settleObserver.disconnect(); } catch (e2) {}
      settleObserver = null;
    }
  }
  function onSaveTimer() {
    saveTimer = 0;
    if (!lastPoint) return;
    if (isGuarded(lastPoint.k)) {
      saveTimer = setTimeout(onSaveTimer, Math.max(60, guardedUntil - Date.now() + 30));
      return;
    }
    var p = lastPoint;
    lastPoint = null;
    writeY(p.k, p.y);
  }
  function scheduleSave() {
    if (!saveTimer) saveTimer = setTimeout(onSaveTimer, 120);
  }
  function recordPoint() {
    lastPoint = { k: currentKey(), y: getY() };
    scheduleSave();
  }
  function commitPoint() {
    if (saveTimer) { clearTimeout(saveTimer); saveTimer = 0; }
    if (!lastPoint) return;
    if (isGuarded(lastPoint.k)) { lastPoint = null; return; }
    var p = lastPoint;
    lastPoint = null;
    writeY(p.k, p.y);
  }
  function flush() {
    if (saveTimer) { clearTimeout(saveTimer); saveTimer = 0; }
    var k = currentKey();
    var y = getY();
    if (isGuarded(k)) return;
    writeY(k, y);
    if (lastPoint && lastPoint.k === k) lastPoint = null;
  }

  window.addEventListener("scroll", recordPoint, false);
  window.addEventListener("pagehide", flush, false);
  window.addEventListener("beforeunload", flush, false);
  document.addEventListener("visibilitychange", function () {
    try { if (document.visibilityState === "hidden") flush(); } catch (e) {}
  });
  document.addEventListener("click", function (ev) {
    try {
      var t = ev.target;
      var a = t && t.closest ? t.closest("a[href]") : null;
      if (a) flush();
    } catch (e) {}
  }, true);

  function stopRestore() {
    cancelled = true;
    wanted = null;
    guardedUntil = 0;
    clearSettle();
  }
  var stopTypes = ["wheel", "touchstart", "pointerdown", "mousedown", "keydown"];
  for (var s = 0; s < stopTypes.length; s += 1) {
    window.addEventListener(stopTypes[s], stopRestore, true);
  }

  /* One restore per saved route: wait until the view is tall enough, then jump
     straight to the saved y once. No scrollTo(0,0) before it, and no repeated
     calls once the position is reached. */
  function scheduleRestore(key, y) {
    settleKey = key;
    var done = false;
    function cleanup() {
      if (done) return;
      done = true;
      clearSettle();
    }
    function stillOurs() {
      return !done && !cancelled && wanted === y && currentKey() === key;
    }
    function attempt(final) {
      if (!stillOurs()) return true;
      var m = maxY();
      if (m >= y) {
        guardedUntil = Math.max(guardedUntil, Date.now() + 900);
        apply(y);
        if (getY() + 1 >= y) { cleanup(); return true; }
        return false;
      }
      if (final) {
        guardedUntil = Math.max(guardedUntil, Date.now() + 900);
        apply(Math.min(y, m));
        cleanup();
        return true;
      }
      return false;
    }
    if (attempt(false)) return;
    var delays = [140, 380, 800, 1500, 2600, 4200];
    for (var i = 0; i < delays.length; i += 1) {
      (function (idx) {
        var isFinal = idx === delays.length - 1;
        var id = setTimeout(function () {
          if (isFinal) attempt(true);
          else attempt(false);
        }, delays[idx]);
        settleTimers.push(id);
      })(i);
    }
    try {
      if (typeof window.MutationObserver === "function" && document.documentElement) {
        settleObserver = new window.MutationObserver(function () { attempt(false); });
        settleObserver.observe(document.documentElement, { childList: true, subtree: true });
      }
    } catch (e) {}
    if (document.readyState !== "complete") {
      var onLoad = function () {
        try { window.removeEventListener("load", onLoad, false); } catch (e) {}
        attempt(false);
      };
      window.addEventListener("load", onLoad, false);
    }
  }

  function beginRoute(isBoot) {
    var key = currentKey();
    if (!isBoot) {
      if (key === handledKey && Date.now() - handledAt < 500) return;
    }
    handledKey = key;
    handledAt = Date.now();
    var h = currentHashRaw();
    var hashChanged = lastRouteHash === null || h !== lastRouteHash;
    lastRouteHash = h;
    clearSettle();
    cancelled = false;
    wanted = null;
    lastPoint = null;
    var y = readY(key);
    guardKey = key;
    if (y !== null) {
      wanted = y;
      guardedUntil = Date.now() + (routeMode ? 1600 : 950);
      scheduleRestore(key, y);
    } else if (routeMode && hashChanged) {
      guardedUntil = 0;
      apply(0);
    } else {
      guardedUntil = 0;
    }
  }

  function runNav() {
    if (!navPending) return;
    navPending = false;
    if (navRaf) {
      try { if (window.cancelAnimationFrame) window.cancelAnimationFrame(navRaf); } catch (e) {}
      navRaf = 0;
    }
    if (navFallback) { clearTimeout(navFallback); navFallback = 0; }
    beginRoute(false);
  }
  function queueRouteDecision() {
    if (navPending) return;
    navPending = true;
    if (typeof window.requestAnimationFrame === "function") {
      try { navRaf = window.requestAnimationFrame(runNav); } catch (e) { navRaf = 0; }
    }
    navFallback = setTimeout(runNav, 20);
  }

  var hashTimer = 0;
  function legacyHashNav() {
    if (hashTimer) clearTimeout(hashTimer);
    hashTimer = setTimeout(function () {
      hashTimer = 0;
      clearSettle();
      cancelled = false;
      wanted = null;
      var key = currentKey();
      guardKey = key;
      var y = readY(key);
      if (y !== null) {
        wanted = y;
        guardedUntil = Date.now() + 900;
        scheduleRestore(key, y);
      } else {
        guardedUntil = 0;
      }
    }, 60);
  }

  function onNavEvent() {
    commitPoint();
    if (routeMode) queueRouteDecision();
    else legacyHashNav();
  }
  window.addEventListener("hashchange", onNavEvent, false);
  window.addEventListener("popstate", onNavEvent, false);

  function restoreOnBoot() {
    beginRoute(true);
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", restoreOnBoot);
  } else {
    restoreOnBoot();
  }
  window.addEventListener("pageshow", function (ev) {
    if (!ev || !ev.persisted) return;
    clearSettle();
    cancelled = false;
    wanted = null;
    beginRoute(true);
  });

  window.LillahScroll = {
    enableRouteMode: function () { routeMode = true; },
    isRouteMode: function () { return routeMode; },
    key: currentKey,
    getY: getY,
    refresh: function () { if (routeMode) queueRouteDecision(); }
  };
})();
'''
s = s[:i] + new_block
open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched i18n.js", len(s))

# 2) library page: load i18n v4, enable route mode, let the manager own scrolling
p = "library-lillah/index.html"
s = open(p, encoding="utf-8").read()
old = '<script src="/i18n.js?v=3"></script>'
assert s.count(old) == 1, s.count(old)
new = '<script src="/i18n.js?v=4"></script><script>if(window.LillahScroll&&window.LillahScroll.enableRouteMode)window.LillahScroll.enableRouteMode();</script>'
s = s.replace(old, new)

a = '    if (solid && window.scrollTo) window.scrollTo(0, 0);'
assert s.count(a) == 1, s.count(a)
s = s.replace(a, '    if (solid && !window.LillahScroll && window.scrollTo) window.scrollTo(0, 0);')

b = '    if (currentRoute !== hash && window.scrollTo) window.scrollTo(0, 0);'
assert s.count(b) == 1, s.count(b)
s = s.replace(b, '    if (currentRoute !== hash && !window.LillahScroll && window.scrollTo) window.scrollTo(0, 0);')

c = '      if (lastRouteHash !== hash && window.scrollTo) window.scrollTo(0, 0);'
assert s.count(c) == 2, s.count(c)
s = s.replace(c, '      if (lastRouteHash !== hash && !window.LillahScroll && window.scrollTo) window.scrollTo(0, 0);')

open(p, "w", encoding="utf-8", newline="\n").write(s)
print("patched library-lillah/index.html", len(s))

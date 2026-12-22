/* lillah:app-perf v3 — global surface fixes that must apply to every page:
   no entrance animation, no expensive backdrop blur on the fixed tab bar,
   full-height themed background, and the right bottom tab marked active. */
(function () {
  if (typeof document === "undefined") return;
  /* theme / font-size storage fix: some pages save these values as JSON strings
     ('"dark"'), while every head theme script compares the raw value ('dark').
     Keep them as plain strings on every write and accept plain strings in JSON.parse. */
  try {
    var LSKEY_T = "lillah:theme", LSKEY_F = "lillah:fs";
    var sp = window.Storage && window.Storage.prototype;
    var origSet = sp && sp.setItem;
    if (sp && origSet && !sp.__lillahStrFix) {
      sp.setItem = function (k, v) {
        if (k === LSKEY_T || k === LSKEY_F) {
          var s = String(v == null ? "" : v);
          if (s.length >= 2 && s.charAt(0) === '"' && s.charAt(s.length - 1) === '"') {
            try { var p = JSON.parse(s); if (typeof p === "string") s = p; } catch (e1) {}
          }
          v = s;
        }
        return origSet.call(this, k, v);
      };
      sp.__lillahStrFix = true;
    }
    var origParse = JSON.parse;
    if (!JSON.__lillahStrParse) {
      var tolerantParse = function (text, reviver) {
        try { return origParse(text, reviver); }
        catch (err) {
          var s2 = String(text == null ? "" : text).trim();
          if (/^[A-Za-z0-9_-]{1,24}$/.test(s2)) return s2;
          throw err;
        }
      };
      tolerantParse.__lillahStrParse = true;
      JSON.parse = tolerantParse;
    }
    [LSKEY_T, LSKEY_F].forEach(function (k) {
      try {
        var raw = localStorage.getItem(k);
        if (raw && raw.length >= 2 && raw.charAt(0) === '"' && raw.charAt(raw.length - 1) === '"') {
          var val = origParse(raw);
          if (typeof val === "string" && origSet) origSet.call(localStorage, k, val);
        }
      } catch (e2) {}
    });
  } catch (eFix) {}
  function applyStoredTheme() {
    try {
      var t = null;
      try { t = localStorage.getItem("lillah:theme"); } catch (e) {}
      if (t == null || t === "") t = "auto";
      if (t.length >= 2 && t.charAt(0) === '"' && t.charAt(t.length - 1) === '"') { try { t = JSON.parse(t); } catch (e2) {} }
      if (t === "dark" || t === "light") {
        document.documentElement.setAttribute("data-lillah-theme", t);
      } else if (typeof window.__lillahApplyTheme === "function") {
        window.__lillahApplyTheme();
      } else {
        var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        document.documentElement.setAttribute("data-lillah-theme", dark ? "dark" : "light");
      }
      var f = null; try { f = localStorage.getItem("lillah:fs"); } catch (e3) {}
      if (f && f.charAt && f.charAt(0) === '"') { try { f = JSON.parse(f); } catch (e4) {} }
      if (f === "s" || f === "l" || f === "m") document.documentElement.setAttribute("data-lillah-fs", f);
      var btns = document.querySelectorAll("[data-theme-choice]");
      for (var i = 0; i < btns.length; i++) {
        btns[i].setAttribute("aria-pressed", btns[i].getAttribute("data-theme-choice") === (t || "auto") ? "true" : "false");
      }
    } catch (e) {}
  }
  applyStoredTheme();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", applyStoredTheme);
  window.addEventListener("pageshow", applyStoredTheme);
  try {
    var css = 'html{min-height:100%;background:var(--app-bg,var(--color-bg,#eef0e6));}'
      + 'body{min-height:100vh;min-height:100dvh;background-attachment:scroll!important;}'
      + '.screen{animation:none!important;}'
      + '.tabbar{backdrop-filter:none!important;-webkit-backdrop-filter:none!important;background:var(--app-green-deep,#0a3527)!important;}'
      + 'html.ll-scroll-pending body,html.ll-scroll-restoring body{opacity:0!important;visibility:hidden!important;}'
      + 'body:has(.rd-bg) .page-head h1,body:has(.rd-bg) .page-head h1 *{color:#f7f3e4!important;}'
      + 'body:has(.rd-bg) .page-head .back{color:#f7f3e4!important;border-color:rgba(246,243,230,.32)!important;background:rgba(246,243,230,.08)!important;}'
      + 'body:has(.rd-bg) .page-head .back .ic{color:#e6d09a!important;}'
      + 'body:has(.rd-bg) .page-head .muted{color:rgba(246,243,230,.84)!important;}';
    var st = document.getElementById("lillah-perf-fix");
    if (!st) {
      st = document.createElement("style");
      st.id = "lillah-perf-fix";
      st.textContent = css;
      (document.head || document.documentElement).appendChild(st);
    }
  } catch (e) {}
  function setActiveTab() {
    try {
      var path = String(window.location.pathname || "/").replace(/\/index\.html?$/i, "/");
      while (path.length > 1 && path.charAt(path.length - 1) === "/") path = path.slice(0, -1);
      var active = null;
      if (path === "" || path === "/") active = "/";
      else {
        var tabs = ["/prayer", "/tasbih", "/progress", "/more"];
        for (var t = 0; t < tabs.length; t += 1) {
          var x = tabs[t];
          if (path === x || path.indexOf(x + "/") === 0) { active = x; break; }
        }
      }
      if (!active) return;
      var links = document.querySelectorAll(".tabbar .tab");
      for (var i = 0; i < links.length; i += 1) {
        var a = links[i];
        var href = String(a.getAttribute("href") || "").replace(/\/$/, "") || "/";
        var on = href === active;
        if (on) { a.classList.add("is-active"); a.setAttribute("aria-current", "page"); }
        else { a.classList.remove("is-active"); a.removeAttribute("aria-current"); }
      }
    } catch (e) {}
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", setActiveTab);
  else setActiveTab();
  window.addEventListener("pageshow", setActiveTab);
})();
/* lillah:scroll-keep v4 — one scroll manager for the whole app, no top flash.
   Saved scroll positions live in the native bridge (LillahNative.getScroll/setScroll)
   when the Android app provides it; otherwise sessionStorage, with localStorage as
   fallback when sessionStorage is missing or throws (file://).
   A returning page (history back/forward, reload, or a .back/.tab link coming from
   another page) is hidden until its saved scroll is applied, then shown already at
   that position. A fresh open (tile click, app launch) starts at the top.
   In route mode (the library app) a saved hash route is restored once on the
   next frame and a new route starts at the top once. Routers must not scroll. */
(function () {
  if (typeof window === "undefined" || typeof document === "undefined") return;
  var here = "";
  try { here = String(window.location.pathname || "/"); } catch (e) { here = "/"; }
  if (here === "/mushaf" || here.indexOf("/mushaf/") !== -1) return;
  try { if (window.history && "scrollRestoration" in window.history) window.history.scrollRestoration = "manual"; } catch (e) {}

  var PREFIX = "lillah:scroll:";
  var RETURN_KEY = PREFIX + "__return__";
  var root = document.documentElement;

  var nativeBridge = null;
  try { nativeBridge = window.LillahNative || null; } catch (e) { nativeBridge = null; }
  function bridgeGet(k) {
    if (!nativeBridge || typeof nativeBridge.getScroll !== "function") return null;
    try { var v = nativeBridge.getScroll(String(k)); return v == null ? null : String(v); } catch (e) { return null; }
  }
  function bridgeSet(k, v) {
    if (!nativeBridge || typeof nativeBridge.setScroll !== "function") return false;
    try { nativeBridge.setScroll(String(k), String(v)); return true; } catch (e) { return false; }
  }
  function readRaw(k) {
    var v = bridgeGet(k);
    if (v !== null && v !== "") return v;
    try { v = window.sessionStorage.getItem(k); if (v !== null && v !== "") return v; } catch (e1) {}
    try { v = window.localStorage.getItem(k); if (v !== null && v !== "") return v; } catch (e2) {}
    return null;
  }
  function writeRaw(k, v) {
    var s = String(v == null ? "" : v);
    bridgeSet(k, s);
    try { window.sessionStorage.setItem(k, s); } catch (e1) {}
    try { window.localStorage.setItem(k, s); } catch (e2) {}
  }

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
  function keyForUrl(href) {
    try {
      var u = new URL(String(href), window.location.href);
      var proto = u.protocol || "";
      if (proto !== "file:" && proto !== "http:" && proto !== "https:") return "";
      if (proto !== "file:") {
        if (window.location.protocol === "file:") return "";
        if (window.location.origin && u.origin !== window.location.origin) return "";
      }
      return makeKey(u.pathname, u.search, u.hash);
    } catch (e) { return ""; }
  }
  function readY(k) {
    var raw = readRaw(k);
    if (raw === null || raw === "") return null;
    var n = parseInt(raw, 10);
    return isFinite(n) && n > 0 ? n : null;
  }
  function writeY(k, y) {
    try { writeRaw(k, String(Math.max(0, Math.round(y || 0)))); } catch (e) {}
  }
  function getY() {
    try {
      return window.pageYOffset || root.scrollTop || (document.body ? document.body.scrollTop : 0) || 0;
    } catch (e) { return 0; }
  }
  function maxY() {
    try {
      var b = document.body;
      var h = Math.max(root ? (root.scrollHeight || 0) : 0, b ? (b.scrollHeight || 0) : 0);
      var vh = window.innerHeight || (root && root.clientHeight) || 0;
      return Math.max(0, h - vh);
    } catch (e) { return 0; }
  }
  function apply(y) {
    y = Math.max(0, Math.round(y || 0));
    if (Math.abs(getY() - y) < 1) return false;
    try { window.scrollTo(0, y); }
    catch (e) { try { root.scrollTop = y; } catch (e2) {} }
    if (Math.abs(getY() - y) >= 1) {
      try { root.scrollTop = y; } catch (e3) {}
    }
    return true;
  }
  function reveal() {
    try { root.classList.remove("ll-scroll-pending"); root.classList.remove("ll-scroll-restoring"); } catch (e) {}
  }

  function navType() {
    try {
      var entries = window.performance && window.performance.getEntriesByType ? window.performance.getEntriesByType("navigation") : null;
      if (entries && entries.length && entries[0] && entries[0].type) return entries[0].type;
      var legacy = window.performance && window.performance.navigation ? window.performance.navigation.type : 0;
      if (legacy === 1) return "reload";
      if (legacy === 2) return "back_forward";
    } catch (e) {}
    return "navigate";
  }
  function historyMarked() {
    try {
      var st = window.history && window.history.state;
      return !!(st && typeof st === "object" && st.__lillahScroll);
    } catch (e) { return false; }
  }
  function markHistoryEntry() {
    try {
      if (!window.history || !window.history.replaceState) return;
      var st = window.history.state;
      if (st && typeof st === "object" && st.__lillahScroll) return;
      var next = {};
      if (st && typeof st === "object") {
        for (var k in st) { if (Object.prototype.hasOwnProperty.call(st, k)) next[k] = st[k]; }
      }
      next.__lillahScroll = 1;
      window.history.replaceState(next, "");
    } catch (e) {}
  }
  function markPendingReturn(destKey) {
    if (!destKey) return;
    try { writeRaw(RETURN_KEY, String(destKey) + "\n" + String(Date.now())); } catch (e) {}
  }
  function consumeReturnFlag(key) {
    var raw = readRaw(RETURN_KEY);
    if (!raw) return false;
    try { writeRaw(RETURN_KEY, ""); } catch (e) {}
    var parts = String(raw).split("\n");
    if (parts.length < 2) return false;
    var at = parseInt(parts[1], 10);
    if (!isFinite(at) || Date.now() - at > 15000) return false;
    return parts[0] === key;
  }

  var bootKey = currentKey();
  var bootType = navType();
  var bootHistory = historyMarked();
  var bootReturning = bootHistory || bootType === "back_forward" || bootType === "reload";
  if (!bootReturning) {
    if (consumeReturnFlag(bootKey)) bootReturning = true;
  } else {
    try { if (readRaw(RETURN_KEY)) writeRaw(RETURN_KEY, ""); } catch (e) {}
  }
  var bootY = bootReturning ? readY(bootKey) : null;
  if (bootY !== null && bootY > 0) {
    try {
      root.classList.add("ll-scroll-pending");
      setTimeout(function () { if (root.classList.contains("ll-scroll-pending")) reveal(); }, 1200);
    } catch (e) {}
  }

  var saveTimer = 0;
  var guardedUntil = 0;
  var guardKey = "";
  var cancelled = false;
  var wanted = null;
  var routeMode = false;
  var pendingKey = "";
  var pendingY = 0;
  var restoreSeq = 0;
  var navPending = false;
  var navRaf = 0;
  var navFallback = 0;
  var handledKey = "";
  var handledAt = 0;
  var lastRouteHash = null;
  var lastPoint = null;

  function isGuarded(k) {
    return !!k && k === guardKey && Date.now() < guardedUntil;
  }
  function clearRestore() {
    restoreSeq += 1;
    pendingKey = "";
    pendingY = 0;
    reveal();
  }
  function onSaveTimer() {
    saveTimer = 0;
    if (!lastPoint) return;
    if (isGuarded(lastPoint.k)) {
      saveTimer = setTimeout(onSaveTimer, Math.max(50, guardedUntil - Date.now() + 30));
      return;
    }
    var p = lastPoint;
    lastPoint = null;
    writeY(p.k, p.y);
  }
  function scheduleSave() {
    if (!saveTimer) saveTimer = setTimeout(onSaveTimer, 100);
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

  window.addEventListener("scroll", recordPoint, { passive: true });
  function leavePage() {
    flush();
    markHistoryEntry();
  }
  window.addEventListener("pagehide", leavePage, false);
  window.addEventListener("beforeunload", leavePage, false);
  document.addEventListener("visibilitychange", function () {
    try { if (document.visibilityState === "hidden") flush(); } catch (e) {}
  });
  document.addEventListener("click", function (ev) {
    try {
      var t = ev.target;
      var a = t && t.closest ? t.closest("a[href]") : null;
      if (!a) return;
      if (a.target && a.target === "_blank") return;
      flush();
      markHistoryEntry();
      var href = String(a.getAttribute("href") || "");
      if (href && href.charAt(0) === "#") return;
      var backLike = false;
      try {
        backLike = !!(a.classList && (a.classList.contains("back") || a.classList.contains("tab")));
      } catch (e1) {}
      if (!backLike) {
        try { backLike = !!(a.closest && a.closest(".back")); } catch (e2) {}
      }
      if (backLike) {
        var dest = keyForUrl(a.href);
        if (dest) markPendingReturn(dest);
      }
    } catch (e) {}
  }, true);

  function stopRestore() {
    cancelled = true;
    wanted = null;
    guardedUntil = 0;
    reveal();
  }
  var stopTypes = ["wheel", "touchstart", "pointerdown", "mousedown", "keydown"];
  for (var s = 0; s < stopTypes.length; s += 1) {
    try { window.addEventListener(stopTypes[s], stopRestore, { capture: true, passive: true }); }
    catch (e) { window.addEventListener(stopTypes[s], stopRestore, true); }
  }

  function restoreNow(key, y) {
    if (!key || y === null || y === undefined) return;
    clearRestore();
    var seq = restoreSeq;
    pendingKey = key;
    pendingY = y;
    wanted = y;
    guardKey = key;
    guardedUntil = Date.now() + 1400;
    if (!routeMode) {
      try { root.classList.add("ll-scroll-pending"); root.classList.add("ll-scroll-restoring"); } catch (e) {}
    }
    var started = Date.now();
    function done() {
      if (seq !== restoreSeq) return;
      pendingKey = "";
      pendingY = 0;
      reveal();
    }
    function attempt() {
      if (seq !== restoreSeq || cancelled || currentKey() !== key) return done();
      var m = maxY();
      if (m >= y) {
        apply(y);
        if (getY() + 1 >= y || Date.now() - started > 90) return done();
      }
      if (Date.now() - started > 320) {
        apply(Math.min(y, m));
        return done();
      }
      var raf = window.requestAnimationFrame || function (fn) { return setTimeout(fn, 16); };
      raf(attempt);
    }
    var m0 = maxY();
    if (m0 >= y) {
      apply(y);
      if (getY() + 1 >= y) return done();
    }
    var raf = window.requestAnimationFrame || function (fn) { return setTimeout(fn, 16); };
    raf(attempt);
    setTimeout(function () { if (seq === restoreSeq && pendingKey === key) { apply(Math.min(y, maxY())); done(); } }, 420);
  }

  function beginRoute(isBoot, forceReturn) {
    var key = currentKey();
    if (!isBoot) {
      if (key === handledKey && Date.now() - handledAt < 400) return;
    }
    handledKey = key;
    handledAt = Date.now();
    var h = currentHashRaw();
    var hashChanged = lastRouteHash === null || h !== lastRouteHash;
    lastRouteHash = h;
    cancelled = false;
    lastPoint = null;
    var y = readY(key);
    var allow = routeMode || !isBoot || bootReturning || forceReturn;
    if (y !== null && allow) {
      guardedUntil = Date.now() + 1400;
      restoreNow(key, y);
    } else {
      clearRestore();
      guardedUntil = 0;
      if (routeMode && hashChanged) apply(0);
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
    navFallback = setTimeout(runNav, 30);
  }

  var hashTimer = 0;
  function legacyHashNav() {
    if (hashTimer) clearTimeout(hashTimer);
    hashTimer = setTimeout(function () {
      hashTimer = 0;
      cancelled = false;
      var key = currentKey();
      var y = readY(key);
      if (y !== null) restoreNow(key, y);
      else { guardKey = key; guardedUntil = Date.now() + 1400; clearRestore(); }
    }, 0);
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
  window.addEventListener("load", function () {
    if (pendingKey && wanted !== null && currentKey() === pendingKey) {
      var m = maxY();
      if (m >= wanted) { apply(wanted); reveal(); }
    }
  });
  window.addEventListener("pageshow", function (ev) {
    if (!ev || !ev.persisted) return;
    cancelled = false;
    beginRoute(true, true);
  });

  window.LillahScroll = {
    enableRouteMode: function () { routeMode = true; },
    isRouteMode: function () { return routeMode; },
    key: currentKey,
    getY: getY,
    refresh: function () { if (routeMode) queueRouteDecision(); }
  };
})();

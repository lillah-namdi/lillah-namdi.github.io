import re

NEW_SCROLL = r'''/* lillah:scroll-keep v2 — keep each page's scroll position for this session.
   Restore only when coming back (browser/Android back or bfcache); opening a
   page from any button starts it at the top. No visible jumping timers. */
(function () {
  if (typeof window === "undefined" || typeof document === "undefined") return;
  var here = "";
  try { here = String(window.location.pathname || "/"); } catch (e) { here = "/"; }
  if (here === "/mushaf" || here.indexOf("/mushaf/") !== -1) return;
  try { if (window.history && "scrollRestoration" in window.history) window.history.scrollRestoration = "manual"; } catch (e) {}

  var PREFIX = "lillah:scroll:";
  var saveTimer = 0;
  var restored = false;
  var cancelled = false;
  var guard = 0;

  function normPath(p) {
    p = String(p || "/");
    try { p = p.replace(/\\/index\\.html?$/i, "/"); } catch (e2) {}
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
  function apply(y, smoothOff) {
    try {
      if (smoothOff && document.documentElement) document.documentElement.style.scrollBehavior = "auto";
      window.scrollTo(0, y);
    } catch (e) {
      try { document.documentElement.scrollTop = y; } catch (e2) {}
    }
  }
  function saveNow() {
    if (cancelled || Date.now() < guard) return;
    writeY(currentKey(), getY());
  }
  function flush() {
    if (saveTimer) { clearTimeout(saveTimer); saveTimer = 0; }
    saveNow();
  }
  function scheduleSave() {
    if (saveTimer) return;
    saveTimer = setTimeout(function () { saveTimer = 0; saveNow(); }, 120);
  }

  window.addEventListener("scroll", scheduleSave, false);
  window.addEventListener("pagehide", flush, false);
  window.addEventListener("beforeunload", flush, false);
  document.addEventListener("visibilitychange", function () {
    try { if (document.visibilityState === "hidden") flush(); } catch (e) {}
  });
  document.addEventListener("click", function (ev) {
    try {
      var t = ev.target;
      var a = t && t.closest ? t.closest("a[href]") : null;
      if (a) {
        var h = a.getAttribute("href") || "";
        if (h && h.charAt(0) !== "#") flush();
      }
    } catch (e) {}
  }, true);
  var stopTypes = ["wheel", "touchstart", "pointerdown", "mousedown", "keydown"];
  for (var s = 0; s < stopTypes.length; s += 1) {
    window.addEventListener(stopTypes[s], function () { cancelled = true; }, true);
  }

  function cameBack() {
    try {
      if (window.performance && performance.getEntriesByType) {
        var n = performance.getEntriesByType("navigation");
        if (n && n.length && n[0].type) return n[0].type === "back_forward";
      }
      if (window.performance && performance.navigation) {
        return performance.navigation.type === 2;
      }
    } catch (e) {}
    return false;
  }

  function restoreOnce(smoothOff) {
    if (cancelled || restored) return;
    var y = readY(currentKey());
    if (y === null) return;
    restored = true;
    guard = Date.now() + 350;
    apply(y, smoothOff);
    setTimeout(function () { guard = 0; }, 360);
  }

  function onReady() {
    if (cameBack()) {
      restoreOnce(true);
      try {
        requestAnimationFrame(function () {
          if (!cancelled && restored) {
            var y = readY(currentKey());
            if (y !== null) apply(y, true);
          }
        });
      } catch (e) {}
      window.addEventListener("load", function () {
        if (!cancelled && restored) {
          var y = readY(currentKey());
          if (y !== null) apply(y, true);
        }
      }, { once: true });
    } else {
      try { window.scrollTo(0, 0); } catch (e) {}
    }
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", onReady);
  } else {
    onReady();
  }
  window.addEventListener("pageshow", function (ev) {
    if (!ev || !ev.persisted) return;
    cancelled = false;
    restored = false;
    restoreOnce(true);
  });

  var hashTimer = 0;
  function onHashNav() {
    if (hashTimer) clearTimeout(hashTimer);
    hashTimer = setTimeout(function () {
      hashTimer = 0;
      cancelled = false;
      var y = readY(currentKey());
      if (y !== null) {
        restored = true;
        guard = Date.now() + 300;
        apply(y, true);
        setTimeout(function () { guard = 0; }, 310);
      } else {
        guard = 0;
      }
    }, 50);
  }
  window.addEventListener("hashchange", onHashNav, false);
  window.addEventListener("popstate", onHashNav, false);
})();
'''

s = open('i18n.js', encoding='utf-8').read()
idx = s.find('/* lillah:scroll-keep v1')
assert idx > 0, 'scroll-keep marker missing'
s = s[:idx] + NEW_SCROLL
open('i18n.js', 'w', encoding='utf-8').write(s)
assert 'scroll-keep v2' in s and 'cameBack' in s and 'scroll-keep v1' not in s

c = open('checkin/index.html', encoding='utf-8').read()
if 'href="/progress" class="btn"' not in c:
    anchor = '<p class="muted">عيّن ما أنجزته اليوم؛ يُحفظ تقدمك وسجل أيامك على جهازك.</p>\n</div>'
    assert c.count(anchor) == 1, 'checkin head anchor'
    replacement = '<p class="muted">عيّن ما أنجزته اليوم؛ يُحفظ تقدمك وسجل أيامك على جهازك.</p>\n  <a class="btn" href="/progress" style="margin-block-start:.55rem">الإحصائيات</a>\n</div>'
    c = c.replace(anchor, replacement, 1)
    open('checkin/index.html', 'w', encoding='utf-8').write(c)

chk = open('checkin/index.html', encoding='utf-8').read()
assert 'href="/progress" style="margin-block-start:.55rem">الإحصائيات</a>' in chk
assert 'data-save-checkin' in chk
print('FINAL PRE42 PATCHES OK')

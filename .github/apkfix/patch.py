#!/usr/bin/env python3
"""Fix offline library data loading inside the Android APK.

1) library-lillah/index.html: load data/*.json through JSONP <script> tags when the
   page runs from file:// (WebView assets), keep fetch() for http(s) exactly as before.
2) android/tools/prepare-assets.mjs: convert every library-lillah/data/**/*.json in the
   APK asset copy into a .js JSONP wrapper and drop the .json from the APK copy only.
"""
import io
import pathlib
import sys

repo = pathlib.Path.cwd()
index_path = repo / "library-lillah" / "index.html"
prep_path = repo / "android" / "tools" / "prepare-assets.mjs"

# ---------- 1) library-lillah/index.html ----------
html = index_path.read_text(encoding="utf-8")

HELPER = r'''  /* ll-jsonp-start: offline library data loader (JSONP scripts on file://, fetch on http) */
  var LL_IS_FILE = (typeof location !== "undefined" && String(location.protocol || "") === "file:");
  var llJsonpCache = {};
  var llJsonpWait = {};
  window.__llJsonp = function (path, data) {
    var key = String(path || "").replace(/^\.\//, "");
    llJsonpCache[key] = data;
    var wait = llJsonpWait[key];
    if (wait) {
      delete llJsonpWait[key];
      wait.resolve(data);
    }
  };
  function llLoadJson(url) {
    if (!LL_IS_FILE) {
      return fetch(url).then(function (r) {
        if (!r.ok) throw new Error(url + " " + r.status);
        return r.json();
      });
    }
    var key = String(url).replace(/^\.\//, "");
    if (Object.prototype.hasOwnProperty.call(llJsonpCache, key)) return Promise.resolve(llJsonpCache[key]);
    if (llJsonpWait[key]) return llJsonpWait[key].promise;
    var entry = {};
    entry.promise = new Promise(function (resolve, reject) {
      entry.resolve = resolve;
      var script = document.createElement("script");
      var finished = false;
      script.async = true;
      script.src = key.replace(/\.json(\?[^#]*)?$/i, ".js$1");
      script.onload = function () {
        if (finished) return;
        finished = true;
        delete llJsonpWait[key];
        if (Object.prototype.hasOwnProperty.call(llJsonpCache, key)) resolve(llJsonpCache[key]);
        else reject(new Error("jsonp " + key));
      };
      script.onerror = function () {
        if (finished) return;
        finished = true;
        delete llJsonpWait[key];
        reject(new Error("jsonp " + key));
      };
      document.head.appendChild(script);
    });
    llJsonpWait[key] = entry;
    return entry.promise;
  }
  /* ll-jsonp-end */
'''

def replace_once(text: str, old: str, new: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"expected exactly 1 match, got {count} for:\n{old[:200]}")
    return text.replace(old, new)

if "ll-jsonp-start" in html:
    raise SystemExit("index.html already patched")

html = replace_once(
    html,
    '  var currentRoute = "";\n',
    '  var currentRoute = "";\n' + HELPER,
)

html = replace_once(
    html,
    '''    idxPromises[col] = fetch(url).then(function (r) {
      if (!r.ok) throw new Error("index " + r.status);
      return r.json();
    }).then(function (d) {''',
    '''    idxPromises[col] = llLoadJson(url).then(function (d) {''',
)

html = replace_once(
    html,
    '''    chunkPromises[id] = fetch("data/" + col + "/" + file).then(function (r) {
      if (!r.ok) throw new Error("chunk " + r.status);
      return r.json();
    }).then(function (d) {''',
    '''    chunkPromises[id] = llLoadJson("data/" + col + "/" + file).then(function (d) {''',
)

html = replace_once(
    html,
    '''    manifestPromise = fetch("data/manifest.json").then(function (r) {
      if (!r.ok) throw new Error("manifest " + r.status);
      return r.json();
    }).then(function (data) {''',
    '''    manifestPromise = llLoadJson("data/manifest.json").then(function (data) {''',
)

html = replace_once(
    html,
    '''    bookPromises[id] = fetch("data/" + col + "/" + key + ".json").then(function (r) {
      if (!r.ok) throw new Error("book " + r.status);
      return r.json();
    }).then(function (data) {''',
    '''    bookPromises[id] = llLoadJson("data/" + col + "/" + key + ".json").then(function (data) {''',
)

html = replace_once(
    html,
    '''    bukPending[book] = fetch("data/bukhari/" + book + ".json").then(function (r) {
      if (!r.ok) throw new Error("bukhari " + r.status);
      return r.json();
    }).then(function (d) {''',
    '''    bukPending[book] = llLoadJson("data/bukhari/" + book + ".json").then(function (d) {''',
)

# sanity: no data fetch calls left in the library loader section
start = html.index('  var manifest = null;')
end = html.index('  window.addEventListener("hashchange", routeBukhari);')
section = html[start:end].replace(HELPER, "")
if "fetch(" in section:
    raise SystemExit("a fetch() call remains in the library loader section")

index_path.write_text(html, encoding="utf-8")
print("patched library-lillah/index.html")

# ---------- 2) android/tools/prepare-assets.mjs ----------
prep = prep_path.read_text(encoding="utf-8")

if "library-lillah JSON files to JSONP scripts" in prep:
    raise SystemExit("prepare-assets.mjs already patched")

anchor = '''const fcmStub = path.join(dest, "fcm-client.js");'''
insert = '''const llRoot = path.join(dest, "library-lillah");
const llDataDir = path.join(llRoot, "data");
let llConverted = 0;
let llJsonLeft = 0;
if (fs.existsSync(llDataDir)) {
  const llJsonFiles = [];
  function collectLibraryJson(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const abs = path.join(dir, entry.name);
      if (entry.isDirectory()) collectLibraryJson(abs);
      else if (entry.name.toLowerCase().endsWith(".json")) llJsonFiles.push(abs);
    }
  }
  collectLibraryJson(llDataDir);
  for (const abs of llJsonFiles) {
    const dataPath = path.relative(llRoot, abs).split(path.sep).join("/");
    let raw = fs.readFileSync(abs, "utf8");
    if (raw.charCodeAt(0) === 0xfeff) raw = raw.slice(1);
    try {
      JSON.parse(raw);
    } catch (err) {
      throw new Error("invalid JSON in " + dataPath + ": " + err.message);
    }
    raw = raw.replace(/\\u2028/g, "\\\\u2028").replace(/\\u2029/g, "\\\\u2029");
    const js = "window.__llJsonp && window.__llJsonp(" + JSON.stringify(dataPath) + "," + raw + ");\\n";
    fs.writeFileSync(abs.replace(/\\.json$/i, ".js"), js, "utf8");
    fs.rmSync(abs, { force: true });
    llConverted += 1;
  }
  const leftover = [];
  function checkLibraryJsonLeft(dir) {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const abs = path.join(dir, entry.name);
      if (entry.isDirectory()) checkLibraryJsonLeft(abs);
      else if (entry.name.toLowerCase().endsWith(".json")) leftover.push(abs);
    }
  }
  checkLibraryJsonLeft(llDataDir);
  llJsonLeft = leftover.length;
}
console.log(`converted ${llConverted} library-lillah JSON files to JSONP scripts (.json left in APK assets: ${llJsonLeft})`);
if (llJsonLeft) throw new Error("library-lillah JSON files still present in APK assets");

'''
prep = replace_once(prep, anchor, insert + anchor)
prep_path.write_text(prep, encoding="utf-8")
print("patched android/tools/prepare-assets.mjs")

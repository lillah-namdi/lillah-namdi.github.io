/* Local + CI test for offline library data loading (JSONP on file://, fetch on http).
   Usage: node .github/apkfix/test-jsonp.mjs
   Env: LL_ASSETS  -> prepared library-lillah dir inside APK assets (default: android/app/src/main/assets/www/library-lillah)
        LL_STRICT=1 -> full expectations (19 collections, 98 bukhari books, 7658 hadiths) */
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import assert from "node:assert/strict";

const repo = process.cwd();
const assetsRoot = process.env.LL_ASSETS || path.join(repo, "android/app/src/main/assets/www/library-lillah");
const repoLib = path.join(repo, "library-lillah");
const strict = process.env.LL_STRICT === "1";

function walkFiles(dir, filter, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const abs = path.join(dir, entry.name);
    if (entry.isDirectory()) walkFiles(abs, filter, out);
    else if (filter(abs)) out.push(abs);
  }
  return out;
}

const results = [];
function log(line) {
  console.log(line);
  results.push(line);
}

// ---------- 1) check the APK asset copy: .json converted to .js JSONP ----------
const assetJson = walkFiles(path.join(assetsRoot, "data"), (p) => p.endsWith(".json"));
const assetJs = walkFiles(path.join(assetsRoot, "data"), (p) => p.endsWith(".js"));
assert.equal(assetJson.length, 0, "APK data copy still has .json files");
assert.ok(assetJs.length > 0, "no .js files in APK data copy");

const repoJsons = walkFiles(path.join(repoLib, "data"), (p) => p.endsWith(".json"));
if (strict) assert.equal(assetJs.length, repoJsons.length, "converted .js count differs from repo .json count");
if (fs.existsSync(path.join(repoLib, "data", "manifest.json"))) {
  assert.equal(repoJsons.length, assetJs.length, "converted .js count differs from repo .json count");
}

// sample payload check: wrapper + identical data
function evalWrapper(file) {
  const code = fs.readFileSync(file, "utf8");
  const m = /^window\.__llJsonp && window\.__llJsonp\("([^"]+)",([\s\S]*)\);\n?$/.exec(code);
  assert.ok(m, "wrapper format wrong in " + file);
  assert.ok(m[1].startsWith("data/"), "wrapper path should start with data/: " + m[1]);
  return { dataPath: m[1], data: JSON.parse(m[2]) };
}
for (const rel of ["data/manifest.json", "data/bukhari/1.json"]) {
  const src = path.join(repoLib, rel);
  const conv = path.join(assetsRoot, rel.replace(/\.json$/, ".js"));
  if (fs.existsSync(src) && fs.existsSync(conv)) {
    const w = evalWrapper(conv);
    assert.equal(w.dataPath, rel);
    assert.deepEqual(w.data, JSON.parse(fs.readFileSync(src, "utf8")));
  }
}
log(`assets: ${assetJs.length} JSONP .js files, 0 .json files under APK library-lillah/data`);

// ---------- 2) inline script syntax + fetch replacement ----------
const html = fs.readFileSync(path.join(repoLib, "index.html"), "utf8");
const helperStart = html.indexOf("/* ll-jsonp-start");
const helperEnd = html.indexOf("/* ll-jsonp-end */");
assert.ok(helperStart > 0 && helperEnd > helperStart, "ll-jsonp helper markers missing");
const helperSrc = html.slice(helperStart, helperEnd + "/* ll-jsonp-end */".length);

const loaderStart = html.indexOf("  var manifest = null;");
const loaderEnd = html.indexOf('  window.addEventListener("hashchange", routeBukhari);');
assert.ok(loaderStart > 0 && loaderEnd > loaderStart, "library loader block not found");
const loaderSrc = html.slice(loaderStart, loaderEnd);
const loaderBody = loaderSrc.replace(helperSrc, "");
assert.ok(!/fetch\s*\(/.test(loaderBody), "fetch() still used in library data loader");
const calls = (loaderBody.match(/llLoadJson\s*\(/g) || []).length;
assert.equal(calls, 5, "expected 5 llLoadJson call sites in library loader");
assert.ok(/llLoadJson\("data\/manifest\.json"\)/.test(loaderSrc), "manifest call not switched");
assert.ok(/llLoadJson\("data\/bukhari\/" \+ book \+ "\.json"\)/.test(loaderSrc), "bukhari call not switched");

// syntax-check inline scripts of the library page
const scriptRegex = /<script(?![^>]*\bsrc=)([^>]*)>([\s\S]*?)<\/script>/gi;
let m, checked = 0;
while ((m = scriptRegex.exec(html))) {
  const attrs = m[1] || "";
  const typeMatch = /type\s*=\s*["']([^"']+)["']/i.exec(attrs);
  if (typeMatch && !/javascript|ecmascript|module/i.test(typeMatch[1])) continue;
  const code = m[2];
  if (!code.trim()) continue;
  try {
    new vm.Script(code, { filename: "library-lillah/index.html#script" + checked });
  } catch (err) {
    throw new Error("inline script syntax error: " + err.message);
  }
  checked += 1;
}
log(`syntax: ${checked} inline scripts parsed ok; 5 data loaders now use llLoadJson`);

// ---------- 3) VM harness: file:// JSONP loader ----------
function makeFileContext(dataRoot, protocol) {
  const state = { scriptLoads: 0, fetchCalls: 0, loaded: [] };
  const doc = {
    head: {
      appendChild(el) {
        state.scriptLoads += 1;
        const rel = String(el.src || "");
        state.loaded.push(rel);
        setImmediate(() => {
          const abs = path.join(dataRoot, rel);
          if (!fs.existsSync(abs)) {
            if (typeof el.onerror === "function") el.onerror(new Error("not found"));
            return;
          }
          try {
            vm.runInContext(fs.readFileSync(abs, "utf8"), sandbox, { filename: rel });
            if (typeof el.onload === "function") el.onload();
          } catch (err) {
            if (typeof el.onerror === "function") el.onerror(err);
          }
        });
      },
    },
    createElement(tag) {
      assert.equal(tag, "script");
      return {};
    },
  };
  const sandbox = {
    console,
    Promise,
    setTimeout,
    clearTimeout,
    Object,
    JSON,
    Error,
    String,
    location: { protocol },
    document: doc,
    fetch(url) {
      state.fetchCalls += 1;
      return Promise.reject(new Error("fetch should not be used on " + protocol + ": " + url));
    },
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(helperSrc, sandbox, { filename: "ll-jsonp-helper" });
  assert.equal(typeof sandbox.llLoadJson, "function", "llLoadJson missing");
  return { sandbox, state };
}

function makeHttpContext(dataRoot, protocol = "https:") {
  const state = { scriptLoads: 0, fetchCalls: [], scriptCreated: 0 };
  const doc = {
    head: { appendChild() { state.scriptCreated += 1; } },
    createElement() { state.scriptCreated += 1; return {}; },
  };
  const sandbox = {
    console,
    Promise,
    setTimeout,
    clearTimeout,
    Object,
    JSON,
    Error,
    String,
    location: { protocol },
    document: doc,
    fetch(url) {
      state.fetchCalls.push(url);
      const abs = path.join(dataRoot, url);
      if (!fs.existsSync(abs)) return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
      const text = fs.readFileSync(abs, "utf8");
      return Promise.resolve({ ok: true, status: 200, json: async () => JSON.parse(text) });
    },
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(helperSrc, sandbox, { filename: "ll-jsonp-helper" });
  return { sandbox, state };
}

const { sandbox: fileCtx, state: fileState } = makeFileContext(assetsRoot, "file:");

// manifest
const manifest = await fileCtx.llLoadJson("data/manifest.json");
assert.ok(manifest && Array.isArray(manifest.collections), "manifest collections missing");
if (strict) assert.equal(manifest.collections.length, 19, "manifest should have 19 collections");
log(`file:// manifest: ${manifest.collections.length} collections`);

const manifestLoadsAfterFirst = fileState.scriptLoads;
await fileCtx.llLoadJson("data/manifest.json");
assert.equal(fileState.scriptLoads, manifestLoadsAfterFirst, "manifest should be cached, no extra script tag");

let totalHadiths = 0;
const collectionReport = [];
for (const col of manifest.collections) {
  if (Array.isArray(col.books)) {
    let colTotal = 0;
    let countMismatch = 0;
    for (const book of col.books) {
      const d = await fileCtx.llLoadJson("data/" + col.id + "/" + book.id + ".json");
      assert.ok(d && Array.isArray(d.h), `book ${col.id}/${book.id} has no hadith array`);
      if (typeof book.count === "number" && d.h.length !== book.count) countMismatch += 1;
      colTotal += d.h.length;
    }
    const sumCounts = col.books.reduce((s, b) => s + (b.count || 0), 0);
    assert.ok(colTotal > 0, `collection ${col.id} loaded 0 hadiths`);
    const expectedTotal = typeof col.hadiths === "number" ? col.hadiths : sumCounts;
    const diffNote = colTotal === expectedTotal ? "" : ` (manifest ${expectedTotal})`;
    totalHadiths += colTotal;
    collectionReport.push(`${col.id}: ${col.books.length} books / ${colTotal} hadiths${diffNote}; per-book count diffs: ${countMismatch}`);
  } else if (col.kind === "official") {
    const idxPath = col.index || ("data/" + col.id + "/index.json");
    const idx = await fileCtx.llLoadJson(idxPath);
    assert.ok(idx && Array.isArray(idx.chunks), `official ${col.id} index has no chunks`);
    let colTotal = 0;
    let chapters = 0;
    for (const ck of idx.chunks) {
      const chunk = await fileCtx.llLoadJson("data/" + col.id + "/" + ck.file);
      assert.ok(chunk && Array.isArray(chunk.s), `official chunk ${col.id}/${ck.file} has no sections`);
      for (const sec of chunk.s) {
        assert.ok(sec && Array.isArray(sec.h), `official section missing h in ${col.id}/${ck.file}`);
        colTotal += sec.h.length;
      }
      for (let k = 0; k < (ck.chapters || []).length; k += 1) {
        const sec = chunk.s[k];
        assert.ok(sec && Array.isArray(sec.h), `official chapter ${k} missing in ${col.id}/${ck.file}`);
      }
      chapters += (ck.chapters || []).length;
    }
    if (typeof col.books === "number") {
      assert.ok(chapters >= col.books, `official ${col.id} chapters ${chapters} < ${col.books}`);
    }
    assert.ok(colTotal > 0, `official ${col.id} loaded 0 hadiths`);
    const diffNote = colTotal === col.hadiths ? "" : ` (manifest ${col.hadiths})`;
    totalHadiths += colTotal;
    collectionReport.push(`${col.id}: ${chapters} chapters / ${colTotal} hadiths${diffNote} (official)`);
  } else {
    throw new Error("unknown collection shape " + col.id);
  }
}

// bukhari 1..98
let bukBooks = 0;
let bukHadiths = 0;
for (let n = 1; n <= 98; n += 1) {
  const file = path.join(assetsRoot, "data", "bukhari", n + ".js");
  if (!fs.existsSync(file)) {
    if (strict) throw new Error("missing bukhari book " + n);
    continue;
  }
  const d = await fileCtx.llLoadJson("data/bukhari/" + n + ".json");
  assert.ok(d && Array.isArray(d.h), "bukhari " + n + " has no hadith array");
  bukBooks += 1;
  bukHadiths += d.h.length;
}
if (strict) {
  assert.equal(bukBooks, 98, "bukhari books should be 98");
  assert.equal(bukHadiths, 7658, "bukhari hadiths should be 7658");
}
const stripTashkeel = (s) => String(s || "").replace(/[\u064B-\u065F\u0670]/g, "");
const buk1 = await fileCtx.llLoadJson("data/bukhari/1.json");
assert.ok(String(buk1.b || "").includes("بدء الوحي"), "bukhari book 1 title mismatch");
assert.ok(stripTashkeel((buk1.h[0] || [])[1]).includes("الأعمال"), "bukhari hadith 1 text mismatch");

assert.equal(fileState.fetchCalls, 0, "fetch must not be called on file://");
log(`file:// bukhari: ${bukBooks} books / ${bukHadiths} hadiths; script loads: ${fileState.scriptLoads}`);
log(`file:// collections: ${totalHadiths} hadiths across ${manifest.collections.length} collections`);
for (const line of collectionReport) log("  " + line);

// missing file rejects cleanly
await assert.rejects(() => fileCtx.llLoadJson("data/__does_not_exist__.json"), /jsonp/);
log("file:// missing file rejects cleanly");

// ---------- 4) http(s) mode still uses fetch, no script tags ----------
const { sandbox: httpCtx, state: httpState } = makeHttpContext(repoLib, "https:");
const httpManifest = await httpCtx.llLoadJson("data/manifest.json");
assert.ok(httpManifest && Array.isArray(httpManifest.collections) && httpManifest.collections.length > 0, "http manifest failed");
assert.equal(httpState.scriptCreated, 0, "http mode must not create script tags");
assert.equal(httpState.fetchCalls[0], "data/manifest.json");
const firstBook = httpManifest.collections.find((c) => Array.isArray(c.books) && c.books.length);
if (firstBook) {
  const bookUrl = "data/" + firstBook.id + "/" + firstBook.books[0].id + ".json";
  const bd = await httpCtx.llLoadJson(bookUrl);
  assert.ok(bd && Array.isArray(bd.h), "http book load failed");
  assert.ok(httpState.fetchCalls.includes(bookUrl));
}
log(`https:// fetch mode ok: ${httpState.fetchCalls.length} fetch calls, 0 script tags`);

const file = path.join(repo, ".github", "apkfix", "test-report.txt");
if (fs.existsSync(path.dirname(file))) {
  fs.writeFileSync(file, results.join("\n") + "\n", "utf8");
}
console.log("ALL TESTS PASSED");

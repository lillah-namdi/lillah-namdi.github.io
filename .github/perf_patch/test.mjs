import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { JSDOM, VirtualConsole } from "jsdom";

const repo = process.cwd();
const lib = path.join(repo, "library-lillah");
const html = fs.readFileSync(path.join(lib, "index.html"), "utf8");
const i18n = fs.readFileSync(path.join(repo, "i18n.js"), "utf8");

// ---------- 1. static HTML structure ----------
const secMatches = html.match(/<section\b/g) || [];
assert.ok(secMatches.length < 500, "HTML still has too many sections: " + secMatches.length);
assert.equal((html.match(/data-bukhari-page="/g) || []).length, 98, "98 Bukhari book pages");
assert.equal((html.match(/<section class="full" data-bukhari-view hidden>/g) || []).length, 1, "one shared Bukhari view");
assert.equal(/<a class="back" href="#bukhari-\d+">/.test(html), false, "no per-hadith DOM pages left");
assert.equal((html.match(/data-fiqh-page="/g) || []).length, 50, "fiqh pages kept");
assert.equal((html.match(/data-tahara-page="/g) || []).length, 27, "tahara pages kept");
assert.equal((html.match(/data-islamic-page="/g) || []).length, 12, "islamic pages kept");
assert.ok(html.includes("/i18n.js?v=3"), "i18n cache bumped");
assert.ok(html.includes("/sw.js?v=72"), "sw registration bumped");
assert.ok(fs.readFileSync(path.join(repo, "sw.js"), "utf8").includes("lillah-namdi-v5"), "sw cache bumped");
assert.ok(!i18n.includes("lillah:bukhari-reader"), "old heavy bukhari-reader removed from i18n.js");

const slugsM = html.match(/var BUK_SLUGS = (\{[^;]+\});/);
assert.ok(slugsM, "BUK_SLUGS present");
const BUK_SLUGS = JSON.parse(slugsM[1]);
assert.equal(Object.keys(BUK_SLUGS).length, 98, "98 slugs mapped");

// ---------- 2. data/bukhari completeness ----------
const dataDir = path.join(lib, "data", "bukhari");
let total = 0;
for (let n = 1; n <= 98; n++) {
  const d = JSON.parse(fs.readFileSync(path.join(dataDir, n + ".json"), "utf8"));
  assert.ok(Array.isArray(d.h) && d.h.length > 0, "book " + n + " has hadiths");
  assert.ok(typeof d.b === "string" && d.b.trim(), "book " + n + " has title");
  for (const it of d.h) {
    assert.ok(it.length >= 2 && typeof it[0] === "number" && typeof it[1] === "string" && it[1].trim(), "item ok in book " + n);
  }
  total += d.h.length;
}
assert.equal(total, 7658, "total Bukhari hadiths = 7658");

// ---------- 3. syntax check every inline script + i18n.js ----------
const scripts = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map((m) => m[1]).filter((s) => s.trim());
fs.mkdirSync("/tmp/perfcheck", { recursive: true });
for (let i = 0; i < scripts.length; i++) {
  const f = "/tmp/perfcheck/s" + i + ".js";
  fs.writeFileSync(f, scripts[i]);
  const r = spawnSync(process.execPath, ["--check", f], { encoding: "utf8" });
  assert.equal(r.status, 0, "syntax error in inline script " + i + ": " + r.stderr);
}
const r2 = spawnSync(process.execPath, ["--check", path.join(repo, "i18n.js")], { encoding: "utf8" });
assert.equal(r2.status, 0, "i18n.js syntax: " + r2.stderr);

// ---------- 4. jsdom behaviour tests ----------
const wait = (ms = 40) => new Promise((r) => setTimeout(r, ms));
const vc = new VirtualConsole();
const errors = [];
vc.on("jsdomError", (e) => {
  const s = String(e && e.message || e);
  if (s.includes("Could not parse CSS")) return;
  errors.push(s);
});
vc.on("error", (m) => errors.push("console.error: " + m));

const dom = new JSDOM(html, {
  url: "https://example.test/library-lillah/",
  runScripts: "dangerously",
  pretendToBeVisual: true,
  virtualConsole: vc,
  beforeParse(window) {
    window.scrollTo = () => {};
    window.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    window.Notification = { permission: "default", requestPermission: () => Promise.resolve("default") };
    window.fetch = (url) => {
      let u = String(url).split("?")[0].split("#")[0];
      try { u = decodeURIComponent(u); } catch (e) {}
      if (u.startsWith("/")) u = u.slice(1);
      const p = path.join(lib, u);
      if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) {
        return Promise.resolve({ ok: false, status: 404, json: () => Promise.resolve({}) });
      }
      const txt = fs.readFileSync(p, "utf8");
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(JSON.parse(txt)) });
    };
  },
});
const w = dom.window;
const d = w.document;

async function go(hash) {
  w.location.hash = "#" + hash;
  await wait(10);
  w.dispatchEvent(new w.Event("hashchange"));
  await wait(120);
}
const $ = (sel, root = d) => root.querySelector(sel);
const $$ = (sel, root = d) => [...root.querySelectorAll(sel)];
const isShown = (el) => !!el && !el.hidden;
const view = $("[data-bukhari-view]");

// initial list page
assert.ok(isShown($("[data-library-list]")), "initial library list shown");
assert.ok($$("[data-library-item]").every((el) => el.hidden), "no library item shown initially");

// Bukhari 98-book list page stays static
await go("library-1");
const item1 = $('[data-library-item="1"]');
assert.ok(isShown(item1), "#library-1 shows Bukhari");
assert.equal($$("[data-bukhari-list] a.fiqh-row", item1).length, 98, "98 book buttons on Bukhari page");

// opening book 1 builds 7 rows dynamically
await go("bukhari-1");
const book1 = $('[data-bukhari-page="1"]');
assert.ok(isShown(book1), "#bukhari-1 shows book page");
assert.ok(!isShown(view), "shared view hidden on book page");
let rows = $$(".fiqh-list a.fiqh-row", book1);
assert.equal(rows.length, 7, "book 1 rows built from JSON");
assert.ok(rows[0].textContent.includes("كتاب بدء الوحي (1)"), "label 1: " + rows[0].textContent);
assert.equal(rows[0].getAttribute("href"), "#wahy-1");
assert.equal(rows[6].getAttribute("href"), "#wahy-7");
assert.ok(rows[6].textContent.includes("كتاب بدء الوحي (7)"));

// opening a hadith shows the single reused view with the full text
const b1 = JSON.parse(fs.readFileSync(path.join(dataDir, "1.json"), "utf8"));
await go("wahy-1");
assert.ok(isShown(view), "#wahy-1 shows shared hadith view");
assert.ok(!isShown(book1), "book page hidden on hadith");
assert.equal($("[data-bukhari-view-title]", view).textContent, "كتاب بدء الوحي (1)");
assert.equal($("[data-bukhari-view-back]", view).getAttribute("href"), "#bukhari-1");
assert.equal($("[data-bukhari-view-back-label]", view).textContent, "كتاب بدء الوحي");
assert.ok($("[data-bukhari-view-meta]", view).textContent.includes("صحيح البخاري · كتاب بدء الوحي · رقم الحديث 1"));
assert.equal($("[data-bukhari-view-text]", view).textContent, b1.h[0][1], "hadith text matches data/bukhari/1.json");
assert.equal($$(".fiqh-row", view).length, 0, "no per-hadith sections in view");

// last hadith of the last book (98, tawhid 200)
const b98 = JSON.parse(fs.readFileSync(path.join(dataDir, "98.json"), "utf8"));
await go("tawhid-200");
assert.ok(isShown(view), "#tawhid-200 shows view");
assert.equal($("[data-bukhari-view-text]", view).textContent, b98.h[199][1], "tawhid 200 text");
assert.equal($("[data-bukhari-view-title]", view).textContent, "كتاب التوحيد (200)");

// back to a book page: large list built, previous book list cleared
await go("bukhari-98");
const book98 = $('[data-bukhari-page="98"]');
assert.ok(isShown(book98), "#bukhari-98 shown");
assert.ok(!isShown(view), "view hidden again after back");
assert.equal($$(".fiqh-list a.fiqh-row", book98).length, 200, "book 98 has 200 buttons");
assert.equal($$(".fiqh-list a.fiqh-row", book1).length, 0, "previous book list cleared to keep DOM small");

// back to book 1 again: rebuilt from memory cache
await go("bukhari-1");
assert.equal($$(".fiqh-list a.fiqh-row", book1).length, 7, "book 1 rebuilt");

// big book mid-way (maghazi 517)
await go("maghazi-517");
assert.equal($("[data-bukhari-view-text]", view).textContent.length > 20, true, "maghazi 517 has text");
await go("bukhari-64");
assert.equal($$(".fiqh-list a.fiqh-row", $('[data-bukhari-page="64"]')).length, 517, "maghazi 517 buttons");

// Fiqh book still works (list + chapter content)
await go("library-2");
assert.ok(isShown($('[data-library-item="2"]')), "#library-2 shows fiqh");
assert.equal($$('[data-fiqh-list] a.fiqh-row', $('[data-library-item="2"]')).length, 50, "50 fiqh chapters");
await go("fiqh-1");
assert.ok(isShown($('[data-fiqh-page="1"]')), "#fiqh-1 shows tahara list");
assert.equal($$('[data-tahara-list] a.fiqh-row', $('[data-fiqh-page="1"]')).length, 27, "27 tahara pages");
await go("tahara-1");
const tah = $('[data-tahara-page="1"]');
assert.ok(isShown(tah), "#tahara-1 shown");
assert.ok(tah.textContent.length > 200 && $(".fiqh-read", tah), "tahara-1 keeps its content");

// Islamic library static content
await go("library-5");
assert.ok(isShown($('[data-library-item="5"]')));
await go("allah-1");
const allah1 = $('[data-allah-page="1"]');
assert.ok(isShown(allah1), "#allah-1 shown");
assert.ok($(".fiqh-read", allah1) && allah1.textContent.includes("الله"), "allah-1 keeps content");

// Muslim (dynamic via manifest) still works
await go("library-4");
const item4 = $('[data-library-item="4"]');
assert.equal($$('[data-hadith-books="muslim"] a.fiqh-row', item4).length, 57, "muslim 57 books");
await go("kitab-muslim-0");
const bookView = $("[data-hadith-book-view]");
assert.ok(isShown(bookView), "muslim book view shown");
assert.equal($("[data-hadith-book-title]", bookView).textContent, "المقدمة");
assert.equal($$("[data-hadith-book-list] a.fiqh-row", bookView).length, 91, "muslim intro 91 hadiths");
await go("hadith-muslim-0-0");
const textView = $("[data-hadith-text-view]");
assert.ok(isShown(textView), "muslim hadith view shown");
assert.ok($("[data-hadith-text-p]", textView).textContent.length > 20, "muslim hadith text present");

// unknown hash still falls back to the library list
await go("library-list");
assert.ok(isShown($("[data-library-list]")), "#library-list shows the library list");
assert.ok(!isShown(view) && !isShown(bookView) && !isShown(textView), "views hidden on list");

// ---------- 5. i18n behaviour (light + keeps hadith text untouched) ----------
await go("wahy-1");
const hadithText = $("[data-bukhari-view-text]", view).textContent;
w.eval(i18n);
assert.ok(w.LillahI18n, "i18n loaded");
w.LillahI18n.setLang("en");
await wait(30);
const libTitle = $("[data-library-list] h1");
assert.ok(!/مكتبة/.test(libTitle.textContent), "library heading translated in en: " + libTitle.textContent);
assert.equal($("[data-bukhari-view-text]", view).textContent, hadithText, "hadith text never translated");
w.LillahI18n.setLang("ar");
await wait(30);
assert.equal(libTitle.textContent, "مكتبة لِله نمضي", "arabic restored");

if (errors.length) {
  console.error("Page errors:\n" + errors.join("\n"));
}
assert.equal(errors.length, 0, "no runtime errors in page scripts");
console.log("ALL DOM TESTS PASSED");

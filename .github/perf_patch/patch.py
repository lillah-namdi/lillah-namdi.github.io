# -*- coding: utf-8 -*-
import re, json, os, sys, hashlib

ROOT = os.getcwd()
IDX = os.path.join(ROOT, "library-lillah", "index.html")
I18N = os.path.join(ROOT, "i18n.js")
SW = os.path.join(ROOT, "sw.js")
DATA = os.path.join(ROOT, "library-lillah", "data", "bukhari")

SLUGS = json.load(open(os.path.join(os.path.dirname(__file__), "slugs.json"), encoding="utf-8"))

def readf(p):
    with open(p, "r", encoding="utf-8") as f:
        return f.read()

def writef(p, s):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)

html = readf(IDX)
orig_bytes = len(html.encode("utf-8"))
orig_sections = len(re.findall(r"<section\b", html))
orig_anchors = len(re.findall(r"<a\s", html))
orig_svgs = len(re.findall(r"<svg\b", html))

# ---- 1. read the 98 Bukhari book sections (static book list pages) ----
book_re = re.compile(r'<section class="full" data-bukhari-page="(\d+)" hidden>([\s\S]*?)</section>')
books = {}
for m in book_re.finditer(html):
    n = int(m.group(1)); body = m.group(2)
    h1m = re.search(r"<h1>(.*?)</h1>", body)
    h1 = h1m.group(1) if h1m else ""
    rows = re.findall(r'<a class="fiqh-row" href="#([a-z0-9]+)-(\d+)"', body)
    slugs = sorted(set(a for a, b in rows))
    assert len(slugs) == 1, (n, slugs)
    slug = slugs[0]
    nums = [int(b) for a, b in rows]
    assert nums == list(range(1, len(nums) + 1)), (n, len(nums))
    assert SLUGS.get(slug) == n, (n, slug, SLUGS.get(slug))
    books[n] = {"title": h1, "slug": slug, "count": len(nums), "match": m}
assert len(books) == 98, len(books)
assert sum(b["count"] for b in books.values()) == 7658

# ---- 2. remove the 7658 Bukhari hadith sections (empty page-head only) ----
had_re = re.compile(r'<section class="full" data-([a-z0-9]+)-page="(\d+)" hidden>\s*<div class="page-head">\s*<a class="back" href="#bukhari-(\d+)">[\s\S]*?</section>\n?')
had_matches = list(had_re.finditer(html))
assert len(had_matches) == 7658, len(had_matches)
for m in had_matches:
    body = m.group(0)
    assert "data-bukhari-read" not in body and "fiqh-read" not in body, "hadith section not empty"
    assert m.group(1) in SLUGS, m.group(1)
    assert SLUGS[m.group(1)] == int(m.group(3)), (m.group(1), m.group(3))

edits = []  # (start, end, replacement)

for m in had_matches:
    edits.append((m.start(), m.end(), ""))

# ---- 3. empty the per-book static lists (built dynamically from data/bukhari/N.json) ----
for n, b in books.items():
    m = b["match"]
    body = m.group(2)
    new_body, cnt = re.subn(r'(<div class="fiqh-list" data-' + re.escape(b["slug"]) + r'-list>)[\s\S]*?</div>',
                            r'\1</div>', body, count=1)
    assert cnt == 1, n
    assert 'class="fiqh-row"' not in new_body
    # verify anchors removed count equals book count
    removed = len(re.findall(r'<a class="fiqh-row"', body)) - len(re.findall(r'<a class="fiqh-row"', new_body))
    assert removed == b["count"], (n, removed, b["count"])
    edits.append((m.start(), m.end(), '<section class="full" data-bukhari-page="%d" hidden>%s</section>' % (n, new_body)))

# ---- 4. add one shared Bukhari hadith view section right after the last book section ----
last_end = max(b["match"].end() for b in books.values())
VIEW_HTML = '''
<section class="full" data-bukhari-view hidden>
  <div class="page-head">
    <a class="back" data-bukhari-view-back href="#library-1"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span data-bukhari-view-back-label>صحيح البخاري</span></a>
    <h1 data-bukhari-view-title></h1>
  </div>
  <article class="fiqh-read" data-no-i18n>
    <p class="fiqh-sep" data-bukhari-view-meta></p>
    <p class="fiqh-p" data-bukhari-view-text></p>
  </article>
</section>
'''
edits.append((last_end, last_end, VIEW_HTML))

# ---- 5. replace the bloated router (script 5) with a compact generic router ----
anchor_router = 'var chapters = root.querySelectorAll("[data-fiqh-page]");'
i5 = html.find(anchor_router)
assert i5 > 0
r_start = html.rfind("<script>", 0, i5)
r_end = html.find("</script>", i5) + len("</script>")
assert r_start > 0 and r_end > r_start
old_router = html[r_start:r_end]
assert 'querySelectorAll("[data-bukhari-page]")' in old_router
assert html.count(anchor_router) == 1

NEW_ROUTER = r'''<script>
(function () {
  "use strict";
  var root = document.querySelector("[data-library-page]");
  if (!root) return;
  var list = root.querySelector("[data-library-list]");
  var items = root.querySelectorAll("[data-library-item]");
  var sections = root.querySelectorAll("section");
  var index = {};
  for (var i = 0; i < sections.length; i++) {
    var el = sections[i];
    if (el.hasAttribute("data-library-item") || el.hasAttribute("data-library-list")) continue;
    var attrs = el.attributes || [];
    for (var a = 0; a < attrs.length; a++) {
      var name = attrs[a].name || "";
      if (name.length > 10 && name.indexOf("data-") === 0 && name.slice(-5) === "-page") {
        var key = name.slice(5, -5);
        if (!index[key]) index[key] = {};
        index[key][attrs[a].value] = el;
      }
    }
  }
  function currentHash() {
    try { return String(window.location.hash || "").replace(/^#/, ""); } catch (e) { return ""; }
  }
  function show() {
    var hash = currentHash();
    var chosen = null;
    var page = null;
    var lm = /^library-([0-9]+)$/.exec(hash);
    if (lm) {
      for (var i = 0; i < items.length; i++) {
        if (items[i].getAttribute("data-library-item") === lm[1]) { chosen = items[i]; break; }
      }
    } else if (hash && hash !== "library-list") {
      var pm = /^([a-z0-9]+)-([0-9]+)$/.exec(hash);
      if (pm && index[pm[1]]) page = index[pm[1]][pm[2]] || null;
    }
    var solid = !!(chosen || page);
    if (list) list.hidden = solid;
    for (var j = 0; j < items.length; j++) items[j].hidden = items[j] !== chosen;
    for (var k = 0; k < sections.length; k++) {
      var s = sections[k];
      if (s === list || s.hasAttribute("data-library-item")) continue;
      s.hidden = s !== page;
    }
    if (solid && window.scrollTo) window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", show);
  show();
})();
</script>'''
edits.append((r_start, r_end, NEW_ROUTER))

# ---- 6. rewrite script 6 (hadith collections + dynamic Bukhari list/view) ----
s6_start = html.find('<script data-hadith-dynamic>')
assert s6_start > 0
s6_end = html.find("</script>", s6_start) + len("</script>")
s6 = html[s6_start:s6_end]
marker = "  var bukhariPages = [];"
mi = s6.find(marker)
assert mi > 0
head6 = s6[len("<script data-hadith-dynamic>"):mi]

slug_json = json.dumps(SLUGS, ensure_ascii=False, separators=(",", ":"))
NEW_BUK = r'''  /* --- dynamic Sahih al-Bukhari: lists + one reused hadith view (data/bukhari/N.json) --- */
  var BUK_SLUGS = __SLUGS__;
  var BUK_BOOKS = {};
  for (var bukSl in BUK_SLUGS) { if (Object.prototype.hasOwnProperty.call(BUK_SLUGS, bukSl)) BUK_BOOKS[BUK_SLUGS[bukSl]] = bukSl; }
  var bukSecs = {};
  (function () {
    var allSecs = root.querySelectorAll("section[data-bukhari-page]");
    for (var i = 0; i < allSecs.length; i++) bukSecs[allSecs[i].getAttribute("data-bukhari-page")] = allSecs[i];
  })();
  var bukView = root.querySelector("[data-bukhari-view]");
  var bukViewBack = bukView ? bukView.querySelector("[data-bukhari-view-back]") : null;
  var bukViewBackLabel = bukView ? bukView.querySelector("[data-bukhari-view-back-label]") : null;
  var bukViewTitle = bukView ? bukView.querySelector("[data-bukhari-view-title]") : null;
  var bukViewMeta = bukView ? bukView.querySelector("[data-bukhari-view-meta]") : null;
  var bukViewText = bukView ? bukView.querySelector("[data-bukhari-view-text]") : null;
  var bukCache = {};
  var bukPending = {};
  var bukListSeq = 0;
  var bukViewSeq = 0;
  var bukLastList = null;
  var bukCurrent = "";

  function bukLoad(book) {
    if (bukCache[book]) return Promise.resolve(bukCache[book]);
    if (bukPending[book]) return bukPending[book];
    bukPending[book] = fetch("data/bukhari/" + book + ".json").then(function (r) {
      if (!r.ok) throw new Error("bukhari " + r.status);
      return r.json();
    }).then(function (d) {
      bukCache[book] = d;
      delete bukPending[book];
      return d;
    }).catch(function (err) {
      delete bukPending[book];
      throw err;
    });
    return bukPending[book];
  }
  function bukEsc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function bukRowHtml(slug, title, n) {
    return '<a class="fiqh-row" href="#' + slug + '-' + n + '"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg><span class="fiqh-title">' + bukEsc(title + " (" + n + ")") + '</span><span class="fiqh-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span></a>';
  }
  function bukItemNum(item, i) {
    if (item && item.length > 2 && item[2] !== null && item[2] !== undefined) return item[2];
    if (item && item[0] !== null && item[0] !== undefined) return item[0];
    return i + 1;
  }
  function bukFillList(book) {
    var sec = bukSecs[book];
    if (!sec) return;
    var box = sec.querySelector(".fiqh-list");
    if (!box) return;
    if (lastRouteHash === "bukhari-" + book && box.getAttribute("data-buk-ready") === "1") return;
    if (bukLastList && bukLastList !== box) {
      bukLastList.innerHTML = "";
      bukLastList.removeAttribute("data-buk-ready");
      bukLastList.removeAttribute("data-buk-loading");
    }
    bukLastList = box;
    if (box.getAttribute("data-buk-ready") === "1") return;
    if (box.getAttribute("data-buk-loading") === "1") return;
    box.setAttribute("data-buk-loading", "1");
    var token = ++bukListSeq;
    var slug = BUK_BOOKS[book] || "";
    var h1 = sec.querySelector("h1");
    var title = h1 ? (h1.textContent || "").trim() : "";
    box.innerHTML = '<div class="fiqh-row">جارٍ التحميل…</div>';
    bukLoad(book).then(function (d) {
      if (token !== bukListSeq || bukLastList !== box) return;
      box.removeAttribute("data-buk-loading");
      var arr = (d && d.h) || [];
      var tt = title || (d && d.b) || "";
      var out = [];
      for (var i = 0; i < arr.length; i++) {
        out.push(bukRowHtml(slug, tt, bukItemNum(arr[i], i)));
      }
      box.innerHTML = out.length ? out.join("") : '<div class="fiqh-row">لا توجد أحاديث</div>';
      box.setAttribute("data-buk-ready", "1");
    }, function () {
      if (token !== bukListSeq || bukLastList !== box) return;
      box.removeAttribute("data-buk-loading");
      box.innerHTML = '<div class="fiqh-row">تعذر تحميل الأحاديث</div>';
    });
  }
  function bukShowHadith(slug, n) {
    var book = BUK_SLUGS[slug];
    if (!book || !bukView) return false;
    hideAllSections(bukView);
    if (bookView) bookView.hidden = true;
    if (textView) textView.hidden = true;
    bukView.hidden = false;
    var sec = bukSecs[book];
    var h1 = sec ? sec.querySelector("h1") : null;
    var title = h1 ? (h1.textContent || "").trim() : "";
    if (bukViewBack) bukViewBack.setAttribute("href", "#bukhari-" + book);
    if (bukViewBackLabel) bukViewBackLabel.textContent = title;
    if (bukViewTitle) bukViewTitle.textContent = title + " (" + n + ")";
    if (bukViewMeta) bukViewMeta.textContent = "صحيح البخاري · " + title + " · رقم الحديث " + n;
    if (bukViewText) bukViewText.textContent = "جارٍ التحميل…";
    var token = ++bukViewSeq;
    bukLoad(book).then(function (d) {
      if (token !== bukViewSeq) return;
      var arr = (d && d.h) || [];
      var item = null;
      for (var i = 0; i < arr.length; i++) {
        if (arr[i] && Number(arr[i][0]) === n) { item = arr[i]; break; }
      }
      if (!item) item = arr[n - 1] || null;
      var tt = (d && d.b) || title;
      if (!item || typeof item[1] !== "string" || !item[1].trim()) {
        if (bukViewMeta) bukViewMeta.textContent = "صحيح البخاري · " + tt + " · رقم الحديث " + n;
        if (bukViewText) bukViewText.textContent = "لم يُعثر على الحديث";
        return;
      }
      var num = bukItemNum(item, n - 1);
      if (bukViewBackLabel) bukViewBackLabel.textContent = tt;
      if (bukViewTitle) bukViewTitle.textContent = tt + " (" + num + ")";
      if (bukViewMeta) bukViewMeta.textContent = "صحيح البخاري · " + tt + " · رقم الحديث " + num;
      if (bukViewText) bukViewText.textContent = item[1];
    }, function () {
      if (token !== bukViewSeq) return;
      if (bukViewText) bukViewText.textContent = "تعذر تحميل الحديث";
    });
    return true;
  }
  var lastRouteHash = "";
  function routeBukhari() {
    var hash = currentHash();
    var sm = /^([a-z0-9]+)-([0-9]+)$/.exec(hash);
    if (sm && BUK_SLUGS[sm[1]]) {
      if (lastRouteHash !== hash && window.scrollTo) window.scrollTo(0, 0);
      lastRouteHash = hash;
      bukShowHadith(sm[1], parseInt(sm[2], 10));
      return;
    }
    bukViewSeq++;
    if (bukView) bukView.hidden = true;
    var bm = /^bukhari-([0-9]+)$/.exec(hash);
    if (bm) {
      if (lastRouteHash !== hash && window.scrollTo) window.scrollTo(0, 0);
      lastRouteHash = hash;
      bukFillList(bm[1]);
      return;
    }
    lastRouteHash = hash;
  }
  window.addEventListener("hashchange", routeBukhari);
  routeBukhari();
})();
</script>'''.replace("__SLUGS__", slug_json)

new_s6 = '<script data-hadith-dynamic>' + head6 + NEW_BUK
edits.append((s6_start, s6_end, new_s6))

# ---- 7. cache-busting versions in index.html ----
assert html.count('/i18n.js?v=2') == 1
assert html.count('/sw.js?v=71') == 1

edits.sort(key=lambda x: (x[0], x[1]), reverse=True)
# check no overlaps
for i in range(1, len(edits)):
    if edits[i][1] > edits[i - 1][0]:
        raise SystemExit("overlapping edits: %r %r" % (edits[i], edits[i-1]))
for start, end, rep in edits:
    html = html[:start] + rep + html[end:]

assert html.count('/i18n.js?v=2') == 1
html = html.replace('/i18n.js?v=2', '/i18n.js?v=3')
assert html.count('/sw.js?v=71') == 1
html = html.replace('/sw.js?v=71', '/sw.js?v=72')

# sanity post-checks on HTML
assert html.count('data-bukhari-page="') >= 98
assert html.count('data-bukhari-view') >= 1
assert not re.search(r'<a class="back" href="#bukhari-\d+">', html), "old hadith sections remain"
assert len(re.findall(r'<section class="full" data-bukhari-page="\d+" hidden>', html)) == 98
assert 'data-fiqh-page="1"' in html and 'data-fiqh-page="50"' in html
assert 'data-islamic-page="1"' in html and 'data-islamic-page="12"' in html
assert html.count('<div class="fiqh-list" data-wahy-list></div>') == 1

new_bytes = len(html.encode("utf-8"))
new_sections = len(re.findall(r"<section\b", html))
new_anchors = len(re.findall(r"<a\s", html))
new_svgs = len(re.findall(r"<svg\b", html))
writef(IDX, html)

# ---- 8. i18n.js: lighter walk + remove old per-section Bukhari reader block ----
i18n = readf(I18N)
orig_i18n_bytes = len(i18n.encode("utf-8"))
assert "/* lillah:bukhari-reader v2" in i18n
cut = i18n.find("/* lillah:bukhari-reader v2")
i18n = i18n[:cut].rstrip() + "\n"

reps = [
("  var textOrig = typeof WeakMap !== \"undefined\" ? new WeakMap() : null;\n  var attrOrig = typeof WeakMap !== \"undefined\" ? new WeakMap() : null;",
 "  var textOrig = typeof WeakMap !== \"undefined\" ? new WeakMap() : null;\n  var attrOrig = typeof WeakMap !== \"undefined\" ? new WeakMap() : null;\n  var dirtied = false;"),
("""  function processText(node) {
    if (!node || node.nodeType !== 3) return;
    var parent = node.parentNode;
    if (!parent || parent.nodeType !== 1) return;
    if (closestSkip(parent)) return;
    var cur = node.nodeValue || "";
    var orig = (textOrig && textOrig.get(node)) || cur;
    if (norm(cur) === "") return;
    if (lang === "ar") {
      if (textOrig && textOrig.has(node)) { node.nodeValue = orig; textOrig.delete(node); }
      return;
    }
    if (!hasArabic(orig)) return;""",
 """  function processText(node) {
    if (!node || node.nodeType !== 3) return;
    var parent = node.parentNode;
    if (!parent || parent.nodeType !== 1) return;
    var cur = node.nodeValue || "";
    var orig = (textOrig && textOrig.get(node)) || cur;
    if (lang === "ar") {
      if (textOrig && textOrig.has(node)) { node.nodeValue = orig; textOrig.delete(node); }
      return;
    }
    if (closestSkip(parent)) return;
    if (norm(cur) === "") return;
    if (!hasArabic(orig)) return;"""),
("""    if (cur !== nextVal) {
      if (textOrig) textOrig.set(node, orig);
      node.nodeValue = nextVal;
    }""",
 """    if (cur !== nextVal) {
      if (textOrig) textOrig.set(node, orig);
      node.nodeValue = nextVal;
      dirtied = true;
    }"""),
("""    if (cur !== out) {
      if (map) map[attr] = orig;
      el.setAttribute(attr, out);
    }""",
 """    if (cur !== out) {
      if (map) map[attr] = orig;
      el.setAttribute(attr, out);
      dirtied = true;
    }"""),
("""  function walk(root) {
    if (!root) return;
    if (root.nodeType === 3) { processText(root); return; }""",
 """  function walk(root) {
    if (!root) return;
    if (lang === "ar" && !dirtied) return;
    if (root.nodeType === 3) { processText(root); return; }"""),
("""    walk(document.body || document.documentElement);
    if (!document.body) walk(document.documentElement);
    processTitle();
    refreshModal();""",
 """    walk(document.body || document.documentElement);
    if (!document.body) walk(document.documentElement);
    if (lang === "ar") dirtied = false;
    processTitle();
    refreshModal();"""),
("""  function schedule() {
    if (scheduled) return;""",
 """  function schedule() {
    if (lang === "ar" && !dirtied) return;
    if (scheduled) return;"""),
("""    observer = new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {""",
 """    observer = new MutationObserver(function (muts) {
      if (lang === "ar" && !dirtied) return;
      for (var i = 0; i < muts.length; i++) {"""),
]
for old, new in reps:
    assert i18n.count(old) == 1, "i18n pattern not unique/found: " + old[:60]
    i18n = i18n.replace(old, new)
writef(I18N, i18n)
new_i18n_bytes = len(i18n.encode("utf-8"))

# ---- 9. sw.js cache bump ----
sw = readf(SW)
assert "const CACHE = 'lillah-namdi-v4';" in sw
sw = sw.replace("const CACHE = 'lillah-namdi-v4';", "const CACHE = 'lillah-namdi-v5';")
writef(SW, sw)

# ---- 10. verify data/bukhari matches the 98 books (7658 hadiths) ----
files = sorted([f for f in os.listdir(DATA) if re.fullmatch(r"\d+\.json", f)], key=lambda x: int(x.split(".")[0]))
assert len(files) == 98, len(files)
total_h = 0
for n in range(1, 99):
    d = json.load(open(os.path.join(DATA, "%d.json" % n), encoding="utf-8"))
    h = d.get("h") or []
    assert len(h) == books[n]["count"], (n, len(h), books[n]["count"])
    for item in h:
        assert isinstance(item[0], (int, float)) and isinstance(item[1], str) and item[1].strip(), (n, item[0])
    total_h += len(h)
assert total_h == 7658, total_h

report = {
    "html_bytes_before": orig_bytes,
    "html_bytes_after": new_bytes,
    "html_sections_before": orig_sections,
    "html_sections_after": new_sections,
    "html_anchors_before": orig_anchors,
    "html_anchors_after": new_anchors,
    "html_svgs_before": orig_svgs,
    "html_svgs_after": new_svgs,
    "i18n_bytes_before": orig_i18n_bytes,
    "i18n_bytes_after": new_i18n_bytes,
    "bukhari_books": 98,
    "bukhari_hadith_items": total_h,
    "bukhari_html_sections_removed": 7658,
    "sw_cache": "lillah-namdi-v5",
}
print(json.dumps(report, ensure_ascii=False, indent=2))

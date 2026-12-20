#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بناء بيانات كتب الحديث (مسلم والسنن الأربعة) ودمجها في مكتبة لِله نمضي.
يقرأ ملفات hadith-json الخام (أو يزيلها من GitHub عند غياب --raw-dir)، ثم:
  - يكتب library-lillah/data/<collection>/<book>.json و data/manifest.json
  - يعدّل library-lillah/index.html (ترتيب المكتبة + أزرار وقراءة ديناميكية)
  - يرفع إصدار sw.js
"""
import argparse, hashlib, json, os, re, sys, urllib.request

BASE_URL = "https://raw.githubusercontent.com/AhmedBaset/hadith-json/ca32fd72aa16eeeb9a819c80bb65c9e78766532d/db/by_book/the_9_books/"
COLLECTIONS = [
    ("muslim", "muslim.json", "صحيح مسلم", "530ed720dea65c7eb4d6ebfef86e9be22ed284f3cb2d33e33d1d66c8318fd24f"),
    ("abudawud", "abudawud.json", "سنن أبي داود", "7bfced5699eed170bd996601f810863b8fb171c48f093925de4c54e4d194a0bd"),
    ("tirmidhi", "tirmidhi.json", "جامع الترمذي", "e6fa74f574f6f5e6b4d90bef77e00e672af5ee92901a1eb8da99eefb8858daa1"),
    ("nasai", "nasai.json", "سنن النسائي", "07c94b52058c781943cfc0f2ddf15af5877c0e134e71b286d40f14aaeb67e7ce"),
    ("ibnmajah", "ibnmajah.json", "سنن ابن ماجه", "081fb0e9b715c0b9e67de8d6a88276b80f88ec48517e3564b7bd9e8ff9a2312f"),
]

def clean(t):
    t = (t or "").strip()
    return re.sub(r"\s+", " ", t)

def fetch_raw(fname, expect_sha, raw_dir):
    if raw_dir:
        p = os.path.join(raw_dir, fname)
        data = open(p, "rb").read()
    else:
        url = BASE_URL + fname
        req = urllib.request.Request(url, headers={"User-Agent": "lillah-namdi-library/1.0"})
        data = urllib.request.urlopen(req, timeout=180).read()
    got = hashlib.sha256(data).hexdigest()
    if got != expect_sha:
        raise RuntimeError("sha256 mismatch for %s: %s" % (fname, got))
    return json.loads(data.decode("utf-8"))

def build_data(root, raw_dir):
    out_root = os.path.join(root, "library-lillah", "data")
    collections = []
    for cid, fname, title, sha in COLLECTIONS:
        d = fetch_raw(fname, sha, raw_dir)
        hadiths = d["hadiths"]
        chapters = {c["id"]: c["arabic"] for c in d["chapters"]}
        order = sorted(chapters.keys(), key=lambda k: (0 if k == 0 else 1, 35.5 if k is None else k))
        outdir = os.path.join(out_root, cid)
        os.makedirs(outdir, exist_ok=True)
        books = []
        total = 0
        for b in order:
            items = [x for x in hadiths if x["chapterId"] == b]
            items.sort(key=lambda x: x["idInBook"])
            obj = {"b": chapters[b], "h": [[x["idInBook"], clean(x["arabic"])] for x in items]}
            key = "x" if b is None else str(b)
            with open(os.path.join(outdir, key + ".json"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
            total += len(items)
            books.append({"id": key, "title": chapters[b], "count": len(items)})
        collections.append({"id": cid, "title": title, "books": books})
        print("[data]", cid, len(books), "books", total, "hadiths")
    with open(os.path.join(out_root, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump({"collections": collections}, fh, ensure_ascii=False, separators=(",", ":"))
    print("[data] manifest written")

ICON_BOOK = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg>'
def tile(cls, href, icon, label):
    return '    <a class="tile %s" href="%s">%s<span>%s</span></a>' % (cls, href, icon, label)

NEW_TILES = "\n".join([
    '  <div class="tiles" style="grid-template-columns:repeat(2,minmax(0,1fr))">',
    tile("t-dusk", "#library-3", '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-moon"></use></svg>', "تفسير الأحلام"),
    '    <a class="tile t-clay" style="min-height:5.4rem;font-size:1rem" href="#library-5"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-mosque"></use></svg><span>المكتبة الإسلامية</span></a>',
    '  </div>',
    '  <h2 class="block-title">كتب الحديث</h2>',
    '  <div class="tiles" style="grid-template-columns:repeat(2,minmax(0,1fr))">',
    tile("t-sage", "#library-1", ICON_BOOK, "صحيح البخاري"),
    tile("t-mist", "#library-4", ICON_BOOK, "صحيح مسلم"),
    tile("t-olive", "#library-6", ICON_BOOK, "سنن أبي داود"),
    tile("t-clay", "#library-7", ICON_BOOK, "جامع الترمذي"),
    tile("t-dusk", "#library-8", ICON_BOOK, "سنن النسائي"),
    tile("t-sage", "#library-9", ICON_BOOK, "سنن ابن ماجه"),
    '    <a class="tile t-sand" href="#library-2"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-scroll"></use></svg><span>كتاب الفقه</span></a>',
    '  </div>',
])

BACK_SVG = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg>'

def collection_section(item_id, title, cid):
    return """<section class="full" data-library-item="%s" hidden>
  <div class="page-head">
    <a class="back" href="#library-list">%s<span>مكتبة لِله نمضي</span></a>
    <h1>%s</h1>
  </div>
  <div class="fiqh-list" data-hadith-books="%s"></div>
</section>""" % (item_id, BACK_SVG, title, cid)

NEW_VIEWS = """<section class="full" data-hadith-book-view hidden>
  <div class="page-head">
    <a class="back" href="#library-list" data-hadith-book-back>%s<span data-hadith-book-back-label>مكتبة لِله نمضي</span></a>
    <h1 data-hadith-book-title></h1>
  </div>
  <div class="fiqh-list" data-hadith-book-list></div>
</section>
<section class="full" data-hadith-text-view hidden>
  <div class="page-head">
    <a class="back" href="#library-list" data-hadith-text-back>%s<span data-hadith-text-back-label></span></a>
    <h1 data-hadith-text-title></h1>
  </div>
  <article class="fiqh-read" data-hadith-text-body>
    <p class="fiqh-sep" data-hadith-meta></p>
    <p class="fiqh-p" data-hadith-text-p></p>
  </article>
</section>""" % (BACK_SVG, BACK_SVG)

NEW_SCRIPT = r"""<script data-hadith-dynamic>
(function () {
  var root = document.querySelector("[data-library-page]");
  if (!root) return;
  if (root.getAttribute("data-hadith-init") === "1") return;
  root.setAttribute("data-hadith-init", "1");
  var items = root.querySelectorAll("[data-library-item]");
  var bookView = root.querySelector("[data-hadith-book-view]");
  var textView = root.querySelector("[data-hadith-text-view]");
  if (!bookView || !textView) return;
  var bookBack = bookView.querySelector("[data-hadith-book-back]");
  var bookBackLabel = bookView.querySelector("[data-hadith-book-back-label]");
  var bookTitle = bookView.querySelector("[data-hadith-book-title]");
  var bookList = bookView.querySelector("[data-hadith-book-list]");
  var textBack = textView.querySelector("[data-hadith-text-back]");
  var textBackLabel = textView.querySelector("[data-hadith-text-back-label]");
  var textTitle = textView.querySelector("[data-hadith-text-title]");
  var textMeta = textView.querySelector("[data-hadith-meta]");
  var textP = textView.querySelector("[data-hadith-text-p]");
  var containers = root.querySelectorAll("[data-hadith-books]");
  var manifest = null;
  var manifestPromise = null;
  var bookPromises = {};
  var bookData = {};
  var currentRoute = "";

  function makeRow(href, label) {
    var a = document.createElement("a");
    a.className = "fiqh-row";
    a.setAttribute("href", href);
    a.innerHTML = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg><span class="fiqh-title"></span><span class="fiqh-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span>';
    a.querySelector(".fiqh-title").textContent = label;
    return a;
  }
  function messageRow(text) {
    var d = document.createElement("div");
    d.className = "fiqh-row";
    d.textContent = text;
    return d;
  }
  function sectionFor(col) {
    var c = root.querySelector('[data-hadith-books="' + col + '"]');
    if (!c) return null;
    var sec = c;
    while (sec && sec !== root) {
      if (sec.getAttribute && sec.getAttribute("data-library-item")) return sec;
      sec = sec.parentNode;
    }
    return null;
  }
  function sectionTitle(sec) {
    if (!sec) return "مكتبة لِله نمضي";
    var h = sec.querySelector("h1");
    return h ? h.textContent : "مكتبة لِله نمضي";
  }
  function currentHash() {
    try { return String(window.location.hash || "").replace(/^#/, ""); } catch (e) { return ""; }
  }
  function isRoute(h) { return currentHash() === h; }
  function hideAllSections(except) {
    var secs = root.querySelectorAll("section");
    for (var i = 0; i < secs.length; i++) {
      if (secs[i] !== except) secs[i].hidden = true;
    }
  }
  function colInfo(id) {
    if (!manifest || !manifest.collections) return null;
    for (var i = 0; i < manifest.collections.length; i++) {
      if (manifest.collections[i].id === id) return manifest.collections[i];
    }
    return null;
  }
  function fillBookLists() {
    Array.prototype.forEach.call(containers, function (box) {
      if (box.getAttribute("data-filled") === "1") return;
      var col = box.getAttribute("data-hadith-books");
      var info = colInfo(col);
      if (!info) return;
      box.innerHTML = "";
      (info.books || []).forEach(function (b) {
        box.appendChild(makeRow("#kitab-" + col + "-" + b.id, b.title));
      });
      box.setAttribute("data-filled", "1");
    });
  }
  function loadManifest() {
    if (manifestPromise) return manifestPromise;
    manifestPromise = fetch("data/manifest.json").then(function (r) {
      if (!r.ok) throw new Error("manifest " + r.status);
      return r.json();
    }).then(function (data) {
      manifest = data;
      fillBookLists();
      return data;
    }).catch(function (err) {
      manifestPromise = null;
      throw err;
    });
    return manifestPromise;
  }
  function getBook(col, key) {
    var id = col + "/" + key;
    if (bookData[id]) return Promise.resolve(bookData[id]);
    if (bookPromises[id]) return bookPromises[id];
    bookPromises[id] = fetch("data/" + col + "/" + key + ".json").then(function (r) {
      if (!r.ok) throw new Error("book " + r.status);
      return r.json();
    }).then(function (data) {
      bookData[id] = data;
      delete bookPromises[id];
      return data;
    }).catch(function (err) {
      delete bookPromises[id];
      throw err;
    });
    return bookPromises[id];
  }
  function showBook(col, key, hash) {
    var sec = sectionFor(col);
    var colTitle = sectionTitle(sec);
    var itemId = sec ? sec.getAttribute("data-library-item") : "list";
    bookBack.setAttribute("href", "#library-" + itemId);
    bookBackLabel.textContent = colTitle;
    bookTitle.textContent = "";
    bookList.innerHTML = "";
    bookList.appendChild(messageRow("جارٍ التحميل…"));
    getBook(col, key).then(function (d) {
      if (!isRoute(hash)) return;
      var title = (d && d.b) || "";
      bookTitle.textContent = title;
      bookList.innerHTML = "";
      var arr = (d && d.h) || [];
      for (var i = 0; i < arr.length; i++) {
        bookList.appendChild(makeRow("#hadith-" + col + "-" + key + "-" + i, title + " (" + arr[i][0] + ")"));
      }
      if (!arr.length) bookList.appendChild(messageRow("لا توجد أحاديث"));
    }).catch(function () {
      if (!isRoute(hash)) return;
      bookList.innerHTML = "";
      bookList.appendChild(messageRow("تعذر تحميل الأحاديث"));
    });
  }
  function showHadith(col, key, idx, hash) {
    var sec = sectionFor(col);
    var colTitle = sectionTitle(sec);
    textBack.setAttribute("href", "#kitab-" + col + "-" + key);
    textBackLabel.textContent = "";
    textTitle.textContent = "";
    textMeta.textContent = "";
    textP.textContent = "جارٍ التحميل…";
    getBook(col, key).then(function (d) {
      if (!isRoute(hash)) return;
      var title = (d && d.b) || "";
      var arr = (d && d.h) || [];
      var item = arr[idx];
      if (!item) {
        textP.textContent = "لم يُعثر على الحديث";
        return;
      }
      textBackLabel.textContent = title;
      textTitle.textContent = title + " (" + item[0] + ")";
      textMeta.textContent = colTitle + " · " + title + " · رقم الحديث " + item[0];
      textP.textContent = item[1];
    }).catch(function () {
      if (!isRoute(hash)) return;
      textP.textContent = "تعذر تحميل الحديث";
    });
  }
  function route() {
    var hash = currentHash();
    var bookM = /^kitab-([a-z]+)-([a-z0-9]+)$/.exec(hash);
    var textM = /^hadith-([a-z]+)-([a-z0-9]+)-([0-9]+)$/.exec(hash);
    var libM = /^library-([0-9]+)$/.exec(hash);
    if (!bookM && !textM) {
      bookView.hidden = true;
      textView.hidden = true;
      if (libM) {
        var sec = root.querySelector('[data-library-item="' + libM[1] + '"]');
        var box = sec ? sec.querySelector("[data-hadith-books]") : null;
        if (box) {
          loadManifest().then(function () {
            fillBookLists();
          }).catch(function () {
            if (box.getAttribute("data-filled") !== "1") {
              box.innerHTML = "";
              box.appendChild(messageRow("تعذر تحميل القائمة"));
            }
          });
        }
      }
      return;
    }
    if (currentRoute !== hash && window.scrollTo) window.scrollTo(0, 0);
    currentRoute = hash;
    if (bookM) {
      hideAllSections(bookView);
      bookView.hidden = false;
      textView.hidden = true;
      showBook(bookM[1], bookM[2], hash);
    } else if (textM) {
      hideAllSections(textView);
      textView.hidden = false;
      bookView.hidden = true;
      showHadith(textM[1], textM[2], parseInt(textM[3], 10), hash);
    }
  }
  function refresh() {
    var h = currentHash();
    if (/^(library-[0-9]+|kitab-|hadith-)/.test(h)) route();
    else {
      bookView.hidden = true;
      textView.hidden = true;
    }
  }
  window.addEventListener("hashchange", refresh);
  refresh();
})();
</script>"""

def patch_index(root):
    p = os.path.join(root, "library-lillah", "index.html")
    s = open(p, encoding="utf-8").read()
    if "data-hadith-dynamic" in s:
        print("[index] already patched")
        return
    # 1) library tiles order + كتب الحديث section
    start = s.index('<section class="full" data-library-list>')
    end = s.index("</section>", start)
    block = s[start:end]
    new_block, n = re.subn(r'<div class="tiles"[^>]*>.*?</div>', lambda m: NEW_TILES, block, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError("library tiles block not found")
    s = s[:start] + new_block + s[end:]
    # 2) Muslim item list -> dynamic container
    m4s = s.index('<section class="full" data-library-item="4" hidden>')
    m4e = s.index("</section>", m4s)
    m4 = s[m4s:m4e]
    m4new, n = re.subn(r'<div class="fiqh-list" data-muslim-list>.*?</div>', '<div class="fiqh-list" data-hadith-books="muslim"></div>', m4, count=1, flags=re.S)
    if n != 1:
        raise RuntimeError("muslim list not found")
    s = s[:m4s] + m4new + s[m4e:]
    # 3) remove stale static Muslim book stubs
    s, n = re.subn(r'\n?<section class="full" data-muslim-page="[0-9]+" hidden>\s*<div class="page-head">.*?</div>\s*</section>', "", s, flags=re.S)
    if n != 57:
        raise RuntimeError("expected 57 muslim stubs, removed %d" % n)
    if re.search(r"<section[^>]*data-muslim-page", s):
        raise RuntimeError("data-muslim-page sections still present")
    # 4) add collection item sections after item 5
    i5 = s.index('<section class="full" data-library-item="5" hidden>')
    i5end = s.index("</section>", i5) + len("</section>")
    new_items = "\n" + "\n".join([
        collection_section("6", "سنن أبي داود", "abudawud"),
        collection_section("7", "جامع الترمذي", "tirmidhi"),
        collection_section("8", "سنن النسائي", "nasai"),
        collection_section("9", "سنن ابن ماجه", "ibnmajah"),
    ])
    s = s[:i5end] + new_items + s[i5end:]
    # 5) add shared dynamic views before closing of screen
    marker = "</section>\n</div><nav class=\"tabbar\""
    if s.count(marker) != 1:
        raise RuntimeError("screen closing marker count %d" % s.count(marker))
    s = s.replace(marker, "</section>\n" + NEW_VIEWS + "\n</div><nav class=\"tabbar\"", 1)
    # 6) append script before </body>
    if s.count("</body>") != 1:
        raise RuntimeError("body close count")
    s = s.replace("</body>", NEW_SCRIPT + "\n</body>", 1)
    open(p, "w", encoding="utf-8").write(s)
    print("[index] patched, new size", len(s.encode("utf-8")))

def patch_sw(root):
    p = os.path.join(root, "sw.js")
    s = open(p, encoding="utf-8").read()
    if "lillah-namdi-v1" in s:
        s = s.replace("lillah-namdi-v1", "lillah-namdi-v2")
        open(p, "w", encoding="utf-8").write(s)
        print("[sw] bumped to v2")
    else:
        print("[sw] already bumped")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--raw-dir", default=None)
    args = ap.parse_args()
    build_data(args.root, args.raw_dir)
    patch_index(args.root)
    patch_sw(args.root)

if __name__ == "__main__":
    main()

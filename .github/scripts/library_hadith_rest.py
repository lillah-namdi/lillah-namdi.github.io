# -*- coding: utf-8 -*-
"""يبني بقية كتب الحديث (14 مجموعة) داخل library-lillah/data/ ويحدّث manifest.json
ويضيف بطاقاتها وأقسامها ويكمل السكربت الديناميكي في library-lillah/index.html.
لا يفسد كتب البخاري ولا مجموعات مسلم/السنن الأربعة الموجودة.
"""
import argparse, io, json, os, re, sys, time, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ifta_stream import iter_array

WS = re.compile(r'[\s\u200f\u200e\u00a0]+')
PAGE = re.compile(r'\[\s*\d+\s*/\s*\d+\s*\]')
NUM = re.compile(r'(?:^|[\s\.،:;\)])(\d{1,5})\s*[-–—]\s*')
BAD = re.compile(r'[\u00d8\u00d9\u00c3\u00c2]')

# ترتيب كتب الحديث الجديدة كما سمّاها حسين (بعد الستة الحالية: البخاري، مسلم، أبو داود، الترمذي، النسائي، ابن ماجه)
IFTA_BOOKS = [
    ('ahmad',        'musnad-ahmad.json',                 'مسند أحمد'),
    ('muwatta',      'muwatta-malik.json',                'موطأ مالك'),
    ('darimi',       'musnad-al-darimi.json',             'سنن الدارمي'),
    ('ibnhibban',    'sahih-ibn-hibban.json',             'صحيح ابن حبان'),
    ('ibnkhuzaymah', 'sahih-ibn-khuzaymah.json',          'صحيح ابن خزيمة'),
    ('mustadrak',    'al-mustadrak-ala-al-sahihayn.json', 'المستدرك على الصحيحين'),
    ('shamail',      'al-shamail-al-muhammadiyyah.json',  'الشمائل المحمدية'),
    ('musannaf',     'musannaf-ibn-abi-shaybah.json',     'مصنف ابن أبي شيبة'),
    ('bayhaqi',      'sunan-al-bayhaqi-al-kubra.json',    'السنن الكبرى للبيهقي'),
]
HADITH_JSON_BOOKS = [
    ('riyad',   'riyad_assalihin.json',   'رياض الصالحين'),
    ('bulugh',  'bulugh_almaram.json',    'بلوغ المرام'),
    ('nawawi',  'nawawi40.json',          'الأربعون النووية'),
    ('adab',    'aladab_almufrad.json',   'الأدب المفرد'),
    ('mishkat', 'mishkat_almasabih.json', 'مشكاة المصابيح'),
]
# ترتيب البطاقات والأقسام الجديدة (ids 10..23) كما في قائمة حسين
ORDER = ['ahmad', 'muwatta', 'darimi', 'ibnhibban', 'ibnkhuzaymah', 'mustadrak',
         'riyad', 'bulugh', 'nawawi', 'adab', 'mishkat', 'shamail', 'musannaf', 'bayhaqi']
TITLES = {s: t for s, _, t in IFTA_BOOKS}
TITLES.update({s: t for s, _, t in HADITH_JSON_BOOKS})

MAX_CHUNK_RECORDS = 250
MAX_CHUNK_BYTES = 650000

def clean(t):
    t = PAGE.sub(' ', t or '')
    return WS.sub(' ', t).strip()

def strip_head(t, num):
    cand = None
    for mm in NUM.finditer(t[:280]):
        if num and mm.group(1) == str(num):
            return t[mm.end():].strip(), str(num)
        if cand is None:
            cand = mm
    if cand is not None:
        return t[cand.end():].strip(), cand.group(1)
    return t, None

def write_json(path, obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(s)
    return s

def check_title(s, where):
    if not s or not str(s).strip():
        raise RuntimeError('empty title at %s' % where)
    if BAD.search(s):
        raise RuntimeError('mojibake title at %s: %r' % (where, s[:80]))

def build_hadith_json(raw_dir, out_root):
    meta = {}
    for slug, fname, title in HADITH_JSON_BOOKS:
        check_title(title, slug)
        d = json.load(open(os.path.join(raw_dir, fname), encoding='utf-8'))
        chapters = {c['id']: c['arabic'] for c in d['chapters']}
        order = [c['id'] for c in d['chapters']]
        outdir = os.path.join(out_root, slug)
        os.makedirs(outdir, exist_ok=True)
        for fn in os.listdir(outdir):
            if fn.endswith('.json'):
                os.remove(os.path.join(outdir, fn))
        books = []
        total = 0
        bytes_total = 0
        gz_total = 0
        for cid in order:
            items = [h for h in d['hadiths'] if h.get('chapterId') == cid]
            items.sort(key=lambda h: h.get('idInBook', 0))
            hs = []
            for h in items:
                txt = WS.sub(' ', (h.get('arabic') or '')).strip()
                hs.append([h.get('idInBook'), txt])
            btitle = chapters[cid]
            check_title(btitle, '%s/%s' % (slug, cid))
            obj = {'b': btitle, 'h': hs}
            key = str(cid)
            write_json(os.path.join(outdir, key + '.json'), obj)
            total += len(hs)
            bytes_total += os.path.getsize(os.path.join(outdir, key + '.json'))
            books.append({'id': key, 'title': btitle, 'count': len(hs)})
        meta[slug] = {'id': slug, 'title': title, 'books': books, 'hadiths': total}
        print('[hadith-json]', slug, len(books), 'books', total, 'hadiths', round(bytes_total / 1e6, 2), 'MB', flush=True)
    return meta

def build_ifta(zip_path, out_root):
    meta = {}
    z = zipfile.ZipFile(zip_path)
    for slug, fname, title in IFTA_BOOKS:
        check_title(title, slug)
        t0 = time.time()
        outdir = os.path.join(out_root, slug)
        os.makedirs(outdir, exist_ok=True)
        for fn in os.listdir(outdir):
            if fn.endswith('.json'):
                os.remove(os.path.join(outdir, fn))
        cur_title = None
        cur_h = []
        seq = 0
        chunks_meta = []
        total_raw = 0
        total_bytes = 0
        chunk_buf = []
        chunk_records = 0
        chunk_bytes_est = 0
        chunk_sections = []
        chunks_count = 0

        def flush_chunk():
            nonlocal chunk_buf, chunk_records, chunk_bytes_est, chunk_sections, chunks_count, total_bytes
            if not chunk_buf:
                return
            obj = {'b': title, 's': chunk_buf}
            outname = '%d.json' % chunks_count
            s = write_json(os.path.join(outdir, outname), obj)
            total_bytes += len(s.encode('utf-8'))
            chunks_meta.append({'file': outname, 'hadiths': chunk_records,
                                'sections': len(chunk_sections), 'chapters': chunk_sections})
            chunks_count += 1
            chunk_buf = []
            chunk_records = 0
            chunk_bytes_est = 0
            chunk_sections = []

        def push_section(sec_title, sec_h):
            nonlocal chunk_records, chunk_bytes_est
            check_title(sec_title, '%s %s' % (slug, seq))
            sec_obj = {'b': sec_title, 'h': sec_h}
            sec_bytes = len(json.dumps(sec_obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
            if chunk_buf and (chunk_records + len(sec_h) > MAX_CHUNK_RECORDS or chunk_bytes_est + sec_bytes > MAX_CHUNK_BYTES):
                flush_chunk()
            chunk_buf.append(sec_obj)
            chunk_records += len(sec_h)
            chunk_bytes_est += sec_bytes
            chunk_sections.append({'t': sec_title, 'count': len(sec_h)})

        with z.open(fname) as raw_fh:
            fh = io.TextIOWrapper(raw_fh, encoding='utf-8')
            for o in iter_array(fh):
                seq += 1
                chap = WS.sub(' ', (o.get('chapter') or '').strip())
                num = str(o.get('hadith_num') or '').strip()
                t = clean(o.get('hadith_text_diac') or o.get('hadith_text'))
                body, found = strip_head(t, num)
                if not num:
                    num = found if found else ''
                src_num = num if str(num).isdigit() else None
                if not body.strip():
                    body = t
                if chap != cur_title:
                    if cur_title is not None and cur_h:
                        push_section(cur_title, cur_h)
                    cur_title = chap
                    cur_h = []
                cur_h.append([len(cur_h) + 1, body, int(src_num)] if src_num else [len(cur_h) + 1, body])
            if cur_h:
                push_section(cur_title, cur_h)
            flush_chunk()
        idx = {'title': title, 'source': 'sunna.alifta.gov.sa (Ifta Sunnah corpus)', 'slug': slug,
               'hadiths': seq, 'sections': len([c for ck in chunks_meta for c in ck['chapters']]),
               'bytes': total_bytes, 'gzip': 0, 'chunks': chunks_meta}
        write_json(os.path.join(outdir, 'index.json'), idx)
        meta[slug] = {'id': slug, 'title': title, 'kind': 'official',
                      'books': idx['sections'], 'hadiths': seq, 'index': 'data/%s/index.json' % slug}
        print('[ifta]', slug, 'hadiths', seq, 'chapters', idx['sections'], 'chunks', len(chunks_meta),
              round(total_bytes / 1e6, 2), 'MB in', round(time.time() - t0, 1), 's', flush=True)
    return meta

def merge_manifest(out_root, meta):
    path = os.path.join(out_root, 'manifest.json')
    data = json.load(open(path, encoding='utf-8'))
    existing = [c for c in data.get('collections', []) if c['id'] not in ORDER]
    for c in existing:
        check_title(c.get('title', ''), c.get('id'))
    new_cols = [meta[s] for s in ORDER]
    data['collections'] = existing + new_cols
    write_json(path, data)
    print('[manifest] collections', len(data['collections']))
    return data

ICON_BOOK = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg>'
BACK_SVG = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg>'
TILE_CLASSES = ['t-dusk', 't-clay', 't-olive', 't-mist', 't-sand', 't-sage']

def tile_html(item_id, title, cls):
    return '    <a class="tile %s" href="#library-%d">%s<span>%s</span></a>' % (cls, item_id, ICON_BOOK, title)

def section_html(item_id, title, cid):
    return ('<section class="full" data-library-item="%d" hidden>\n'
            '  <div class="page-head">\n'
            '    <a class="back" href="#library-list">%s<span>مكتبة لِله نمضي</span></a>\n'
            '    <h1>%s</h1>\n'
            '  </div>\n'
            '  <div class="fiqh-list" data-hadith-books="%s"></div>\n'
            '</section>') % (item_id, BACK_SVG, title, cid)

def patch_index(root):
    p = os.path.join(root, 'library-lillah', 'index.html')
    s = open(p, encoding='utf-8').read()
    # 1) البطاقات الجديدة بعد بطاقة سنن ابن ماجه (#library-9) وقبل كتاب الفقه (#library-2)
    if 'href="#library-10"' not in s:
        m = re.search(r'<a class="tile [^"]*" href="#library-9">.*?</a>', s, flags=re.S)
        if not m:
            raise RuntimeError('tile library-9 not found')
        new_tiles = '\n'.join(tile_html(10 + i, TITLES[slug], TILE_CLASSES[i % len(TILE_CLASSES)]) for i, slug in enumerate(ORDER))
        s = s[:m.end()] + '\n' + new_tiles + s[m.end():]
    # 2) أقسام المجموعات الجديدة بعد قسم ابن ماجه (data-library-item="9")
    if 'data-library-item="10"' not in s:
        i9 = s.index('<section class="full" data-library-item="9" hidden>')
        i9_end = s.index('</section>', i9) + len('</section>')
        new_sections = '\n'.join(section_html(10 + i, TITLES[slug], slug) for i, slug in enumerate(ORDER))
        s = s[:i9_end] + '\n' + new_sections + s[i9_end:]
    # 3) استبدال السكربت الديناميكي بنسخة تدعم المجموعات الرسمية
    js = NEW_SCRIPT.strip()
    script_re = re.compile(r'<script data-hadith-dynamic>.*?</script>', re.S)
    if len(script_re.findall(s)) != 1:
        raise RuntimeError('dynamic script marker count %d' % len(script_re.findall(s)))
    s = script_re.sub(lambda m: '<script data-hadith-dynamic>\n' + js + '\n</script>', s, count=1)
    # 4) رفع كاش sw.js في الصفحة
    def bump(m):
        return 'sw.js?v=%d' % (int(m.group(1)) + 1)
    s, n = re.subn(r'sw\.js\?v=(\d+)', bump, s)
    print('[index] sw.js bump count', n)
    open(p, 'w', encoding='utf-8').write(s)
    print('[index] patched, bytes', len(s.encode('utf-8')))

def bump_sw(root):
    p = os.path.join(root, 'sw.js')
    s = open(p, encoding='utf-8').read()
    def repl(m):
        return "const CACHE = 'lillah-namdi-v%d';" % (int(m.group(1)) + 1)
    s2, n = re.subn(r"const CACHE = 'lillah-namdi-v(\d+)';", repl, s)
    if n != 1:
        raise RuntimeError('sw cache marker count %d' % n)
    open(p, 'w', encoding='utf-8').write(s2)
    print('[sw] bumped', re.search(r"lillah-namdi-v\d+", s2).group(0))

NEW_SCRIPT = r'''(function () {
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
  var idxPromises = {};
  var idxData = {};
  var chunkPromises = {};
  var chunkData = {};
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
  function isOfficial(info) {
    return !!(info && info.kind === "official");
  }
  function loadOfficialIndex(col) {
    if (idxData[col]) return Promise.resolve(idxData[col]);
    if (idxPromises[col]) return idxPromises[col];
    var info = colInfo(col);
    var url = (info && info.index) || ("data/" + col + "/index.json");
    idxPromises[col] = fetch(url).then(function (r) {
      if (!r.ok) throw new Error("index " + r.status);
      return r.json();
    }).then(function (d) {
      var chapters = [];
      (d.chunks || []).forEach(function (ck) {
        (ck.chapters || []).forEach(function (c, k) {
          chapters.push({ chunk: ck.file, sec: k, title: c.t || "", count: c.count || 0 });
        });
      });
      idxData[col] = chapters;
      delete idxPromises[col];
      return chapters;
    }).catch(function (err) {
      delete idxPromises[col];
      throw err;
    });
    return idxPromises[col];
  }
  function loadChunk(col, file) {
    var id = col + "/" + file;
    if (chunkData[id]) return Promise.resolve(chunkData[id]);
    if (chunkPromises[id]) return chunkPromises[id];
    chunkPromises[id] = fetch("data/" + col + "/" + file).then(function (r) {
      if (!r.ok) throw new Error("chunk " + r.status);
      return r.json();
    }).then(function (d) {
      chunkData[id] = d;
      delete chunkPromises[id];
      return d;
    }).catch(function (err) {
      delete chunkPromises[id];
      throw err;
    });
    return chunkPromises[id];
  }
  function fillBookLists() {
    Array.prototype.forEach.call(containers, function (box) {
      if (box.getAttribute("data-filled") === "1" || box.getAttribute("data-loading") === "1") return;
      var col = box.getAttribute("data-hadith-books");
      var info = colInfo(col);
      if (!info) return;
      if (isOfficial(info)) {
        box.setAttribute("data-loading", "1");
        if (!box.innerHTML) box.appendChild(messageRow("جارٍ التحميل…"));
        loadOfficialIndex(col).then(function (chapters) {
          box.innerHTML = "";
          chapters.forEach(function (ch, i) {
            box.appendChild(makeRow("#kitab-" + col + "-" + i, (i + 1) + ". " + ch.title));
          });
          box.setAttribute("data-filled", "1");
          box.removeAttribute("data-loading");
        }).catch(function () {
          box.innerHTML = "";
          box.appendChild(messageRow("تعذر تحميل القائمة"));
          box.removeAttribute("data-loading");
        });
        return;
      }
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
  function getChapter(col, key) {
    var ord = parseInt(key, 10);
    return loadOfficialIndex(col).then(function (chapters) {
      var ch = chapters[ord];
      if (!ch) throw new Error("no chapter");
      return loadChunk(col, ch.chunk).then(function (d) {
        var sec = (d && d.s && d.s[ch.sec]) || null;
        if (!sec) throw new Error("no section");
        return { b: ch.title || sec.b || "", h: sec.h || [], official: true };
      });
    });
  }
  function getUnit(col, key) {
    if (manifest) {
      return isOfficial(colInfo(col)) ? getChapter(col, key) : getBook(col, key);
    }
    return loadManifest().then(function () {
      return getUnit(col, key);
    }).catch(function () {
      return getChapter(col, key).catch(function () { return getBook(col, key); });
    });
  }
  function hadithNum(item) {
    if (item && item.length > 2 && item[2] !== null && item[2] !== undefined) return item[2];
    return item ? item[0] : "";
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
    getUnit(col, key).then(function (d) {
      if (!isRoute(hash)) return;
      var title = (d && d.b) || "";
      var official = !!(d && d.official);
      bookTitle.textContent = title;
      bookList.innerHTML = "";
      var arr = (d && d.h) || [];
      for (var i = 0; i < arr.length; i++) {
        var label = official ? ("الحديث (" + hadithNum(arr[i]) + ")") : (title + " (" + arr[i][0] + ")");
        bookList.appendChild(makeRow("#hadith-" + col + "-" + key + "-" + i, label));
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
    getUnit(col, key).then(function (d) {
      if (!isRoute(hash)) return;
      var title = (d && d.b) || "";
      var arr = (d && d.h) || [];
      var item = arr[idx];
      if (!item) {
        textP.textContent = "لم يُعثر على الحديث";
        return;
      }
      var num = hadithNum(item);
      textBackLabel.textContent = title;
      textTitle.textContent = title + " (" + num + ")";
      textMeta.textContent = colTitle + " · " + title + " · رقم الحديث " + num;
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
'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--zip', required=True)
    ap.add_argument('--raw-dir', required=True)
    ap.add_argument('--skip-patch', action='store_true')
    args = ap.parse_args()
    out_root = os.path.join(args.root, 'library-lillah', 'data')
    meta = {}
    meta.update(build_hadith_json(args.raw_dir, out_root))
    meta.update(build_ifta(args.zip, out_root))
    merge_manifest(out_root, meta)
    if not args.skip_patch:
        patch_index(args.root)
        bump_sw(args.root)

if __name__ == '__main__':
    main()

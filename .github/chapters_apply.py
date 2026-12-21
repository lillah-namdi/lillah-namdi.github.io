import json, os, re, sys, codecs, zipfile, collections, unicodedata

ROOT = os.getcwd()
BASE = os.path.join(ROOT, "library-lillah", "data")
IFTA_ZIP = os.environ.get("IFTA_ZIP", "/tmp/ifta.zip")
HF_DIR = os.environ.get("HF_DIR", "/tmp/hf")
COLS = ["muslim", "abudawud", "tirmidhi", "nasai", "ibnmajah"]
IFTA_FILES = {
    "tirmidhi": "jami-al-tirmidhi.json",
    "muslim": "sahih-muslim.json",
    "abudawud": "sunan-abi-dawud.json",
    "nasai": "sunan-al-nasai.json",
    "ibnmajah": "sunan-ibn-majah.json",
}

def toks(t):
    t = unicodedata.normalize("NFKD", t or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("\u0640", "")
    t = re.sub("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", t)
    for a, b in [("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي")]:
        t = t.replace(a, b)
    t = re.sub(r"[^\w\u0600-\u06FF]+", " ", t)
    return tuple(w for w in t.split() if len(w) > 2 and not w.isdigit())

def sh(t, k=4):
    return set(zip(*[t[i:] for i in range(k)])) if len(t) >= k else ({(t,)} if t else set())

def clean_title(t):
    t = re.sub("[\u200b-\u200f\u202a-\u202e\u2066-\u2069]", " ", t or "")
    return re.sub(r"\s+", " ", t).strip()

def strip_diac(t):
    return "".join(c for c in unicodedata.normalize("NFKD", t or "") if not unicodedata.combining(c))

TITLE_RE = re.compile(r'"chapter"\s*:\s*("(?:[^"\\]|\\.)*")|"hadith_num"\s*:\s*"([^"]*)"|"hadith_text"\s*:\s*("(?:[^"\\]|\\.)*")')

def read_ifta(zip_path, name):
    out = []
    cur = None
    buf = ""
    with zipfile.ZipFile(zip_path).open(name) as fh:
        dec = codecs.getincrementaldecoder("utf-8")("replace")
        while True:
            b = fh.read(1 << 20)
            if not b:
                break
            buf += dec.decode(b)
            last = 0
            for m in TITLE_RE.finditer(buf):
                if m.group(1) is not None:
                    cur = {"c": json.loads(m.group(1))}
                elif m.group(2) is not None:
                    if cur is None: cur = {}
                    cur["n"] = m.group(2)
                elif m.group(3) is not None and cur is not None:
                    cur["t"] = json.loads(m.group(3))
                    out.append(cur); cur = None
                last = m.end()
            if last: buf = buf[last:]
            if len(buf) > 2_000_000: buf = buf[-1_000_000:]
        buf += dec.decode(b"", final=True)
        for m in TITLE_RE.finditer(buf):
            if m.group(1) is not None: cur = {"c": json.loads(m.group(1))}
            elif m.group(2) is not None:
                if cur is None: cur = {}
                cur["n"] = m.group(2)
            elif m.group(3) is not None and cur is not None:
                cur["t"] = json.loads(m.group(3))
                out.append(cur); cur = None
    recs = []
    for r in out:
        txt = r.get("t") or ""
        recs.append([r.get("n"), clean_title(r.get("c")), " ".join(toks(txt))])
    return recs

def ordered_books(col, meta):
    if col == "muslim": return ["0"] + [str(i) for i in range(1, 57)]
    if col == "ibnmajah": return ["0"] + [str(i) for i in range(1, 38)]
    ids = [b["id"] for b in meta[col]["books"]]
    first = {k: json.load(open(os.path.join(BASE, col, k + ".json"), encoding="utf-8"))["h"][0][0] for k in ids}
    return sorted(ids, key=lambda k: first[k])

def build_col(col, meta):
    off = read_ifta(IFTA_ZIP, IFTA_FILES[col])
    ds, dsh = [], []
    for x in off:
        A = tuple(x[2].split())
        ds.append(set(A)); dsh.append(sh(A))
    df = collections.Counter()
    for s in dsh:
        for g in s: df[g] += 1
    inv = collections.defaultdict(list)
    for i, s in enumerate(dsh):
        for g in s:
            if df[g] <= 150: inv[g].append(i)
    def cands(A):
        As = set(A); c = collections.Counter()
        for g in sh(A):
            for i in inv.get(g, ()): c[i] += 1
        res = {}
        for i, _ in c.most_common(40):
            jac = len(As & ds[i]) / max(1, len(As | ds[i]))
            if jac >= 0.12: res[i] = jac
        return res
    ids = ordered_books(col, meta)
    items = []
    for bid in ids:
        d = json.load(open(os.path.join(BASE, col, bid + ".json"), encoding="utf-8"))
        for j, (num, txt) in enumerate(d["h"]):
            items.append((bid, j, int(num), txt))
    N = len(items)
    anchors = [None] * N
    prev = -1
    for k, (bid, j, num, txt) in enumerate(items):
        cs = cands(toks(txt)); pick = None; bs = -1
        for i, jac in cs.items():
            if prev <= i <= prev + 40:
                sc = jac - 0.008 * (i - prev)
                if sc > bs: bs = sc; pick = (i, jac)
        if pick and pick[1] < 0.25: pick = None
        if not pick:
            av = [(i, jac) for i, jac in cs.items() if prev - 6 <= i < prev and jac >= 0.55]
            if av:
                av.sort(key=lambda x: (-x[1], x[0])); pick = av[0]
        if pick:
            prev = pick[0]; anchors[k] = pick
    filled = [None] * N
    for k in range(N):
        if anchors[k]: filled[k] = anchors[k][0]
    k = 0
    while k < N:
        if filled[k] is not None: k += 1; continue
        s = k
        while k < N and filled[k] is None: k += 1
        e = k
        lo = (filled[s - 1] + 1) if s > 0 else 0
        hi = (filled[e] - 1) if e < N else len(off) - 1
        if hi < lo: hi = lo
        for q in range(s, e):
            A = set(toks(items[q][3])); best = None; bj = 0
            for i in range(max(0, lo), min(len(off), hi + 1)):
                jc = len(A & ds[i]) / max(1, len(A | ds[i]))
                if jc > bj: bj = jc; best = i
            filled[q] = best if best is not None else lo
    bybook = collections.defaultdict(list)
    for k, it in enumerate(items):
        ch = off[filled[k]][1] if filled[k] is not None else None
        bybook[it[0]].append([it[2], ch])
    hf = {}
    if os.path.exists(os.path.join(HF_DIR, col + ".json")):
        hfd = json.load(open(os.path.join(HF_DIR, col + ".json"), encoding="utf-8"))
        hf = {}
        for x in hfd:
            b = str(x.get("Chapter_Number"))
            if b not in hf: hf[b] = clean_title(x.get("Chapter_Title_Arabic"))
    payload = {}
    for bid in ids:
        rows = bybook[bid]
        first = next((r[1] for r in rows if r[1]), None)
        last = first
        for r in rows:
            if r[1]: last = r[1]
            else: r[1] = last
        groups = []
        for num, ch in rows:
            ch = clean_title(ch or "")
            if not groups or groups[-1][0] != ch: groups.append([ch, [num]])
            else: groups[-1][1].append(num)
        newg = []
        for t, nums in groups:
            st = strip_diac(t)
            if st.startswith("كتاب"):
                ht = hf.get(bid, "")
                if strip_diac(ht).startswith("باب") and len(strip_diac(ht)) > 6:
                    t = ht
            st = strip_diac(t)
            if not (st.startswith("باب") or st.startswith("كتاب")):
                t = "باب " + t
            if newg and newg[-1][0] == t: newg[-1][1].extend(nums)
            else: newg.append([t, nums])
        payload[bid] = newg
    return payload

def patch_index():
    p = os.path.join(ROOT, "library-lillah", "index.html")
    s = open(p, encoding="utf-8").read()
    if "data-hadith-bab-view" in s:
        print("index already patched")
        return
    marker = '</section>\n</div><nav class="tabbar"'
    if s.count(marker) != 1: raise RuntimeError("marker count " + str(s.count(marker)))
    bab_section = '''</section>
<section class="full" data-hadith-bab-view hidden>
  <div class="page-head">
    <a class="back" href="#library-list" data-hadith-bab-back><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span data-hadith-bab-back-label></span></a>
    <h1 data-hadith-bab-title></h1>
  </div>
  <div class="fiqh-list" data-hadith-bab-list></div>
</section>
</div><nav class="tabbar"'''
    s = s.replace(marker, bab_section, 1)
    a = s.index("<script data-hadith-dynamic>")
    b = s.index("</script>", a) + len("</script>")
    old = s[a:b]
    new = old
    reps = []
    reps.append(('  var textP = textView.querySelector("[data-hadith-text-p]");\n',
'''  var textP = textView.querySelector("[data-hadith-text-p]");
  var babView = root.querySelector("[data-hadith-bab-view]");
  var babBack = babView ? babView.querySelector("[data-hadith-bab-back]") : null;
  var babBackLabel = babView ? babView.querySelector("[data-hadith-bab-back-label]") : null;
  var babTitle = babView ? babView.querySelector("[data-hadith-bab-title]") : null;
  var babList = babView ? babView.querySelector("[data-hadith-bab-list]") : null;
'''))
    reps.append(('''      bookTitle.textContent = title;
      bookList.innerHTML = "";
      var arr = (d && d.h) || [];''','''      bookTitle.textContent = title;
      bookList.innerHTML = "";
      var chapters = (d && d.c) || [];
      if (chapters.length) {
        for (var ci = 0; ci < chapters.length; ci++) {
          bookList.appendChild(makeRow("#bab-" + col + "-" + key + "-" + ci, chapters[ci][0]));
        }
        return;
      }
      var arr = (d && d.h) || [];'''))
    reps.append(('  function showHadith(col, key, idx, hash) {', '''  function chapterFor(d, num) {
    var cs = (d && d.c) || [];
    for (var ci = 0; ci < cs.length; ci++) {
      var ns = cs[ci][1] || [];
      for (var k = 0; k < ns.length; k++) {
        if (Number(ns[k]) === Number(num)) return { i: ci, t: cs[ci][0] };
      }
    }
    return null;
  }
  function indexForNum(d, num) {
    var arr = (d && d.h) || [];
    for (var i = 0; i < arr.length; i++) {
      if (Number(arr[i][0]) === Number(num)) return i;
    }
    return -1;
  }
  function showBab(col, key, ci, hash) {
    if (!babView) return;
    babBack.setAttribute("href", "#kitab-" + col + "-" + key);
    babBackLabel.textContent = "";
    babTitle.textContent = "";
    babList.innerHTML = "";
    babList.appendChild(messageRow("جارٍ التحميل…"));
    getUnit(col, key).then(function (d) {
      if (!isRoute(hash)) return;
      babBackLabel.textContent = (d && d.b) || "";
      var cs = (d && d.c) || [];
      var ch = cs[ci];
      if (!ch) {
        babList.innerHTML = "";
        babList.appendChild(messageRow("لم يُعثر على الباب"));
        return;
      }
      babTitle.textContent = ch[0];
      babList.innerHTML = "";
      var nums = ch[1] || [];
      for (var i = 0; i < nums.length; i++) {
        var hi = indexForNum(d, nums[i]);
        if (hi < 0) continue;
        babList.appendChild(makeRow("#hadith-" + col + "-" + key + "-" + hi, "حديث " + nums[i]));
      }
      if (!nums.length) babList.appendChild(messageRow("لا توجد أحاديث"));
    }).catch(function () {
      if (!isRoute(hash)) return;
      babList.innerHTML = "";
      babList.appendChild(messageRow("تعذر تحميل الأحاديث"));
    });
  }
  function showHadith(col, key, idx, hash) {'''))
    reps.append(('''      var num = hadithNum(item);
      textBackLabel.textContent = title;
      textTitle.textContent = title + " (" + num + ")";
      textMeta.textContent = colTitle + " · " + title + " · رقم الحديث " + num;
      textP.textContent = item[1];''','''      var num = hadithNum(item);
      var ch = chapterFor(d, num);
      if (ch) {
        textBack.setAttribute("href", "#bab-" + col + "-" + key + "-" + ch.i);
        textBackLabel.textContent = ch.t;
        textTitle.textContent = ch.t + " (" + num + ")";
        textMeta.textContent = colTitle + " · " + title + " · " + ch.t + " · رقم الحديث " + num;
      } else {
        textBack.setAttribute("href", "#kitab-" + col + "-" + key);
        textBackLabel.textContent = title;
        textTitle.textContent = title + " (" + num + ")";
        textMeta.textContent = colTitle + " · " + title + " · رقم الحديث " + num;
      }
      textP.textContent = item[1];'''))
    reps.append(('''    var bookM = /^kitab-([a-z]+)-([a-z0-9]+)$/.exec(hash);
    var textM = /^hadith-([a-z]+)-([a-z0-9]+)-([0-9]+)$/.exec(hash);
    var libM = /^library-([0-9]+)$/.exec(hash);
    if (!bookM && !textM) {
      bookView.hidden = true;
      textView.hidden = true;''','''    var bookM = /^kitab-([a-z]+)-([a-z0-9]+)$/.exec(hash);
    var babM = /^bab-([a-z]+)-([a-z0-9]+)-([0-9]+)$/.exec(hash);
    var textM = /^hadith-([a-z]+)-([a-z0-9]+)-([0-9]+)$/.exec(hash);
    var libM = /^library-([0-9]+)$/.exec(hash);
    if (!bookM && !babM && !textM) {
      bookView.hidden = true;
      if (babView) babView.hidden = true;
      textView.hidden = true;'''))
    reps.append(('''    if (bookM) {
      hideAllSections(bookView);
      bookView.hidden = false;
      textView.hidden = true;
      showBook(bookM[1], bookM[2], hash);
    } else if (textM) {
      hideAllSections(textView);
      textView.hidden = false;
      bookView.hidden = true;
      showHadith(textM[1], textM[2], parseInt(textM[3], 10), hash);
    }''','''    if (bookM) {
      hideAllSections(bookView);
      bookView.hidden = false;
      if (babView) babView.hidden = true;
      textView.hidden = true;
      showBook(bookM[1], bookM[2], hash);
    } else if (babM) {
      hideAllSections(babView);
      if (babView) babView.hidden = false;
      bookView.hidden = true;
      textView.hidden = true;
      showBab(babM[1], babM[2], parseInt(babM[3], 10), hash);
    } else if (textM) {
      hideAllSections(textView);
      textView.hidden = false;
      bookView.hidden = true;
      if (babView) babView.hidden = true;
      showHadith(textM[1], textM[2], parseInt(textM[3], 10), hash);
    }'''))
    reps.append(('''    if (/^(library-[0-9]+|kitab-|hadith-)/.test(h)) route();
    else {
      bookView.hidden = true;
      textView.hidden = true;
    }''','''    if (/^(library-[0-9]+|kitab-|bab-|hadith-)/.test(h)) route();
    else {
      bookView.hidden = true;
      if (babView) babView.hidden = true;
      textView.hidden = true;
    }'''))
    for o, n in reps:
        if new.count(o) != 1:
            raise RuntimeError("index pattern missing/ambiguous: " + o[:60])
        new = new.replace(o, n, 1)
    s = s[:a] + new + s[b:]
    open(p, "w", encoding="utf-8").write(s)
    print("patched library-lillah/index.html, bytes", len(s.encode("utf-8")))

def verify_hf(meta, payload):
    diffs = []
    for col in COLS:
        hp = os.path.join(HF_DIR, col + ".json")
        if not os.path.exists(hp): continue
        hfd = json.load(open(hp, encoding="utf-8"))
        bybook = collections.defaultdict(list)
        for x in hfd:
            m = re.search(r"Book\s+(\d+)", str(x.get("In-book reference") or ""))
            if m: bybook[m.group(1)].append(x)
        counts = {b["id"]: b["count"] for b in meta[col]["books"]}
        ok = 0; bad = 0
        for bid, rows in bybook.items():
            our = json.load(open(os.path.join(BASE, col, bid + ".json"), encoding="utf-8"))["h"]
            if len(rows) != len(our):
                bad += 1; continue
            for hrow, orow in zip(rows, our):
                A = set(toks(hrow.get("Arabic_Text", ""))); B = set(toks(orow[1]))
                if len(A & B) / max(1, len(A | B)) >= 0.5: ok += 1
                else: bad += 1
        diffs.append({"col": col, "hf": len(hfd), "ours": sum(counts.values()), "diff": sum(counts.values()) - len(hfd), "text_ok": ok, "text_bad": bad})
    print("HF check:", json.dumps(diffs, ensure_ascii=False))

def main():
    test_only = "--test" in sys.argv
    manifest = json.load(open(os.path.join(BASE, "manifest.json"), encoding="utf-8"))
    meta = {c["id"]: c for c in manifest["collections"]}
    payload = {}
    for col in COLS:
        payload[col] = build_col(col, meta)
    total_h = total_b = total_c = 0
    bad = []
    for col in COLS:
        mbooks = {str(b["id"]): b["count"] for b in meta[col]["books"]}
        if set(mbooks) != set(payload[col]):
            raise SystemExit("book id mismatch " + col)
        for bid, chapters in payload[col].items():
            p = os.path.join(BASE, col, bid + ".json")
            d = json.load(open(p, encoding="utf-8"))
            hnums = [int(x[0]) for x in d["h"]]
            flat = []
            for ch in chapters:
                if not ch[0].strip() or not ch[1]: raise SystemExit("bad chapter %s/%s" % (col, bid))
                flat.extend(int(n) for n in ch[1])
            if flat != hnums or len(flat) != mbooks[bid]:
                bad.append((col, bid, len(flat), len(hnums), mbooks[bid]))
                continue
            if not test_only:
                d["c"] = chapters
                with open(p, "w", encoding="utf-8") as fh:
                    json.dump(d, fh, ensure_ascii=False, separators=(",", ":"))
            total_h += len(flat); total_b += 1; total_c += len(chapters)
    if bad:
        print("BAD:", bad[:20]); raise SystemExit(1)
    stats = {col: {"books": len(payload[col]), "chapters": sum(len(v) for v in payload[col].values()), "hadiths": sum(len(ch[1]) for v in payload[col].values() for ch in v)} for col in COLS}
    print("APPLIED" if not test_only else "DAY_TEST_OK", json.dumps(stats, ensure_ascii=False), "total", total_h, total_b, total_c)
    tirm = payload["tirmidhi"]["2"]
    print("tirmidhi book 2: %d chapters, first: %s -> %s, hadith 149 in it: %s" % (len(tirm), tirm[0][0][:60], tirm[0][1][:5], 149 in tirm[0][1]))
    if not test_only:
        patch_index()
        verify_hf(meta, payload)
if __name__ == "__main__":
    main()

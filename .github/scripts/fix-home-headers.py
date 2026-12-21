import re, glob, html, os

LABELS = {
    "/": "الرئيسية",
    "/ila-alhuda/": "إلى الهدى",
    "/ila-alhuda/al-tariq-ila-allah/": "الطريق إلى الله",
    "/ila-alhuda/nasaem-imaniyah/": "نسائم إيمانية",
    "/ila-alhuda/nahw-al-qimma/": "نحو القمة",
    "/ibad-alrahman/": "عباد الرحمن",
}

def plain(inner):
    inner = re.sub(r'<span class="[^"]*-title-ic"[^>]*>.*?</span>', '', inner, flags=re.S)
    inner = re.sub(r'<svg.*?</svg>', '', inner, flags=re.S)
    text = re.sub(r'<[^>]+>', '', inner)
    return html.unescape(text).strip()

def patch_page(path):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'<header class="(ihd|ibad)-bar">.*?</header>\s*', s, re.S)
    if not m:
        return False, 'no header'
    hdr = m.group(0)
    pre = m.group(1)
    hm = re.search(r'<a class="' + pre + r'-back"[^>]*?href="([^"]+)"', hdr)
    if hm:
        href = hm.group(1)
    else:
        d = os.path.dirname(path).replace('\\', '/').strip('/')
        href = '/' if d in ('ila-alhuda', 'ibad-alrahman') else '/' + d + '/'
    tm = re.search(r'<h1 class="[^"]*-title[^"]*">(.*?)</h1>', hdr, re.S)
    title = plain(tm.group(1)) if tm else ''
    if not title:
        title = 'إلى الهدى' if 'ila-alhuda' in path else 'عباد الرحمن'
    label = LABELS.get(href, 'رجوع')
    new = '<div class="page-head full">\n'
    new += '  <a class="back" href="' + href + '"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>' + label + '</span></a>\n'
    new += '  <h1>' + title + '</h1>\n'
    new += '</div>\n'
    s2 = s[:m.start()] + new + s[m.end():]
    s2, n = re.subn(r'padding-block-start:\s*calc\(3\.(?:85|95)rem \+ env\(safe-area-inset-top, 0px\)\)',
                    'padding-block-start: 0.35rem', s2, count=1)
    if s2 == s:
        return False, 'unchanged'
    open(path, 'w', encoding='utf-8').write(s2)
    return True, (href, title, label, n)

def patch_home(path):
    s = open(path, encoding='utf-8').read()
    removed = 0
    for title in ['الصلاة', 'أدوات']:
        pat = re.compile(r'<section class="full block">\s*<h2 class="block-title">' + title + r'</h2>.*?</section>\s*', re.S)
        s, n = pat.subn('', s, count=1)
        removed += n
    if removed:
        open(path, 'w', encoding='utf-8').write(s)
    return removed

def patch_checkin(cp):
    c = open(cp, encoding='utf-8').read()
    assert c.count('</head>') == 1, 'head anchor'
    c = c.replace('</head>', '<style>\n.save-row{display:grid;justify-items:center;gap:.35rem;margin-block-start:.9rem}\n.save-note{margin:0;font-size:.82rem;color:var(--app-green)}\n</style>\n</head>', 1)

    old_html = '    <div class="history" data-history></div>\n  </div>'
    new_html = '    <div class="history" data-history></div>\n'
    new_html += '    <div class="save-row">\n'
    new_html += '      <button type="button" class="btn" data-save-checkin>حفظ</button>\n'
    new_html += '      <p class="save-note" data-save-note role="status" hidden></p>\n'
    new_html += '    </div>\n'
    new_html += '  </div>'
    assert c.count(old_html) == 1, 'history markup anchor'
    c = c.replace(old_html, new_html, 1)

    newfn = '''  function paintHistory() {
    var box = one("[data-history]");
    if (!box) return;
    var total = ticks.length;
    var seen = {};
    for (var k = 0; k < 7; k++) {
      var d0 = new Date();
      d0.setHours(12, 0, 0, 0);
      d0.setDate(d0.getDate() - k);
      seen[dayKey(d0)] = true;
    }
    Object.keys(log || {}).forEach(function (key) {
      if ((log[key] || []).length > 0) seen[key] = true;
    });
    var sorted = Object.keys(seen).sort().reverse();
    var days = sorted.map(function (key) {
      var parts = key.split("-");
      var d = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]), 12);
      return { d: d, key: key, n: (log[key] || []).length };
    });
    var first = days[days.length - 1].d, last = days[0].d;
    var multiMonth = first.getMonth() !== last.getMonth() || first.getFullYear() !== last.getFullYear();
    var multiYear = first.getFullYear() !== last.getFullYear();
    var now = new Date();
    var out = "";
    for (var i = 0; i < days.length; i++) {
      var it = days[i], dd = it.d, key = it.key, n = it.n;
      var done = n > 0;
      var full = total > 0 && n >= total;
      var title = done ? ar(n) + " من " + ar(total) + " · " + ar(dd.getDate()) + " " + AR_MONTHS[dd.getMonth()] : "لم يُسجَّل · " + ar(dd.getDate()) + " " + AR_MONTHS[dd.getMonth()];
      var otherMonth = dd.getMonth() !== now.getMonth() || dd.getFullYear() !== now.getFullYear();
      out += '<span class="day-chip' + (key === today ? " is-today" : "") + (done ? " is-done" : "") + (full ? " is-full" : "") + '" title="' + title + '"><b>' + (done ? "✓" : "") + '</b><i>' + ar(dd.getDate()) + '</i>' + ((multiMonth || otherMonth) ? '<em class="day-mn">' + AR_MONTHS[dd.getMonth()] + ((multiYear || dd.getFullYear() !== now.getFullYear()) ? ' ' + ar(dd.getFullYear()) : '') + '</em>' : '') + '</span>';
    }
    box.innerHTML = out;
  }
'''
    pat = re.compile(r'  function paintHistory\(\) \{.*?\n  \}\n(?=  function paintProgress)', re.S)
    assert len(pat.findall(c)) == 1, 'paintHistory anchor'
    c = pat.sub(newfn, c, count=1)

    old2 = '  paintProgress();\n  paintHistory();\n\n  var counts = load("dhikr", {}) || {};'
    new2 = '''  paintProgress();
  paintHistory();

  var saveBtn = one("[data-save-checkin]");
  var saveNote = one("[data-save-note]");
  if (saveBtn) saveBtn.addEventListener("click", function () {
    var list = [];
    ticks.forEach(function (b) { if (b.getAttribute("aria-pressed") === "true") list.push(b.getAttribute("data-item")); });
    log[today] = list;
    save("days", log);
    paintProgress();
    paintHistory();
    if (saveNote) {
      saveNote.textContent = "تم الحفظ ✓";
      saveNote.hidden = false;
      clearTimeout(saveNote._t);
      saveNote._t = setTimeout(function () { saveNote.hidden = true; }, 2200);
    }
  });

  var counts = load("dhikr", {}) || {};'''
    assert c.count(old2) == 1, 'save anchor'
    c = c.replace(old2, new2, 1)
    open(cp, 'w', encoding='utf-8').write(c)
    assert 'data-save-checkin' in c and 'تم الحفظ ✓' in c and 'Object.keys(seen)' in c
    return True

def main():
    home = patch_home('index.html')
    print('HOME sections removed:', home)
    hs = open('index.html', encoding='utf-8').read()
    assert home == 2, 'home sections not both removed'
    assert 'block-title">الصلاة' not in hs and 'block-title">أدوات' not in hs
    assert 'href="/progress"><svg' not in hs, 'progress tile still on home'
    assert 'class="tab" href="/progress"' in hs, 'progress tab missing'
    assert hs.count('<h2 class="block-title">') == 2, 'home block count ' + str(hs.count('<h2 class="block-title">'))

    pages = sorted(glob.glob('ila-alhuda/**/index.html', recursive=True) +
                   glob.glob('ibad-alrahman/**/index.html', recursive=True))
    ok = 0
    for p in pages:
        changed, info = patch_page(p)
        print(('OK ' if changed else 'SKIP '), p, info)
        if changed:
            ok += 1
        else:
            raise SystemExit('failed on ' + p + ': ' + str(info))
    print('PATCHED PAGES:', ok)
    assert ok == len(pages)
    for p in pages:
        t = open(p, encoding='utf-8').read()
        assert '<header class="ihd-bar">' not in t and '<header class="ibad-bar">' not in t, p
        assert 'class="back"' in t, p
    print('VERIFIED ALL PAGES OK')

    patch_checkin('checkin/index.html')
    print('CHECKIN PATCHED OK')

if __name__ == '__main__':
    main()

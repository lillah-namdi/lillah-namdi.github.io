import base64, gzip, json, html, hashlib

parts = []
for i in (1, 2, 3, 4):
    parts.append(open('.github/sawm-fill/p%d.txt' % i, encoding='utf-8').read().strip())
b64 = ''.join(parts)
assert len(b64) == 44060, len(b64)
assert hashlib.sha256(b64.encode('ascii')).hexdigest() == 'fc9546d1e2d45a7b69bc72391f5ce191fd68a4759eaefec718c9bfb2bcfc737d'
payload = json.loads(gzip.decompress(base64.b64decode(b64)).decode('utf-8'))

p = 'library-lillah/index.html'
s = open(p, encoding='utf-8').read()
if 'data-sawm-page' in s or 'data-sawm-list' in s:
    print('already applied')
    raise SystemExit(0)

def esc(t):
    return html.escape(t, quote=False)

old = '''<section class="full" data-fiqh-page="4" hidden>
  <div class="page-head">
    <a class="back" href="#library-2"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>كتاب الفقه</span></a>
    <h1>الصيام</h1>
  </div>
</section>
'''
assert s.count(old) == 1, s.count(old)

main = payload['main']
pages = payload['pages']
assert len(pages) == 22, len(pages)

rows = []
for pg in pages:
    rows.append('    <a class="fiqh-row" href="#sawm-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg><span class="fiqh-title">%s</span><span class="fiqh-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span></a>' % (pg['n'], esc(pg['title'])))

new_sec = '''<section class="full" data-fiqh-page="4" hidden>
  <div class="page-head">
    <a class="back" href="#library-2"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>كتاب الفقه</span></a>
    <h1>الصيام</h1>
  </div>

  <article class="fiqh-read" data-sawm-main-body>
%s  </article>

  <div class="fiqh-list" data-sawm-list>
%s
  </div>
</section>
''' % (main['html'], '\n'.join(rows))

secs = []
for pg in pages:
    secs.append('''<section class="full" data-sawm-page="%d" hidden>
  <div class="page-head">
    <a class="back" href="#fiqh-4"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>الصيام</span></a>
    <h1>%s</h1>
  </div>
  <article class="fiqh-read" data-sawm-body>
%s  </article>
</section>
''' % (pg['n'], esc(pg['title']), pg['html']))

s = s.replace(old, new_sec + ''.join(secs), 1)

old_js = '''  var zakatChapters = root.querySelectorAll("[data-zakat-page]");
'''
assert s.count(old_js) == 1
s = s.replace(old_js, old_js + '  var sawmChapters = root.querySelectorAll("[data-sawm-page]");\n', 1)

old_js2 = '''    var zakatMatch = /^zakat-([0-9]+)$/.exec(hash);
'''
assert s.count(old_js2) == 1
s = s.replace(old_js2, old_js2 + '    var sawmMatch = /^sawm-([0-9]+)$/.exec(hash);\n', 1)

old_js3 = '''    var zChapter = null;
'''
assert s.count(old_js3) == 1
s = s.replace(old_js3, old_js3 + '    var sChapter = null;\n', 1)

old_js4 = '''    } else if (bukhariMatch) {
'''
assert s.count(old_js4) == 1
s = s.replace(old_js4, '''    } else if (sawmMatch) {
      var sawmKey = sawmMatch[1];
      Array.prototype.forEach.call(sawmChapters, function (page) {
        if (!sChapter && page.getAttribute("data-sawm-page") === sawmKey) sChapter = page;
      });
''' + old_js4, 1)

s = s.replace('if (list) list.hidden = !!(chosen || chapter || tChapter || zChapter || bChapter || mChapter || iChapter);',
              'if (list) list.hidden = !!(chosen || chapter || tChapter || zChapter || bChapter || mChapter || iChapter || sChapter);', 1)

old_js5 = '''    Array.prototype.forEach.call(zakatChapters, function (page) { page.hidden = page !== zChapter; });
'''
assert s.count(old_js5) == 1
s = s.replace(old_js5, old_js5 + '    Array.prototype.forEach.call(sawmChapters, function (page) { page.hidden = page !== sChapter; });\n', 1)

s = s.replace('if ((chosen || chapter || tChapter || zChapter || bChapter || mChapter || iChapter) && window.scrollTo)',
              'if ((chosen || chapter || tChapter || zChapter || bChapter || mChapter || iChapter || sChapter) && window.scrollTo)', 1)

assert s.count('/sw.js?v=61') == 1
s = s.replace('/sw.js?v=61', '/sw.js?v=62', 1)

open(p, 'w', encoding='utf-8').write(s)

chk = open(p, encoding='utf-8').read()
assert chk.count('data-sawm-page="') == 22
assert chk.count('href="#sawm-') == 22
assert chk.count('data-sawm-body') == 22
assert chk.count('data-sawm-main-body') == 1
assert chk.count('class="fiqh-read"') == 83, chk.count('class="fiqh-read"')
assert chk.count('sw.js?v=62') == 1
assert 'وعند اللجنة الدائمة للبحوث العلمية والإفتاء في المملكة العربية السعودية' in chk
for pg in pages:
    assert pg['html'] in chk, pg['n']
print('OK sawm: main + 22 pages, size', len(chk))

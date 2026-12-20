import html, pathlib

NL = chr(10)
lines = pathlib.Path('.github/sunah_payload.txt').read_text(encoding='utf-8').strip().splitlines()
data = []
for line in lines:
    n, title, hadith = line.split(' ||| ', 2)
    data.append({'n': int(n), 'title': title, 'hadith': hadith})
assert len(data) == 20, len(data)
assert [d['n'] for d in data] == list(range(1, 21))

p = pathlib.Path('sunah-mahjurah/index.html')
s = p.read_text(encoding='utf-8')
assert 'data-sunah-page' not in s, 'already patched'

old = NL.join([
    '<div class="screen">',
    '<div class="page-head full">',
    '  <a class="back" href="/"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>لِله نمضي</span></a>',
    '  <h1>سنن مهجورة</h1>',
    '</div>',
    '</div>',
])
assert s.count(old) == 1, s.count(old)

tones = ['t-sage', 't-sand', 't-mist', 't-clay', 't-dusk', 't-olive']
svg = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg>'
back = '<a class="back" href="#sunah-list"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>سنن مهجورة</span></a>'

tiles = []
items = []
for d in data:
    n = d['n']
    t = html.escape(d['title'], quote=False)
    b = html.escape(d['hadith'], quote=False)
    tone = tones[(n - 1) % len(tones)]
    tiles.append('<a class="tile ' + tone + '" href="#sunah-' + str(n) + '">' + svg + '<span>' + t + '</span></a>')
    items.append(NL.join([
        '<section class="full" data-sunah-item="' + str(n) + '" hidden>',
        '  <div class="page-head">',
        '    ' + back,
        '    <h1>' + t + '</h1>',
        '  </div>',
        '  <section class="card light-card">',
        '    <p class="dhikr-text">' + b + '</p>',
        '  </section>',
        '</section>',
    ]))

block = NL.join([
    '<div class="screen" data-sunah-page>',
    '<section class="full" data-sunah-list>',
    '  <div class="page-head">',
    '    <a class="back" href="/"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>لِله نمضي</span></a>',
    '    <h1>سنن مهجورة</h1>',
    '  </div>',
    '  <div class="tiles">',
    '    ' + (NL + '    ').join(tiles),
    '  </div>',
    '</section>',
    NL.join(items),
    '</div>',
])

js = """<script>
(function () {
  var root = document.querySelector("[data-sunah-page]");
  if (!root) return;
  var list = root.querySelector("[data-sunah-list]");
  var items = root.querySelectorAll("[data-sunah-item]");
  function show() {
    var hash = "";
    try { hash = String(window.location.hash || "").replace(/^#/, ""); } catch (error) { hash = ""; }
    var chosen = null;
    if (/^sunah-[0-9]+$/.test(hash)) {
      var key = hash.slice(6);
      Array.prototype.forEach.call(items, function (item) {
        if (!chosen && item.getAttribute("data-sunah-item") === key) chosen = item;
      });
    }
    if (list) list.hidden = !!chosen;
    Array.prototype.forEach.call(items, function (item) { item.hidden = item !== chosen; });
    if (chosen && window.scrollTo) window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", show);
  show();
})();
</script>"""

out = s.replace(old, block)
assert out.count('</body>') == 1
out = out.replace('</body>', js + NL + '</body>')
assert out.count('class="tile ') == 20, out.count('class="tile ')
assert out.count('data-sunah-item="') == 20
for d in data:
    assert out.count(d['title']) == 2, (d['n'], out.count(d['title']))
    assert out.count(d['hadith']) == 1, d['n']
p.write_text(out, encoding='utf-8')
print('patched', len(out))

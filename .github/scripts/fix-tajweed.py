import re

CSS = '''<style>
/* أزرار التجويد */
.tjw-wrap{width:100%;max-width:34rem;margin-inline:auto;padding-block-end:1rem}
.tjw-list{display:grid;gap:.7rem}
.tjw-row{display:flex;align-items:center;gap:.55rem;min-height:3.4rem;padding:.9rem 1rem;border:1px solid var(--app-line);border-radius:1.4rem;background:var(--app-card);box-shadow:var(--app-shadow);color:var(--app-ink);text-decoration:none;transition:transform 150ms ease-out,box-shadow 150ms ease-out}
.tjw-row:focus-visible{outline:3px solid var(--app-green);outline-offset:-3px}
.tjw-row>.ic{width:1.2rem;height:1.2rem;color:var(--app-gold)}
.tjw-row-title{flex:1;min-width:0;font-family:var(--font-display);font-size:1.05rem;font-weight:600;line-height:1.4;color:var(--app-ink)}
.tjw-row-chev{display:inline-flex;color:var(--app-muted)}
.tjw-row-chev .ic{width:1rem;height:1rem;color:var(--app-muted)}
.tjw-row:hover{transform:translateY(-2px)}
.tjw-row:active{transform:scale(.99)}
</style>
</head>'''

ITEMS = [
    ('/tajweed/makharij-was-sifat/', 'i-sliders', 'المخارج والصفات'),
    ('/tajweed/ahkam-nun-wal-mim/', 'i-beads', 'أحكام النون والميم'),
    ('/tajweed/al-mudud/', 'i-clock', 'المدود'),
    ('/tajweed/tafkhim-wa-tarqiq/', 'i-compass', 'التفخيم والترقيق'),
    ('/tajweed/waqf-wal-ibtida/', 'i-check', 'الوقف والابتداء'),
    ('/tajweed/ikhtabir-nafsak/', 'i-search', 'اختبر نفسك'),
]

rows = '<section class="full block">\n<div class="tjw-wrap">\n  <div class="tjw-list">\n'
for href, ic, title in ITEMS:
    rows += '    <a class="tjw-row" href="' + href + '"><svg class="ic" aria-hidden="true" focusable="false"><use href="#' + ic + '"></use></svg><span class="tjw-row-title">' + title + '</span><span class="tjw-row-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span></a>\n'
rows += '  </div>\n</div>\n</section>'

t = open('tajweed/index.html', encoding='utf-8').read()

if 'tjw-row' in t and 'tjw-card' not in t:
    print('already row layout')
else:
    m = re.search(r'<section class="full block">\s*<div class="tjw-wrap">.*?</section>', t, re.S)
    if m:
        t = t[:m.start()] + rows + t[m.end():]
    else:
        m2 = re.search(r'<section class="full block"><div class="tiles">.*?</section>', t, re.S)
        assert m2, 'tajweed section not found'
        t = t[:m2.start()] + rows + t[m2.end():]

    m3 = re.search(r'<style>\s*/\* بطاقات التجويد \*/.*?</style>\s*</head>', t, re.S)
    if m3:
        t = t[:m3.start()] + CSS + t[m3.end():]
    else:
        assert t.count('</head>') == 1
        t = t.replace('</head>', CSS, 1)

    open('tajweed/index.html', 'w', encoding='utf-8').write(t)

chk = open('tajweed/index.html', encoding='utf-8').read()
i0 = chk.find('<div class="tjw-list">')
assert i0 > 0
seg = chk[i0:chk.find('</section>', i0)]
assert seg.count('class="tjw-row"') == 6
assert 'tjw-card' not in chk and 'tile t-sage' not in seg and 'tjw-glyph' not in chk
assert [h for h in re.findall(r'href="([^"]+)"', seg) if h.startswith('/')] == [x[0] for x in ITEMS]
assert 'tjw-row{' in chk and 'sunah' not in chk
print('TAJWEED ROWS OK')

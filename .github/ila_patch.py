from pathlib import Path

CSS = '''<style>
/* صفحات إلى الهدى */
.ihd-bar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  margin-inline: auto;
  width: 100%;
  max-width: 66rem;
  z-index: 55;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: 2.9rem minmax(0, 1fr) 2.9rem;
  align-items: center;
  gap: 0.35rem;
  min-height: calc(3.7rem + env(safe-area-inset-top, 0px));
  padding: calc(0.4rem + env(safe-area-inset-top, 0px)) 0.7rem 0.4rem;
  background: linear-gradient(100deg, #2f7fee 0%, #6f6ff5 45%, #ef5fa5 100%);
  color: #fff;
  box-shadow: 0 14px 26px -18px rgba(11, 34, 84, 0.85), inset 0 -1px 0 rgba(255, 255, 255, 0.22);
}
.ihd-back {
  grid-column: 3;
  grid-row: 1;
  justify-self: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.7rem;
  height: 2.5rem;
  color: #ffd43b;
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.ihd-back .ic { width: 1.85rem; height: 1.85rem; color: #ffd43b; stroke-width: 2.6; }
.ihd-back:hover .ic { color: #ffe066; }
.ihd-back:focus-visible { outline: 3px solid #ffe066; outline-offset: 2px; border-radius: 999px; }
.app .ihd-title {
  grid-column: 2;
  grid-row: 1;
  justify-self: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.38rem;
  min-width: 0;
  margin: 0;
  color: #fff;
  font-family: var(--font-display);
  font-size: clamp(1.12rem, 4.8vw, 1.42rem);
  font-weight: 600;
  line-height: 1.4;
  letter-spacing: 0;
  white-space: nowrap;
  text-shadow: 0 1px 2px rgba(20, 30, 80, 0.3);
}
.ihd-title-ic { font-size: 1.15rem; line-height: 1; filter: drop-shadow(0 1px 2px rgba(20, 30, 80, 0.3)); }
.app .ihd-title.is-sm {
  font-size: clamp(0.9rem, 3.8vw, 1.08rem);
  line-height: 1.35;
  white-space: normal;
  text-align: center;
}
.ihd-heart {
  grid-column: 1;
  grid-row: 1;
  justify-self: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.7rem;
  height: 2.5rem;
}
.ihd-heart .ic {
  width: 1.5rem;
  height: 1.5rem;
  fill: #ff2f55;
  stroke: #ff2f55;
  stroke-width: 1.2;
  filter: drop-shadow(0 1px 2px rgba(60, 10, 30, 0.3));
}
.ihd-wrap {
  width: 100%;
  max-width: 34rem;
  margin-inline: auto;
  padding-block-start: calc(3.85rem + env(safe-area-inset-top, 0px));
  padding-block-end: 1rem;
}
.ihd-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; }
.ihd-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.9rem;
  padding: 1.2rem 1rem 1.15rem;
  border-radius: 1.5rem;
  border: 1px solid rgba(15, 60, 46, 0.1);
  background: #ffffff;
  box-shadow: 0 1px 2px rgba(14, 74, 56, 0.06), 0 16px 30px -24px rgba(7, 40, 30, 0.55);
  color: var(--app-ink);
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.ihd-art {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 5.8rem;
  font-size: clamp(3.4rem, 17vw, 4.4rem);
  line-height: 1;
}
.ihd-art > span { display: block; filter: drop-shadow(0 5px 8px rgba(23, 64, 47, 0.14)); }
.ihd-name {
  display: block;
  font-family: var(--font-display);
  font-size: clamp(1.05rem, 4.7vw, 1.32rem);
  font-weight: 700;
  line-height: 1.45;
  text-align: center;
  color: var(--app-ink);
}
.ihd-card:hover .ihd-name { color: var(--app-green); }
.ihd-card:focus-visible { outline: 3px solid var(--app-green); outline-offset: 2px; }
@media (prefers-reduced-motion: no-preference) {
  .ihd-card { transition: transform 150ms ease-out; }
  .ihd-card:active { transform: scale(0.98); }
}
.ihd-lamp {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 7.2rem;
  height: 7.2rem;
  margin: 0.35rem auto 1.15rem;
  border-radius: 50%;
  border: 1px solid rgba(15, 60, 46, 0.08);
  background: #ffffff;
  box-shadow: 0 1px 2px rgba(14, 74, 56, 0.06), 0 16px 28px -20px rgba(7, 40, 30, 0.45);
  font-size: 3.3rem;
  line-height: 1;
}
.ihd-lamp > span { display: block; filter: drop-shadow(0 4px 6px rgba(23, 64, 47, 0.14)); }
.ihd-list { display: grid; gap: 0.8rem; }
.ihd-row {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 4.05rem;
  padding: 0.85rem 2.7rem;
  border-radius: 1.15rem;
  border: 1px solid rgba(15, 60, 46, 0.08);
  background: #ffffff;
  box-shadow: 0 1px 2px rgba(14, 74, 56, 0.05), 0 12px 24px -20px rgba(7, 40, 30, 0.5);
  color: var(--app-ink);
  font-family: var(--font-display);
  font-size: clamp(1.02rem, 4.5vw, 1.22rem);
  font-weight: 700;
  line-height: 1.45;
  text-align: center;
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.ihd-row-go {
  position: absolute;
  left: 0.72rem;
  top: 50%;
  transform: translateY(-50%);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.55rem;
  height: 1.55rem;
  border-radius: 50%;
  background: #b9b9b9;
  color: #fff;
}
.ihd-row-go .ic { width: 0.85rem; height: 0.95rem; color: #fff; stroke-width: 2.6; }
.ihd-row:hover { border-color: rgba(15, 60, 46, 0.22); }
.ihd-row:hover .ihd-row-go { background: var(--app-green); }
.ihd-row:focus-visible { outline: 3px solid var(--app-green); outline-offset: 2px; }
@media (prefers-reduced-motion: no-preference) {
  .ihd-row { transition: transform 150ms ease-out; }
  .ihd-row:active { transform: scale(0.985); }
}
html[data-lillah-theme="dark"] .ihd-bar {
  background: linear-gradient(100deg, #2a66cc 0%, #5f5cdc 45%, #d24d8e 100%);
}
html[data-lillah-theme="dark"] .ihd-card,
html[data-lillah-theme="dark"] .ihd-row,
html[data-lillah-theme="dark"] .ihd-lamp {
  background: var(--app-card);
  border-color: var(--app-line);
  box-shadow: var(--app-shadow);
}
html[data-lillah-theme="dark"] .ihd-row:hover .ihd-row-go { background: var(--app-gold); }
html[data-lillah-theme="dark"] .ihd-card:hover .ihd-name { color: var(--app-gold); }
html[data-lillah-theme="dark"] .ihd-card:focus-visible,
html[data-lillah-theme="dark"] .ihd-row:focus-visible { outline-color: var(--app-gold); }
</style>'''

START = '<div class="app" dir="rtl" lang="ar"><div class="screen">'
END = '<nav class="tabbar"'

HEART = '<span class="ihd-heart" aria-hidden="true"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-heart"></use></svg></span>'
ARROW = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-arrow"></use></svg>'
STAR = '<span class="ihd-title-ic" aria-hidden="true">🌟</span>'

def header(back_href, back_label, title, icon=None, small=False):
    t = '<h1 class="ihd-title' + (' is-sm' if small else '') + '">'
    if icon:
        t += icon
    t += '<span>' + title + '</span></h1>'
    return ('<header class="ihd-bar">\n'
            '  <a class="ihd-back" href="' + back_href + '" aria-label="' + back_label + '">' + ARROW + '</a>\n'
            '  ' + t + '\n'
            '  ' + HEART + '\n'
            '</header>')

def rows_html(parent_href, items):
    out = []
    for title, slug in items:
        out.append('  <a class="ihd-row" href="' + parent_href + slug + '/">\n'
                   '    <span>' + title + '</span>\n'
                   '    <span class="ihd-row-go" aria-hidden="true"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span>\n'
                   '  </a>')
    return '\n'.join(out)

def replace_content(s, new_inner, expect_old=''):
    i = s.find(START)
    j = s.find(END, i)
    assert i != -1 and j != -1 and j > i, 'content markers missing'
    if expect_old:
        assert expect_old in s[i:j], 'unexpected content'
    return s[:i] + START + '\n' + new_inner + '\n</div>\n' + s[j:]

def add_css(s):
    assert '/* صفحات إلى الهدى */' not in s, 'css already there'
    assert '</head>' in s
    s = s.replace('</head>', CSS + '\n</head>', 1)
    return s

def head_title(s, old, new):
    n = s.count(old)
    assert n >= 1, old
    return s.replace(old, new)

# ---------- 1. ila-alhuda/index.html ----------
p = Path('ila-alhuda/index.html')
s = p.read_text(encoding='utf-8')
cards = [
    ('/ila-alhuda/al-tariq-ila-allah/', '🚶', 'الطريق إلى الله'),
    ('/ila-alhuda/nasaem-imaniyah/', '🕌', 'نسائم إيمانية'),
    ('/ila-alhuda/nahw-al-qimma/', '🌙', 'نحو القمة'),
]
card_html = '\n'.join(
    '    <a class="ihd-card" href="' + href + '">\n'
    '      <span class="ihd-art" aria-hidden="true"><span>' + emoji + '</span></span>\n'
    '      <span class="ihd-name">' + title + '</span>\n'
    '    </a>' for href, emoji, title in cards)
inner = ('<header class="ihd-bar">\n'
         '  <a class="ihd-back" href="/" aria-label="رجوع إلى لِله نمضي">' + ARROW + '</a>\n'
         '  <h1 class="ihd-title"><span class="ihd-title-ic" aria-hidden="true">🌸</span><span>إلى الهدى</span></h1>\n'
         '  ' + HEART + '\n'
         '</header>\n'
         '<div class="ihd-wrap">\n'
         '  <div class="ihd-grid">\n' + card_html + '\n  </div>\n'
         '</div>')
s = replace_content(s, inner, '<div class="cards one full">')
s = add_css(s)
for href, _, title in cards:
    assert s.count('href="' + href + '"') == 1, href
assert s.count('class="ihd-card"') == 3
p.write_text(s, encoding='utf-8')
print('ila-alhuda/index.html ok', len(s.encode()))

# ---------- 2. list pages ----------
lists = [
    {
        'path': 'ila-alhuda/al-tariq-ila-allah/index.html',
        'title': 'الطريق إلى الله',
        'old_head': 'الطريق إلى الله — لِله نمضي',
        'lamp': True,
        'items': [
            ('وصايا إيمانية للشيخ ٥...', 'wasaya-imaniyah'),
            ('تزكية النفس للشيخ ٥...', 'tazkiyat-al-nafs'),
            ('كيف تتعامل مع ذنبك', 'kaifa-tataamal-maa-dhanbik'),
            ('اركب معنا', 'irkab-maana'),
            ('سهام المواعظ', 'siham-al-mawaidh'),
            ('مواعظ الآخرة', 'mawaidh-al-akhirah'),
        ],
    },
    {
        'path': 'ila-alhuda/nasaem-imaniyah/index.html',
        'title': 'نسائم إيمانية',
        'old_head': 'نسائم إيمانية — لِله نمضي',
        'lamp': False,
        'items': [
            ('الذنوب جراحات وآلام', 'al-dhunub-jirahat'),
            ('نعم بلا شكر', 'niam-bila-shukr'),
            ('عندما يفرح الرب', 'indama-yafrah-al-rabb'),
            ('الموعد الجنة', 'al-mawid-al-jannah'),
            ('أين الله', 'ayna-allah'),
            ('أنا الفقير إليك', 'ana-al-faqir-ilayk'),
            ('واشوقاه رسول الله', 'wa-shawqah-rasul-allah'),
        ],
    },
    {
        'path': 'ila-alhuda/nahw-al-qimma/index.html',
        'title': 'نحو القمة',
        'old_head': 'نحو القمة — لِله نمضي',
        'lamp': False,
        'items': [
            ('نيران المعاصي', 'niran-al-maasi'),
            ('12 سببا يرغبك في', 'ithna-ashar-sabab'),
            ('التوبة إلى الله', 'al-tawbah-ila-allah'),
            ('محاسبة النفس ضرورة', 'muhasabat-al-nafs-darurah'),
            ('محاسبة النفس', 'muhasabat-al-nafs'),
            ('أيام معدودات', 'ayyam-madudat'),
            ('محطات بين الشبهة', 'mahattat-bayn-al-shubhah'),
        ],
    },
]

for L in lists:
    p = Path(L['path'])
    s = p.read_text(encoding='utf-8')
    parent_dir = '/' + L['path'].rsplit('/', 1)[0] + '/'
    inner = header('/ila-alhuda/', 'رجوع إلى الهدى', L['title'], icon=STAR)
    inner += '\n<div class="ihd-wrap">\n'
    if L['lamp']:
        inner += '  <div class="ihd-lamp" aria-hidden="true"><span>💡</span></div>\n'
    inner += '  <nav class="ihd-list" aria-label="' + L['title'] + '">\n'
    inner += rows_html(parent_dir, L['items'])
    inner += '\n  </nav>\n</div>'
    s = replace_content(s, inner, '<h1>' + L['title'] + '</h1>')
    s = add_css(s)
    for title, slug in L['items']:
        assert s.count('href="' + parent_dir + slug + '/"') == 1
    assert s.count('class="ihd-row"') == len(L['items'])
    p.write_text(s, encoding='utf-8')
    print(L['path'], 'ok', len(s.encode()))

    template = s
    for title, slug in L['items']:
        sub = template
        sub = replace_content(sub, header(parent_dir, 'رجوع إلى ' + L['title'], title, small=True))
        sub = head_title(sub, L['old_head'], title + ' — لِله نمضي')
        out = p.parent / slug / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(sub, encoding='utf-8')
        assert ('<a class="ihd-back" href="' + parent_dir + '"') in sub
        assert ('<h1 class="ihd-title is-sm"><span>' + title + '</span></h1>') in sub
    print('  created', len(L['items']), 'subpages')

print('ALL DONE')

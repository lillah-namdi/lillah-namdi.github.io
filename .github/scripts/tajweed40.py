# -*- coding: utf-8 -*-
import io, os, re

def read(p):
    with io.open(p, encoding='utf-8') as f: return f.read()
def write(p, s):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with io.open(p, 'w', encoding='utf-8') as f: f.write(s)

ITEMS = [
    ("makharij-was-sifat", "المخارج والصفات"),
    ("ahkam-nun-wal-mim", "أحكام النون والميم"),
    ("al-mudud", "المدود"),
    ("tafkhim-wa-tarqiq", "التفخيم والترقيق"),
    ("waqf-wal-ibtida", "الوقف والابتداء"),
    ("ikhtabir-nafsak", "اختبر نفسك"),
]

s = read('tajweed/index.html')
theme = ''
m = re.search(r'<script>(\(function\(\)\{var LS=function\(k\)[\s\S]*?\}\)\(\)\);)</script>', s)
if m:
    theme = '<script>' + m.group(1) + '</script>'

if 'href="/tajweed/makharij-was-sifat/"' not in s:
    tiles = ''.join(
        '<a class="tile t-sage" href="/tajweed/%s/"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg><span>%s</span></a>' % (slug, title)
        for slug, title in ITEMS
    )
    block = '\n<section class="full block"><div class="tiles">%s</div></section>\n' % tiles
    marker = '</div><nav class="tabbar"'
    i = s.find(marker)
    if i > 0:
        s = s[:i] + block + s[i:]
        write('tajweed/index.html', s)
        print('tajweed buttons added')

TABBAR = '<nav class="tabbar" aria-label="أقسام التطبيق"><a class="tab" href="/"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-home"></use></svg><span>لِله نمضي</span></a><a class="tab" href="/prayer"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-mosque"></use></svg><span>الصلاة</span></a><a class="tab" href="/tasbih"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-beads"></use></svg><span>السبحة</span></a><a class="tab" href="/progress"><span class="ic" aria-hidden="true" style="font-size:1.1rem;line-height:1;display:inline-flex;align-items:center;justify-content:center">📈</span><span>التقدم</span></a><a class="tab" href="/more"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-grid"></use></svg><span>المزيد</span></a></nav>'

for slug, title in ITEMS:
    p = 'tajweed/%s/index.html' % slug
    page = '''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ — التجويد — لِله نمضي</title>
<meta name="theme-color" content="#0e4a38">
<link rel="manifest" href="/manifest.webmanifest?v=58">
<link rel="icon" type="image/svg+xml" href="/icon.svg">
<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
<link rel="apple-touch-icon" href="/icon-192.png">
<meta name="application-name" content="لِله نمضي">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Almarai:wght@400;700;800&family=Reem+Kufi:wght@500;600;700&family=Noto+Naskh+Arabic:wght@400;600&display=swap" media="print" onload="this.media='all'">
__THEME__
<style>
:root{--bg:#eef0e6;--card:#fbfaf3;--ink:#12261f;--green:#0e4a38;--green2:#0a3527;--on:#f6f3e6;--line:rgba(14,74,56,.16)}
html[data-lillah-theme="dark"]{--bg:#08221b;--card:#0f2b23;--ink:#eef1e6;--green:#dcb96c;--green2:#14362c;--on:#f1e7c8;--line:rgba(238,241,230,.14)}
*{box-sizing:border-box}html{touch-action:manipulation}html,body{margin:0;background:var(--bg);color:var(--ink);font-family:"Almarai","Segoe UI",system-ui,sans-serif}
@keyframes ll-in{from{opacity:0;transform:translate3d(0,8px,0)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:no-preference){.screen{animation:ll-in .2s cubic-bezier(.2,.7,.3,1) both}}
.wrap{width:min(100% - 1.6rem,44rem);margin:0 auto;padding:1rem 0 6rem}
.page-head{display:flex;align-items:center;justify-content:space-between;gap:.6rem;margin:.2rem 0 1rem}
.back{display:inline-flex;align-items:center;gap:.25rem;padding:.5rem .85rem;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--green);text-decoration:none;font-weight:700;font-size:.86rem}
h1{font-size:1.5rem;line-height:1.3;margin:0;text-align:center}
.tabbar{position:fixed;left:0;right:0;bottom:0;display:flex;justify-content:space-around;background:var(--green2);color:var(--on);padding:.45rem .4rem;z-index:20}
.tabbar a{color:var(--on);text-decoration:none;font-size:.68rem;display:flex;flex-direction:column;align-items:center;opacity:.86;padding:.3rem .45rem}
</style>
</head>
<body>
<div class="screen"><div class="wrap">
<div class="page-head"><a class="back" href="/tajweed/">→ التجويد</a><h1>__TITLE__</h1><span></span></div>
</div></div>
__TABBAR__
</body>
</html>
'''.replace('__TITLE__', title).replace('__THEME__', theme).replace('__TABBAR__', TABBAR)
    write(p, page)
print('tajweed subpages created')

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
CHILDREN = {
    "makharij-was-sifat": [
        ("makhraj-al-jawf", "مخرج الجوف"),
        ("makhraj-al-halq", "مخرج الحلق"),
        ("makhraj-al-lisan", "مخرج اللسان"),
        ("makhraj-al-shafatayn", "مخرج الشفتين"),
        ("makhraj-al-khayshum", "مخرج الخيشوم"),
        ("sifat-al-hams-wal-jahr", "صفات الهمس والجهر"),
        ("sifat-al-shiddah-war-rakhawah", "صفات الشدة والرخاوة"),
        ("sifat-al-istila-wal-istifal", "صفات الاستعلاء والاستفال"),
        ("sifat-al-itbaq-wal-infitah", "صفات الإطباق والانفتاح"),
        ("qalqalah-wa-safir-wa-tafashi", "القلقلة والصفير والتفشي"),
    ],
    "ahkam-nun-wal-mim": [
        ("al-izhar-al-halqi", "الإظهار الحلقي"),
        ("al-idgham-bi-ghunnah", "الإدغام بغنة"),
        ("al-idgham-bila-ghunnah", "الإدغام بغير غنة"),
        ("al-iqlab", "الإقلاب"),
        ("al-ikhfa-al-haqiqi", "الإخفاء الحقيقي"),
        ("al-ikhfa-al-shafawi", "الإخفاء الشفوي"),
        ("al-idgham-al-shafawi", "الإدغام الشفوي"),
        ("al-izhar-al-shafawi", "الإظهار الشفوي"),
        ("al-nun-wal-mim-al-mushaddadatayn", "النون والميم المشددتين"),
    ],
    "al-mudud": [
        ("al-madd-al-tabii", "المد الطبيعي"),
        ("madd-al-badal", "مد البدل"),
        ("madd-al-iwad", "مد العوض"),
        ("al-madd-al-muttasil", "المد المتصل"),
        ("al-madd-al-munfasil", "المد المنفصل"),
        ("madd-al-silah-al-sughra", "مد الصلة الصغرى"),
        ("madd-al-silah-al-kubra", "مد الصلة الكبرى"),
        ("al-madd-al-lazim-al-kalimi", "المد اللازم الكلمي"),
        ("al-madd-al-lazim-al-harfi", "المد اللازم الحرفي"),
        ("al-madd-al-arid-lil-sukun", "المد العارض للسكون"),
        ("madd-al-lin", "مد اللين"),
    ],
    "tafkhim-wa-tarqiq": [
        ("al-huruf-al-mufakhkhamah", "الحروف المفخمة دائماً"),
        ("al-huruf-al-muraqqaqah", "الحروف المرققة دائماً"),
        ("ahkam-al-ra", "أحكام الراء"),
        ("lam-lafz-al-jalalah", "لام لفظ الجلالة"),
        ("al-alif-al-maddiyyah", "الألف المدية"),
    ],
    "waqf-wal-ibtida": [
        ("al-waqf-al-tam", "الوقف التام"),
        ("al-waqf-al-kafi", "الوقف الكافي"),
        ("al-waqf-al-hasan", "الوقف الحسن"),
        ("al-waqf-al-qabih", "الوقف القبيح"),
        ("al-rawm-wal-ishmam", "الروم والإشمام"),
        ("hamzat-al-wasl", "همزة الوصل"),
        ("al-sakt", "السكت"),
        ("alamat-al-waqf", "علامات الوقف في المصحف (م - لا - ج - صلى - قلى)"),
    ],
    "ikhtabir-nafsak": [
        ("ikhtibar-ahkam-nun-wal-mim", "اختبار أحكام النون والميم"),
        ("ikhtibar-al-mudud", "اختبار المدود"),
        ("ikhtibar-al-makharij", "اختبار المخارج"),
        ("ikhtibar-al-tafkhim-wat-tarqiq", "اختبار التفخيم والترقيق"),
        ("ikhtibar-al-waqf-wal-ibtida", "اختبار الوقف والابتداء"),
        ("tahaddi-isma-wa-qallid", "تحدي اسمع وقلد"),
        ("lawhat-al-niqat-wal-mustawayat", "لوحة النقاط والمستويات"),
    ],
}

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

PAGE = '''<!doctype html>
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
@media (prefers-reduced-motion:no-preference){.screen{animation:ll-in .2s cubic-bezier(.2,.7,.3,1) both}a,button{transition:transform .15s ease}a:active,button:active{transform:scale(.97)}}
.wrap{width:min(100% - 1.6rem,44rem);margin:0 auto;padding:1rem 0 6rem}
.page-head{display:flex;align-items:center;justify-content:space-between;gap:.6rem;margin:.2rem 0 1rem}
.back{display:inline-flex;align-items:center;gap:.25rem;padding:.5rem .85rem;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--green);text-decoration:none;font-weight:700;font-size:.86rem}
h1{font-size:1.5rem;line-height:1.3;margin:0;text-align:center}
.tiles{display:flex;flex-wrap:wrap;justify-content:center;gap:.6rem;margin-top:1rem}
.tile{flex:0 0 calc((100% - 1.2rem) / 3);display:flex;flex-direction:column;align-items:center;gap:.45rem;padding:.95rem .4rem;border-radius:1.2rem;border:1px solid var(--line);background:var(--card);color:var(--ink);text-decoration:none;font-size:.86rem;font-weight:700;text-align:center}
.tile .ic{width:1.4rem;height:1.4rem;color:var(--green)}
.tabbar{position:fixed;left:0;right:0;bottom:0;display:flex;justify-content:space-around;background:var(--green2);color:var(--on);padding:.45rem .4rem;z-index:20}
.tabbar a{color:var(--on);text-decoration:none;font-size:.68rem;display:flex;flex-direction:column;align-items:center;opacity:.86;padding:.3rem .45rem}
</style>
</head>
<body>
<div class="screen"><div class="wrap">
<div class="page-head"><a class="back" href="__BACK__">→ __BACKLABEL__</a><h1>__TITLE__</h1><span></span></div>
__BODY__
</div></div>
__TABBAR__
</body>
</html>
'''

def render(title, back, backlabel, body):
    return (PAGE.replace('__TITLE__', title).replace('__BACK__', back)
            .replace('__BACKLABEL__', backlabel).replace('__BODY__', body)
            .replace('__THEME__', theme).replace('__TABBAR__', TABBAR))

ICON = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg>'

for slug, title in ITEMS:
    kids = CHILDREN[slug]
    links = ''.join('<a class="tile" href="/tajweed/%s/%s/">%s<span>%s</span></a>' % (slug, cslug, ICON, ctitle) for cslug, ctitle in kids)
    write('tajweed/%s/index.html' % slug, render(title, '/tajweed/', 'التجويد', '<div class="tiles">%s</div>' % links))
    for cslug, ctitle in kids:
        write('tajweed/%s/%s/index.html' % (slug, cslug), render(ctitle, '/tajweed/%s/' % slug, title, ''))
print('tajweed pages created')

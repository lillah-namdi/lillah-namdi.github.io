# -*- coding: utf-8 -*-
import os, re, html, time, urllib.request

ROOT = os.getcwd()
TEMPLATE = os.path.join(ROOT, 'ila-alhuda', 'nahw-al-qimma', 'al-tawbah-ila-allah', 'index.html')
INDEX = os.path.join(ROOT, 'ila-alhuda', 'nahw-al-qimma', 'index.html')

PUA = {
    '\uf049': 'سبحانه وتعالى',
    '\uf055': 'عز وجل',
    '\uf074': 'رضي الله عنه',
    '\uf079': 'رضي الله عنهم',
    '\uf075': 'عليه السلام',
    '\uf065': 'صلى الله عليه وسلم',
    '\uf072': 'صلى الله عليه وسلم',
    '\uf051': 'الله',
    '\uf059': 'جل جلاله',
    '\uf050': 'بسم الله الرحمن الرحيم',
    '\uf702': '',
}

BOOKS = [
    {
        'slug': 'al-tawbah-wal-istighfar',
        'title': 'التوبة والاستغفار',
        'kt_page': '9001',
        'files': [
            ('90011', 'https://binbaz.org.sa/fatwas/17964/%D9%81%D8%B6%D9%84-%D8%A7%D9%84%D8%A7%D8%B3%D8%AA%D8%BA%D9%81%D8%A7%D8%B1-%D9%88%D8%B4%D8%B1%D9%88%D8%B7-%D8%A7%D9%84%D8%AA%D9%88%D8%A8%D8%A9'),
            ('90012', 'https://binbaz.org.sa/fatwas/17687/%D8%A7%D9%84%D9%81%D8%B1%D9%82-%D8%A8%D9%8A%D9%86-%D8%A7%D9%84%D8%AA%D9%88%D8%A8%D8%A9-%D9%88%D8%A7%D9%84%D8%A7%D8%B3%D8%AA%D8%BA%D9%81%D8%A7%D8%B1'),
            ('90013', 'https://binbaz.org.sa/fatwas/19662/%D9%87%D9%84-%D8%A7%D9%84%D8%AA%D9%88%D8%A8%D8%A9-%D8%AA%D9%83%D9%81%D8%B1-%D8%A7%D9%84%D9%83%D8%A8%D8%A7%D8%A6%D8%B1'),
            ('90014', 'https://binbaz.org.sa/fatwas/8094/%D9%88%D8%AC%D9%88%D8%A8-%D8%A7%D9%84%D8%AA%D9%88%D8%A8%D8%A9-%D9%88%D8%B4%D8%B1%D9%88%D8%B7%D9%87%D8%A7-%D9%88%D8%A7%D8%AF%D8%A7%D8%A1-%D8%A7%D9%84%D9%83%D9%81%D8%A7%D8%B1%D8%A7%D8%AA-%D8%A7%D9%86-%D9%88%D8%AC%D8%A8%D8%AA-%D8%B9%D9%84%D9%8A%D9%87'),
            ('90015', 'https://binbaz.org.sa/fatwas/10241/%D8%A7%D9%84%D8%A7%D8%B3%D8%AA%D8%BA%D9%81%D8%A7%D8%B1-%D9%88%D9%83%D9%8A%D9%81%D9%8A%D8%AA%D9%87-%D9%88%D8%B9%D8%AF%D8%AF%D9%87'),
            ('90016', 'https://binbaz.org.sa/audios/1155/%D9%88%D8%AC%D9%88%D8%A8-%D8%A7%D9%84%D8%AA%D9%88%D8%A8%D8%A9-%D8%B9%D9%84%D9%89-%D9%83%D9%84-%D9%85%D9%83%D9%84%D9%81'),
            ('90017', 'https://binbaz.org.sa/articles/49/%D9%88%D8%AC%D9%88%D8%A8-%D8%A7%D9%84%D8%AA%D9%88%D8%A8%D8%A9-%D8%A7%D9%84%D9%89-%D8%A7%D9%84%D9%84%D9%87-%D9%88%D8%A7%D9%84%D8%B6%D8%B1%D8%A7%D8%B9%D8%A9-%D8%B9%D9%86%D8%AF-%D9%86%D8%B2%D9%88%D9%84-%D8%A7%D9%84%D9%85%D8%B5%D8%A7%D9%89%D8%A8'),
        ],
    },
    {
        'slug': 'asbab-al-hidayah',
        'title': 'أسباب الهداية',
        'kt_page': '9002',
        'files': [
            ('90021', 'https://binbaz.org.sa/fatwas/15387/%D9%85%D9%86-%D8%A7%D8%B3%D8%A8%D8%A7%D8%A8-%D8%A7%D9%84%D9%87%D8%AF%D8%A7%D9%8A%D8%A9'),
            ('90022', 'https://binbaz.org.sa/fatwas/9672/%D8%A7%D8%B3%D8%A8%D8%A7%D8%A8-%D8%A7%D9%84%D9%87%D8%AF%D8%A7%D9%8A%D8%A9-%D9%88%D8%AA%D8%B2%D9%83%D9%8A%D8%A9-%D8%A7%D9%84%D9%86%D9%81%D8%B3'),
            ('90023', 'https://binbaz.org.sa/fatwas/9728/%D9%85%D8%A7-%D9%85%D8%B9%D9%86%D9%89-%D9%81%D9%85%D9%86-%D8%A7%D8%AA%D8%A8%D8%B9-%D9%87%D8%AF%D8%A7%D9%8A-%D9%81%D9%84%D8%A7-%D9%8A%D8%B6%D9%84-%D9%88%D9%84%D8%A7-%D9%8A%D8%B4%D9%82%D9%89'),
            ('90024', 'https://binbaz.org.sa/fatwas/16971/%D8%AA%D9%81%D8%B3%D9%8A%D8%B1-%D9%82%D9%88%D9%84%D9%87-%D8%AA%D8%B9%D8%A7%D9%84%D9%89-%D9%88%D9%87%D8%AF%D9%8A%D9%86%D8%A7%D9%87-%D8%A7%D9%84%D9%86%D8%AC%D8%AF%D9%8A%D9%86'),
            ('90025', 'https://binbaz.org.sa/fatwas/16263/%D8%AA%D9%81%D8%B3%D9%8A%D8%B1-%D9%82%D9%88%D9%84%D9%87-%D8%AA%D8%B9%D8%A7%D9%84%D9%89-%D9%8A%D8%B6%D9%84-%D9%85%D9%86-%D9%8A%D8%B4%D8%A7%D8%A1-%D9%88%D9%8A%D9%87%D8%AF%D9%8A-%D9%85%D9%86-%D9%8A%D8%B4%D8%A7%D8%A1'),
            ('90026', 'https://binbaz.org.sa/audios/3412/%D8%AA%D9%81%D8%B3%D9%8A%D8%B1-%D9%82%D9%88%D9%84%D9%87-%D8%AA%D8%B9%D8%A7%D9%84%D9%89-%D9%85%D9%86-%D9%8A%D9%87%D8%AF-%D8%A7%D9%84%D9%84%D9%87-%D9%81%D9%87%D9%88-%D8%A7%D9%84%D9%85%D9%87%D8%AA%D8%AF%D9%8A-%D9%88%D9%85%D9%86-%D9%8A%D8%B6%D9%84%D9%84-%D9%81%D8%A7%D9%88%D9%84%D9%89%D9%83-%D9%87%D9%85-%D8%A7%D9%84%D8%AE%D8%A7%D8%B3%D8%B1%D9%88%D9%86'),
            ('90027', 'https://binbaz.org.sa/pearls/504/%D8%A7%D9%84%D9%81%D8%B1%D9%82-%D8%A8%D9%8A%D9%86-%D9%87%D8%AF%D8%A7%D9%8A%D8%A9-%D8%A7%D9%84%D8%AA%D9%88%D9%81%D9%8A%D9%82-%D9%88%D9%87%D8%AF%D8%A7%D9%8A%D8%A9-%D8%A7%D9%84%D8%A8%D9%84%D8%A7%D8%BA'),
            ('90028', 'https://binbaz.org.sa/fatwas/21003/%D9%87%D9%84-%D9%81%D8%B6%D9%84-%D8%AD%D9%85%D8%B1-%D8%A7%D9%84%D9%86%D8%B9%D9%85-%D9%8A%D8%B9%D9%85%D9%85-%D9%87%D8%AF%D8%A7%D9%8A%D8%A9-%D9%85%D8%B3%D9%84%D9%85-%D8%B9%D8%A7%D8%B5'),
            ('90029', 'https://binbaz.org.sa/fatwas/30949/%D8%AD%D9%83%D9%85-%D8%A7%D9%84%D8%AF%D8%B9%D8%A7%D8%A1-%D9%84%D9%84%D9%83%D9%81%D8%A7%D8%B1-%D9%88%D8%A7%D9%84%D9%85%D8%A8%D8%AA%D8%AF%D8%B9%D8%A9-%D8%A8%D8%A7%D9%84%D9%87%D8%AF%D8%A7%D9%8A%D8%A9-%D9%88%D8%A7%D9%84%D8%B5%D9%84%D8%A7%D8%AD'),
        ],
    },
    {
        'slug': 'al-raqaiq',
        'title': 'الرقائق',
        'kt_page': '9003',
        'files': [
            ('90031', 'https://binbaz.org.sa/articles/61/%D8%A7%D9%84%D8%AA%D9%82%D9%88%D9%89-%D8%B3%D8%A8%D8%A8-%D9%83%D9%84-%D8%AE%D9%8A%D8%B1'),
            ('90032', 'https://binbaz.org.sa/audios/191/%D8%A7%D9%84%D8%B9%D9%86%D8%A7%D9%8A%D8%A9-%D8%A8%D8%B7%D9%87%D8%A7%D8%B1%D8%A9-%D8%A7%D9%84%D9%82%D9%84%D8%A8'),
            ('90033', 'https://binbaz.org.sa/audios/193/%D9%88%D8%AC%D9%88%D8%A8-%D8%A7%D9%84%D8%A7%D8%B3%D8%AA%D9%82%D8%A7%D9%85%D8%A9'),
            ('90034', 'https://binbaz.org.sa/articles/183/%D8%A7%D9%84%D8%A7%D8%AE%D9%84%D8%A7%D8%B5-%D9%84%D9%84%D9%87-%D8%AC%D9%84-%D9%88%D8%B9%D9%84%D8%A7-%D9%81%D9%8A-%D8%A7%D9%84%D8%B9%D9%85%D9%84'),
            ('90035', 'https://binbaz.org.sa/audios/196/%D8%AD%D9%82-%D8%A7%D9%84%D9%84%D9%87-%D8%B9%D9%84%D9%89-%D8%B9%D8%A8%D8%A7%D8%AF%D9%87'),
            ('90036', 'https://binbaz.org.sa/audios/197/%D8%AD%D9%82-%D8%A7%D9%84%D9%85%D8%B3%D9%84%D9%85-%D8%B9%D9%84%D9%89-%D8%A7%D8%AE%D9%8A%D9%87-%D8%A7%D9%84%D9%85%D8%B3%D9%84%D9%85'),
            ('90037', 'https://binbaz.org.sa/articles/100/%D9%88%D8%AC%D9%88%D8%A8-%D8%B4%D9%83%D8%B1-%D8%A7%D9%84%D9%86%D8%B9%D9%85-%D9%88%D8%A7%D9%84%D8%AD%D8%B0%D8%B1-%D9%85%D9%86-%D8%B5%D8%B1%D9%81%D9%87%D8%A7-%D9%81%D9%8A-%D8%BA%D9%8A%D8%B1-%D9%85%D8%B5%D8%A7%D8%B1%D9%81%D9%87%D8%A7'),
            ('90038', 'https://binbaz.org.sa/audios/181/%D8%A7%D9%84%D8%A7%D8%B3%D8%AA%D9%81%D8%A7%D8%AF%D8%A9-%D9%85%D9%86-%D8%A7%D9%84%D8%B9%D8%B7%D9%84%D8%A9-%D8%A7%D9%84%D8%B5%D9%8A%D9%81%D9%8A%D8%A9'),
        ],
    },
]

def fetch(url):
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml',
                'Accept-Language': 'ar,en;q=0.8',
            })
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read().decode('utf-8', errors='replace')
        except Exception as e:
            last = e
            time.sleep(3 * (attempt + 1))
    raise RuntimeError('fetch failed: %s (%s)' % (url, last))

def find_div_block(s, needle):
    i = s.find(needle)
    if i < 0:
        return None
    j = s.find('>', i) + 1
    depth = 1
    pos = j
    while depth > 0:
        m = re.search(r'<div\b|</div\s*>', s[pos:], re.I)
        if not m:
            break
        if m.group(0).lower().startswith('</'):
            depth -= 1
        else:
            depth += 1
        pos += m.end()
    return s[j:pos - (6 if depth == 0 else 0)]

def extract(s):
    m = re.search(r'<h1[^>]*class="[^"]*article-title[^"]*"[^>]*>(.*?)</h1>', s, re.S)
    title = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else ''
    title = re.sub(r'\s+', ' ', title)
    body = None
    for needle in ['itemprop="articleBody"', 'class="article-content"']:
        body = find_div_block(s, needle)
        if body and len(body) > 100:
            break
    if not body:
        raise RuntimeError('no article body found')
    body = re.sub(r'<section class="footnotes">.*?</section>', '', body, flags=re.S)
    t = re.sub(r'<(?:br|/p|/div|/h[1-6]|/li|/blockquote)[^>]*>', '\n', body, flags=re.I)
    t = re.sub(r'<li[^>]*>', '\n', t, flags=re.I)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    t = t.replace('\xa0', ' ')
    for k, v in PUA.items():
        t = t.replace(k, v)
    lines = []
    for ln in t.split('\n'):
        ln = re.sub(r'[ \t\r]+', ' ', ln)
        ln = re.sub(r'\s+([،؛.:!؟])', r'\1', ln)
        ln = ln.strip()
        if not ln:
            continue
        if re.match(r'^[\.\-–—]+$', ln):
            continue
        if ln.startswith('المقدم'):
            continue
        lines.append(ln)
    if not lines:
        raise RuntimeError('empty body')
    return title, lines

tpl = open(TEMPLATE, 'rb').read().decode('utf-8')
i0 = tpl.find('<div class="page-head')
i1 = tpl.find('<nav class="tabbar"')
assert i0 > 0 and i1 > i0
suffix = tpl[i1:]
prefix = tpl[:i0].replace('التوبة إلى الله — لِله نمضي', '@@BOOKTITLE@@ — لِله نمضي')

for b in BOOKS:
    articles = []
    for item_id, url in b['files']:
        title, lines = extract(fetch(url))
        ps = '\n'.join('<p>' + html.escape(x, quote=False) + '</p>' for x in lines)
        articles.append('<article class="kt-card" data-kt-item="%s">\n  <h2 class="kt-title">%s</h2>\n  <div class="kt-body article">\n%s\n  </div>\n</article>' % (item_id, html.escape(title), ps))
    kt = '<div class="page-head full">\n  <a class="back" href="/ila-alhuda/nahw-al-qimma/"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>نحو القمة</span></a>\n  <h1>%s</h1>\n</div>\n<div class="ihd-wrap kt-wrap" data-kt-page="%s">\n%s\n</div>\n</div>\n' % (html.escape(b['title']), b['kt_page'], '\n'.join(articles))
    page = prefix.replace('@@BOOKTITLE@@', html.escape(b['title'])) + kt + suffix
    outdir = os.path.join(ROOT, 'ila-alhuda', 'nahw-al-qimma', b['slug'])
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, 'index.html'), 'wb') as f:
        f.write(page.encode('utf-8'))
    print('built', b['slug'], len(page), 'chapters', len(articles))

s = open(INDEX, 'rb').read().decode('utf-8')
nav_start = s.find('<nav class="ihd-list" aria-label="نحو القمة">')
assert nav_start > 0
nav_end = s.find('</nav>', nav_start)
assert nav_end > nav_start
rows = ''
for b in BOOKS:
    href = '/ila-alhuda/nahw-al-qimma/%s/' % b['slug']
    if href in s[nav_start:nav_end]:
        continue
    rows += '  <a class="ihd-row" href="%s">\n    <span>%s</span>\n    <span class="ihd-row-go" aria-hidden="true"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span>\n  </a>\n' % (href, html.escape(b['title']))
s = s[:nav_end] + rows + s[nav_end:]
with open(INDEX, 'wb') as f:
    f.write(s.encode('utf-8'))
print('index rows added:', rows.count('<a class="ihd-row"'))

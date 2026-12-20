# -*- coding: utf-8 -*-
import re, sys, json

PATH = sys.argv[1] if len(sys.argv) > 1 else 'library-lillah/index.html'
HTML = open(PATH, encoding='utf-8').read()

BOOKS = [
    (20, 'fadl',   10,  'كتاب فضل الصلاة'),
    (21, 'amal',   27,  'كتاب العمل في الصلاة'),
    (22, 'sahw',   14,  'كتاب السهو'),
    (23, 'janaiz', 165, 'كتاب الجنائز'),
    (24, 'bzakat', 125, 'كتاب الزكاة'),
    (25, 'hajj',   262, 'كتاب الحج'),
    (26, 'umrah',  35,  'كتاب العمرة'),
    (27, 'muhsar', 17,  'كتاب المحصر'),
]

SVG_BOOK = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg>'
SVG_CHEV = '<svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg>'

def row(slug, i, title):
    return ('    <a class="fiqh-row" href="#%s-%d">%s<span class="fiqh-title">%s (%d)</span>'
            '<span class="fiqh-chev">%s</span></a>\n' % (slug, i, SVG_BOOK, title, i, SVG_CHEV))

def subpage(slug, i, title, main_page):
    return ('<section class="full" data-%s-page="%d" hidden>\n'
            '  <div class="page-head">\n'
            '    <a class="back" href="#bukhari-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>%s</span></a>\n'
            '    <h1>%s (%d)</h1>\n'
            '  </div>\n'
            '</section>\n' % (slug, i, main_page, title, title, i))

added = []
for page_no, slug, count, title in BOOKS:
    has_list = ('data-%s-list' % slug) in HTML
    has_pages = ('data-%s-page=' % slug) in HTML
    if has_list and has_pages:
        print('SKIP (already present):', slug)
        continue
    if has_list or has_pages:
        raise SystemExit('PARTIAL state for %s: list=%s pages=%s' % (slug, has_list, has_pages))
    pat = re.compile(r'(<section class="full" data-bukhari-page="%d" hidden>.*?)(</section>)' % page_no, re.S)
    m = pat.search(HTML)
    if not m:
        raise SystemExit('MAIN SECTION NOT FOUND for page %d' % page_no)
    block = m.group(1)
    if 'fiqh-list' in block:
        raise SystemExit('section %d already has a list' % page_no)
    rows = ''.join(row(slug, i, title) for i in range(1, count + 1))
    new_block = block + '  <div class="fiqh-list" data-%s-list>\n%s  </div>\n' % (slug, rows)
    HTML = HTML[:m.start()] + new_block + m.group(2) + HTML[m.end():]
    added.append((page_no, slug, count, title))

if added:
    marker = '</section>\n</div><nav class="tabbar"'
    pos = HTML.find(marker)
    if pos == -1:
        raise SystemExit('insert marker not found')
    insert_at = pos + len('</section>\n')
    chunks = []
    for page_no, slug, count, title in added:
        for i in range(1, count + 1):
            chunks.append(subpage(slug, i, title, page_no))
    HTML = HTML[:insert_at] + ''.join(chunks) + HTML[insert_at:]

    anchor = '  var tahajjudChapters = root.querySelectorAll("[data-tahajjud-page]");\n'
    if anchor not in HTML:
        raise SystemExit('anchor chapters not found')
    add_lines = ''.join('  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (slug, slug) for _, slug, _, _ in added)
    HTML = HTML.replace(anchor, anchor + add_lines, 1)

    anchor = '    var tahajjudChapter = null;\n'
    if anchor not in HTML:
        raise SystemExit('anchor chapter var not found')
    add_lines = ''.join('    var %sChapter = null;\n' % slug for _, slug, _, _ in added)
    HTML = HTML.replace(anchor, anchor + add_lines, 1)

    anchor = '    var tahajjudMatch = /^tahajjud-([0-9]+)$/.exec(hash);\n'
    if anchor not in HTML:
        raise SystemExit('anchor match not found')
    add_lines = ''.join('    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (slug, slug) for _, slug, _, _ in added)
    HTML = HTML.replace(anchor, anchor + add_lines, 1)

    anchor_end = '    } else if (/^library-[0-9]+$/.test(hash)) {'
    if anchor_end not in HTML:
        raise SystemExit('anchor library branch not found')
    blocks = []
    for _, slug, _, _ in added:
        blocks.append(
            '    } else if (%sMatch) {\n'
            '      var %sKey = %sMatch[1];\n'
            '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
            '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
            '      });\n' % (slug, slug, slug, slug, slug, slug, slug, slug))
    HTML = HTML.replace(anchor_end, ''.join(blocks) + anchor_end, 1)

    HTML, n1 = re.subn(r'if \(list\) list\.hidden = !!\((.*?)\);', lambda m: 'if (list) list.hidden = !!(' + m.group(1) + ''.join(' || %sChapter' % slug for _, slug, _, _ in added if ('%sChapter' % slug) not in m.group(1)) + ');', HTML, count=1)
    if n1 != 1:
        raise SystemExit('list.hidden condition not found')
    HTML, n2 = re.subn(r'if \(\((.*?)\) && window\.scrollTo\)', lambda m: 'if ((' + m.group(1) + ''.join(' || %sChapter' % slug for _, slug, _, _ in added if ('%sChapter' % slug) not in m.group(1)) + ') && window.scrollTo)', HTML, count=1)
    if n2 != 1:
        raise SystemExit('scroll condition not found')

    anchor = '    Array.prototype.forEach.call(tahajjudChapters, function (page) { page.hidden = page !== tahajjudChapter; });\n'
    if anchor not in HTML:
        raise SystemExit('hide loop anchor not found')
    add_lines = ''.join('    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (slug, slug) for _, slug, _, _ in added)
    HTML = HTML.replace(anchor, anchor + add_lines, 1)

if '/sw.js?v=65' in HTML:
    HTML = HTML.replace('/sw.js?v=65', '/sw.js?v=66')

open(PATH, 'w', encoding='utf-8').write(HTML)

HTML = open(PATH, encoding='utf-8').read()
report = {}
for page_no, slug, count, title in BOOKS:
    rows = re.findall(r'href="#%s-(\d+)"' % slug, HTML)
    pages = re.findall(r'data-%s-page="(\d+)"' % slug, HTML)
    m = re.search(r'<section[^>]*data-bukhari-page="%d"[^>]*>(.*?)</section>' % page_no, HTML, re.S)
    inside = bool(m and ('data-%s-list' % slug) in m.group(1))
    tr = re.findall(r'href="#%s-(\d+)"[^>]*>.*?<span class="fiqh-title">(.*?)</span>' % slug, (m.group(1) if m else ''), re.S)
    rows_ok = (len(tr) == count) and all(t == '%s (%d)' % (title, int(a)) for a, t in tr)
    backs = set()
    empties = 0
    for k in range(1, count + 1):
        pm = re.search(r'<section[^>]*data-%s-page="%d"[^>]*>(.*?)</section>' % (slug, k), HTML, re.S)
        if not pm:
            backs.add('MISSING')
            continue
        body = pm.group(1).strip()
        bm = re.search(r'<span>(.*?)</span>', body)
        backs.add(bm.group(1) if bm else 'NOBACK')
        h = re.search(r'<h1>(.*?)</h1>', body)
        if h and h.group(1) != '%s (%d)' % (title, k):
            backs.add('BADTITLE')
        rest = re.sub(r'<div class="page-head">.*?</div>', '', body, flags=re.S).strip()
        if rest == '':
            empties += 1
    report[slug] = dict(page=page_no, expected=count, rows=len(set(rows)), pages=len(set(pages)),
                        list_in_section=inside, rows_ok=rows_ok, backs=sorted(backs), empty=empties)
sw = re.findall(r'sw\.js\?v=(\d+)', HTML)
print(json.dumps({'books': report, 'sw': sw}, ensure_ascii=False, indent=1))

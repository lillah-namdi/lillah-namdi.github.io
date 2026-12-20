# -*- coding: utf-8 -*-
# Adds buttons + empty pages for five Bukhari books:
#   كتاب الإيمان (1-51), كتاب الوضوء (1-114), كتاب الغسل (1-46),
#   كتاب الحيض (1-40), كتاب التيمم (1-15), كتاب الصلاة (1-170)
# and bumps the /sw.js cache version to 65.
import re, html, sys, pathlib

path = pathlib.Path('library-lillah/index.html')
orig = path.read_text(encoding='utf-8')
s = orig
changed = False

def esc(t):
    return html.escape(t, quote=False)

def add_book(s, page, ns, label, count):
    global changed
    book_re = re.compile(r'<section class="full" data-bukhari-page="%d" hidden>.*?</section>' % page, re.S)
    if not book_re.search(s):
        print('MISSING book section', page); sys.exit(1)
    if ('data-%s-page="1"' % ns) in s:
        print('sub pages already exist', ns)
    else:
        subs = []
        for j in range(1, count + 1):
            t = '%s (%d)' % (label, j)
            subs.append(
                '<section class="full" data-%s-page="%d" hidden>\n'
                '  <div class="page-head">\n'
                '    <a class="back" href="#bukhari-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>%s</span></a>\n'
                '    <h1>%s</h1>\n'
                '  </div>\n'
                '</section>' % (ns, j, page, esc(label), esc(t)))
        anchor = '</section>\n</div><nav class="tabbar"'
        if s.count(anchor) != 1:
            print('MISSING anchor'); sys.exit(1)
        s = s.replace(anchor, '</section>\n' + '\n'.join(subs) + '\n</div><nav class="tabbar"', 1)
        changed = True
        print('added sub pages', ns, count)

    m = book_re.search(s)
    sec = m.group(0)
    if ('data-%s-list' % ns) in sec:
        print('list already exists', ns)
        return s
    rows = []
    for j in range(1, count + 1):
        t = '%s (%d)' % (label, j)
        rows.append('    <a class="fiqh-row" href="#%s-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg><span class="fiqh-title">%s</span><span class="fiqh-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span></a>' % (ns, j, esc(t)))
    news = sec[:-len('</section>')] + '  <div class="fiqh-list" data-%s-list>\n%s\n  </div>\n</section>' % (ns, '\n'.join(rows))
    if s.count(sec) != 1:
        print('NON-UNIQUE book section', page); sys.exit(1)
    s = s.replace(sec, news, 1)
    changed = True
    print('added list', ns, count)
    return s

books = [
    (2, 'iman', 'كتاب الإيمان', 51),
    (4, 'wudu', 'كتاب الوضوء', 114),
    (5, 'ghusl', 'كتاب الغسل', 46),
    (6, 'hayd', 'كتاب الحيض', 40),
    (7, 'tayammum', 'كتاب التيمم', 15),
    (8, 'salah', 'كتاب الصلاة', 170),
]
for page, ns, label, count in books:
    s = add_book(s, page, ns, label, count)

def once(old, new, label):
    global s, changed
    c = s.count(old)
    if c != 1:
        print('COUNT', c, 'for', label); sys.exit(1)
    s = s.replace(old, new, 1)
    changed = True

names = ['iman', 'wudu', 'ghusl', 'hayd', 'tayammum', 'salah']

if 'var imanChapters' not in s:
    block = ''.join('  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (ns, ns) for ns in names)
    once('  var ilmChapters = root.querySelectorAll("[data-ilm-page]");\n',
         '  var ilmChapters = root.querySelectorAll("[data-ilm-page]");\n' + block, 'chapters vars')

if 'var imanChapter = null' not in s:
    block = ''.join('    var %sChapter = null;\n' % ns for ns in names)
    once('    var ilmChapter = null;\n', '    var ilmChapter = null;\n' + block, 'chapter vars')

if 'var imanMatch' not in s:
    block = ''.join('    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (ns, ns) for ns in names)
    once('    var ilmMatch = /^ilm-([0-9]+)$/.exec(hash);\n',
         '    var ilmMatch = /^ilm-([0-9]+)$/.exec(hash);\n' + block, 'match vars')

if '} else if (imanMatch) {' not in s:
    block = ''
    for ns in names:
        block += ('    } else if (%sMatch) {\n'
                  '      var %sKey = %sMatch[1];\n'
                  '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
                  '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
                  '      });\n') % (ns, ns, ns, ns, ns, ns, ns, ns)
    once('    } else if (/^library-[0-9]+$/.test(hash)) {\n',
         block + '    } else if (/^library-[0-9]+$/.test(hash)) {\n', 'branches')

extra = ' || imanChapter || wuduChapter || ghuslChapter || haydChapter || tayammumChapter || salahChapter'

if 'imanChapter)' not in s.split('if (list) list.hidden')[1].split('\n')[0]:
    line_old = next(l for l in s.split('\n') if 'if (list) list.hidden' in l)
    line_new = line_old.replace('ilmChapter)', 'ilmChapter' + extra + ')')
    once(line_old, line_new, 'list.hidden')

if 'page !== imanChapter' not in s:
    block = ''.join('    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (ns, ns) for ns in names)
    once('    Array.prototype.forEach.call(ilmChapters, function (page) { page.hidden = page !== ilmChapter; });\n',
         '    Array.prototype.forEach.call(ilmChapters, function (page) { page.hidden = page !== ilmChapter; });\n' + block, 'hide loops')

if 'imanChapter ||' not in s.split('window.scrollTo')[0].split('\n')[-1]:
    line_old = next(l for l in s.split('\n') if 'window.scrollTo' in l and 'chosen ||' in l)
    line_new = line_old.replace('ilmChapter)', 'ilmChapter' + extra + ')')
    once(line_old, line_new, 'scrollTo')

if '"/sw.js?v=64"' in s:
    once('"/sw.js?v=64"', '"/sw.js?v=65"', 'cache bump')
elif '"/sw.js?v=65"' in s:
    print('cache already 65')
else:
    print('WARN: unknown sw version'); sys.exit(1)

# final verification before writing
for page, ns, label, count in books:
    m = re.search(r'<section class="full" data-bukhari-page="%d" hidden>.*?</section>' % page, s, re.S)
    titles = re.findall(r'fiqh-title">([^<]+)<', m.group(0))
    expected = ['%s (%d)' % (label, j) for j in range(1, count + 1)]
    if titles != expected:
        print('VERIFY list failed', ns, len(titles)); sys.exit(1)
    pages = re.findall(r'<section class="full" data-%s-page="([0-9]+)" hidden>' % ns, s)
    if len(pages) != count or pages[0] != '1' or pages[-1] != str(count):
        print('VERIFY pages failed', ns, len(pages)); sys.exit(1)

if s == orig:
    print('NO CHANGES'); sys.exit(0)

path.write_text(s, encoding='utf-8')
print('changed: %d -> %d chars' % (len(orig), len(s)))

# -*- coding: utf-8 -*-
# Adds buttons + empty pages for Bukhari books (idempotent, appends only missing):
#   الإيمان 1-51, الوضوء 1-114, الغسل 1-46, الحيض 1-40, التيمم 1-15,
#   الصلاة 1-170, مواقيت الصلاة 1-85, الأذان 1-279, الجمعة 1-66, صلاة الخوف 1-6, العيدين 1-42, الوتر 1-15, الاستسقاء 1-35, الكسوف 1-27, سجود القرآن 1-13, تقصير الصلاة 1-40, التهجد 1-69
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
    (9, 'mawaqit', 'كتاب مواقيت الصلاة', 85),
    (10, 'adhan', 'كتاب الأذان', 279),
    (11, 'jumuah', 'كتاب الجمعة', 66),
    (12, 'khawf', 'كتاب صلاة الخوف', 6),
    (13, 'eidayn', 'كتاب العيدين', 42),
    (14, 'witr', 'كتاب الوتر', 15),
    (15, 'istisqa', 'كتاب الاستسقاء', 35),
    (16, 'kusuf', 'كتاب الكسوف', 27),
    (17, 'sujud', 'كتاب سجود القرآن', 13),
    (18, 'qasr', 'كتاب تقصير الصلاة', 40),
    (19, 'tahajjud', 'كتاب التهجد', 69),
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

names = ['iman', 'wudu', 'ghusl', 'hayd', 'tayammum', 'salah', 'mawaqit', 'adhan', 'jumuah', 'khawf', 'eidayn', 'witr', 'istisqa', 'kusuf', 'sujud', 'qasr', 'tahajjud']

for ns in names:
    if ('var %sChapters' % ns) not in s:
        once('  var ilmChapters = root.querySelectorAll("[data-ilm-page]");\n',
             '  var ilmChapters = root.querySelectorAll("[data-ilm-page]");\n'
             '  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (ns, ns),
             ns + ' chapters var')
    if ('var %sChapter = null' % ns) not in s:
        once('    var ilmChapter = null;\n',
             '    var ilmChapter = null;\n    var %sChapter = null;\n' % ns,
             ns + ' chapter var')
    if ('var %sMatch' % ns) not in s:
        once('    var ilmMatch = /^ilm-([0-9]+)$/.exec(hash);\n',
             '    var ilmMatch = /^ilm-([0-9]+)$/.exec(hash);\n'
             '    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (ns, ns),
             ns + ' match var')
    if ('} else if (%sMatch) {' % ns) not in s:
        branch = ('    } else if (%sMatch) {\n'
                  '      var %sKey = %sMatch[1];\n'
                  '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
                  '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
                  '      });\n') % (ns, ns, ns, ns, ns, ns, ns, ns)
        once('    } else if (/^library-[0-9]+$/.test(hash)) {\n',
             branch + '    } else if (/^library-[0-9]+$/.test(hash)) {\n', ns + ' branch')
    if ('page !== %sChapter' % ns) not in s:
        once('    Array.prototype.forEach.call(ilmChapters, function (page) { page.hidden = page !== ilmChapter; });\n',
             '    Array.prototype.forEach.call(ilmChapters, function (page) { page.hidden = page !== ilmChapter; });\n'
             '    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (ns, ns),
             ns + ' hide loop')

line_old = next(l for l in s.split('\n') if 'if (list) list.hidden' in l)
if any(('|| %sChapter' % ns) not in line_old for ns in names):
    add = ''.join(' || %sChapter' % ns for ns in names if ('|| %sChapter' % ns) not in line_old)
    line_new = line_old[:-2] + add + line_old[-2:]
    once(line_old, line_new, 'list.hidden')
    changed = True

line_old = next(l for l in s.split('\n') if 'window.scrollTo' in l and 'chosen ||' in l)
add = ''.join(' || %sChapter' % ns for ns in names if ('|| %sChapter' % ns) not in line_old)
if add:
    line_new = line_old.replace(') && window.scrollTo', add + ') && window.scrollTo', 1)
    once(line_old, line_new, 'scrollTo')
    changed = True

if '"/sw.js?v=64"' in s:
    once('"/sw.js?v=64"', '"/sw.js?v=65"', 'cache bump')
elif '"/sw.js?v=65"' in s:
    print('cache already 65')
else:
    print('WARN: unknown sw version'); sys.exit(1)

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

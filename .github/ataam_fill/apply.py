# -*- coding: utf-8 -*-
import io, re, sys

path = sys.argv[1] if len(sys.argv) > 1 else 'library-lillah/index.html'
s = io.open(path, encoding='utf-8').read()

BOOK_N = 74
BOOK_NAME = 'كتاب الأشربة'
SLUG = 'ashriba'
COUNT = 66
PREV = 'adahi'  # last inserted slug, used as the JS anchor

assert s.count('data-%s-page' % SLUG) == 0, SLUG + ' already present'
assert s.count('sw.js?v=68') == 1, 'sw.js?v=68 count != 1'
assert s.count('|| adahiChapter)') == 2, 'unexpected adahi condition count'

pat = r'(<section class="full" data-bukhari-page="%d" hidden>\s*<div class="page-head">.*?</div>\s*)(</section>)' % BOOK_N
m = re.search(pat, s, re.S)
assert m, 'book %d section not found' % BOOK_N
assert '<h1>%s</h1>' % BOOK_NAME in m.group(1), 'book %d title mismatch' % BOOK_N
rows = []
for i in range(1, COUNT + 1):
    rows.append(
        '    <a class="fiqh-row" href="#%s-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg>'
        '<span class="fiqh-title">%s (%d)</span>'
        '<span class="fiqh-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span></a>'
        % (SLUG, i, BOOK_NAME, i)
    )
list_html = '  <div class="fiqh-list" data-%s-list>\n%s\n  </div>\n' % (SLUG, '\n'.join(rows))
s = s[:m.start(2)] + list_html + s[m.end(1):]

anchor = '</div><nav class="tabbar"'
assert s.count(anchor) == 1, 'tabbar anchor count != 1'
pages = []
for i in range(1, COUNT + 1):
    pages.append(
        '<section class="full" data-%s-page="%d" hidden>\n'
        '  <div class="page-head">\n'
        '    <a class="back" href="#bukhari-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>%s</span></a>\n'
        '    <h1>%s (%d)</h1>\n'
        '  </div>\n'
        '</section>\n' % (SLUG, i, BOOK_N, BOOK_NAME, BOOK_NAME, i)
    )
s = s.replace(anchor, ''.join(pages) + anchor, 1)

a = '  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (PREV, PREV)
assert s.count(a) == 1
s = s.replace(a, a + '  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (SLUG, SLUG), 1)

a = '    var %sChapter = null;\n' % PREV
assert s.count(a) == 1
s = s.replace(a, a + '    var %sChapter = null;\n' % SLUG, 1)

a = '    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (PREV, PREV)
assert s.count(a) == 1
s = s.replace(a, a + '    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (SLUG, SLUG), 1)

a = ('    } else if (%sMatch) {\n'
     '      var %sKey = %sMatch[1];\n'
     '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
     '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
     '      });\n' % (PREV, PREV, PREV, PREV, PREV, PREV, PREV, PREV))
assert s.count(a) == 1, 'prev block count %d' % s.count(a)
b = ('    } else if (%sMatch) {\n'
     '      var %sKey = %sMatch[1];\n'
     '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
     '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
     '      });\n' % (SLUG, SLUG, SLUG, SLUG, SLUG, SLUG, SLUG, SLUG))
s = s.replace(a, a + b, 1)

s = s.replace('|| %sChapter)' % PREV, '|| %sChapter || %sChapter)' % (PREV, SLUG))

a = '    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (PREV, PREV)
assert s.count(a) == 1
s = s.replace(a, a + '    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (SLUG, SLUG), 1)

io.open(path, 'w', encoding='utf-8').write(s)
print('patched OK: chars', len(s), 'bytes', len(s.encode('utf-8')))

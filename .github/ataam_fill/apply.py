# -*- coding: utf-8 -*-
import io, re, sys

path = sys.argv[1] if len(sys.argv) > 1 else 'library-lillah/index.html'
s = io.open(path, encoding='utf-8').read()

BOOKS = [
    (70, 'كتاب الأطعمة', 'ataam', 96),
    (71, 'كتاب العقيقة', 'aqiqa', 10),
    (72, 'كتاب الذبائح', 'dhabaih', 70),
    (73, 'كتاب الأضاحي', 'adahi', 31),
]

for n, name, slug, count in BOOKS:
    assert s.count('data-%s-page' % slug) == 0, slug + ' already present'
assert s.count('sw.js?v=67') == 1, 'sw.js?v=67 count != 1'
assert s.count('|| nafaqatChapter)') == 2, 'unexpected nafaqat condition count'

for n, name, slug, count in BOOKS:
    pat = r'(<section class="full" data-bukhari-page="%d" hidden>\s*<div class="page-head">.*?</div>\s*)(</section>)' % n
    m = re.search(pat, s, re.S)
    assert m, 'book %d section not found' % n
    assert '<h1>%s</h1>' % name in m.group(1), 'book %d title mismatch' % n
    rows = []
    for i in range(1, count + 1):
        rows.append(
            '    <a class="fiqh-row" href="#%s-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg>'
            '<span class="fiqh-title">%s (%d)</span>'
            '<span class="fiqh-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span></a>'
            % (slug, i, name, i)
        )
    list_html = '  <div class="fiqh-list" data-%s-list>\n%s\n  </div>\n' % (slug, '\n'.join(rows))
    s = s[:m.start(2)] + list_html + s[m.end(1):]

anchor = '</div><nav class="tabbar"'
assert s.count(anchor) == 1, 'tabbar anchor count != 1'
pages = []
for n, name, slug, count in BOOKS:
    for i in range(1, count + 1):
        pages.append(
            '<section class="full" data-%s-page="%d" hidden>\n'
            '  <div class="page-head">\n'
            '    <a class="back" href="#bukhari-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>%s</span></a>\n'
            '    <h1>%s (%d)</h1>\n'
            '  </div>\n'
            '</section>\n' % (slug, i, n, name, name, i)
        )
s = s.replace(anchor, ''.join(pages) + anchor, 1)

chap_vars = ''
chapter_vars = ''
match_vars = ''
branches = ''
hides = ''
for n, name, slug, count in BOOKS:
    chap_vars += '  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (slug, slug)
    chapter_vars += '    var %sChapter = null;\n' % slug
    match_vars += '    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (slug, slug)
    branches += (
        '    } else if (%sMatch) {\n'
        '      var %sKey = %sMatch[1];\n'
        '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
        '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
        '      });\n' % (slug, slug, slug, slug, slug, slug, slug, slug)
    )
    hides += '    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (slug, slug)

a = '  var nafaqatChapters = root.querySelectorAll("[data-nafaqat-page]");\n'
assert s.count(a) == 1
s = s.replace(a, a + chap_vars, 1)

a = '    var nafaqatChapter = null;\n'
assert s.count(a) == 1
s = s.replace(a, a + chapter_vars, 1)

a = '    var nafaqatMatch = /^nafaqat-([0-9]+)$/.exec(hash);\n'
assert s.count(a) == 1
s = s.replace(a, a + match_vars, 1)

a = ('    } else if (nafaqatMatch) {\n'
     '      var nafaqatKey = nafaqatMatch[1];\n'
     '      Array.prototype.forEach.call(nafaqatChapters, function (page) {\n'
     '        if (!nafaqatChapter && page.getAttribute("data-nafaqat-page") === nafaqatKey) nafaqatChapter = page;\n'
     '      });\n')
assert s.count(a) == 1, 'nafaqat block count %d' % s.count(a)
s = s.replace(a, a + branches, 1)

new_cond = '|| nafaqatChapter' + ''.join(' || %sChapter' % slug for _, _, slug, _ in BOOKS) + ')'
s = s.replace('|| nafaqatChapter)', new_cond)

a = '    Array.prototype.forEach.call(nafaqatChapters, function (page) { page.hidden = page !== nafaqatChapter; });\n'
assert s.count(a) == 1
s = s.replace(a, a + hides, 1)

s = s.replace('sw.js?v=67', 'sw.js?v=68')

io.open(path, 'w', encoding='utf-8').write(s)
print('patched OK: chars', len(s), 'bytes', len(s.encode('utf-8')))

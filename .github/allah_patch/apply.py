# -*- coding: utf-8 -*-
import gzip, json, pathlib, re, html, sys

base = pathlib.Path('.github/allah_patch')
path = pathlib.Path('library-lillah/index.html')
s = path.read_text(encoding='utf-8')
meta = json.loads((base / 'meta.json').read_text(encoding='utf-8'))
changed = False

# 1) fill allah pages 2..7 if empty
for n in range(2, 8):
    body = gzip.decompress((base / ('page%d.html.gz' % n)).read_bytes()).decode('utf-8')
    m = re.search(r'<section class="full" data-allah-page="%d" hidden>.*?</section>' % n, s, re.S)
    if not m:
        print('MISSING allah section', n); sys.exit(1)
    sec = m.group(0)
    if 'data-allah-body' in sec:
        print('allah page', n, 'already filled')
        continue
    newsec = sec[:-len('</section>')] + '  <article class="fiqh-read" data-allah-body>\n' + body + '\n  </article>\n</section>'
    assert s.count(sec) == 1
    s = s.replace(sec, newsec, 1)
    changed = True
    print('filled allah page', n)

# 2) lists + sub pages for islamic and bukhari sections
all_sections = []
for x in meta['islamic_sections']:
    all_sections.append(('islamic', x))
for x in meta['bukhari_sections']:
    all_sections.append(('bukhari', x))

subs_parts = []
for kind, secdef in all_sections:
    page_no, ns, label, items = secdef['page'], secdef['ns'], secdef['label'], secdef['items']
    attr = 'data-islamic-page' if kind == 'islamic' else 'data-bukhari-page'
    m = re.search(r'<section class="full" %s="%d" hidden>.*?</section>' % (attr, page_no), s, re.S)
    if not m:
        print('MISSING section', kind, page_no); sys.exit(1)
    sec = m.group(0)
    if ('data-%s-list' % ns) not in sec:
        rows = []
        for j, t in enumerate(items, 1):
            rows.append('    <a class="fiqh-row" href="#%s-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-book"></use></svg><span class="fiqh-title">%s</span><span class="fiqh-chev"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span></a>' % (ns, j, html.escape(t, quote=False)))
        newsec = sec[:-len('</section>')] + '  <div class="fiqh-list" data-%s-list>\n%s\n  </div>\n</section>' % (ns, '\n'.join(rows))
        assert s.count(sec) == 1
        s = s.replace(sec, newsec, 1)
        changed = True
        print('added list', ns)
    else:
        print('list', ns, 'exists')
    subs = []
    for j, t in enumerate(items, 1):
        subs.append(
'<section class="full" data-%s-page="%d" hidden>\n'
'  <div class="page-head">\n'
'    <a class="back" href="#%s-%d"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg><span>%s</span></a>\n'
'    <h1>%s</h1>\n'
'  </div>\n'
'</section>' % (ns, j, 'islamic' if kind == 'islamic' else 'bukhari', page_no, label, html.escape(t, quote=False)))
    subs_parts.append('\n'.join(subs))

all_ns = [x['ns'] for k, x in all_sections]
if 'data-%s-page=' % all_ns[0] not in s:
    start7 = s.index('<section class="full" data-allah-page="7" hidden>')
    end7 = s.index('</section>', start7) + len('</section>')
    sec7 = s[start7:end7]
    assert s.count(sec7) == 1
    s = s.replace(sec7, sec7 + '\n' + '\n'.join(subs_parts), 1)
    changed = True
    print('added sub pages')
else:
    print('sub pages exist')

# 3) JS support
def once(old, new):
    global s, changed
    if new in s and old not in s:
        return
    c = s.count(old)
    if c != 1:
        print('COUNT', c, 'for', repr(old[:80])); sys.exit(1)
    s = s.replace(old, new, 1)
    changed = True

if (all_ns[0] + 'Chapters') not in s:
    once('  var allahChapters = root.querySelectorAll("[data-allah-page]");\n',
         '  var allahChapters = root.querySelectorAll("[data-allah-page]");\n' +
         ''.join('  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (ns, ns) for ns in all_ns))
    once('    var aChapter = null;\n',
         '    var aChapter = null;\n' + ''.join('    var %sChapter = null;\n' % ns for ns in all_ns))
    once('    var allahMatch = /^allah-([0-9]+)$/.exec(hash);\n',
         '    var allahMatch = /^allah-([0-9]+)$/.exec(hash);\n' + ''.join('    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (ns, ns) for ns in all_ns))
    i = s.index('    } else if (allahMatch) {\n')
    j = s.index('    } else if (/^library-[0-9]+$/.test(hash)) {', i)
    block = s[i:j]
    new_block = block + ''.join(
        ('    } else if (%sMatch) {\n'
         '      var %sKey = %sMatch[1];\n'
         '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
         '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
         '      });\n') % (ns, ns, ns, ns, ns, ns, ns, ns) for ns in all_ns)
    once(block, new_block)
    cond_old = '    if (list) list.hidden = !!(chosen || chapter || tChapter || zChapter || bChapter || mChapter || iChapter || aChapter || sChapter);\n'
    once(cond_old, cond_old.replace('aChapter || sChapter', 'aChapter || sChapter' + ''.join(' || %sChapter' % ns for ns in all_ns)))
    hide_old = '    Array.prototype.forEach.call(allahChapters, function (page) { page.hidden = page !== aChapter; });\n'
    once(hide_old, hide_old + ''.join('    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (ns, ns) for ns in all_ns))
    scroll_old = '    if ((chosen || chapter || tChapter || zChapter || bChapter || mChapter || iChapter || aChapter || sChapter) && window.scrollTo) window.scrollTo(0, 0);\n'
    once(scroll_old, scroll_old.replace('aChapter || sChapter', 'aChapter || sChapter' + ''.join(' || %sChapter' % ns for ns in all_ns)))
    print('patched JS')
else:
    print('JS already patched')

# 4) cache bump
if '"/sw.js?v=63"' in s:
    assert s.count('"/sw.js?v=63"') == 1
    s = s.replace('"/sw.js?v=63"', '"/sw.js?v=64"', 1)
    changed = True
    print('bumped sw to v=64')
elif '"/sw.js?v=64"' in s:
    print('sw already v=64')
else:
    print('WARN: no sw.js?v=63 found'); sys.exit(1)

path.write_text(s, encoding='utf-8')
print('changed' if changed else 'no changes', len(s))

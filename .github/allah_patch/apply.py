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
    if ('data-%s-page="1"' % ns) in s:
        print('sub pages', ns, 'exist')
        continue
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

if subs_parts:
    start7 = s.index('<section class="full" data-allah-page="7" hidden>')
    end7 = s.index('</section>', start7) + len('</section>')
    sec7 = s[start7:end7]
    assert s.count(sec7) == 1
    s = s.replace(sec7, sec7 + '\n' + '\n'.join(subs_parts), 1)
    changed = True
    print('added sub pages')

# 3) JS support (incremental per namespace)
all_ns = [x['ns'] for k, x in all_sections]

def once(old, new, label=''):
    global s, changed
    if new in s and old not in s:
        return
    c = s.count(old)
    if c != 1:
        print('COUNT', c, 'for', label or repr(old[:80])); sys.exit(1)
    s = s.replace(old, new, 1)
    changed = True

for ns in all_ns:
    if ('var %sChapters' % ns) not in s:
        once('  var allahChapters = root.querySelectorAll("[data-allah-page]");\n',
             '  var allahChapters = root.querySelectorAll("[data-allah-page]");\n'
             '  var %sChapters = root.querySelectorAll("[data-%s-page]");\n' % (ns, ns), ns + ' chapters')
        print('js chapters', ns)
    if ('var %sChapter = null' % ns) not in s:
        once('    var aChapter = null;\n',
             '    var aChapter = null;\n    var %sChapter = null;\n' % ns, ns + ' Chapter')
    if ('var %sMatch' % ns) not in s:
        once('    var allahMatch = /^allah-([0-9]+)$/.exec(hash);\n',
             '    var allahMatch = /^allah-([0-9]+)$/.exec(hash);\n'
             '    var %sMatch = /^%s-([0-9]+)$/.exec(hash);\n' % (ns, ns), ns + ' Match')
    if ('} else if (%sMatch) {' % ns) not in s:
        anchor = '    } else if (/^library-[0-9]+$/.test(hash)) {\n'
        branch = ('    } else if (%sMatch) {\n'
                  '      var %sKey = %sMatch[1];\n'
                  '      Array.prototype.forEach.call(%sChapters, function (page) {\n'
                  '        if (!%sChapter && page.getAttribute("data-%s-page") === %sKey) %sChapter = page;\n'
                  '      });\n') % (ns, ns, ns, ns, ns, ns, ns, ns)
        once(anchor, branch + anchor, ns + ' branch')
        print('js branch', ns)
    # list hidden condition
    lines = s.split('\n')
    hit = None
    for idx, line in enumerate(lines):
        if 'if (list) list.hidden = !!' in line:
            hit = idx; break
    if hit is None:
        print('no list hidden line'); sys.exit(1)
    if ('|| %sChapter' % ns) not in lines[hit]:
        line = lines[hit]
        newline = line[:-2] + ' || %sChapter);' % ns
        s = s.replace(line, newline, 1)
        changed = True
    # hide loop
    loop_anchor = '    Array.prototype.forEach.call(allahChapters, function (page) { page.hidden = page !== aChapter; });\n'
    loop_new = '    Array.prototype.forEach.call(%sChapters, function (page) { page.hidden = page !== %sChapter; });\n' % (ns, ns)
    if loop_new not in s:
        once(loop_anchor, loop_anchor + loop_new, ns + ' loop')
    # scroll line
    lines = s.split('\n')
    hit = None
    for idx, line in enumerate(lines):
        if '(chosen ||' in line and 'window.scrollTo' in line:
            hit = idx; break
    if hit is None:
        print('no scroll line'); sys.exit(1)
    if ('|| %sChapter' % ns) not in lines[hit]:
        line = lines[hit]
        newline = line.replace(') && window.scrollTo', ' || %sChapter) && window.scrollTo' % ns, 1)
        s = s.replace(line, newline, 1)
        changed = True
    print('js ok', ns)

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

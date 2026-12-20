import os
import re
from html.parser import HTMLParser
from collections import Counter, OrderedDict

SKIP_DIRS = {'.git', '.github', 'android', 'node_modules', 'downloads', 'lillah-namdi'}
SKIP_TAGS = {'script', 'style', 'svg', 'noscript', 'template'}


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.texts = []
        self.attrs = []
        self.title = ''
        self.in_title = False
        self.scripts = []
        self.html_attrs = ''
        self.head_links = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == 'html':
            self.html_attrs = str(attrs)
        if tag == 'title':
            self.in_title = True
        if tag == 'script' and d.get('src'):
            self.scripts.append(d.get('src'))
        if tag == 'link':
            rel = d.get('rel') or ''
            if 'icon' in rel or 'manifest' in rel or 'stylesheet' in rel:
                self.head_links.append(rel + ':' + str(d.get('href')))
        if tag in SKIP_TAGS:
            self.skip_depth += 1
            self.stack.append(tag)
            return
        for k in ('placeholder', 'aria-label', 'title', 'alt'):
            if k in d and d[k] and self.skip_depth == 0:
                self.attrs.append(d[k].strip())
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        if tag in SKIP_TAGS and self.skip_depth > 0:
            self.skip_depth -= 1
        if tag in self.stack:
            while self.stack:
                t = self.stack.pop()
                if t == tag:
                    break

    def handle_data(self, data):
        if self.in_title:
            self.title += data
            return
        if self.skip_depth > 0:
            return
        t = ' '.join(data.split())
        if t:
            self.texts.append(t)


pages = []
for dp, dirs, files in os.walk('.'):
    dirs[:] = sorted([d for d in dirs if d not in SKIP_DIRS], key=str)
    if 'index.html' in files:
        p = os.path.normpath(os.path.join(dp, 'index.html')).replace(os.sep, '/')
        pages.append(p)
pages.sort()

out = []
alltexts = Counter()
per_page = {}
for p in pages:
    s = open(p, encoding='utf-8', errors='replace').read()
    pr = P()
    try:
        pr.feed(s)
    except Exception as e:
        out.append('PARSE ERROR ' + p + ' ' + str(e))
        continue
    shorts = [t for t in pr.texts if 2 <= len(t) <= 60]
    alltexts.update(shorts)
    alltexts.update(pr.attrs)
    per_page[p] = (len(pr.texts), len(set(shorts)), pr.title.strip())
    has = []
    for k in ('lillah:lang', 'i18n', 'LillahI18n', 'LillahNative', 'fcm-client.js', 'sw.js'):
        if k in s:
            has.append(k)
    out.append('PAGE\t%s\t%d\ttitle=%s\ttexts=%d\tshortunique=%d\tscripts=%s\tlinks=%s\thas=%s\thtml=%s' % (
        p, len(s), pr.title.strip(), len(pr.texts), len(set(shorts)),
        ','.join(pr.scripts), ','.join(pr.head_links), ','.join(has), pr.html_attrs[:120]))

out.append('')
out.append('=== UNIQUE SHORT TEXTS (%d) ===' % len(alltexts))
for t, c in sorted(alltexts.items(), key=lambda x: (-x[1], x[0])):
    out.append('%d\t%s' % (c, t))

for target in ('index.html', 'more/index.html'):
    if target not in per_page:
        continue
    s = open(target, encoding='utf-8', errors='replace').read()
    body = s[s.find('<body'):]
    body = re.sub(r'<svg[\s\S]*?</svg>', '', body)
    body = re.sub(r'<script[\s\S]*?</script>', '', body)
    body = re.sub(r'<style[\s\S]*?</style>', '', body)
    out.append('')
    out.append('=== BODY OUTLINE %s (chars=%d) ===' % (target, len(body)))
    lines = []
    for m in re.finditer(r'<(h1|h2|h3|button|a|summary|label|option|div|section|header|nav|p)([^>]*)>([^<]{0,140})', body):
        tag, attrs, txt = m.group(1), m.group(2), ' '.join(m.group(3).split())
        if tag in ('div', 'section', 'p') and not txt:
            continue
        c = re.search(r'class="([^"]*)"', attrs)
        i = re.search(r'id="([^"]*)"', attrs)
        h = re.search(r'href="([^"]*)"', attrs)
        dk = re.search(r'data-[a-z-]+="([^"]*)"', attrs)
        lines.append('<%s%s%s%s%s> %s' % (
            tag,
            ('#' + i.group(1)) if i else '',
            ('.' + c.group(1)[:44]) if c else '',
            ('@' + h.group(1)[:44]) if h else '',
            ('[' + dk.group(0)[:44] + ']') if dk else '',
            txt[:110]))
    out.append('\n'.join(lines[:500]))

report = '\n'.join(out)
open('i18n-report.txt', 'w', encoding='utf-8').write(report)
print('report lines:', len(out), 'chars:', len(report))

import os
import re
from html.parser import HTMLParser
from collections import OrderedDict

SKIP_DIRS = {'.git', '.github', 'android', 'node_modules', 'downloads', 'lillah-namdi'}
SKIP_TAGS = {'script', 'style', 'svg', 'noscript', 'template'}
INLINE_TAGS = {'span', 'b', 'strong', 'i', 'em', 'small', 'br', 'sup', 'sub'}


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.items = []  # (tag, cls, id, text)
        self.in_title = False
        self.title = ''
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == 'title':
            self.in_title = True
        if tag in SKIP_TAGS:
            self.skip += 1
        self.stack.append((tag, d.get('class') or '', d.get('id') or ''))

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        if tag in SKIP_TAGS and self.skip > 0:
            self.skip -= 1
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.in_title:
            self.title += data
            return
        if self.skip > 0:
            return
        t = ' '.join(data.split())
        if not t:
            return
        if self.stack:
            tag, cls, idv = self.stack[-1]
        else:
            tag, cls, idv = '', '', ''
        self.items.append((tag, cls, idv, t))


def page_key(path):
    parts = path.split('/')
    return path if len(parts) <= 2 else parts[0] + '/' + parts[1] + '/*'


pages = []
for dp, dirs, files in os.walk('.'):
    dirs[:] = sorted([d for d in dirs if d not in SKIP_DIRS], key=str)
    if 'index.html' in files:
        pages.append(os.path.normpath(os.path.join(dp, 'index.html')).replace(os.sep, '/'))
pages.sort()

groups = OrderedDict()
for p in pages:
    s = open(p, encoding='utf-8', errors='replace').read()
    pr = P()
    try:
        pr.feed(s)
    except Exception as e:
        continue
    key = page_key(p)
    if key not in groups:
        groups[key] = OrderedDict()
    for tag, cls, idv, t in pr.items:
        if len(t) > 75:
            continue
        label = tag + ('.' + cls.split()[0] if cls else '') + ('#' + idv if idv else '')
        groups[key].setdefault((label, t), 0)
        groups[key][(label, t)] += 1

out = []
for key, items in groups.items():
    out.append('### ' + key + ' (%d)' % len(items))
    for (label, t), c in items.items():
        out.append('%s\t%s' % (label, t))
    out.append('')

open('i18n-report2.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('report2 lines:', len(out))

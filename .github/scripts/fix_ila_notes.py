# -*- coding: utf-8 -*-
import os, re

root = os.getcwd()
for slug in ['al-tawbah-wal-istighfar', 'asbab-al-hidayah', 'al-raqaiq']:
    p = os.path.join(root, 'ila-alhuda', 'nahw-al-qimma', slug, 'index.html')
    s = open(p, 'rb').read().decode('utf-8')
    i = s.find('<div class="ihd-wrap kt-wrap"')
    j = s.find('<nav class="tabbar"', i)
    assert i > 0 and j > i
    seg = s[i:j]
    n = len(re.findall(r'\[\d+\]', seg))
    new = re.sub(r'\s*\[\d+\]', '', seg)
    s = s[:i] + new + s[j:]
    with open(p, 'wb') as f:
        f.write(s.encode('utf-8'))
    print(slug, 'removed markers', n)

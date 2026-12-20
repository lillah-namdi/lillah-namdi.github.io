# -*- coding: utf-8 -*-
import json, os, re, sys

ROOT = '.'
DATA = os.path.join(ROOT, 'library-lillah', 'data')
OFFICIAL = {'ahmad': 28245, 'muwatta': 1781, 'darimi': 3541, 'ibnhibban': 7499,
            'ibnkhuzaymah': 3413, 'mustadrak': 8919, 'shamail': 415, 'musannaf': 39096, 'bayhaqi': 21890}
FIVE = {'riyad': 1896, 'bulugh': 1767, 'nawawi': 42, 'adab': 1326, 'mishkat': 4428}
ORDER = ['ahmad', 'muwatta', 'darimi', 'ibnhibban', 'ibnkhuzaymah', 'mustadrak',
         'riyad', 'bulugh', 'nawawi', 'adab', 'mishkat', 'shamail', 'musannaf', 'bayhaqi']
BAD = re.compile(r'[\u00d8\u00d9\u00c3\u00c2]')

m = json.load(open(os.path.join(DATA, 'manifest.json'), encoding='utf-8'))
cols = m['collections']
assert len(cols) == 19, len(cols)
by = {c['id']: c for c in cols}
assert [c['id'] for c in cols[:5]] == ['muslim', 'abudawud', 'tirmidhi', 'nasai', 'ibnmajah']
assert [c['id'] for c in cols[5:]] == ORDER
existing_books = sum(len(c['books']) for c in cols[:5])
existing_h = sum(b['count'] for c in cols[:5] for b in c['books'])
assert existing_books == 239, existing_books
assert existing_h == 26901, existing_h
for c in cols:
    assert c.get('title') and not BAD.search(c['title']), c['id']

total_new = 0
for slug, expected_h in OFFICIAL.items():
    c = by[slug]
    assert c.get('kind') == 'official', slug
    assert c['hadiths'] == expected_h, (slug, c['hadiths'])
    idx = json.load(open(os.path.join(DATA, slug, 'index.json'), encoding='utf-8'))
    assert idx['hadiths'] == expected_h, slug
    assert idx['sections'] == c['books'], slug
    total = 0
    chapters = 0
    for ck in idx['chunks']:
        p = os.path.join(DATA, slug, ck['file'])
        assert os.path.exists(p), p
        d = json.load(open(p, encoding='utf-8'))
        assert len(d['s']) == len(ck['chapters']), (slug, ck['file'])
        for si, sec in enumerate(d['s']):
            ch = ck['chapters'][si]
            assert sec['b'] == ch['t'], (slug, ck['file'], si)
            assert len(sec['h']) == ch['count'], (slug, ck['file'], si)
            assert not BAD.search(sec['b']), (slug, sec['b'][:50])
            for it in sec['h']:
                assert str(it[1]).strip(), (slug, ck['file'], si)
            total += len(sec['h'])
            chapters += 1
    assert total == expected_h, (slug, total)
    assert chapters == c['books'], (slug, chapters)
    total_new += total
    print('[verify] official', slug, 'ok', total)

for slug, expected_h in FIVE.items():
    c = by[slug]
    assert 'kind' not in c, slug
    assert len(c['books']) > 0
    total = 0
    for b in c['books']:
        p = os.path.join(DATA, slug, str(b['id']) + '.json')
        assert os.path.exists(p), p
        d = json.load(open(p, encoding='utf-8'))
        assert d['b'] == b['title'], (slug, b['id'])
        assert len(d['h']) == b['count'], (slug, b['id'])
        for it in d['h']:
            assert str(it[1]).strip(), (slug, b['id'])
        total += len(d['h'])
    assert total == expected_h, (slug, total)
    total_new += total
    print('[verify] hadith-json', slug, 'ok', len(c['books']), 'books', total)

assert total_new == 124258, total_new
print('[verify] new hadiths total', total_new)

html = open(os.path.join(ROOT, 'library-lillah', 'index.html'), encoding='utf-8').read()
for i in range(14):
    assert html.count('href="#library-%d"' % (10 + i)) == 1, (10 + i)
    assert html.count('data-library-item="%d"' % (10 + i)) == 1, (10 + i)
i9 = html.index('href="#library-9"')
i2 = html.index('href="#library-2"')
i10 = html.index('href="#library-10"')
assert i9 < i10 < i2, (i9, i10, i2)
assert 'data-hadith-dynamic' in html
script = re.search(r'<script data-hadith-dynamic>([\s\S]*?)</script>', html).group(1)
assert 'loadOfficialIndex' in script and 'loadChunk' in script
bk = 0
for mm in re.finditer(r'<section class="full" data-bukhari-page="\d+" hidden>', html):
    end = html.find('</section>', mm.end())
    bk += html[mm.end():end].count('<a class="fiqh-row"')
assert bk == 7658, bk
assert not re.search(r'<section[^>]*data-muslim-page', html)
assert 'sw.js?v=70' in html, re.findall(r'sw\.js\?v=\d+', html)
sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
assert 'lillah-namdi-v3' in sw, sw[:60]
print('[verify] HTML ok: 14 tiles+sections, bukhari 7658 unchanged, sw v3 / ?v=70')
print('VERIFY ALL OK')

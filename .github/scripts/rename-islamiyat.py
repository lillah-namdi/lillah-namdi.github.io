import pathlib, sys
root = pathlib.Path('.')
old = '\u0625\u0633\u0644\u0627\u0645\u064a\u0627\u062a \u0639\u0627\u0645\u0629'
new = '\u0645\u0646\u0648\u0639\u0627\u062a \u0625\u0633\u0644\u0627\u0645\u064a\u0629'
total = 0
for p in ['index.html', '404.html', 'islamiyat/index.html', 'i18n.js']:
    f = root / p
    s = f.read_text(encoding='utf-8')
    c = s.count(old)
    if c:
        f.write_text(s.replace(old, new), encoding='utf-8')
    print(p, c)
    total += c
print('total', total)
if total == 0:
    sys.exit(1)

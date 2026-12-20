# -*- coding: utf-8 -*-
import gzip, json, pathlib, sys

payload = json.loads(gzip.decompress(pathlib.Path('.github/allah_patch/payload.json.gz').read_bytes()).decode('utf-8'))
path = pathlib.Path('library-lillah/index.html')
s = path.read_text(encoding='utf-8')
for i, pair in enumerate(payload['replacements']):
    old, new = pair
    if new in s and old not in s:
        print('already applied part', i)
        continue
    if s.count(old) != 1:
        print('PART', i, 'COUNT', s.count(old), 'OLD START:', repr(old[:120]))
        sys.exit(1)
    s = s.replace(old, new, 1)
    print('applied part', i)
path.write_text(s, encoding='utf-8')
print('written', len(s))

import os

c = open('checkin/index.html', encoding='utf-8').read()
if 'href="/progress"' not in c:
    anchor = '<p class="muted">عيّن ما أنجزته اليوم؛ يُحفظ تقدمك وسجل أيامك على جهازك.</p>\n</div>'
    assert c.count(anchor) == 1, 'checkin head anchor'
    replacement = '<p class="muted">عيّن ما أنجزته اليوم؛ يُحفظ تقدمك وسجل أيامك على جهازك.</p>\n  <a class="btn" href="/progress" style="margin-block-start:.55rem">الإحصائيات</a>\n</div>'
    c = c.replace(anchor, replacement, 1)
    open('checkin/index.html', 'w', encoding='utf-8').write(c)
assert '<a class="btn" href="/progress" style="margin-block-start:.55rem">الإحصائيات</a>' in open('checkin/index.html', encoding='utf-8').read()

tmp_files = [
    '.github/workflows/fix-home-headers.yml',
    '.github/workflows/fix-tajweed.yml',
    '.github/workflows/final-pre42.yml',
    '.github/workflows/pre42-finish.yml',
    '.github/scripts/fix-home-headers.py',
    '.github/scripts/fix-tajweed.py',
    '.github/scripts/final-pre42.py',
    '.github/scripts/pre42-finish.py',
]
for f in tmp_files:
    if os.path.exists(f):
        os.remove(f)
        print('removed', f)
print('PRE42 FINISH OK')

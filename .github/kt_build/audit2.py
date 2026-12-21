# -*- coding: utf-8 -*-
import re, json, requests
from bs4 import BeautifulSoup
from collections import Counter

HEAD = {"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36", "Accept-Language": "ar"}
BASE = "https://kalemtayeb.com/safahat/item/"

ITEMS = [
    ("ila-alhuda/al-tariq-ila-allah/tazkiyat-al-nafs/index.html", "20506"),
    ("ila-alhuda/tariq-ila-allah/tazkiyat-al-nafs/index.html", "20506"),
    ("ila-alhuda/nahw-al-qimma/al-tawbah-ila-allah/index.html", "41792"),
    ("ila-alhuda/nahw-al-qimma/afat-ala-al-tariq/index.html", "24145"),
    ("ila-alhuda/al-tariq-ila-allah/kaifa-tataamal-maa-dhanbik/index.html", "18017"),
]


def norm(t):
    return re.sub(r"\s+", " ", t.replace("\u00a0", " ")).strip()


def first_diff(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    return n


out = []
for path, iid in ITEMS:
    if not __import__('os').path.exists(path):
        continue
    page = open(path, encoding="utf-8").read()
    card = BeautifulSoup(page, "lxml").select_one(f'article.kt-card[data-kt-item="{iid}"] .kt-body')
    got = norm(card.get_text(" ")) if card else ""
    r = requests.get(BASE + iid, headers=HEAD, timeout=45)
    r.encoding = "utf-8"
    ss = BeautifulSoup(r.text, "lxml")
    art = ss.select_one("div.article")
    want = norm(art.get_text(" "))
    tags = Counter(t.name for t in art.find_all(True))
    i = first_diff(got, want)
    out.append({
        "item": iid, "path": path, "equal": got == want,
        "first_diff": i,
        "got_ctx": got[max(0, i-60):i+90],
        "want_ctx": want[max(0, i-60):i+90],
        "tags": dict(tags),
    })

# also scan every stored article body for leftover DROP tags we dropped from source:
open(".github/kt_explore/audit2.json", "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
print(json.dumps(out, ensure_ascii=False, indent=2))

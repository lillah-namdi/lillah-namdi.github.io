# -*- coding: utf-8 -*-
import re, json, time, requests
from bs4 import BeautifulSoup

HEAD = {"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36", "Accept-Language": "ar"}
BASE = "https://kalemtayeb.com/safahat/item/"

SAMPLES = [
    ("ila-alhuda/al-tariq-ila-allah/wasaya-imaniyah/index.html", "18172"),
    ("ila-alhuda/al-tariq-ila-allah/wasaya-imaniyah/index.html", "18770"),
    ("ila-alhuda/al-tariq-ila-allah/tazkiyat-al-nafs/index.html", "20506"),
    ("ila-alhuda/al-tariq-ila-allah/tazkiyat-al-nafs/index.html", "21918"),
    ("ila-alhuda/al-tariq-ila-allah/kaifa-tataamal-maa-dhanbik/index.html", "18017"),
    ("ila-alhuda/al-tariq-ila-allah/irkab-maana/index.html", "25040"),
    ("ila-alhuda/al-tariq-ila-allah/siham-al-mawaidh/index.html", "25076"),
    ("ila-alhuda/al-tariq-ila-allah/mawaidh-al-akhirah/index.html", "34372"),
    ("ila-alhuda/nahw-al-qimma/al-tawbah-ila-allah/index.html", "41792"),
    ("ila-alhuda/nahw-al-qimma/niran-al-maasi/index.html", "41155"),
    ("ila-alhuda/nahw-al-qimma/uluww-al-himmah/index.html", "43054"),
    ("ila-alhuda/nahw-al-qimma/hakadha-hazamu-al-yaas/index.html", "39371"),
    ("ila-alhuda/nahw-al-qimma/afat-ala-al-tariq/index.html", "24117"),
    ("ila-alhuda/nahw-al-qimma/afat-ala-al-tariq/index.html", "24145"),
]


def norm(t):
    t = t.replace("\u00a0", " ")
    t = re.sub(r"\s+", " ", t)
    return t.strip()


report = {"checks": [], "box_extra": []}
for path, iid in SAMPLES:
    page = open(path, encoding="utf-8").read()
    soup = BeautifulSoup(page, "lxml")
    card = soup.select_one(f'article.kt-card[data-kt-item="{iid}"] .kt-body')
    got = norm(card.get_text(" ")) if card else ""
    r = requests.get(BASE + iid, headers=HEAD, timeout=45)
    r.encoding = "utf-8"
    ss = BeautifulSoup(r.text, "lxml")
    art = ss.select_one("div.article")
    want = norm(art.get_text(" ")) if art else ""
    report["checks"].append({
        "path": path, "item": iid, "equal": got == want,
        "got_len": len(got), "want_len": len(want),
        "head_equal": got[:200] == want[:200],
    })
    # check what is in .box-content outside div.article
    box = ss.select_one(".featured-box .box-content")
    if box is not None and art is not None:
        art.extract()
        extra = norm(box.get_text(" "))
        report["box_extra"].append({"item": iid, "extra_len": len(extra), "extra": extra[:300]})
    time.sleep(0.2)

open(".github/kt_explore/audit.json", "w", encoding="utf-8").write(json.dumps(report, ensure_ascii=False, indent=2))
print(json.dumps(report, ensure_ascii=False, indent=2))

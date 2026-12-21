import requests, os, re, json
from bs4 import BeautifulSoup

HEAD = {"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36", "Accept-Language": "ar"}
os.makedirs(".github/kt_explore", exist_ok=True)
report = []
for name, url in [("sub1147", "https://kalemtayeb.com/safahat/sub/1147"), ("item18172", "https://kalemtayeb.com/safahat/item/18172")]:
    r = requests.get(url, headers=HEAD, timeout=60)
    r.encoding = r.apparent_encoding if r.encoding is None else r.encoding
    html = r.text
    open(f".github/kt_explore/{name}.html", "w", encoding="utf-8").write(html)
    report.append(f"=== {name} status={r.status_code} len={len(html)} enc={r.encoding}")
    soup = BeautifulSoup(html, "lxml")
    # list tags with class/id and substantial text
    seen = set()
    for el in soup.find_all(True):
        txt = el.get_text(" ", strip=True)
        if len(txt) < 40:
            continue
        if len(el.find_all(True)) > 25:
            continue
        cls = " ".join(el.get("class", []))
        eid = el.get("id", "")
        key = (el.name, cls, eid)
        if key in seen:
            continue
        seen.add(key)
        report.append(f"{el.name} #{eid} .{cls} textlen={len(txt)} :: {txt[:120]!r}")
    report.append("")
open(".github/kt_explore/report.txt", "w", encoding="utf-8").write("\n".join(report))
print("\n".join(report[:80]))

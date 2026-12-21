#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os, re, time, json, html as htmlmod
import requests
from bs4 import BeautifulSoup

BASE = "https://kalemtayeb.com"
HEAD = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36",
    "Accept-Language": "ar",
}
S = requests.Session()
S.headers.update(HEAD)

TARGETS = [
    {"sub": "1147", "path": "ila-alhuda/al-tariq-ila-allah/wasaya-imaniyah/index.html", "parent": "/ila-alhuda/al-tariq-ila-allah/"},
    {"sub": "1191", "path": "ila-alhuda/al-tariq-ila-allah/tazkiyat-al-nafs/index.html", "parent": "/ila-alhuda/al-tariq-ila-allah/"},
    {"sub": "1142", "path": "ila-alhuda/al-tariq-ila-allah/kaifa-tataamal-maa-dhanbik/index.html", "parent": "/ila-alhuda/al-tariq-ila-allah/"},
    {"sub": "1410", "path": "ila-alhuda/al-tariq-ila-allah/irkab-maana/index.html", "parent": "/ila-alhuda/al-tariq-ila-allah/"},
    {"sub": "1409", "path": "ila-alhuda/al-tariq-ila-allah/siham-al-mawaidh/index.html", "parent": "/ila-alhuda/al-tariq-ila-allah/"},
    {"sub": "1542", "path": "ila-alhuda/al-tariq-ila-allah/mawaidh-al-akhirah/index.html", "parent": "/ila-alhuda/al-tariq-ila-allah/"},
    {"sub": "1863", "path": "ila-alhuda/nahw-al-qimma/al-tawbah-ila-allah/index.html", "parent": "/ila-alhuda/nahw-al-qimma/"},
    {"sub": "1836", "path": "ila-alhuda/nahw-al-qimma/niran-al-maasi/index.html", "parent": "/ila-alhuda/nahw-al-qimma/"},
]

NEW_PAGES = [
    {"sub": "1911", "slug": "uluww-al-himmah", "title": "علو الهمة طريقك إلى القمة", "parent": "/ila-alhuda/nahw-al-qimma/"},
    {"sub": "1719", "slug": "hakadha-hazamu-al-yaas", "title": "هكذا هزموا اليأس", "parent": "/ila-alhuda/nahw-al-qimma/"},
    {"sub": "1393", "slug": "afat-ala-al-tariq", "title": "آفات على الطريق", "parent": "/ila-alhuda/nahw-al-qimma/"},
]
TEMPLATE_PATH = "ila-alhuda/nahw-al-qimma/mahattat-bayn-al-shubhah/index.html"
TEMPLATE_TITLE = "محطات بين الشبهة"
LIST_PATH = "ila-alhuda/nahw-al-qimma/index.html"
SW_PATH = "sw.js"

KT_CSS = """<style id="kt-style">
.kt-wrap { display: grid; gap: 1rem; }
.kt-card { padding: 1.1rem 1rem 1.15rem; border-radius: 1.5rem; border: 1px solid rgba(15, 60, 46, 0.1); background: #ffffff; box-shadow: 0 1px 2px rgba(14, 74, 56, 0.06), 0 16px 30px -24px rgba(7, 40, 30, 0.55); color: var(--app-ink); }
html[data-lillah-theme="dark"] .kt-card { background: var(--app-card); border-color: var(--app-line); box-shadow: var(--app-shadow); }
.kt-title { margin: 0 0 0.75rem; padding-bottom: 0.65rem; border-bottom: 1px solid var(--app-line); font-family: var(--font-display); font-size: clamp(1.05rem, 4.7vw, 1.3rem); font-weight: 700; line-height: 1.5; text-align: center; color: var(--app-green); }
html[data-lillah-theme="dark"] .kt-title { color: var(--app-gold); }
.kt-body { font-size: 1.02rem; line-height: 1.95; color: var(--app-ink); text-align: right; overflow-wrap: break-word; }
.kt-body p { margin: 0 0 0.8rem; }
.kt-body > :last-child { margin-bottom: 0; }
.kt-body h1, .kt-body h2, .kt-body h3, .kt-body h4, .kt-body h5, .kt-body h6 { margin: 0.9rem 0 0.5rem; font-family: var(--font-display); font-size: 1.08rem; line-height: 1.5; color: var(--app-green); }
html[data-lillah-theme="dark"] .kt-body h1, html[data-lillah-theme="dark"] .kt-body h2, html[data-lillah-theme="dark"] .kt-body h3, html[data-lillah-theme="dark"] .kt-body h4, html[data-lillah-theme="dark"] .kt-body h5, html[data-lillah-theme="dark"] .kt-body h6 { color: var(--app-gold); }
.kt-body ol, .kt-body ul { margin: 0 0 0.8rem; padding-inline-start: 1.4rem; }
.kt-body li { margin-bottom: 0.35rem; }
.kt-body blockquote { margin: 0.6rem 0; padding: 0.5rem 0.8rem; border-inline-start: 3px solid var(--app-gold); background: var(--app-card-2); border-radius: 0.6rem; }
.kt-body table { width: 100%; border-collapse: collapse; margin: 0.6rem 0; }
.kt-body td, .kt-body th { border: 1px solid var(--app-line); padding: 0.4rem 0.5rem; vertical-align: top; }
.kt-body hr { border: 0; border-top: 1px solid var(--app-line); margin: 0.9rem 0; }
.kt-body sup { font-size: 0.75em; }
</style>
"""

ALLOWED = {"p", "br", "hr", "h1", "h2", "h3", "h4", "h5", "h6", "strong", "b", "em", "i", "u", "s", "small", "sup", "sub", "blockquote", "ol", "ul", "li", "table", "thead", "tbody", "tfoot", "tr", "td", "th", "q", "cite"}
DROP = ["script", "style", "iframe", "img", "video", "audio", "svg", "button", "form", "input", "select", "textarea", "noscript", "object", "embed", "figure", "figcaption"]


def fetch(url, tries=5):
    last = ""
    for i in range(tries):
        try:
            r = S.get(url, timeout=45)
            if r.status_code == 200 and len(r.content) > 500:
                r.encoding = "utf-8"
                return r.text
            last = f"status {r.status_code}"
        except Exception as e:
            last = str(e)
        time.sleep(1.2 * (i + 1))
    raise RuntimeError(f"fetch failed {url}: {last}")


def parse_sub(sub_id):
    html = fetch(f"{BASE}/safahat/sub/{sub_id}")
    soup = BeautifulSoup(html, "lxml")
    h1 = soup.select_one(".page-tree h1.title")
    sub_title = h1.get_text(strip=True) if h1 else ""
    links = []
    seen = set()
    for a in soup.select("a.arts_item[href*='/safahat/item/']"):
        m = re.search(r"/item/(\d+)", a.get("href", ""))
        if not m:
            continue
        iid = m.group(1)
        if iid in seen:
            continue
        seen.add(iid)
        links.append(iid)
    if not links:
        box = soup.select_one(".featured-box .box-content ul") or soup
        for a in box.select("a[href*='/safahat/item/']"):
            m = re.search(r"/item/(\d+)", a.get("href", ""))
            if m and m.group(1) not in seen:
                seen.add(m.group(1))
                links.append(m.group(1))
    if not links:
        raise RuntimeError(f"no item links on sub {sub_id}")
    return sub_title, links


def clean_article(node):
    for t in node.find_all(DROP):
        t.decompose()
    for a in node.find_all("a"):
        a.unwrap()
    for el in list(node.find_all(True)):
        if el.name not in ALLOWED:
            el.unwrap()
            continue
        keep = {}
        if el.name in ("td", "th"):
            for k in ("colspan", "rowspan"):
                if el.has_attr(k):
                    keep[k] = el[k]
        el.attrs = keep
    return node


def parse_item(iid):
    html = fetch(f"{BASE}/safahat/item/{iid}")
    soup = BeautifulSoup(html, "lxml")
    h1 = soup.select_one(".page-tree h1.title")
    title = h1.get_text(strip=True) if h1 else ""
    art = soup.select_one("div.article")
    if art is None:
        raise RuntimeError(f"no div.article in item {iid}")
    stats = {
        "img": len(art.find_all("img")),
        "iframe": len(art.find_all("iframe")),
        "table": len(art.find_all("table")),
        "lists": len(art.find_all(["ol", "ul"])),
        "heads": len(art.find_all(re.compile(r"^h[1-6]$"))),
        "links": len(art.find_all("a")),
    }
    clean_article(art)
    inner = art.decode_contents().strip()
    text_len = len(art.get_text(" ", strip=True))
    if text_len < 5:
        raise RuntimeError(f"empty article {iid}")
    if not title:
        raise RuntimeError(f"no title in item {iid}")
    return {"id": iid, "title": title, "html": inner, "text_len": text_len, "stats": stats}


def article_block(a):
    return (
        f'\n<article class="kt-card" data-kt-item="{a["id"]}">'
        f'\n  <h2 class="kt-title">{htmlmod.escape(a["title"])}</h2>'
        f'\n  <div class="kt-body article">\n{a["html"]}\n  </div>\n</article>'
    )


def patch_page(path, sub_id, articles):
    s = open(path, encoding="utf-8").read()
    if "data-kt-page" in s:
        return "already_filled"
    n_header_close = s.count("</header>")
    if n_header_close != 1:
        raise RuntimeError(f"{path}: expected 1 </header>, got {n_header_close}")
    if 'id="kt-style"' not in s:
        if "</head>" not in s:
            raise RuntimeError(f"{path}: no </head>")
        s = s.replace("</head>", KT_CSS + "</head>", 1)
    blocks = "".join(article_block(a) for a in articles)
    wrap = f'\n<div class="ihd-wrap kt-wrap" data-kt-page="{sub_id}">{blocks}\n</div>'
    s = s.replace("</header>", "</header>" + wrap, 1)
    open(path, "w", encoding="utf-8").write(s)
    return "patched"


def create_new_page(slug, title, parent):
    path = f"ila-alhuda/nahw-al-qimma/{slug}/index.html"
    if os.path.exists(path):
        return path, "exists"
    tpl = open(TEMPLATE_PATH, encoding="utf-8").read()
    if "data-kt-page" in tpl:
        raise RuntimeError("template page is filled")
    old_meta = TEMPLATE_TITLE + " — لِله نمضي"
    if old_meta not in tpl:
        raise RuntimeError("template title not found in template")
    s = tpl.replace(old_meta, title + " — لِله نمضي")
    span_old = f"<span>{TEMPLATE_TITLE}</span>"
    if span_old not in s:
        raise RuntimeError("template h1 span not found")
    s = s.replace(span_old, f"<span>{title}</span>", 1)
    if f'href="{parent}"' not in s:
        raise RuntimeError("template back link mismatch")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(s)
    return path, "created"


def patch_list_page():
    s = open(LIST_PATH, encoding="utf-8").read()
    added = []
    rows = ""
    for b in NEW_PAGES:
        href = f'/ila-alhuda/nahw-al-qimma/{b["slug"]}/'
        if f'href="{href}"' in s:
            continue
        rows += (
            f'  <a class="ihd-row" href="{href}">\n'
            f'    <span>{b["title"]}</span>\n'
            '    <span class="ihd-row-go" aria-hidden="true"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></span>\n'
            '  </a>\n'
        )
        added.append(b["title"])
    if rows:
        i = s.index('<nav class="ihd-list"')
        j = s.index("</nav>", i)
        s = s[:j] + rows + s[j:]
        open(LIST_PATH, "w", encoding="utf-8").write(s)
    return added


def bump_sw():
    s = open(SW_PATH, encoding="utf-8").read()
    if "lillah-namdi-v7" in s:
        s = s.replace("lillah-namdi-v7", "lillah-namdi-v8", 1)
        open(SW_PATH, "w", encoding="utf-8").write(s)
        return "v7->v8"
    return "unchanged"


def main():
    report = {"pages": [], "new_pages": [], "list_added": [], "sw": None, "problems": []}
    jobs = []
    for t in TARGETS:
        sub_title, ids = parse_sub(t["sub"])
        jobs.append((t["path"], t["sub"], sub_title, ids, t["parent"], t["path"]))
    for b in NEW_PAGES:
        sub_title, ids = parse_sub(b["sub"])
        path, st = create_new_page(b["slug"], b["title"], b["parent"])
        jobs.append((path, b["sub"], sub_title, ids, b["parent"], b["path"] if "path" in b else None))

    for path, sub_id, sub_title, ids, parent, _ in jobs:
        articles = []
        agg = {"img": 0, "iframe": 0, "table": 0, "lists": 0, "heads": 0, "links": 0}
        for iid in ids:
            a = parse_item(iid)
            articles.append(a)
            for k in agg:
                agg[k] += a["stats"][k]
            time.sleep(0.12)
        status = patch_page(path, sub_id, articles)
        entry = {
            "sub": sub_id,
            "sub_title": sub_title,
            "path": path,
            "status": status,
            "count": len(articles),
            "first": articles[0]["title"],
            "last": articles[-1]["title"],
            "text_chars": sum(a["text_len"] for a in articles),
            "stats": agg,
        }
        report["pages"].append(entry)
        print("PAGE", json.dumps(entry, ensure_ascii=False), flush=True)

    report["list_added"] = patch_list_page()
    report["sw"] = bump_sw()

    # Verify every target page
    for path, sub_id, sub_title, ids, parent, _ in jobs:
        s = open(path, encoding="utf-8").read()
        soup = BeautifulSoup(s, "lxml")
        wrap = soup.select_one(f'[data-kt-page="{sub_id}"]')
        if not wrap:
            report["problems"].append(f"{path}: no wrap")
            continue
        cards = wrap.select("article.kt-card[data-kt-item]")
        if len(cards) != len(ids):
            report["problems"].append(f"{path}: cards {len(cards)} != ids {len(ids)}")
        got = [c.get("data-kt-item") for c in cards]
        if got != ids:
            report["problems"].append(f"{path}: order mismatch")
        for c in cards:
            body = c.select_one(".kt-body")
            if body is None or len(body.get_text(" ", strip=True)) < 5:
                report["problems"].append(f"{path}: empty body {c.get('data-kt-item')}")
            if body is not None and body.select("a, script, img, iframe"):
                report["problems"].append(f"{path}: stray tags {c.get('data-kt-item')}")
        back = soup.select_one("a.ihd-back")
        if back is None or back.get("href") != parent:
            report["problems"].append(f"{path}: back link mismatch {back.get('href') if back else None}")
        if 'id="kt-style"' not in s:
            report["problems"].append(f"{path}: missing kt-style")

    # Verify list page
    ls = open(LIST_PATH, encoding="utf-8").read()
    lsoup = BeautifulSoup(ls, "lxml")
    nav = lsoup.select_one('nav[aria-label="نحو القمة"]')
    if nav is None:
        report["problems"].append("list: nav missing")
    else:
        hrefs = [a.get("href") for a in nav.select("a.ihd-row")]
        report["list_hrefs"] = hrefs
        for b in NEW_PAGES:
            href = f'/ila-alhuda/nahw-qimma/{b["slug"]}/'
            # fix: real base is /ila-alhuda/nahw-al-qimma/
            href = f'/ila-alhuda/nahw-al-qimma/{b["slug"]}/'
            if href not in hrefs:
                report["problems"].append(f"list: missing {href}")
    os.makedirs(".github/kt_explore", exist_ok=True)
    open(".github/kt_explore/build_report.json", "w", encoding="utf-8").write(json.dumps(report, ensure_ascii=False, indent=2))
    print("PROBLEMS", report["problems"], flush=True)
    if report["problems"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

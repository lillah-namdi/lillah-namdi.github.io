import os
import re
import sys

LANG_BTN = """  <button type="button" class="lang-btn" data-lang-open aria-haspopup="dialog">
    <svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="8.6"/><path d="M3.4 12h17.2"/><path d="M12 3.4c2.3 2.3 3.6 5.4 3.6 8.6S14.3 18.3 12 20.6c-2.3-2.3-3.6-5.4-3.6-8.6S9.7 5.7 12 3.4z"/></svg>
    <span>اللغات</span><b data-lang-current>العربية</b>
  </button>"""

MODAL = """<div class="lang-modal" id="lang-modal" hidden>
  <div class="lang-backdrop" data-lang-close></div>
  <div class="lang-sheet" role="dialog" aria-modal="true" aria-labelledby="lang-title">
    <div class="lang-head">
      <h2 id="lang-title">اللغات</h2>
      <button type="button" class="lang-close" data-lang-close aria-label="إغلاق">×</button>
    </div>
    <ul class="lang-list">
      <li><button type="button" class="lang-opt" data-lang="ar" aria-pressed="true"><span class="lang-flag">🇸🇦</span><span class="lang-name">العربية</span><span class="lang-check">✓</span></button></li>
      <li><button type="button" class="lang-opt" data-lang="en" aria-pressed="false"><span class="lang-flag">🇬🇧</span><span class="lang-name">English</span><span class="lang-check">✓</span></button></li>
      <li><button type="button" class="lang-opt" data-lang="ur" aria-pressed="false"><span class="lang-flag">🇵🇰</span><span class="lang-name">اردو</span><span class="lang-check">✓</span></button></li>
      <li><button type="button" class="lang-opt" data-lang="ru" aria-pressed="false"><span class="lang-flag">🇷🇺</span><span class="lang-name">Русский</span><span class="lang-check">✓</span></button></li>
      <li><button type="button" class="lang-opt" data-lang="zh" aria-pressed="false"><span class="lang-flag">🇨🇳</span><span class="lang-name">中文</span><span class="lang-check">✓</span></button></li>
    </ul>
  </div>
</div>"""

CSS = """
.lang-btn { display: inline-flex; align-items: center; gap: 0.45rem; min-height: 2.5rem; margin-block-start: 0.15rem; padding: 0.35rem 0.95rem; border-radius: 999px; border: 1px solid var(--app-line); background: var(--app-card); color: var(--app-ink); font: inherit; font-size: 0.86rem; font-weight: 800; cursor: pointer; }
.lang-btn .ic { width: 1.1rem; height: 1.1rem; color: var(--app-green); }
html[data-lillah-theme="dark"] .lang-btn .ic { color: var(--app-gold); }
.lang-btn b { font-weight: 700; color: var(--app-muted); font-size: 0.8rem; }
.lang-modal { position: fixed; inset: 0; z-index: 1500; display: flex; align-items: flex-end; justify-content: center; }
.lang-modal[hidden] { display: none; }
.lang-backdrop { position: absolute; inset: 0; background: rgba(4, 20, 15, 0.55); }
.lang-sheet { position: relative; width: min(100% - 1rem, 30rem); margin-block-end: 0.5rem; padding: 0.9rem 0.9rem calc(0.9rem + env(safe-area-inset-bottom)); border-radius: 1.5rem; background: var(--app-card); color: var(--app-ink); border: 1px solid var(--app-line); box-shadow: var(--app-shadow); }
.lang-head { display: flex; align-items: center; justify-content: space-between; padding: 0.15rem 0.3rem 0.6rem; }
.lang-head h2 { margin: 0; }
.lang-close { width: 2.4rem; height: 2.4rem; border-radius: 0.9rem; border: 1px solid var(--app-line); background: var(--app-card-2); color: var(--app-ink); font-size: 1.3rem; line-height: 1; cursor: pointer; }
.lang-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.45rem; }
.lang-opt { display: flex; align-items: center; gap: 0.7rem; width: 100%; min-height: 3.1rem; padding: 0.5rem 0.8rem; border-radius: 1rem; border: 1px solid var(--app-line); background: var(--app-card-2); color: var(--app-ink); font: inherit; font-size: 0.98rem; font-weight: 700; cursor: pointer; text-align: start; }
.lang-opt[aria-pressed="true"] { background: var(--app-green); border-color: transparent; color: var(--app-on-green); }
html[data-lillah-theme="dark"] .lang-opt[aria-pressed="true"] { background: var(--app-gold); color: #08221b; }
.lang-flag { font-size: 1.25rem; line-height: 1; }
.lang-name { flex: 1; }
.lang-check { opacity: 0; font-weight: 800; }
.lang-opt[aria-pressed="true"] .lang-check { opacity: 1; }
"""

SKIP_DIRS = {".git", ".github", "android", "node_modules", "downloads", "lillah-namdi", "404.html"}


def walk_pages(root):
    pages = []
    for dp, dirs, files in os.walk(root):
        dirs[:] = sorted([d for d in dirs if d not in SKIP_DIRS])
        if "index.html" in files:
            rel = os.path.relpath(os.path.join(dp, "index.html"), root).replace(os.sep, "/")
            pages.append(rel)
    return sorted(pages)


def apply(root):
    pages = walk_pages(root)
    changed = 0
    for rel in pages:
        path = os.path.join(root, rel)
        s = open(path, encoding="utf-8").read()
        orig = s
        if "/i18n.js" not in s:
            marker = '<script src="/fcm-client.js'
            assert marker in s, rel + " missing fcm-client script"
            s = s.replace(marker, '<script src="/i18n.js?v=1"></script>\n' + marker, 1)
        if rel == "more/index.html":
            if "data-lang-open" not in s:
                h1 = "<h1>المزيد</h1>"
                assert h1 in s, "more h1 missing"
                s = s.replace(h1, h1 + "\n" + LANG_BTN, 1)
            if 'id="lang-modal"' not in s:
                gate = '<div class="notif-gate"'
                assert gate in s, "more notif-gate missing"
                s = s.replace(gate, MODAL + "\n" + gate, 1)
            if ".lang-btn {" not in s:
                assert "</style>" in s, "more style end missing"
                s = s.replace("</style>", CSS + "\n</style>", 1)
        if s != orig:
            open(path, "w", encoding="utf-8").write(s)
            changed += 1
    prep = os.path.join(root, "android/tools/prepare-assets.mjs")
    if os.path.exists(prep):
        t = open(prep, encoding="utf-8").read()
        if '"i18n.js"' not in t:
            t = t.replace('  "fcm-client.js",\n', '  "fcm-client.js",\n  "i18n.js",\n', 1)
            open(prep, "w", encoding="utf-8").write(t)
    bad = []
    for rel in pages:
        s = open(os.path.join(root, rel), encoding="utf-8").read()
        if s.count('<script src="/i18n.js?v=1"></script>') != 1:
            bad.append(rel + ": i18n script count " + str(s.count('/i18n.js?v=1')))
    m = open(os.path.join(root, "more/index.html"), encoding="utf-8").read()
    checks = {
        "lang-btn": m.count("data-lang-open"),
        "lang-modal": m.count('id="lang-modal"'),
        "lang-opts": m.count('class="lang-opt"'),
        "css": m.count(".lang-btn {"),
    }
    print("pages:", len(pages), "changed:", changed, "checks:", checks, "bad:", bad)
    assert not bad, bad
    assert checks["lang-btn"] == 1 and checks["lang-modal"] == 1 and checks["lang-opts"] == 5 and checks["css"] == 1, checks
    assert '"i18n.js"' in open(prep, encoding="utf-8").read()


if __name__ == "__main__":
    apply(sys.argv[1] if len(sys.argv) > 1 else ".")

from pathlib import Path

p = Path("ibad-alrahman/index.html")
s = p.read_text(encoding="utf-8")

start_marker = '<div class="app" dir="rtl" lang="ar"><div class="screen">'
end_marker = '<nav class="tabbar"'
i = s.find(start_marker)
j = s.find(end_marker, i)
assert i != -1 and j != -1 and j > i, "content markers not found"
assert '<div class="cards two full">' in s[i:j]
assert 'class="ibad-card"' not in s, "already patched"

new_block = r"""<div class="app" dir="rtl" lang="ar"><div class="screen">
<header class="ibad-bar">
  <a class="ibad-back" href="/" aria-label="رجوع إلى لِله نمضي"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></a>
  <h1 class="ibad-title"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-mosque"></use></svg><span>عباد الرحمن</span></h1>
  <span class="ibad-heart" aria-hidden="true"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-heart"></use></svg></span>
</header>
<div class="ibad-grid">
  <a class="ibad-card" href="/ibad-alrahman/sifat-ibad-alrahman/">
    <span class="ibad-art" aria-hidden="true"><span>🤲</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">صفات عباد الرحمن</span>
  </a>
  <a class="ibad-card" href="/ibad-alrahman/warathat-al-firdaws/">
    <span class="ibad-art" aria-hidden="true"><span>🌴</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">ورثة الفردوس</span>
  </a>
  <a class="ibad-card" href="/ibad-alrahman/lamahat-surah-al-hujurat/">
    <span class="ibad-art" aria-hidden="true"><span>📖</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">لمحات من سورة الحجرات</span>
  </a>
  <a class="ibad-card" href="/ibad-alrahman/min-sifat-al-mumineen/">
    <span class="ibad-art" aria-hidden="true"><span>💫</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">من صفات المؤمنين</span>
  </a>
  <a class="ibad-card" href="/ibad-alrahman/fi-zilal-arsh-allah/">
    <span class="ibad-art" aria-hidden="true"><span>☁️</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">في ظلال عرش الله</span>
  </a>
  <a class="ibad-card" href="/ibad-alrahman/hadaeq-al-maaruf/">
    <span class="ibad-art" aria-hidden="true"><span>🌺</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">حدائق المعروف لفيصل بن سعود الحليبي</span>
  </a>
  <a class="ibad-card" href="/ibad-alrahman/al-wasaya-al-ashr/">
    <span class="ibad-art" aria-hidden="true"><span>📜</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">الوصايا العشر في آخر سورة الأنعام</span>
  </a>
  <a class="ibad-card" href="/ibad-alrahman/khutuwat-darb-al-falah/">
    <span class="ibad-art" aria-hidden="true"><span>👣</span></span>
    <span class="ibad-sep" aria-hidden="true"></span>
    <span class="ibad-name">خطوات على درب الفلاح خالد أبو صالح</span>
  </a>
</div>
</div>
"""
s = s[:i] + new_block + s[j:]

anchor = """@media (prefers-reduced-motion: no-preference) { .card-link { transition: transform 150ms ease-out; } .card-link:active { transform: scale(0.98); } }
</style>"""
assert anchor in s, "style anchor not found"
assert "/* صفحة عباد الرحمن */" not in s, "css already present"
css = r"""<style>
/* صفحة عباد الرحمن */
.ibad-bar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  margin-inline: auto;
  width: 100%;
  max-width: 66rem;
  z-index: 55;
  box-sizing: border-box;
  display: grid;
  grid-template-columns: 2.7rem minmax(0, 1fr) 2.7rem;
  align-items: center;
  gap: 0.35rem;
  min-height: calc(3.8rem + env(safe-area-inset-top, 0px));
  padding: calc(0.5rem + env(safe-area-inset-top, 0px)) 0.8rem 0.5rem;
  background: linear-gradient(118deg, #2f7fee 0%, #6f6ff5 45%, #ef5fa5 100%);
  color: #fff;
  border-radius: 0 0 1.5rem 1.5rem;
  box-shadow: 0 14px 26px -18px rgba(11, 34, 84, 0.85), inset 0 -1px 0 rgba(255, 255, 255, 0.22);
}
.ibad-back {
  grid-column: 3;
  grid-row: 1;
  justify-self: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.55rem;
  height: 2.55rem;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.42);
  background: rgba(255, 255, 255, 0.18);
  color: #ffe066;
  text-decoration: none;
  -webkit-tap-highlight-color: transparent;
}
.ibad-back .ic { width: 1.3rem; height: 1.3rem; color: #ffe066; stroke-width: 2.3; }
.ibad-back:hover { background: rgba(255, 255, 255, 0.3); color: #fff08a; }
.ibad-back:hover .ic { color: #fff08a; }
.ibad-back:focus-visible { outline: 3px solid #ffe066; outline-offset: 2px; }
.app .ibad-title {
  grid-column: 2;
  grid-row: 1;
  justify-self: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  min-width: 0;
  margin: 0;
  color: #fff;
  font-family: var(--font-display);
  font-size: clamp(1.12rem, 4.8vw, 1.45rem);
  font-weight: 600;
  line-height: 1.4;
  letter-spacing: 0;
  white-space: nowrap;
  text-shadow: 0 1px 2px rgba(20, 30, 80, 0.28);
}
.app .ibad-title .ic { width: 1.25rem; height: 1.25rem; color: #fff; flex: none; }
.ibad-heart {
  grid-column: 1;
  grid-row: 1;
  justify-self: center;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.55rem;
  height: 2.55rem;
}
.ibad-heart .ic {
  width: 1.5rem;
  height: 1.5rem;
  fill: #ff2f55;
  stroke: #ff2f55;
  stroke-width: 1.2;
  filter: drop-shadow(0 1px 2px rgba(60, 10, 30, 0.3));
}
.ibad-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.85rem;
  width: 100%;
  max-width: 46rem;
  margin-inline: auto;
  padding-block-start: calc(3.95rem + env(safe-area-inset-top, 0px));
}
.ibad-card {
  --a1: #e6f1ff;
  --a2: #d6e4ff;
  display: flex;
  flex-direction: column;
  min-width: 0;
  padding: 0.6rem 0.6rem 0.35rem;
  border-radius: 1.5rem;
  border: 1px solid rgba(15, 60, 46, 0.1);
  background: #ffffff;
  box-shadow: 0 1px 2px rgba(14, 74, 56, 0.06), 0 18px 34px -26px rgba(7, 40, 30, 0.55);
  color: var(--app-ink);
  text-decoration: none;
  overflow: hidden;
  -webkit-tap-highlight-color: transparent;
}
.ibad-card:nth-child(2) { --a1: #e9f8ee; --a2: #d7f0e2; }
.ibad-card:nth-child(3) { --a1: #fff3e2; --a2: #ffe6c9; }
.ibad-card:nth-child(4) { --a1: #f0ecff; --a2: #e3dbff; }
.ibad-card:nth-child(5) { --a1: #e5f5ff; --a2: #d7f0fb; }
.ibad-card:nth-child(6) { --a1: #ffeef4; --a2: #ffdde8; }
.ibad-card:nth-child(7) { --a1: #eef6e2; --a2: #e2f0cf; }
.ibad-card:nth-child(8) { --a1: #fff1dc; --a2: #ffe3bf; }
.ibad-art {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  aspect-ratio: 1.32 / 1;
  max-height: 9.5rem;
  min-height: 5.5rem;
  border-radius: 1.05rem;
  background: linear-gradient(160deg, var(--a1), var(--a2));
  font-size: clamp(2.7rem, 12vw, 3.4rem);
  line-height: 1;
}
.ibad-art > span { display: block; filter: drop-shadow(0 4px 6px rgba(23, 64, 47, 0.14)); }
.ibad-sep { display: block; height: 1px; margin: 0.55rem 0.35rem 0; background: rgba(18, 58, 45, 0.12); }
.ibad-name {
  display: block;
  margin: 0;
  padding: 0.55rem 0.15rem 0.45rem;
  font-family: var(--font-display);
  font-size: clamp(0.82rem, 3.7vw, 1rem);
  font-weight: 600;
  line-height: 1.55;
  text-align: center;
  text-wrap: balance;
  color: var(--app-ink);
}
.ibad-card:hover .ibad-name { color: var(--app-green); }
.ibad-card:focus-visible { outline: 3px solid var(--app-green); outline-offset: 2px; }
@media (prefers-reduced-motion: no-preference) {
  .ibad-card { transition: transform 150ms ease-out, box-shadow 150ms ease-out; }
  .ibad-card:active { transform: scale(0.98); }
}
html[data-lillah-theme="dark"] .ibad-bar {
  background: linear-gradient(118deg, #2a66cc 0%, #5f5cdc 45%, #d24d8e 100%);
}
html[data-lillah-theme="dark"] .ibad-card {
  background: var(--app-card);
  border-color: var(--app-line);
  box-shadow: var(--app-shadow);
}
html[data-lillah-theme="dark"] .ibad-art {
  background: linear-gradient(160deg, color-mix(in srgb, var(--a1) 26%, #0f2b23), color-mix(in srgb, var(--a2) 22%, #0f2b23));
}
html[data-lillah-theme="dark"] .ibad-sep { background: rgba(238, 241, 230, 0.14); }
html[data-lillah-theme="dark"] .ibad-card:hover .ibad-name { color: var(--app-gold); }
html[data-lillah-theme="dark"] .ibad-card:focus-visible { outline-color: var(--app-gold); }
</style>"""
s = s.replace(anchor, anchor + "\n" + css, 1)

# sanity checks
for href in [
    "/ibad-alrahman/sifat-ibad-alrahman/",
    "/ibad-alrahman/warathat-al-firdaws/",
    "/ibad-alrahman/lamahat-surah-al-hujurat/",
    "/ibad-alrahman/min-sifat-al-mumineen/",
    "/ibad-alrahman/fi-zilal-arsh-allah/",
    "/ibad-alrahman/hadaeq-al-maaruf/",
    "/ibad-alrahman/al-wasaya-al-ashr/",
    "/ibad-alrahman/khutuwat-darb-al-falah/",
]:
    assert s.count('href="' + href + '"') == 1, href
assert s.count('class="ibad-card"') == 8
assert "position: fixed;" in s
assert '<div class="cards two full">' not in s
assert 'href="/" aria-label="رجوع إلى لِله نمضي"' in s
assert s.count("<style>") == 3 and s.count("</style>") == 3

p.write_text(s, encoding="utf-8")
print("patched ibad-alrahman/index.html bytes=", len(s.encode("utf-8")))

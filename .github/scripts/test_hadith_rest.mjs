import fs from 'fs';
import path from 'path';
import { JSDOM } from 'jsdom';

const ROOT = process.cwd();
const libDir = path.join(ROOT, 'library-lillah');
const html = fs.readFileSync(path.join(libDir, 'index.html'), 'utf8');
const manifest = JSON.parse(fs.readFileSync(path.join(libDir, 'data', 'manifest.json'), 'utf8'));
const dom = new JSDOM(html, { url: 'https://example.test/library-lillah/index.html', runScripts: 'outside-only' });
const { window } = dom;
const doc = window.document;
const base = libDir;
window.fetch = async (url) => {
  const p = path.join(base, String(url));
  if (!fs.existsSync(p)) {
    return { ok: false, status: 404, json: async () => { throw new Error('404 ' + url); } };
  }
  const text = fs.readFileSync(p, 'utf8');
  return { ok: true, status: 200, json: async () => JSON.parse(text) };
};
window.scrollTo = () => {};
const code = /<script data-hadith-dynamic>([\s\S]*?)<\/script>/.exec(html)[1];
if (!code) throw new Error('dynamic script not found');
window.eval(code);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function assert(cond, msg) { if (!cond) throw new Error('FAIL: ' + msg); }
async function waitFor(label, fn, timeout = 15000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    if (fn()) return;
    await sleep(15);
  }
  throw new Error('TIMEOUT: ' + label);
}
function setHash(h) {
  const old = window.location.hash;
  window.location.hash = '#' + h;
  if (old === '#' + h) window.dispatchEvent(new window.HashChangeEvent('hashchange'));
}
const q = (sel) => doc.querySelector(sel);
const boxFor = (id) => q(`[data-library-item="${id}"] [data-hadith-books]`);
const rowTitle = (row) => (row.querySelector('.fiqh-title') || row).textContent;

// 1) tiles order
const list = q('[data-library-list]');
const tileEls = Array.from(list.querySelectorAll('a.tile'));
const hrefs = tileEls.map((a) => a.getAttribute('href'));
const expectedNew = ['ahmad','muwatta','darimi','ibnhibban','ibnkhuzaymah','mustadrak','riyad','bulugh','nawawi','adab','mishkat','shamail','musannaf','bayhaqi'];
const expectedTitles = ['مسند أحمد','موطأ مالك','سنن الدارمي','صحيح ابن حبان','صحيح ابن خزيمة','المستدرك على الصحيحين','رياض الصالحين','بلوغ المرام','الأربعون النووية','الأدب المفرد','مشكاة المصابيح','الشمائل المحمدية','مصنف ابن أبي شيبة','السنن الكبرى للبيهقي'];
const i9 = hrefs.indexOf('#library-9');
assert(i9 >= 0, 'library-9 tile exists');
for (let i = 0; i < 14; i++) {
  assert(hrefs[i9 + 1 + i] === '#library-' + (10 + i), 'tile order ' + (10 + i) + ' got ' + hrefs[i9 + 1 + i]);
  assert(tileEls[i9 + 1 + i].textContent.trim() === expectedTitles[i], 'tile title ' + expectedTitles[i] + ' got ' + tileEls[i9 + 1 + i].textContent.trim());
  assert(hrefs.indexOf('#library-' + (10 + i)) === i9 + 1 + i, 'new tile once');
}
assert(hrefs[i9 + 15] === '#library-2', 'fiqh tile stays after new tiles');
console.log('ok: tiles (14 new in order, fiqh after)');

// 2) all new collections open and list expected count
const colBySlug = Object.fromEntries(manifest.collections.map((c) => [c.id, c]));
for (let i = 0; i < 14; i++) {
  const slug = expectedNew[i];
  const itemId = 10 + i;
  const info = colBySlug[slug];
  assert(info, 'manifest has ' + slug);
  const expectedCount = info.kind === 'official' ? info.books : info.books.length;
  setHash('library-' + itemId);
  const wantLink = info.kind === 'official' ? '#kitab-' + slug + '-0' : '#kitab-' + slug + '-' + info.books[0].id;
  await waitFor('library-' + itemId, () => boxFor(itemId) && boxFor(itemId).children.length === expectedCount && boxFor(itemId).children[0] && boxFor(itemId).children[0].getAttribute('href') === wantLink);
  assert(boxFor(itemId).children.length === expectedCount, slug + ' count ' + expectedCount);
  if (info.kind === 'official') {
    assert(rowTitle(boxFor(itemId).children[0]).startsWith('1. '), slug + ' chapter numbered');
    assert(boxFor(itemId).children[0].getAttribute('href') === '#kitab-' + slug + '-0', slug + ' first chapter href');
  } else {
    assert(boxFor(itemId).children[0].getAttribute('href') === '#kitab-' + slug + '-' + info.books[0].id, slug + ' first book href');
  }
}
console.log('ok: all 14 collections list their chapters/books');

// 3) official: chapter -> hadiths -> hadith text
for (let i = 0; i < 14; i++) {
  const slug = expectedNew[i];
  const info = colBySlug[slug];
  if (info.kind !== 'official') continue;
  const idx = JSON.parse(fs.readFileSync(path.join(libDir, 'data', slug, 'index.json'), 'utf8'));
  const firstChunk = JSON.parse(fs.readFileSync(path.join(libDir, 'data', slug, idx.chunks[0].file), 'utf8'));
  const firstCount = idx.chunks[0].chapters[0].count;
  assert(firstCount === firstChunk.s[0].h.length, slug + ' index count matches chunk');
  setHash('kitab-' + slug + '-0');
  const wantHref0 = '#hadith-' + slug + '-0-0';
  await waitFor('kitab-' + slug + '-0', () => {
    const l = q('[data-hadith-book-view] [data-hadith-book-list]');
    return !q('[data-hadith-book-view]').hidden && l && l.children.length === firstCount && l.children[0] && l.children[0].getAttribute('href') === wantHref0;
  });
  const rows = Array.from(q('[data-hadith-book-view] [data-hadith-book-list]').children);
  assert(rows[0].getAttribute('href') === wantHref0, slug + ' hadith href');
  assert(rowTitle(rows[0]).includes('الحديث ('), slug + ' row label');
  assert(q('[data-hadith-book-back]').getAttribute('href') === '#library-' + (10 + i), slug + ' back to collection');
  setHash('hadith-' + slug + '-0-0');
  await waitFor('hadith-' + slug + '-0-0', () => {
    const tv = q('[data-hadith-text-view]');
    const p = q('[data-hadith-text-p]');
    return !tv.hidden && p && p.textContent.length > 20 && p.textContent !== 'جارٍ التحميل…' && q('[data-hadith-text-back]').getAttribute('href') === '#kitab-' + slug + '-0';
  });
  assert(q('[data-hadith-text-back]').getAttribute('href') === '#kitab-' + slug + '-0', slug + ' text back');
  assert(q('[data-hadith-meta]').textContent.includes('رقم الحديث'), slug + ' meta has number');
  // last chapter spot check mapping
  const lastOrd = info.books - 1;
  setHash('kitab-' + slug + '-' + lastOrd);
  const lastChunk = idx.chunks[idx.chunks.length - 1];
  const lastCount = lastChunk.chapters[lastChunk.chapters.length - 1].count;
  const wantLastHref = '#hadith-' + slug + '-' + lastOrd + '-0';
  await waitFor('kitab-' + slug + '-' + lastOrd, () => {
    const l = q('[data-hadith-book-view] [data-hadith-book-list]');
    return !q('[data-hadith-book-view]').hidden && l && l.children.length === lastCount && l.children[0] && l.children[0].getAttribute('href') === wantLastHref;
  });
}
console.log('ok: all 9 official collections chapter/hadith flows + last chapters');

// 4) five hadith-json collections: book -> hadiths -> hadith text
for (let i = 0; i < 14; i++) {
  const slug = expectedNew[i];
  const info = colBySlug[slug];
  if (info.kind === 'official') continue;
  const b = info.books[0];
  setHash('kitab-' + slug + '-' + b.id);
  const wantBookHref = '#hadith-' + slug + '-' + b.id + '-0';
  await waitFor('kitab-' + slug + '-' + b.id, () => {
    const l = q('[data-hadith-book-view] [data-hadith-book-list]');
    return !q('[data-hadith-book-view]').hidden && l && l.children.length === b.count && l.children[0] && l.children[0].getAttribute('href') === wantBookHref;
  });
  const rows = Array.from(q('[data-hadith-book-view] [data-hadith-book-list]').children);
  assert(rows[0].getAttribute('href') === '#hadith-' + slug + '-' + b.id + '-0', slug + ' hadith href');
  assert(rowTitle(rows[0]).includes(b.title.slice(0, 4)), slug + ' row shows book title');
  setHash('hadith-' + slug + '-' + b.id + '-0');
  await waitFor('hadith-' + slug + '-' + b.id + '-0', () => {
    const tv = q('[data-hadith-text-view]');
    const p = q('[data-hadith-text-p]');
    return !tv.hidden && p && p.textContent.length > 20 && p.textContent !== 'جارٍ التحميل…' && q('[data-hadith-text-back]').getAttribute('href') === '#kitab-' + slug + '-' + b.id;
  });
  assert(q('[data-hadith-text-back]').getAttribute('href') === '#kitab-' + slug + '-' + b.id, slug + ' text back');
}
console.log('ok: all 5 hadith-json collections book/hadith flows');

// 5) existing muslim unchanged
setHash('library-4');
await waitFor('library-4', () => boxFor(4) && boxFor(4).children.length === 57);
setHash('kitab-muslim-1');
await waitFor('kitab-muslim-1', () => {
  const l = q('[data-hadith-book-view] [data-hadith-book-list]');
  return !q('[data-hadith-book-view]').hidden && l && l.children.length === 439 && l.children[0] && l.children[0].getAttribute('href') === '#hadith-muslim-1-0';
});
console.log('ok: existing muslim flow unchanged (57 books, 439 hadiths)');

console.log('ALL JSDOM TESTS PASSED');

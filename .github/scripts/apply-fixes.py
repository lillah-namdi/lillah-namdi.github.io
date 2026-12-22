import re, pathlib, sys
ROOT = pathlib.Path('.')

def read(p):
    return (ROOT/p).read_text(encoding='utf-8')

def write(p, s):
    q = ROOT/p
    q.parent.mkdir(parents=True, exist_ok=True)
    q.write_text(s, encoding='utf-8')

changed = []

p = 'more/index.html'
s = read(p)
rows = [('wake', 'أذكار الاستيقاظ'), ('morning', 'أذكار الصباح'), ('evening', 'أذكار المساء'), ('sleep', 'أذكار النوم')]
for rid, label in rows:
    if ('href="/adhkar?cat=%s"' % rid) in s:
        continue
    pat = re.compile(r'(<div class="rem-actions"><button type="button" class="switch"[^>]*data-reminder="%s"[^>]*></button>)(</div>)' % rid)
    rep = (r'\1<a class="rem-gear" href="/adhkar?cat=%s" aria-label="فتح %s"><svg class="ic" aria-hidden="true" focusable="false"><use href="#i-chevron"></use></svg></a>\2' % (rid, label))
    s2, n = pat.subn(rep, s, count=1)
    if n != 1:
        print('FAIL more row', rid, file=sys.stderr)
        sys.exit(1)
    s = s2
write(p, s); changed.append(p)

p = 'jannah/index.html'
s = read(p)
for old, new in [
    ('<span class="deed-note">ستة أذكار</span>', '<span class="deed-note">ستة أذكار · <b data-section-count="hasanat">٠</b></span>'),
    ('<span class="deed-note">أدعية اللقاء والسلام</span>', '<span class="deed-note">أدعية اللقاء والسلام · <b data-section-count="luqya">٠</b></span>'),
    ('<span class="deed-note">تسع سور بفضلها</span>', '<span class="deed-note">تسع سور بفضلها · <b data-section-count="fadail">٠</b></span>'),
]:
    if new in s:
        continue
    if old not in s:
        print('FAIL jannah note missing', old, file=sys.stderr); sys.exit(1)
    s = s.replace(old, new, 1)
needle = 'all("[data-istighfar-count]").forEach(function (node) { node.textContent = ar(istighfarCount); });'
if needle in s and 'jState.deeds[sec]' not in s:
    rep = needle + '\n      all("[data-section-count]").forEach(function (node) { var sec = node.getAttribute("data-section-count") || ""; node.textContent = ar(Number(jState.deeds[sec]) || 0); });'
    s = s.replace(needle, rep, 1)
write(p, s); changed.append(p)

section_js_tpl = '''<script>(function(){
  var AR=["٠","١","٢","٣","٤","٥","٦","٧","٨","٩"];
  function ar(n){return String(n).replace(/[0-9]/g,function(d){return AR[Number(d)];});}
  var ITEMS=__ITEMS__;
  var SECTION="__SECTION__";
  var session=0;
  var label=document.querySelector("[data-session-count]");
  function paint(){ if(label) label.textContent=ar(session); }
  function commit(){
    var delta=session; session=0; paint();
    if(delta<=0) return;
    try{
      var raw=localStorage.getItem("lillah:abniTotal");
      var cur=raw===null?0:Number(raw); if(!isFinite(cur)||cur<0)cur=0;
      localStorage.setItem("lillah:abniTotal",String(Math.round(cur)+delta));
    }catch(e){}
  }
  function loadState(){
    try{ var v=JSON.parse(localStorage.getItem("lillah:jannah")||"null");
      if(!v||typeof v!=="object"||Array.isArray(v)) v={total:0,presses:0,deeds:{},log:[]};
      v.total=Number(v.total)||0; v.presses=Number(v.presses)||0;
      v.deeds=(v.deeds&&typeof v.deeds==="object"&&!Array.isArray(v.deeds))?v.deeds:{};
      v.log=Array.isArray(v.log)?v.log:[];
      return v;
    }catch(e){return {total:0,presses:0,deeds:{},log:[]};}
  }
  function saveState(v){ try{localStorage.setItem("lillah:jannah",JSON.stringify(v));}catch(e){} }
  var list=document.getElementById("list");
  ITEMS.forEach(function(text,i){
    var b=document.createElement("button");b.type="button";b.className="dhikr-btn";
    b.appendChild(document.createTextNode(text));
    b.addEventListener("click",function(){
      session+=1; paint();
      var st=loadState();
      st.deeds[SECTION]=(Number(st.deeds[SECTION])||0)+1;
      st.presses+=1; st.total+=1;
      st.log.push("احتسبت «"+text.slice(0,60)+"» — "+ar(st.deeds[SECTION])+" مرة");
      if(st.log.length>60) st.log=st.log.slice(-60);
      saveState(st);
      try{var k="lillah:"+SECTION+":"+i;localStorage.setItem(k,String((Number(localStorage.getItem(k)||0)||0)+1));}catch(e){}
      if(b.animate && !(window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches)) b.animate([{transform:"scale(0.985)"},{transform:"scale(1)"}],{duration:240,easing:"cubic-bezier(.2,.8,.2,1)"});
    });
    list.appendChild(b);
  });
  document.addEventListener("click",function(e){
    var a=e.target&&e.target.closest?e.target.closest("a[href]"):null;
    if(!a||a.hasAttribute("download")) return; commit();
  },true);
  window.addEventListener("pagehide",commit);
  window.addEventListener("beforeunload",commit);
  window.addEventListener("popstate",commit);
  document.addEventListener("visibilitychange",function(){ if(document.hidden) commit(); });
  window.addEventListener("pageshow",function(){ session=0; paint(); });
  paint();
})();</script>'''

def patch_section_page(path, section, title, items_js):
    s = read(path)
    if 'data-session-count' not in s:
        pat = re.compile(r'(<div class="head"><a class="back" href="/jannah">→ ابنِ جنتك</a><strong>%s</strong>)</div>' % re.escape(title))
        rep = r'\1<span class="ist-tally" data-session-count>٠</span></div>'
        s2, n = pat.subn(rep, s, count=1)
        if n != 1:
            print('FAIL head', path, file=sys.stderr); sys.exit(1)
        s = s2
    if '.ist-tally{' not in s:
        css = '.ist-tally{display:inline-flex;align-items:center;justify-content:center;min-width:2.75rem;min-height:2.75rem;padding-inline:.75rem;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--green);font-size:1.02rem;font-weight:800;font-variant-numeric:tabular-nums}'
        s = s.replace('</style>', css + '\n</style>', 1)
    pat = re.compile(r'<script>\(function\(\)\{\s*var AR=\[.*?\}\)\(\);?</script>', re.S)
    js = section_js_tpl.replace('__ITEMS__', items_js).replace('__SECTION__', section)
    s2, n = pat.subn(lambda m: js, s, count=1)
    if n != 1:
        print('FAIL builder script', path, file=sys.stderr); sys.exit(1)
    write(path, s2); changed.append(path)

hasanat_items = "['سبحان الله','سبحان الله وبحمده، عدد خلقه ورضا نفسه وزنة عرشه ومداد كلماته','الله أكبر كبيراً والحمد لله كثيراً وسبحان الله بكرة وأصيلاً','اللهم اغفر للمؤمنين والمؤمنات والمسلمين والمسلمات الأحياء منهم والأموات','لا إله إلا الله وحده لا شريك له، له الملك، وله الحمد، يحيي ويميت، وهو حي لا يموت بيده الخير، وهو على كل شيء قدير','سبحان الله عدد ما خلق، سبحان الله ملء ما خلق، سبحان الله عدد ما في الأرض والسماء، سبحان الله ملء ما في الأرض والسماء، سبحان الله عدد ما أحصى كتابه، سبحان الله ملء ما أحصى كتابه، سبحان الله عدد كل شيء، سبحان الله ملء كل شيء، الحمد لله عدد ما خلق، والحمد لله ملء ما خلق، والحمد لله عدد ما في الأرض والسماء، والحمد لله ملء ما في الأرض والسماء، والحمد لله عدد ما أحصى كتابه، والحمد لله ملء ما أحصى كتابه، والحمد لله عدد كل شيء، والحمد لله ملء كل شيء']"
luqya_items = "['لا إله إلا الله','اللهم صل وسلم على نبينا محمد','سبحان الله وبحمده سبحان الله العظيم','سبحانك اللهم وبحمدك أشهد أن لا إله إلا أنت أستغفرك وأتوب إليك']"
patch_section_page('hasanat/index.html', 'hasanat', 'اكسب حسنات', hasanat_items)
patch_section_page('luqya/index.html', 'luqya', 'حسن لقاؤك', luqya_items)

p = 'istighfar/index.html'
s = read(p)
start = s.find('    var elIstTally = one("[data-ist-tally]");')
end = s.find('    all("[data-ist-btn]", istPage).forEach', start)
if start == -1 or end == -1:
    print('FAIL ist block', file=sys.stderr); sys.exit(1)
new_block = '''    var elIstTally = one("[data-ist-tally]");
    var elIstLive = one("[data-ist-live]");
    var istSession = 0;
    var istPaint = function () {
      if (elIstTally) elIstTally.textContent = ar(istSession);
    };
    var istCommit = function () {
      var delta = istSession;
      istSession = 0;
      istPaint();
      if (delta <= 0) return;
      try {
        var raw = localStorage.getItem("lillah:abniTotal");
        var cur = raw === null ? 0 : Number(raw);
        if (!isFinite(cur) || cur < 0) cur = 0;
        localStorage.setItem("lillah:abniTotal", String(Math.round(cur) + delta));
      } catch (error) {}
    };
    var istPress = function (btn) {
      istSession += 1;
      istState.deeds.istighfar = (Number(istState.deeds.istighfar) || 0) + 1;
      istState.presses += 1;
      istState.total += 1;
      istState.log.push("احتسبت استغفاراً من «أذكار الاستغفار» — " + ar(istState.deeds.istighfar) + " مرة");
      if (istState.log.length > 60) istState.log = istState.log.slice(-60);
      save("jannah", istState);
      btn.setAttribute("data-tapped", "1");
      istPaint();
      if (elIstLive) elIstLive.textContent = "احتسبتَ " + ar(istSession) + " في هذه الجلسة.";
      if (btn.animate && !(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches)) {
        btn.animate([{ transform: "scale(0.985)" }, { transform: "scale(1)" }], { duration: 240, easing: "cubic-bezier(.2,.8,.2,1)" });
      }
    };
'''
s = s[:start] + new_block + s[end:]
needle = '    all("[data-ist-btn]", istPage).forEach(function (btn) {\n      btn.addEventListener("click", function () { istPress(btn); });\n    });\n    istPaint();'
rep = '''    all("[data-ist-btn]", istPage).forEach(function (btn) {
      btn.addEventListener("click", function () { istPress(btn); });
    });
    document.addEventListener("click", function (event) {
      var link = event.target && event.target.closest ? event.target.closest("a[href]") : null;
      if (!link || link.hasAttribute("download")) return;
      istCommit();
    }, true);
    window.addEventListener("pagehide", istCommit);
    window.addEventListener("beforeunload", istCommit);
    window.addEventListener("popstate", istCommit);
    document.addEventListener("visibilitychange", function () { if (document.hidden) istCommit(); });
    window.addEventListener("pageshow", function () { istSession = 0; istPaint(); });
    istPaint();'''
if needle not in s:
    print('FAIL ist bind', file=sys.stderr); sys.exit(1)
s = s.replace(needle, rep, 1)
write(p, s); changed.append(p)

p = 'fadail/index.html'
s = read(p)
s = s.replace('<script><script src="/mushaf/quran-data.js"></script></script>', '<script src="/mushaf/quran-data.js"></script>')
if 'data-session-count' not in s:
    s = s.replace('<div class="head"><a class="back" href="/jannah">→ ابنِ جنتك</a><strong>فضائل السور</strong></div>',
                  '<div class="head"><a class="back" href="/jannah">→ ابنِ جنتك</a><strong>فضائل السور</strong><span class="ist-tally" data-session-count>٠</span></div>', 1)
if '.ist-tally{' not in s:
    css = '.ist-tally{display:inline-flex;align-items:center;justify-content:center;min-width:2.75rem;min-height:2.75rem;padding-inline:.75rem;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--green);font-size:1.02rem;font-weight:800;font-variant-numeric:tabular-nums}'
    s = s.replace('</style>', css + '\n</style>', 1)
fadail_js = '''<script>
(function(){
  var AR=["٠","١","٢","٣","٤","٥","٦","٧","٨","٩"];
  function ar(n){return String(n).replace(/[0-9]/g,function(d){return AR[Number(d)];});}
  var SURAHS=[[1,"الفاتحة"],[2,"البقرة"],[3,"آل عمران"],[18,"الكهف"],[67,"الملك"],[109,"الكافرون"],[112,"الإخلاص"],[113,"الفلق"],[114,"الناس"]];
  var SECTION="fadail";
  var session=0;
  var label=document.querySelector("[data-session-count]");
  function paint(){ if(label) label.textContent=ar(session); }
  function commit(){
    var delta=session; session=0; paint();
    if(delta<=0) return;
    try{
      var raw=localStorage.getItem("lillah:abniTotal");
      var cur=raw===null?0:Number(raw); if(!isFinite(cur)||cur<0)cur=0;
      localStorage.setItem("lillah:abniTotal",String(Math.round(cur)+delta));
    }catch(e){}
  }
  function loadState(){
    try{ var v=JSON.parse(localStorage.getItem("lillah:jannah")||"null");
      if(!v||typeof v!=="object"||Array.isArray(v)) v={total:0,presses:0,deeds:{},log:[]};
      v.total=Number(v.total)||0; v.presses=Number(v.presses)||0;
      v.deeds=(v.deeds&&typeof v.deeds==="object"&&!Array.isArray(v.deeds))?v.deeds:{};
      v.log=Array.isArray(v.log)?v.log:[];
      return v;
    }catch(e){return {total:0,presses:0,deeds:{},log:[]};}
  }
  function saveState(v){ try{localStorage.setItem("lillah:jannah",JSON.stringify(v));}catch(e){} }
  var doors=document.getElementById("doors");
  var reader=document.getElementById("reader");
  var ayahText=document.getElementById("ayahText");
  var readerTitle=document.getElementById("readerTitle");
  var backDoors=document.getElementById("backDoors");
  var addBtn=document.getElementById("addBtn");
  var readerCount=document.getElementById("readerCount");
  var current=null;
  var surahTally=0;
  function renderSurah(ch){
    var names=(window.QURAN_NAMES||{});
    var verses=((window.QURAN_LOCAL||{})[String(ch)])||[];
    if(readerTitle) readerTitle.textContent=names[String(ch)]||("سورة "+ch);
    var html="";
    if(ch!==1 && ch!==9) html+='<span>بِسْمِ ٱللَّهِ ٱلرَّحْمَـٰنِ ٱلرَّحِيمِ</span> ';
    verses.forEach(function(v){
      html+='<span>'+String(v.text||"")+'</span> <span class="n">'+ar(Number(v.n)||0)+'</span> ';
    });
    if(ayahText) ayahText.innerHTML=html||'<span>تعذّر تحميل السورة.</span>';
  }
  SURAHS.forEach(function(pair){
    var b=document.createElement("button");b.type="button";b.className="btn";b.textContent=pair[1];
    b.addEventListener("click",function(){
      current=pair[0]; surahTally=0;
      if(readerCount) readerCount.textContent=ar(0);
      renderSurah(current);
      if(doors) doors.style.display="none";
      if(reader) reader.hidden=false;
    });
    if(doors) doors.appendChild(b);
  });
  if(backDoors) backDoors.addEventListener("click",function(){
    current=null;
    if(reader) reader.hidden=true;
    if(doors) doors.style.display="flex";
  });
  if(addBtn) addBtn.addEventListener("click",function(){
    session+=1; surahTally+=1; paint();
    if(readerCount) readerCount.textContent=ar(surahTally);
    var st=loadState();
    st.deeds[SECTION]=(Number(st.deeds[SECTION])||0)+1;
    st.presses+=1; st.total+=1;
    var nm=(window.QURAN_NAMES||{})[String(current)]||"سورة";
    st.log.push("احتسبت قراءة «"+nm+"» — "+ar(st.deeds[SECTION])+" مرة");
    if(st.log.length>60) st.log=st.log.slice(-60);
    saveState(st);
    if(addBtn.animate && !(window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches)) addBtn.animate([{transform:"scale(0.985)"},{transform:"scale(1)"}],{duration:240,easing:"cubic-bezier(.2,.8,.2,1)"});
  });
  document.addEventListener("click",function(e){
    var a=e.target&&e.target.closest?e.target.closest("a[href]"):null;
    if(!a||a.hasAttribute("download")) return; commit();
  },true);
  window.addEventListener("pagehide",commit);
  window.addEventListener("beforeunload",commit);
  window.addEventListener("popstate",commit);
  document.addEventListener("visibilitychange",function(){ if(document.hidden) commit(); });
  window.addEventListener("pageshow",function(){ session=0; paint(); });
  paint();
})();</script>'''
s = re.sub(r'<script>\s*/\* static hadiths \*/\s*</script>\s*', '', s, count=1)
if 'SECTION="fadail"' not in s:
    s = s.replace('</body>', fadail_js + '\n</body>', 1)
write(p, s); changed.append(p)

arrow_css = '<style>.build-arrow{display:flex;align-items:center;justify-content:center;width:3.6rem;height:3.6rem;margin:-.2rem auto .2rem;border-radius:50%;background:#f6f3e6;color:#0e4a38;border:1px solid rgba(14,74,56,.18);box-shadow:0 6px 18px -10px rgba(14,74,56,.5);text-decoration:none}.build-arrow:active{transform:scale(.95)}</style>'
cards = {
 'b-house': {'aria':'فضائل صلاة التطوع','back':'البيت','title':'فضائل من يصلي اثنتي عشرة ركعة','cards':[(1,'عن أم حبيبة رضي الله عنها قالت: قال رسول الله صلى الله عليه وسلم: «من صلى في اليوم والليلة اثنتي عشرة ركعة تطوعاً بنى الله له بيتاً في الجنة».','رواه مسلم.')]},
 'b-palace': {'aria':'فضائل سورة الإخلاص','back':'القصر','title':'فضائل سورة الإخلاص','cards':[(1,'عن النبي صلى الله عليه وسلم: «من قرأ قل هو الله أحد حتى يختمها عشر مرات، بنى الله له قصراً في الجنة».','السلسلة الصحيحة، قال الألباني: حسن.')]},
 'b-bigtree': {'aria':'فضائل لا إله إلا أنت سبحانك إني كنت من الظالمين','back':'الشجرة الكبيرة','title':'فضائل لا إله إلا أنت سبحانك إني كنت من الظالمين','cards':[(1,'عن سعد بن أبي وقاص رضي الله عنه قال: قال رسول الله صلى الله عليه وسلم: «دعوة ذي النون إذ دعا وهو في بطن الحوت: لا إله إلا أنت سبحانك إني كنت من الظالمين، فإنه لم يدع بها رجل مسلم في شيء قط إلا استجاب الله له».','رواه الترمذي والحاكم وصححه.'),(2,'عن ابن عمر رضي الله عنهما قال: إن كنا لنعد لرسول الله صلى الله عليه وسلم في المجلس يقول: «رب اغفر لي وتب علي إنك أنت التواب الرحيم» مائة مرة.','رواه ابن ماجه وصححه الألباني.')]},
 'b-tree': {'aria':'فضائل الباقيات الصالحات','back':'الشجرة','title':'فضائل الباقيات الصالحات','cards':[(1,'عن أبي سعيد الخدري رضي الله عنه قال: قال رسول الله صلى الله عليه وسلم: «استكثروا من الباقيات الصالحات»، قيل: وما هن يا رسول الله؟ قال: «التسبيح والتحميد والتهليل والتكبير».','رواه النسائي وصححه ابن حبان والحاكم.')]},
 'b-island': {'aria':'فضائل سبحان الله العظيم وبحمده','back':'جزيرة النخيل','title':'فضائل سبحان الله العظيم وبحمده','cards':[(1,'عن جابر رضي الله عنه قال: قال رسول الله صلى الله عليه وسلم: «من قال سبحان الله العظيم وبحمده غرست له نخلة في الجنة».','رواه الترمذي وصححه الألباني.')]},
}
tpl = read('build/b-treasure/fadail/index.html')
for bid, cfg in cards.items():
    bp = 'build/%s/index.html' % bid
    s = read(bp)
    if 'build-arrow' not in s:
        s = s.replace('</head>', arrow_css + '\n</head>', 1)
        arrow = '<a class="build-up build-arrow" href="/build/%s/fadail/" aria-label="%s"><svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true" focusable="false"><path d="M6 9.5 12 15.5 18 9.5" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg></a>\n    ' % (bid, cfg['aria'])
        pat = re.compile(r'(\s*)(<div class="rd-foot build-foot">)')
        s2, n = pat.subn(lambda m: '\n    ' + arrow + m.group(2), s, count=1)
        if n != 1:
            print('FAIL arrow insert', bid, file=sys.stderr); sys.exit(1)
        s = s2
        write(bp, s); changed.append(bp)
    title = cfg['title'] + ' — لِله نمضي'
    fp = tpl
    fp = re.sub(r'<title>[^<]*</title>', '<title>%s</title>' % title, fp, count=1)
    fp = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="أحاديث فضل %s">' % cfg['title'], fp, count=1)
    head = '<div class="head"><a class="back" href="/build/%s">→ %s</a><strong>%s</strong></div>' % (bid, cfg['back'], cfg['title'])
    cards_html = '\n'.join('<div class="hadith"><b>%s</b><p>%s</p><p class="rawi">%s</p></div>' % ('١٢٣٤٥٦٧٨٩'[i], c[1], c[2]) for i, c in enumerate(cfg['cards']))
    fp = re.sub(r'<div class="head">.*?</div>\s*\n\s*<h1>.*?</h1>\s*(?:<div class="hadith">.*?</div>\s*)+', head + '\n<h1>' + cfg['title'] + '</h1>\n' + cards_html + '\n', fp, count=1, flags=re.S)
    write('build/%s/fadail/index.html' % bid, fp); changed.append('build/%s/fadail/index.html' % bid)

print('changed:', len(changed))
for c in changed: print(' ', c)

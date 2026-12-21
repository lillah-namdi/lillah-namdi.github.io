import json, os, re, sys, codecs, zipfile, collections, unicodedata
ROOT = os.getcwd()
BASE = os.path.join(ROOT, "library-lillah", "data")
IFTA_ZIP = os.environ.get("IFTA_ZIP", "/tmp/ifta.zip")
TITLE_RE = re.compile(r'"chapter"\s*:\s*("(?:[^"\\]|\\.)*")|"hadith_num"\s*:\s*"([^"]*)"|"hadith_text"\s*:\s*("(?:[^"\\]|\\.)*")')
def clean(t):
    t = re.sub('[\u200b-\u200f\u202a-\u202e\u2066-\u2069]', ' ', t or '')
    return re.sub(r'\s+', ' ', t).strip()
def toks(t):
    t = unicodedata.normalize("NFKD", t or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.replace("\u0640", "")
    t = re.sub("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", t)
    for a,b in [("أ","ا"),("إ","ا"),("آ","ا"),("ى","ي"),("ة","ه"),("ؤ","و"),("ئ","ي")]: t = t.replace(a,b)
    t = re.sub(r"[^\w\u0600-\u06FF]+", " ", t)
    return [w for w in t.split() if len(w) > 2 and not w.isdigit()]
def read_ifta(zip_path, name):
    out=[]; cur=None; buf=""
    with zipfile.ZipFile(zip_path).open(name) as fh:
        dec=codecs.getincrementaldecoder("utf-8")("replace")
        while True:
            b=fh.read(1<<20)
            if not b: break
            buf += dec.decode(b); last=0
            for m in TITLE_RE.finditer(buf):
                if m.group(1) is not None: cur={"c": json.loads(m.group(1))}
                elif m.group(2) is not None:
                    if cur is None: cur={}
                    cur["n"]=m.group(2)
                elif m.group(3) is not None and cur is not None:
                    cur["t"]=json.loads(m.group(3)); out.append(cur); cur=None
                last=m.end()
            if last: buf=buf[last:]
            if len(buf)>2000000: buf=buf[-1000000:]
        buf += dec.decode(b"", final=True)
        for m in TITLE_RE.finditer(buf):
            if m.group(1) is not None: cur={"c": json.loads(m.group(1))}
            elif m.group(2) is not None:
                if cur is None: cur={}
                cur["n"]=m.group(2)
            elif m.group(3) is not None and cur is not None:
                cur["t"]=json.loads(m.group(3)); out.append(cur); cur=None
    recs=[]
    for r in out:
        recs.append([r.get("n") or "", clean(r.get("c")), set(toks(r.get("t") or ""))])
    return recs
def main():
    if not os.path.exists(IFTA_ZIP):
        import urllib.request
        urllib.request.urlretrieve("https://www.kaggle.com/api/v1/datasets/download/jehadoumer/ifta-hadith-corpus-original", IFTA_ZIP)
    ifta = read_ifta(IFTA_ZIP, "jami-al-tirmidhi.json")
    isets=[x[2] for x in ifta]
    df=collections.Counter()
    for s in isets:
        for w in s: df[w]+=1
    inv=collections.defaultdict(list)
    for i,s in enumerate(isets):
        for w in s:
            if df[w]<=300: inv[w].append(i)
    def fb(A):
        c=collections.Counter()
        for w in sorted(A, key=lambda w: df.get(w,9999))[:12]:
            for di in inv.get(w,())[:500]: c[di]+=1
        best=(0,0)
        for di,_ in c.most_common(60):
            sc=len(A&isets[di])/max(1,len(A))
            if sc>best[0]: best=(sc,di)
        return best[1]
    num2idx=collections.defaultdict(list)
    for i,x in enumerate(ifta):
        if x[0].strip().isdigit(): num2idx[int(x[0])].append(i)
    def offnum(i):
        for k in range(20):
            for j in (i-k,i+k):
                if 0<=j<len(ifta) and ifta[j][0].strip().isdigit(): return int(ifta[j][0])
        return 0
    tdir=os.path.join(BASE,'tirmidhi')
    books=sorted([f[:-5] for f in os.listdir(tdir) if f.endswith('.json')], key=int)
    for bid in books:
        p=os.path.join(tdir,bid+'.json')
        d=json.load(open(p,encoding='utf-8'))
        hs=d['h']
        n0=int(hs[0][0]); n1=int(hs[-1][0])
        o0=offnum(fb(set(toks(hs[0][1])))); o1=offnum(fb(set(toks(hs[-1][1]))))
        off0=n0-o0; off1=n1-o1
        if off1<off0-5 or off1>off0+40: off1=off0
        groups=[]
        for n,txt in hs:
            n=int(n)
            k=off0+(off1-off0)*(n-n0)/max(1,n1-n0)
            m=round(n-k); t=None
            for delta in (0,1,-1,2,-2,3,-3,4,-4,5,-5):
                if (m+delta) in num2idx:
                    t=ifta[num2idx[m+delta][0]][1]; break
            if t is None: t='باب'
            t=clean(t)
            if not (t.startswith('باب') or t.startswith('كتاب')): t=('باب '+t) if t else 'باب'
            if not groups or groups[-1][0]!=t: groups.append([t,[n]])
            else: groups[-1][1].append(n)
        d['c']=groups
        open(p,'w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False,separators=(',',':')))
    np=os.path.join(BASE,'nasai','43.json')
    nd=json.load(open(np,encoding='utf-8'))
    for g in nd['c']:
        if not (g[0].strip().startswith('باب') or g[0].strip().startswith('كتاب')):
            g[0]=' '.join(''.join(c for c in unicodedata.normalize('NFKD',g[0]) if not unicodedata.combining(c)).split())
    open(np,'w',encoding='utf-8').write(json.dumps(nd,ensure_ascii=False,separators=(',',':')))
    ip=os.path.join(ROOT,'library-lillah','index.html')
    s=open(ip,encoding='utf-8').read()
    reps=[('bookList.appendChild(makeRow("#bab-" + col + "-" + key + "-" + ci, chapters[ci][0]));',
           'bookList.appendChild(makeRow("#bab-" + col + "-" + key + "-" + ci, (ci + 1) + ". " + chapters[ci][0]));'),
          ('babTitle.textContent = ch[0];','babTitle.textContent = (ci + 1) + ". " + ch[0];'),
          ('sw.js?v=72','sw.js?v=73')]
    for a,b in reps:
        if s.count(a)!=1: raise SystemExit('pattern count '+str(s.count(a))+' '+a[:50])
        s=s.replace(a,b)
    open(ip,'w',encoding='utf-8').write(s)
    sp=os.path.join(ROOT,'sw.js')
    sw=open(sp,encoding='utf-8').read()
    if sw.count('lillah-namdi-v5')!=1: raise SystemExit('sw pattern')
    open(sp,'w',encoding='utf-8').write(sw.replace('lillah-namdi-v5','lillah-namdi-v6'))
    for col in ['muslim','abudawud','tirmidhi','nasai','ibnmajah']:
        cdir=os.path.join(BASE,col); nb=nch=nh=0
        for f in os.listdir(cdir):
            if not f.endswith('.json'): continue
            raw=open(os.path.join(cdir,f),'rb').read()
            if raw.count(b'\xc3\x98') or raw.count(b'\xc3\x99'): raise SystemExit('mojibake '+col+'/'+f)
            dd=json.loads(raw.decode('utf-8'))
            hn=[int(x[0]) for x in dd['h']]; flat=[]
            for t,ns in dd.get('c',[]):
                if not ns or any(ns[j]>=ns[j+1] for j in range(len(ns)-1)): raise SystemExit('order '+col+'/'+f)
                flat+=ns
            if flat!=hn: raise SystemExit('cover '+col+'/'+f)
            nb+=1; nch+=len(dd.get('c',[])); nh+=len(hn)
        print('CHECK',col,{'books':nb,'chapters':nch,'hadiths':nh})
    print('APPLIED tirmidhi chapters')
if __name__=='__main__': main()

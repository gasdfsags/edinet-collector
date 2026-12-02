# 会社の IR の頁から、決まった開示（表題の語と日付）と、その日かその前の一番近い決算短信の資料を探し、字にして非公開の側にだけ書く。
# robots で断られた所は読まない。TDnet（release.tdnet.info）と JPX の資料置き場は読まない。間は2秒、1社で読む頁は最大25。
# 入力 IN（code,開示の時,表題）。出力 OUTDIR/docs.csv（code,開示の時,種類,URL,資料の日付,字の数,状態）と OUTDIR/texts/*.txt.gz。標準出力は件数だけ。
import csv,re,os,sys,time,gzip,json,subprocess,tempfile,unicodedata,urllib.request,urllib.parse,urllib.robotparser,urllib.error,datetime as dt
UA='Mozilla/5.0 (compatible; personal-research-bot)'
OD=os.environ['OUTDIR']; os.makedirs(OD+'/texts',exist_ok=True); IN=os.environ['IN']
NG=('release.tdnet.info','jpx.co.jp','xj-storage','kabutan','minkabu','yahoo','nikkei')
def norm(s): return unicodedata.normalize('NFKC',s)
_rp={}
def allowed(u):
    if any(x in u for x in NG): return False
    p=urllib.parse.urlparse(u); b=f'{p.scheme}://{p.netloc}'
    if b not in _rp:
        rp=urllib.robotparser.RobotFileParser()
        try: time.sleep(2); rp.parse(urllib.request.urlopen(urllib.request.Request(b+'/robots.txt',headers={'User-Agent':UA}),timeout=20).read().decode('utf-8','ignore').splitlines())
        except Exception: rp.parse([])
        _rp[b]=rp
    return _rp[b].can_fetch(UA,u)
def get(u):
    time.sleep(2); r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=40); return r.read(15_000_000),r.headers.get('Content-Type','')
CTX={}
def links(h,base):
    out=[]
    for m in re.finditer(r'<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',h,re.S|re.I):
        u=urllib.parse.urljoin(base,m.group(1)); t=norm(re.sub(r'<[^>]+>|\s+',' ',m.group(2))).strip()
        CTX[u]=norm(re.sub(r'<[^>]+>|\s+',' ',h[max(0,m.start()-400):m.start()]))[-200:]   # 前の字（日付が別の欄にある形のため）
        out.append((u,t))
    return out
def text_of(b,ct,u):
    if 'pdf' in ct.lower() or u.lower().endswith('.pdf'):
        fd,f=tempfile.mkstemp(suffix='.pdf'); os.write(fd,b); os.close(fd)
        try: return subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True,timeout=90).stdout
        finally: os.remove(f)
    h=b.decode('utf-8','ignore'); h=re.sub(r'(?is)<(script|style).*?</\1>','',h); return re.sub('<[^>]+>','',h)
def site(code):
    q=('SELECT ?site WHERE { ?c p:P414 ?st . ?st ps:P414 wd:Q217475 ; pq:P249 "%s" . ?c wdt:P856 ?site . }'%code)
    try:
        d=json.loads(urllib.request.urlopen(urllib.request.Request('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q),headers={'User-Agent':UA,'Accept':'application/sparql-results+json'}),timeout=60).read())
        b=d['results']['bindings']; return b[0]['site']['value'] if b else None
    except Exception: return None
def dpat(d):   # 開示の日の書き方の候補
    return [d.strftime('%Y%m%d'),d.strftime('%Y/%m/%d'),d.strftime('%Y.%m.%d'),f'{d.year}/{d.month}/{d.day}',f'{d.year}.{d.month}.{d.day}',f'{d.year}年{d.month}月{d.day}日',d.strftime('%Y-%m-%d')]
URLS={}
if os.path.exists(OD+'/urls.csv'): URLS={r['code']:r['url'] for r in csv.DictReader(open(OD+'/urls.csv',encoding='utf-8'))}
done=set()
if os.path.exists(OD+'/docs.csv'): done={(r['code'],r['開示の時']) for r in csv.DictReader(open(OD+'/docs.csv',encoding='utf-8'))}
newf=not os.path.exists(OD+'/docs.csv'); W=csv.writer(open(OD+'/docs.csv','a',newline='',encoding='utf-8'))
if newf: W.writerow(['code','開示の時','種類','URL','資料の日付','字の数','状態'])
n=0
for r in csv.DictReader(open(IN,encoding='utf-8-sig')):
    code=r['code'][:4]; t=r['開示の時']; d=dt.datetime.strptime(t[:10],'%Y-%m-%d').date()
    if (code,t) in done: continue
    top=URLS.get(code) or site(code)
    if not top: W.writerow([code,t,'方針','','','','開けず（会社の URL が無い）']); W.writerow([code,t,'短信','','','','開けず（会社の URL が無い）']); continue
    if not allowed(top): W.writerow([code,t,'方針',top,'','','開けず（robots）']); W.writerow([code,t,'短信',top,'','','開けず（robots）']); continue
    dom=urllib.parse.urlparse(top).netloc.split('.')[-2:]
    def same(u): return urllib.parse.urlparse(u).netloc.split('.')[-2:]==dom
    seen=set(); found=[]; queue=[top]; pages=0
    IRK=r'IR|ir/|investor|投資家|株主|ライブラリ|library|news|ニュース|お知らせ|適時開示|disclosure|release|決算|tanshin|press'
    while queue and pages<40:
        u=queue.pop(0)
        if u in seen or not allowed(u): continue
        seen.add(u)
        try: b,ct=get(u); pages+=1
        except Exception: continue
        if 'html' not in ct.lower(): continue
        for x,tx in links(b.decode('utf-8','ignore'),u):
            if not same(x) and not x.lower().endswith('.pdf'): continue
            found.append((x,tx))
            if same(x) and re.search(IRK,x+tx,re.I) and x not in seen and not x.lower().endswith('.pdf'): queue.append(x)
    def pick(kw,maxday):
        best=None
        for x,tx in found:
            s=norm(tx+' '+urllib.parse.unquote(x))
            if not re.search(kw,s): continue
            s=s+' '+CTX.get(x,'')
            for k in range(0,200):
                dd=maxday-dt.timedelta(days=k)
                if any(p in s for p in dpat(dd)):
                    if best is None or k<best[2]: best=(x,dd,k)
                    break
        return best
    with open(f'{OD}/links_{code}.csv','w',newline='',encoding='utf-8') as lf:
        lw=csv.writer(lf); lw.writerow(['pages',pages]); [lw.writerow([x,tx,CTX.get(x,'')[-80:]]) for x,tx in found if re.search(r'配当|短信|決算|pdf',norm(tx+x),re.I)]
    for kind,kw,mx in (('方針',r'配当方針',d),('短信',r'決算短信',d)):
        p=pick(kw,mx)
        if not p: W.writerow([code,t,kind,top,'','',f'開けず（IR の頁 {pages} 枚で見つからない）']); continue
        x,dd,_=p
        try:
            if not allowed(x): raise ValueError('robots')
            b,ct=get(x); tx=text_of(b,ct,x)
            fn=f'{OD}/texts/{code}_{t[:10]}_{kind}.txt.gz'
            with gzip.open(fn,'wt',encoding='utf-8') as f: f.write(tx)
            W.writerow([code,t,kind,x,dd.isoformat(),len(tx),'ok']); n+=1
        except Exception as e: W.writerow([code,t,kind,x,dd.isoformat(),'',f'開けず（{type(e).__name__}）'])
print('字にした資料',n)

# 月次の頁を1日1回見て、前に無かった月次の資料だけを字にし、非公開の側（OD=priv/getsuji_daily）にだけ書く（まとめ役の頼み 12/3、設計 33 の 6節）。
# 入力 priv/getsuji_pages.csv（code,top,page,状態）。「見る」の行だけ読む。robots で断られた頁は「読まない」と書く。間は3秒。
# 新しいかどうかは、頁の中の月次の資料のリンクの並び（と HTML の表の行）で見る。頁全体のハッシュは使わない。
# 出力: docs.csv（code,頁を見た日時,見つけた日時,URL,種類,字の数,ハッシュ,状態）、texts/{code}_{日}_{n}.txt.gz、nums.csv（code,見つけた日時,URL,ラベル,月の並び,数の並び）
import csv,re,os,sys,time,gzip,hashlib,subprocess,tempfile,unicodedata,urllib.request,urllib.parse,urllib.robotparser,datetime as dt
sys.path.insert(0,os.path.dirname(__file__)); from getsuji import numbers_only
UA='Mozilla/5.0 (compatible; personal-research-bot)'
OD=os.environ.get('OUTDIR','priv/getsuji_daily'); os.makedirs(OD+'/texts',exist_ok=True)
JST=dt.timezone(dt.timedelta(hours=9)); now=lambda: dt.datetime.now(JST).strftime('%Y-%m-%d %H:%M')
NG=('release.tdnet.info','jpx.co.jp','xj-storage')
# Yahoo の資料置き場は robots.txt が 403（無い）。PLYさんの許し 12/3 16:47「取ってよい」で、月次の PDF を毎日取る（3秒おき）
YOK='finance-frontend-pc-dist.west.edge.storage-yahoo.jp'
MK=re.compile(r'月次|既存店|売上速報|営業速報|monthly|getsuji|sales|uriage|前年|月度|\d{4}[._-]?\d{1,2}',re.I)
def norm(s): return unicodedata.normalize('NFKC',s)
_rp={}
def allowed(u):
    if any(x in u for x in NG): return False
    if YOK in u: return True
    p=urllib.parse.urlparse(u); b=f'{p.scheme}://{p.netloc}'
    if b not in _rp:
        rp=urllib.robotparser.RobotFileParser()
        try: time.sleep(3); rp.parse(urllib.request.urlopen(urllib.request.Request(b+'/robots.txt',headers={'User-Agent':UA}),timeout=20).read().decode('utf-8','ignore').splitlines())
        except Exception: rp.parse([])
        _rp[b]=rp
    return _rp[b].can_fetch(UA,u)
def get(u):
    time.sleep(3); r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=40); return r.read(15_000_000),r.headers.get('Content-Type','')
def text_of(b,ct,u):
    if 'pdf' in ct.lower() or u.lower().split('?')[0].endswith('.pdf'):
        fd,f=tempfile.mkstemp(suffix='.pdf'); os.write(fd,b); os.close(fd)
        try: return subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True,timeout=90).stdout
        finally: os.remove(f)
    h=b.decode('utf-8','ignore'); h=re.sub(r'(?is)<(script|style).*?</\1>','',h); h=re.sub(r'(?i)</(tr|p|div|li|h\d)>','\n',h); h=re.sub(r'(?i)</t[dh]>','\t',h)
    return re.sub('<[^>]+>','',h)
seen={}
if os.path.exists(OD+'/docs.csv'):
    for r in csv.DictReader(open(OD+'/docs.csv',encoding='utf-8')): seen[(r['code'],r['URL'])]=r['ハッシュ']
new=not os.path.exists(OD+'/docs.csv')
D=csv.writer(open(OD+'/docs.csv','a',newline='',encoding='utf-8'))
if new: D.writerow(['code','頁を見た日時','見つけた日時','URL','種類','字の数','ハッシュ','状態','開示の日時','題'])
N=csv.writer(open(OD+'/nums.csv','a',newline='',encoding='utf-8'))
nn=nd=0
for r in csv.DictReader(open(os.environ.get('PAGES','priv/getsuji_pages.csv'),encoding='utf-8')):
    if r['状態']!='見る' or not r['page']: continue
    code,page=r['code'],r['page']; t0=now()
    if not allowed(page):
        if (code,'robots') not in seen: D.writerow([code,t0,'','','','','','読まない（robots）']); seen[(code,'robots')]='x'
        continue
    try: b,ct=get(page)
    except Exception as e: D.writerow([code,t0,'',page,'','','',f'頁が読めない {getattr(e,"code","")}']); continue
    h=b.decode('utf-8','ignore'); dom=urllib.parse.urlparse(page).netloc.split('.')[-2:]
    if 'finance.yahoo.co.jp/quote/' in page:   # Yahoo の適時開示の一覧（設計のスレッド 12/3）: 題に月次・月度・速報がある記事の PDF
        first=not any(k[0]==code for k in seen); got=0
        for art in h.split('<article')[1:]:
            ti=norm(re.sub(r'<[^>]+>|\s+',' ',(re.search(r'<h3[^>]*>(.*?)</h3>',art,re.S) or [None,''])[1])).strip()
            tm=(re.search(r'dateTime="([^"]+)"',art) or [None,''])[1]
            pu=(re.search(r'href="(https://finance-frontend-pc-dist[^"]+\.pdf)"',art) or [None,''])[1]
            if not pu or not re.search(r'月次|月度|速報',ti) or '訂正' in ti or (code,pu) in seen: continue
            if first and got>=3: break
            try:
                b2,c2=get(pu); tx=text_of(b2,c2,pu); hh=hashlib.sha1(b2).hexdigest()[:16]; t1=now()
                with gzip.open(f'{OD}/texts/{code}_{t1[:10]}_{hh}.txt.gz','wt',encoding='utf-8') as f: f.write(tx)
                D.writerow([code,t0,t1,pu,'pdf',len(tx),hh,'ok',tm,ti]); seen[(code,pu)]=hh; nd+=1; got+=1
                for lab,mon,nums,yr in numbers_only(tx): N.writerow([code,t1,pu,lab,mon,nums]); nn+=1
            except Exception as e: D.writerow([code,t0,'',pu,'pdf','','',f'読めない {getattr(e,"code","")}',tm,ti])
        continue
    lk=[]
    for m in re.finditer(r'<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',h,re.S|re.I):
        u=urllib.parse.urljoin(page,m.group(1)); t=norm(re.sub(r'<[^>]+>|\s+',' ',m.group(2)))
        if urllib.parse.urlparse(u).netloc.split('.')[-2:]!=dom: continue
        if (u.lower().split('?')[0].endswith('.pdf') or 'pdfviewer' in u) and MK.search(t+' '+urllib.parse.unquote(u)): lk.append(u)
    lk=list(dict.fromkeys(lk))[:40]
    # HTML の表そのものが月次の頁（PDF が無い形）: 表の行のハッシュで見る
    targets=[]
    if not lk:
        tx=text_of(b,ct,page); rows=[l for l in tx.splitlines() if re.search(r'既存店|全店|前年',l)]
        hh=hashlib.sha1('\n'.join(rows).encode()).hexdigest()[:16]
        if rows and seen.get((code,page))!=hh: targets.append((page,tx,hh,'html'))
    else:
        newl=[u for u in lk if (code,u) not in seen]
        if not any(k[0]==code for k in seen): newl=newl[:3]   # 初めての会社は上から3本だけ
        for u in newl[:6]:
            if not allowed(u): D.writerow([code,t0,'',u,'pdf','','','読まない（robots）']); seen[(code,u)]='x'; continue
            try: b2,c2=get(u); tx=text_of(b2,c2,u); targets.append((u,tx,hashlib.sha1(b2).hexdigest()[:16],'pdf'))
            except Exception as e: D.writerow([code,t0,'',u,'pdf','','',f'読めない {getattr(e,"code","")}'])
        # 年に1本の PDF を書き足す形: 一番上のリンクの中身が替わったかも見る
        if lk and (code,lk[0]) in seen and lk[0] not in newl and allowed(lk[0]):
            try:
                b2,c2=get(lk[0]); hh=hashlib.sha1(b2).hexdigest()[:16]
                if hh!=seen[(code,lk[0])]: targets.append((lk[0],text_of(b2,c2,lk[0]),hh,'pdf'))
            except Exception: pass
    for u,tx,hh,kind in targets:
        t1=now(); fn=f'{OD}/texts/{code}_{t1[:10]}_{hh}.txt.gz'
        with gzip.open(fn,'wt',encoding='utf-8') as f: f.write(tx)
        D.writerow([code,t0,t1,u,kind,len(tx),hh,'ok','','']); seen[(code,u)]=hh; nd+=1
        for lab,mon,nums,yr in numbers_only(tx): N.writerow([code,t1,u,lab,mon,nums]); nn+=1
print('新しい資料',nd,'数の行',nn)

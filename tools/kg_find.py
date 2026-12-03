# kg4 の見つける回（設計スレッドの 12 §8、PLYさんの許し 12/3 22:48「出してよい」）。Yahoo の会社ごとの開示の頁（/quote/<code>.T/disclosure、robots で可）を読み、
# 題を NFKC で揃えて印を付ける。KG_RE・読む会社・覚え（state.json）は非公開の側（priv/kg/）。公開の側に置くのは pub,code,mark だけ。標準出力は件数だけ。
import os,re,csv,json,html,time,unicodedata,datetime as dt,urllib.request,urllib.error
P='priv/kg'; PUB='kg'; os.makedirs(f'{P}/titles',exist_ok=True); os.makedirs(f'{P}/marks',exist_ok=True); os.makedirs(PUB,exist_ok=True)
KG=re.compile(open(f'{P}/kg_re.txt',encoding='utf-8').read().strip())
C=list(csv.DictReader(open(f'{P}/codes.csv',encoding='utf-8')))
# 月次の151社（gj_codes.csv）は PBR に関わらず読む。PBR の表に無い会社は足し、有る会社は gj=1 にする
if os.path.exists(f'{P}/gj_codes.csv'):
    G={r['code'] for r in csv.DictReader(open(f'{P}/gj_codes.csv',encoding='utf-8'))}
    for r in C:
        if r['code'] in G: r['gj']='1'
    C+= [{'code':c,'gj':'1'} for c in sorted(G-{r['code'] for r in C})]
SF=f'{P}/state.json'; S=json.load(open(SF)) if os.path.exists(SF) else {}
S.setdefault('last_run',''); S.setdefault('seen',{}); S.setdefault('sfx',{})
JST=dt.timezone(dt.timedelta(hours=9)); now=dt.datetime.now(JST); day=now.strftime('%Y%m%d'); nows=now.strftime('%Y-%m-%d %H:%M:%S')
if S.get('day')!=day: S['day']=day; S['done']=[]   # 朝の回で読み切れなければ、昼の回が同じ日の続きから読む
DONE=set(S['done'])
since0=(now-dt.timedelta(days=1)).strftime('%Y-%m-%d 00:00:00')   # 初めて読む会社だけ、昨日からの行に印
JP=re.compile(r'[぀-ヿ一-鿿]'); N=lambda s: re.sub(r'\s+','',unicodedata.normalize('NFKC',s))
GAP=float(os.environ.get('GAP','3'))
DL=time.time()+float(os.environ.get('MINUTES','95'))*60
ERR={}; T0=time.time(); FIRST=[]; NREAD=[0]
def get(u):
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r: return r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e:
            if e.code==404: return ''
            ERR[e.code]=ERR.get(e.code,0)+1
            if e.code==500 and not FIRST: FIRST.append((NREAD[0]+1,round((time.time()-T0)/60,1)))
        except Exception as e: ERR[type(e).__name__]=ERR.get(type(e).__name__,0)+1
        time.sleep(20*(t+1))
    return None
def rows(body):
    out=[]
    for a in body.split('<article')[1:]:
        m=re.search(r'__heading">(.*?)</h3>',a,re.S); tm=re.search(r'dateTime="([^"]+)"',a); pdf=re.search(r'href="([^"]+?\.pdf)"',a)
        if not m or not tm: continue
        ti=N(html.unescape(re.sub(r'<[^>]+>','',m.group(1))))
        if not JP.search(ti): continue
        pub=dt.datetime.fromisoformat(tm.group(1).replace('Z','+00:00')).astimezone(JST).strftime('%Y-%m-%d %H:%M:%S')
        out.append([pub,ti,os.path.basename(pdf.group(1))[:-4] if pdf else '',int('>TDnet<' in a)])
    return out
key=lambda x: x[2] or (x[0]+x[1])   # 資料の番号（PDF の名）。無い行は日時＋題
T=[]; M=set(); bad=0; n=0; miss=0; over=0; nf=[]
for r in C:
    if time.time()>DL: break
    c=r['code']
    if c in DONE: continue
    NREAD[0]+=1
    seen=set(S['seen'].get(c,[])); got=[]
    sx=S['sfx'].get(c,'T')
    b=get(f'https://finance.yahoo.co.jp/quote/{c}.{sx}/disclosure'); time.sleep(GAP)
    if b=='':   # .T に無い会社（名証・札証・福証だけ）: .N .S .F の順に試す
        for sx in ('T','N','S','F'):
            b=get(f'https://finance.yahoo.co.jp/quote/{c}.{sx}/disclosure'); time.sleep(GAP)
            if b: S['sfx'][c]=sx; break
        if b=='': nf.append(c); n+=1; bad=0; DONE.add(c); continue
    for pg in range(1,6):
        if pg>1: b=get(f'https://finance.yahoo.co.jp/quote/{c}.{sx}/disclosure?page={pg}'); time.sleep(GAP)
        if b is None: break
        rs=rows(b); got+=rs
        if not seen or not rs or any(key(x) in seen for x in rs): break   # あふれ: 1頁が全部初めて見る番号の時だけ次の頁へ
        over+=1
    if b is None and not got:
        bad+=1; miss+=1
        if bad>=3:   # 3社続けて読めない: 5分休んで続ける。3回目でやめる
            pause=locals().get('pause',0)+1
            if pause>=3: break
            time.sleep(900); bad=0
        continue
    bad=0; n+=1
    for pub,ti,doc,td in got:
        T.append([pub,c,ti,doc,td])
        if '訂正' in ti: continue
        if seen and key([pub,ti,doc]) in seen: continue
        if not seen and pub<=since0: continue   # 遅れて載った行も元の開示の日時のまま pub に書く
        if KG.search(ti): M.add((pub,c,'kg'))
        if r.get('gj')=='1' and '月次' in ti: M.add((pub,c,'gj'))
    if got: S['seen'][c]=sorted(seen|{key(x) for x in got})[-300:]
    DONE.add(c)
def merge(fn,head,new):
    old=[]
    if os.path.exists(fn): old=[tuple(x) for x in list(csv.reader(open(fn,encoding='utf-8')))[1:]]
    allr=sorted(set(old)|{tuple(map(str,x)) for x in new})
    with open(fn,'w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow(head); w.writerows(allr)
    return allr
T=merge(f'{P}/titles/{day}.csv',['pub','code','title','doc','tdnet'],T)
M=merge(f'{P}/marks/{day}.csv',['pub','code','mark'],M)
rows_=list(csv.reader(open(f'{P}/marks/{day}.csv',encoding='utf-8')))
ok=rows_[0]==['pub','code','mark'] and all(len(x)==3 and x[2] in ('kg','gj') and re.fullmatch(r'\d{3}[0-9A-Z]',x[1]) and re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d',x[0]) for x in rows_[1:])
if not ok: print('欄が決めと違うので公開へ写さない'); raise SystemExit(1)
for fn in (f'{PUB}/marks_{day}.csv',f'{PUB}/marks_latest.csv'):
    with open(fn,'w',newline='',encoding='utf-8') as f: csv.writer(f).writerows(rows_)
S['done']=sorted(DONE); full=len(DONE)>=len(C)*0.9
if full: S['last_run']=nows   # 9割を読めた回だけ「前の回」として覚える
json.dump(S,open(SF,'w'),ensure_ascii=False)
print('この回で読んだ社',n,'今日の済',len(DONE),'/',len(C),'500の数',ERR.get(500,0),'読めず',miss,'あふれ',over,'題',len(T),'印',len(M))
print('読めなかった時の型',ERR,'間',GAP,'秒')
print('最初の500',f'{FIRST[0][0]}社目・始めて{FIRST[0][1]}分' if FIRST else 'なし')
print('どの市場でも頁が無い会社',len(nf),' '.join(nf))
if not full: raise SystemExit(3)

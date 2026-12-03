# kg4 の見つける回（設計スレッドの 12 §8、PLYさんの許し 12/3 22:48「出してよい」）。Yahoo の会社ごとの開示の頁（/quote/<code>.T/disclosure、robots で可）を読み、
# 題を NFKC で揃えて印を付ける。KG_RE・読む会社・覚え（state.json）は非公開の側（priv/kg/）。公開の側に置くのは pub,code,mark だけ。標準出力は件数だけ。
import os,re,csv,json,html,time,unicodedata,datetime as dt,urllib.request,urllib.error
P='priv/kg'; PUB='kg'; os.makedirs(f'{P}/titles',exist_ok=True); os.makedirs(f'{P}/marks',exist_ok=True); os.makedirs(PUB,exist_ok=True)
KG=re.compile(open(f'{P}/kg_re.txt',encoding='utf-8').read().strip())
C=list(csv.DictReader(open(f'{P}/codes.csv',encoding='utf-8')))
SF=f'{P}/state.json'; S=json.load(open(SF)) if os.path.exists(SF) else {'last_run':'','newest':{}}
JST=dt.timezone(dt.timedelta(hours=9)); now=dt.datetime.now(JST); day=now.strftime('%Y%m%d'); nows=now.strftime('%Y-%m-%d %H:%M:%S')
since=S['last_run'] or (now-dt.timedelta(days=1)).strftime('%Y-%m-%d 00:00:00')   # 前の回の後から今まで（最初の回だけ昨日から）
JP=re.compile(r'[぀-ヿ一-鿿]'); N=lambda s: re.sub(r'\s+','',unicodedata.normalize('NFKC',s))
DL=time.time()+float(os.environ.get('MINUTES','95'))*60
def get(u):
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as r: return r.read().decode('utf-8','ignore')
        except urllib.error.HTTPError as e:
            if e.code==404: return ''
        except Exception: pass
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
T=[]; M=set(); bad=0; n=0; miss=0; over=0
for r in C:
    if time.time()>DL: break
    c=r['code']; old=S['newest'].get(c,''); got=[]
    for pg in range(1,6):
        b=get(f'https://finance.yahoo.co.jp/quote/{c}.T/disclosure'+('' if pg==1 else f'?page={pg}')); time.sleep(1)
        if b is None: break
        rs=rows(b); got+=rs
        if not old or not rs or min(x[0] for x in rs)<=old: break   # あふれ: 1頁が全部前の一番新しい行より新しい時だけ次の頁へ
        over+=1
    if b is None and not got:
        bad+=1; miss+=1
        if bad>=3: break
        continue
    bad=0; n+=1
    for pub,ti,doc,td in got:
        T.append([pub,c,ti,doc,td])
        if pub<=since or '訂正' in ti: continue
        if KG.search(ti): M.add((pub,c,'kg'))
        if r.get('gj')=='1' and '月次' in ti: M.add((pub,c,'gj'))
    if got: S['newest'][c]=max(old,max(x[0] for x in got))
M=sorted(M)
with open(f'{P}/titles/{day}.csv','w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow(['pub','code','title','doc','tdnet']); w.writerows(T)
with open(f'{P}/marks/{day}.csv','w',newline='',encoding='utf-8') as f: w=csv.writer(f); w.writerow(['pub','code','mark']); w.writerows(M)
rows_=list(csv.reader(open(f'{P}/marks/{day}.csv',encoding='utf-8')))
ok=rows_[0]==['pub','code','mark'] and all(len(x)==3 and x[2] in ('kg','gj') and re.fullmatch(r'\d{3}[0-9A-Z]',x[1]) and re.fullmatch(r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d',x[0]) for x in rows_[1:])
if not ok: print('欄が決めと違うので公開へ写さない'); raise SystemExit(1)
for fn in (f'{PUB}/marks_{day}.csv',f'{PUB}/marks_latest.csv'):
    with open(fn,'w',newline='',encoding='utf-8') as f: csv.writer(f).writerows(rows_)
full=n>=len(C)*0.9
if full: S['last_run']=nows   # 9割を読めた回だけ「前の回」として覚える
json.dump(S,open(SF,'w'),ensure_ascii=False)
print('読んだ社',n,'/',len(C),'読めず',miss,'あふれ',over,'題',len(T),'印',len(M))
if not full: raise SystemExit(3)

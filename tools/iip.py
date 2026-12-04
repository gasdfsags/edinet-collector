# H10: 経産省 鉱工業指数（業種別・月次・原指数の出荷と在庫、ウエイト）を基準ごとに取る。先に robots.txt と利用規約を見る。
# 出力は非公開の側 OUTDIR/<基準>/ に元のまま。一覧 list.csv（基準,取った日時,URL,ファイル名,大きさ）。標準出力は件数だけ。
import os,re,csv,time,datetime as dt,urllib.request,urllib.robotparser,urllib.parse
OUT=os.environ.get('OUTDIR','priv/iip'); os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (compatible; data-collector; slow)'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=120) as r: return r.read()
if os.environ.get('PROBE','')=='GPIF':
    # 12/4 23:20 H33 替え（調査方針のレビュー 54 足し2）: GPIF の「保有全銘柄」を年度ごとに。robots.txt は 404（無い）、利用規約は私的使用の複製を認め、機械で取る事の断りは無い（12/4 確かめ）。間は 5秒。元のまま年度ごとのフォルダへ。
    O=f'{OUT}/../gpif'; os.makedirs(O,exist_ok=True); L=[]
    pages=[(str(y),f'https://www.gpif.go.jp/operation/state/{y}.html') for y in range(2013,2025)]+[('2025','https://www.gpif.go.jp/operation/last-years-results.html')]
    for fy,u in pages:
        try: h=get(u).decode('utf-8','replace')
        except Exception as e: L.append([fy,u,'','','頁を読めない '+str(getattr(e,'code',''))]); print(fy,'頁を読めない'); time.sleep(5); continue
        os.makedirs(f'{O}/{fy}',exist_ok=True); open(f'{O}/{fy}/_頁.html','w').write(h)
        for m in re.finditer(r'href="([^"]+)"[^>]*>([^<]{0,80})',h):
            l,tx=m.group(1),m.group(2)
            if '保有' not in tx or '銘柄' not in tx: continue
            l=urllib.parse.urljoin(u,l); fn=l.split('/')[-1]
            time.sleep(5)
            try:
                with urllib.request.urlopen(urllib.request.Request(l,headers={'User-Agent':UA}),timeout=120) as r: b=r.read(); lm=r.headers.get('Last-Modified','')
                open(f'{O}/{fy}/{fn}','wb').write(b); L.append([fy,l,tx.strip(),lm,len(b)]); print(fy,fn,len(b))
            except Exception as e: L.append([fy,l,tx.strip(),'','失敗 '+str(getattr(e,'code',''))]); print(fy,fn,'失敗')
        time.sleep(5)
    with open(f'{O}/list.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['年度','URL','リンクの字','Last-Modified','大きさ']); w.writerows(L)
    raise SystemExit
if os.environ.get('PROBE','').startswith('GET '):
    # 12/3: 経産省の robots.txt が 403 なので、同じ表を e-Stat（robots で可）から取る。入力 'GET 基準|名|URL ...'
    rr=urllib.robotparser.RobotFileParser(); rr.parse(get('https://www.e-stat.go.jp/robots.txt').decode('utf-8','replace').splitlines())
    L=[]
    for it in os.environ['PROBE'].split()[1:]:
        k,nm,u=it.split('|',2)
        if not rr.can_fetch(UA,u): print(k,nm,'robots で不可'); continue
        os.makedirs(f'{OUT}/{k}',exist_ok=True)
        try: b=get(u); fn=f'{nm}.xlsx' if b[:2]==b'PK' else f'{nm}.bin'; open(f'{OUT}/{k}/{fn}','wb').write(b); L.append([k,dt.datetime.utcnow().isoformat(timespec='seconds')+'Z',u,f'{k}/{fn}',len(b)]); print(k,nm,'取った',len(b))
        except Exception as e: L.append([k,'',u,nm,'失敗 '+str(getattr(e,'code',''))]); print(k,nm,'失敗')
        time.sleep(3)
    new=not os.path.exists(f'{OUT}/list.csv')
    with open(f'{OUT}/list.csv','a',newline='',encoding='utf-8') as f:
        w=csv.writer(f); new and w.writerow(['基準','取った日時UTC','元のURL','ファイル','大きさ']); w.writerows(L)
    raise SystemExit
if os.environ.get('PROBE'):
    # 12/3: www.meti.go.jp が robots.txt から 403。他の入口（e-Stat）を見るだけ。中身は非公開の側
    US=os.environ['PROBE'].split() if os.environ['PROBE']!='1' else ['https://www.meti.go.jp/robots.txt']
    for i,u in enumerate(US):
        if 'e-stat' in u and not urllib.robotparser.RobotFileParser and False: pass
        try: b=get(u); open(f"{OUT}/probe_{i}.html",'wb').write(b); print('読めた',i,len(b))
        except Exception as e: print('読めない',i,getattr(e,'code',''))
        time.sleep(5)
    raise SystemExit
rp=urllib.robotparser.RobotFileParser(); rb=get('https://www.meti.go.jp/robots.txt').decode('utf-8','replace'); rp.parse(rb.splitlines())
open(f'{OUT}/robots.txt','w').write(rb)
try:
    t=get('https://www.meti.go.jp/main/rules.html').decode('utf-8','replace'); open(f'{OUT}/rules.html','w').write(t)
    print('利用規約: 政府標準利用規約の字', '政府標準利用規約' in t, '出典' in t)
except Exception as e: print('利用規約を読めない', getattr(e,'code',''))
PAGES={'b2020':'https://www.meti.go.jp/statistics/tyo/iip/b2020_result-2.html',
       'b2015':'https://www.meti.go.jp/statistics/tyo/iip/b2015_result-2.html',
       'b2010':'https://www.meti.go.jp/statistics/tyo/iip/b2010_result-2.html'}
rows=[]
for k,u in PAGES.items():
    if not rp.can_fetch(UA,u): print(k,'robots で不可'); continue
    try: h=get(u).decode('utf-8','replace')
    except Exception as e: print(k,'入口を読めない',getattr(e,'code','')); continue
    os.makedirs(f'{OUT}/{k}',exist_ok=True); open(f'{OUT}/{k}/_入口.html','w').write(h)
    links=sorted({urllib.parse.urljoin(u,m) for m in re.findall(r'href="([^"]+\.(?:xlsx?|csv|zip))"',h,re.I)})
    print(k,'表の数',len(links))
    for l in links:
        if not rp.can_fetch(UA,l): continue
        fn=re.sub(r'[^\w.\-]','_',urllib.parse.urlparse(l).path.split('/')[-1])
        try:
            b=get(l); open(f'{OUT}/{k}/{fn}','wb').write(b)
            rows.append([k,dt.datetime.utcnow().isoformat(timespec='seconds')+'Z',l,fn,len(b)])
        except Exception as e: rows.append([k,'',l,fn,'失敗 '+str(getattr(e,'code',''))])
        time.sleep(3)
with open(f'{OUT}/list.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['基準','取った日時UTC','URL','ファイル名','大きさ']); w.writerows(rows)
print('取った',sum(1 for r in rows if r[1]),'失敗',sum(1 for r in rows if not r[1]))

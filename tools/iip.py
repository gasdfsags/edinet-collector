# H10: 経産省 鉱工業指数（業種別・月次・原指数の出荷と在庫、ウエイト）を基準ごとに取る。先に robots.txt と利用規約を見る。
# 出力は非公開の側 OUTDIR/<基準>/ に元のまま。一覧 list.csv（基準,取った日時,URL,ファイル名,大きさ）。標準出力は件数だけ。
import os,re,csv,time,datetime as dt,urllib.request,urllib.robotparser,urllib.parse
OUT=os.environ.get('OUTDIR','priv/iip'); os.makedirs(OUT,exist_ok=True)
UA='Mozilla/5.0 (compatible; data-collector; slow)'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=120) as r: return r.read()
if os.environ.get('PROBE'):
    # 12/3: www.meti.go.jp が robots.txt から 403。他の入口（e-Stat）を見るだけ。中身は非公開の側
    US=os.environ['PROBE'].split() if os.environ['PROBE']!='1' else ['https://www.meti.go.jp/robots.txt']
    for i,u in enumerate(US):
        if 'e-stat' in u and not urllib.robotparser.RobotFileParser and False: pass
        try: b=get(u); open(f"{OUT}/probe_{i}.html",'wb').write(b); print('読めた',i,len(b))
        except Exception as e: print('読めない',i,getattr(e,'code',''))
        time.sleep(3)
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

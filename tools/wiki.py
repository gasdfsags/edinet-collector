# H14: 日本語版ウィキペディアの会社の記事の閲覧数（人の閲覧だけ）。非公開の側 priv/wiki/ に月ごとの数だけを置く。標準出力は件数だけ。
# 名乗りは道具の名だけ。1回ずつ1秒あける。MODE=probe（robots と決まりを見る）/ map（証券コード→記事）/ views（閲覧数）
import os,re,csv,json,time,gzip,statistics,datetime as dt,urllib.request,urllib.parse,urllib.robotparser,collections
OUT='priv/wiki'; os.makedirs(OUT,exist_ok=True); MODE=os.environ.get('MODE','probe')
UA='h14-pageviews-collector/1.0 (low-rate research tool; 1 request per second)'
def get(u,accept='application/json'):
    req=urllib.request.Request(u,headers={'User-Agent':UA,'Accept':accept,'Api-User-Agent':UA})
    with urllib.request.urlopen(req,timeout=60) as r: return r.read()
def robots(host):
    rp=urllib.robotparser.RobotFileParser()
    try: rp.parse(get(f'https://{host}/robots.txt','text/plain').decode('utf-8','replace').splitlines()); return rp
    except Exception as e: print(host,'robots を読めない',getattr(e,'code','')); return None
PV='https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/ja.wikipedia/all-access/user/'
if MODE=='probe':
    for h,path in [('wikimedia.org','/api/rest_v1/metrics/pageviews/per-article/ja.wikipedia/all-access/user/X/daily/2016010100/2016010200'),('query.wikidata.org','/sparql?query=x'),('ja.wikipedia.org','/w/api.php?action=query')]:
        rp=robots(h); print(h,'robots で可' if rp and rp.can_fetch(UA,'https://'+h+path) else '不可または読めない')
    for u,k in [('https://wikimedia.org/api/rest_v1/','Terms'),('https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy','User-Agent')]:
        try: b=get(u,'text/html').decode('utf-8','replace'); open(f"{OUT}/probe_{k}.html",'w').write(b); print(k,'読めた',len(b))
        except Exception as e: print(k,'読めない',getattr(e,'code',''))
        time.sleep(1)
    raise SystemExit
if MODE=='map':
    q='''SELECT ?t ?a WHERE { ?i p:P414 ?s. ?s ps:P414 wd:Q217475; pq:P249 ?t. ?a schema:about ?i; schema:isPartOf <https://ja.wikipedia.org/>. }'''
    b=get('https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q),'application/sparql-results+json')
    rows=json.loads(b)['results']['bindings']; m=collections.defaultdict(set)
    for r in rows:
        t=r['t']['value'].strip().upper()
        if re.fullmatch(r'\d{3}[0-9A-Z]',t): m[t].add(urllib.parse.unquote(r['a']['value'].rsplit('/',1)[1]))
    with open(f'{OUT}/map.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['code','title','n'])
        for c,s in sorted(m.items()): w.writerow([c,sorted(s)[0],len(s)])
    print('証券コードの数',len(m),'記事が2つ以上',sum(1 for s in m.values() if len(s)>1)); raise SystemExit
if MODE=='views':
    M=list(csv.DictReader(open(f'{OUT}/map.csv',encoding='utf-8')))
    done=set()
    if os.path.exists(f'{OUT}/monthly.csv'): done={r[0] for r in csv.reader(open(f'{OUT}/monthly.csv',encoding='utf-8'))}
    DL=time.time()+float(os.environ.get('MINUTES','150'))*60; n=0; bad=0; nf=0
    end=(dt.date.today().replace(day=1)-dt.timedelta(days=1)).strftime('%Y%m%d')
    f=open(f'{OUT}/monthly.csv','a',newline='',encoding='utf-8'); w=csv.writer(f)
    for r in M:
        if r['code'] in done: continue
        if time.time()>DL: break
        u=PV+urllib.parse.quote(r['title'].replace(' ','_'),safe='')+f'/daily/2015070100/{end}00'
        try: items=json.loads(get(u))['items']
        except urllib.error.HTTPError as e:
            if e.code==404: items=[]; nf+=1
            else:
                bad+=1; time.sleep(5)
                if bad>20: break
                continue
        except Exception:
            bad+=1; time.sleep(5)
            if bad>20: break
            continue
        time.sleep(1); n+=1
        d={x['timestamp'][:8]:x['views'] for x in items}
        day=dt.date(2015,7,1); last=dt.datetime.strptime(end,'%Y%m%d').date(); mon=collections.defaultdict(list)
        while day<=last: mon[day.strftime('%Y-%m')].append(d.get(day.strftime('%Y%m%d'),0)); day+=dt.timedelta(days=1)
        for k,v in mon.items(): w.writerow([r['code'],k,statistics.median(v),sum(v),len(v)])
        f.flush()
    f.close(); print('読んだ記事',n,'閲覧数なし',nf,'失敗',bad,'残り',len(M)-len(done)-n)

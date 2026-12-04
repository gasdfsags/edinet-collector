# H14: 日本語版ウィキペディアの会社の記事の閲覧数（人の閲覧だけ）。非公開の側 priv/wiki/ に月ごとの数だけを置く。標準出力は件数だけ。
# 名乗りは道具の名だけ。1回ずつ1秒あける。MODE=probe（robots と決まりを見る）/ map（証券コード→記事）/ views（閲覧数）
import os,re,csv,json,time,gzip,urllib.error,datetime as dt,urllib.request,urllib.parse,urllib.robotparser,collections
OUT='priv/wiki'; os.makedirs(OUT,exist_ok=True); MODE=os.environ.get('MODE','probe')
UA='h14-pageviews-collector/1.0 (low-rate research tool; 1 request per second)'
def get(u,accept='application/json'):
    req=urllib.request.Request(u,headers={'User-Agent':UA,'Accept':accept,'Api-User-Agent':UA})
    with urllib.request.urlopen(req,timeout=60) as r: return r.read()
def robots(host):
    rp=urllib.robotparser.RobotFileParser()
    try: rp.parse(get(f'https://{host}/robots.txt','text/plain').decode('utf-8','replace').splitlines()); return rp
    except Exception as e: print(host,'robots を読めない',getattr(e,'code','')); return None
ERR={}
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
    # 12/4: query.wikidata.org は robots で /sparql が不可、ja.wikipedia.org は /w/・/api/・/wiki/Special: が不可。
    # 記事の頁（/wiki/<名>、robots で可）を会社の名で開き、頁の中に「東証…<コード>」がある時だけ結び付ける。転送は頁の canonical で追う。
    import unicodedata,html as H
    rp=robots('ja.wikipedia.org')
    N=list(csv.DictReader(open(f'{OUT}/names.csv',encoding='utf-8')))
    done=set()
    if os.path.exists(f'{OUT}/map.csv'): done={r['code'] for r in csv.DictReader(open(f'{OUT}/map.csv',encoding='utf-8'))}
    new=not os.path.exists(f'{OUT}/map.csv'); f=open(f'{OUT}/map.csv','a',newline='',encoding='utf-8'); w=csv.writer(f)
    if new: w.writerow(['code','title','how'])
    DL=time.time()+float(os.environ.get('MINUTES','150'))*60; n=0; hit=0; amb=0; bad=0
    for r in N:
        c=r['code']
        if c in done: continue
        if time.time()>DL: break
        nm=unicodedata.normalize('NFKC',r['名前'])
        base=re.sub(r'\((株|有|同|合)\)|株式会社|有限会社|合同会社','',nm).strip()
        got=None; how=''
        for cand in (base,base+'_(企業)',base+'_(会社)'):
            u='https://ja.wikipedia.org/wiki/'+urllib.parse.quote(cand.replace(' ','_'))
            if not rp or not rp.can_fetch(UA,u): continue
            try: h=get(u,'text/html').decode('utf-8','replace')
            except urllib.error.HTTPError as e:
                time.sleep(1)
                if e.code==404: continue
                bad+=1; continue
            except Exception: bad+=1; time.sleep(5); continue
            time.sleep(1)
            if 'id="disambigbox"' in h or 'Category:曖昧さ回避' in h: amb+=1; continue
            body=re.sub(r'<[^>]+>',' ',h); body=re.sub(r'\s+',' ',H.unescape(body))
            if re.search(r'(東証|名証|札証|福証|東京証券取引所|JASDAQ|マザーズ|グロース|スタンダード|プライム)[^0-9]{0,40}'+re.escape(c)+r'(?![0-9])',body):
                m=re.search(r'<link rel="canonical" href="https://ja.wikipedia.org/wiki/([^"]+)"',h)
                got=urllib.parse.unquote(m.group(1)) if m else cand; how=cand; break
        n+=1
        w.writerow([c,got or '',how]); f.flush()
        if os.environ.get('DEBUG') and not got: print('結び付かない',c)
        if got: hit+=1
        if bad>30: break
    f.close(); print('見た会社',n,'記事が結び付いた',hit,'あいまいさ回避',amb,'失敗',bad); raise SystemExit

if MODE=='official':
    # 12/4 H21（方針のレビュー 43 の1）: 記事の頁（/wiki/<名>）から wgWikibaseItemId を取り、ウィキデータの /wiki/Q番号 の頁（robots で可）から
    # 公式ウェブサイト（P856）を取る。1つのホストごとに5秒あけ、2つのホストを交互に読む。priv/wiki/official.csv（code,title,qid,url）。
    import html as H
    rj=robots('ja.wikipedia.org'); time.sleep(5); rw=robots('www.wikidata.org')
    M=[r for r in csv.DictReader(open(f'{OUT}/map.csv',encoding='utf-8')) if r['title']]
    done=set()
    if os.path.exists(f'{OUT}/official.csv'): done={r['code'] for r in csv.DictReader(open(f'{OUT}/official.csv',encoding='utf-8'))}
    new=not os.path.exists(f'{OUT}/official.csv'); f=open(f'{OUT}/official.csv','a',newline='',encoding='utf-8'); w=csv.writer(f)
    if new: w.writerow(['code','title','qid','url'])
    DL=time.time()+float(os.environ.get('MINUTES','150'))*60; n=0; got=0; bad=0; last={'j':0,'w':0}
    def wait(h):
        d=5-(time.time()-last[h])
        if d>0: time.sleep(d)
        last[h]=time.time()
    for r in M:
        if r['code'] in done: continue
        if time.time()>DL: break
        u='https://ja.wikipedia.org/wiki/'+urllib.parse.quote(r['title'])
        if not (rj and rj.can_fetch(UA,u)): continue
        wait('j')
        try: b=get(u,'text/html').decode('utf-8','replace')
        except urllib.error.HTTPError as e:
            ERR[e.code]=ERR.get(e.code,0)+1
            if e.code in (403,429): print('止める',e.code); break
            bad+=1; continue
        except Exception: bad+=1; continue
        m=re.search(r'"wgWikibaseItemId":"(Q\d+)"',b); q=m.group(1) if m else ''; url=''
        if q:
            u2='https://www.wikidata.org/wiki/'+q
            if rw and rw.can_fetch(UA,u2):
                wait('w')
                try:
                    b2=get(u2,'text/html').decode('utf-8','replace')
                    j=b2.find('id="P856"')
                    if j>=0:
                        mm=re.search(r'href="(https?://[^"]+)"',b2[j:j+6000]); url=H.unescape(mm.group(1)) if mm else ''
                except urllib.error.HTTPError as e:
                    ERR[e.code]=ERR.get(e.code,0)+1
                    if e.code in (403,429): print('止める',e.code); break
                except Exception: bad+=1
        w.writerow([r['code'],r['title'],q,url]); f.flush(); n+=1; got+=bool(url)
    left=sum(1 for r in M if r['code'] not in done)-n
    print('読んだ記事',n,'公式の URL が有る',got,'失敗',bad,'失敗の型',ERR,'残り',left)
    raise SystemExit

if MODE=='views':
    M=[r for r in csv.DictReader(open(f'{OUT}/map.csv',encoding='utf-8')) if r['title']]
    done=set()
    if os.path.exists(f'{OUT}/daily.csv.gz'): done={l.split(',',1)[0] for l in gzip.open(f'{OUT}/daily.csv.gz','rt',encoding='utf-8')}
    DL=time.time()+float(os.environ.get('MINUTES','150'))*60; n=0; bad=0; nf=0
    end=(dt.date.today().replace(day=1)-dt.timedelta(days=1)).strftime('%Y%m%d')
    f=gzip.open(f'{OUT}/daily.csv.gz','at',encoding='utf-8')   # 1行1社: code,記事,最初の日,日ごとの閲覧数（空白で区切る、行の無い日は 0）
    for r in M:
        if r['code'] in done: continue
        if time.time()>DL: break
        u=PV+urllib.parse.quote(r['title'].replace(' ','_'),safe='')+f'/daily/2015070100/{end}00'
        try: items=json.loads(get(u))['items']
        except urllib.error.HTTPError as e:
            if e.code==404: items=[]; nf+=1
            elif e.code==429:   # 速すぎる: 言われた時間（無ければ90秒）休んで、同じ記事は次の回でやり直す
                ERR[429]=ERR.get(429,0)+1; time.sleep(max(90,int(e.headers.get('Retry-After') or 0)))
                if ERR[429]>60: break
                continue
            else:
                bad+=1; ERR[e.code]=ERR.get(e.code,0)+1; time.sleep(5)
                if bad>20: break
                continue
        except Exception as e:
            bad+=1; ERR[type(e).__name__]=ERR.get(type(e).__name__,0)+1; time.sleep(5)
            if bad>20: break
            continue
        time.sleep(float(os.environ.get('GAP','5'))); n+=1
        d={x['timestamp'][:8]:x['views'] for x in items}
        day=dt.date(2015,7,1); last=dt.datetime.strptime(end,'%Y%m%d').date(); v=[]
        while day<=last: v.append(str(d.get(day.strftime('%Y%m%d'),0))); day+=dt.timedelta(days=1)
        f.write(f"{r['code']},{r['title'].replace(',','，')},20150701,{' '.join(v)}\n")
    f.close(); print('失敗の型',ERR); print('読んだ記事',n,'閲覧数なし',nf,'失敗',bad,'残り',len(M)-len(done)-n)

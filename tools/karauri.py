# karauri.net の銘柄の頁（機関の空売り残高）を1本ずつ読む。4.5秒あける。止まる合図で止まる。中身は非公開側だけ。
import os,re,sys,time,csv,json,html,socket,urllib.request,urllib.error,urllib.robotparser
socket.setdefaulttimeout(30)
UA='karauri-reader/1.0 (low-rate research tool)'
P='priv/karauri'; os.makedirs(P,exist_ok=True)
GAP=4.5; END=time.time()+float(os.environ.get('MINUTES','150'))*60
codes=[r['code'] for r in csv.DictReader(open('priv/wiki/names.csv',encoding='utf-8'))]
st_p=f'{P}/state.json'; st=json.load(open(st_p)) if os.path.exists(st_p) else {'done':{}}
SLOW=[]
def get(u):
    global GAP
    t=time.time(); req=urllib.request.Request(u,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=30) as r: b=r.read().decode('utf-8','replace')
    SLOW.append(time.time()-t); del SLOW[:-5]
    if GAP<10 and len(SLOW)==5 and min(SLOW)>10: GAP=10; print('応答が遅いので間を10秒に',flush=True)
    return b
print('始め',len(codes),'済み',len(st['done']),flush=True)
rp=urllib.robotparser.RobotFileParser(); rp.parse(get('https://karauri.net/robots.txt').splitlines()); time.sleep(GAP)
print('robots 読めた',flush=True)
STOP=('captcha','アクセスが集中','アクセス制限','お控え','やめて','禁止しています','too many requests')
def get(u):
    req=urllib.request.Request(u,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=30) as r: return r.read().decode('utf-8','replace')
def rows(h):
    out=[]
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',h,flags=re.S):
        td=[' '.join(html.unescape(re.sub(r'<[^>]+>',' ',x)).split()) for x in re.findall(r'<td[^>]*>(.*?)</td>',tr,flags=re.S)]
        if td and re.match(r'20\d\d/\d\d/\d\d$',td[0]):
            m=re.search(r'[?&](?:amp;)?f=(\d+)',tr)
            out.append(td[:7]+['']*(7-len(td[:7]))+[m.group(1) if m else ''])
    return out
n=err=0; stop=''
for c in codes:
    if c in st['done']: continue
    if time.time()>END: break
    u=f'https://karauri.net/{c}/'
    if not rp.can_fetch(UA,u): st['done'][c]='robots'; continue
    try: h=get(u)
    except urllib.error.HTTPError as e:
        if e.code==404: st['done'][c]='404'; time.sleep(GAP); continue
        if e.code in (403,429,503): stop=f'HTTP {e.code}'; break
        err+=1; time.sleep(30)
        if err>20: stop='誤り20超'; break
        continue
    except Exception: 
        err+=1; time.sleep(30)
        if err>20: stop='誤り20超'; break
        continue
    low=h.lower()
    if any(w in low for w in STOP) and '空売り' not in h[:3000]: stop='止まる合図の文'; break
    rs=rows(h); seen={tuple(r) for r in rs}; back=0
    while len(rows(h))>=100 and time.time()<END:
        if st.get('extra',0)>=15000: stop='足して読む頁が1万5千に届いた'; break  # 上限 1万5千（方針のレビュー 12/4 9:48）
        old=min(r[0] for r in rs).replace('/','-')
        time.sleep(GAP)
        try: h=get(f'https://karauri.net/{c}/?date={old}')
        except urllib.error.HTTPError as e:
            if e.code in (403,429,503): stop=f'HTTP {e.code}'
            break
        except Exception: err+=1; break
        st['extra']=st.get('extra',0)+1; back+=1
        new=[r for r in rows(h) if tuple(r) not in seen]
        if not new:
            import datetime as D
            d=D.date.fromisoformat(old)-D.timedelta(days=1)
            if back>200: break
            # 同じ日に100行を越す時は1日前から
            try: time.sleep(GAP); h=get(f'https://karauri.net/{c}/?date={d}'); st['extra']+=1; back+=1
            except Exception: break
            new=[r for r in rows(h) if tuple(r) not in seen]
            if not new: break
        rs+=new; seen.update(tuple(r) for r in new)
    if stop: break
    if len(rows(h))>=100 and time.time()>=END: break  # 途中までの会社は済みにしない
    st.setdefault('back',{})[c]=back
    os.makedirs(f'{P}/rows',exist_ok=True)
    with open(f'{P}/rows/{c}.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['計算日','空売り者','残高割合','増減率','残高数量','増減量','備考','f']); w.writerows(rs)
    st['done'][c]=len(rs); n+=1
    if n%100==0: print('途中',n,flush=True); json.dump(st,open(st_p,'w'),ensure_ascii=False)
    if n<=2: open(f'{P}/sample_{c}.html','w',encoding='utf-8').write(h)
    time.sleep(GAP)
json.dump(st,open(st_p,'w'),ensure_ascii=False)
left=sum(1 for c in codes if c not in st['done'])
print('1万を越えた' if st.get('extra',0)>=10000 else '', '足して読んだ頁',st.get('extra',0),'読んだ',n,'誤り',err,'済み',len(st['done']),'残り',left,'止まった理由',stop or 'なし')
if stop: sys.exit(2)
sys.exit(0)

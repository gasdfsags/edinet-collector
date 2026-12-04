# 信用残の週ごとの数（Yahoo の信用残時系列）を、並びの会社ごとに取る。31_信用残を取る_始めの頁から.py と同じ取り方。
# 締め切り（環境 DEADLINE = unix 秒）を過ぎたら次の会社へ進まずに終わり、終わりのコード 3 を返す（続きは次の回）。
# 全部済めば 0。1つの働き手だけで、1頁ごとに GAP 秒あける。
# 22 の直し（12/02）: Yahoo の「現在表示できません」の頁（止められた時）を「表の終わり」と取り違えて途中で切っていた。
# 止められた頁は 120秒待って同じ頁を取り直す（5回まで）。本当の頁で行が0なら、そこで終わり。1頁ごとに1.5秒あける。
# 31（12/03）: 24 に「始めの頁」を足した版。並びの各行「code 一番古い日 一番新しい日 始めの頁」。
# 始めの頁の1行めが一番新しい日より古ければ、1頁ずつ前へ戻る。一番新しい日より新しい行は捨てる。
# 使い方: python3 31_….py 並び.txt 出力.csv
import sys,re,time,html,urllib.request,os,csv
q=[l.split() for l in open(sys.argv[1]) if l.strip()]; out=sys.argv[2]
done=set()
if os.path.exists(out):
    for r in csv.reader(open(out)): done.add(r[0])
row_re=re.compile(r'<tr class="_Table__row[^"]*">(.*?)</tr>',re.S)
def fetch(u):
    for t in range(6):
        try:
            req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (research script)'})
            s=urllib.request.urlopen(req,timeout=30).read().decode('utf-8','ignore')
            if '信用残時系列' in s: return s
            print('blocked',u,flush=True)
        except Exception as e:
            if getattr(e,'code',None)==404: return ''  # 頁が無い会社（上場をやめた等）は「なし」
            print('err',u,e,flush=True)
        time.sleep(120)
    return None
f=open(out,'a',newline=''); w=csv.writer(f)
# 取り直しても3回あきらめた会社は「あきらめた」の行を置いて済みにする（同じ会社で回り続けないため）
gp=out+'.gaveup'; gv={}
if os.path.exists(gp):
    for l in open(gp):
        if l.strip(): gv[l.split()[0]]=int(l.split()[1])
left=False
def ymd(t):
    y,m,dd=map(int,t.split('/')); return f'{y:04d}-{m:02d}-{dd:02d}'
DL=float(os.environ.get('DEADLINE','0') or 0)
for line in q:
    if DL and time.time()>DL: f.close(); sys.exit(3)
    c,oldest=line[0],line[1]; newest=line[2] if len(line)>2 else '9999'; p0=int(line[3]) if len(line)>3 else 1
    if c in done: continue
    buf=[]; ok=True
    while p0>1:  # 始めの頁が新しい日を越えていないか確かめ、越えていれば前へ
        s=fetch(f'https://finance.yahoo.co.jp/quote/{c}.T/history?styl=margin&page={p0}'); time.sleep(float(os.environ.get('GAP','1.5')))
        if s is None: break
        d=re.search(r'(\d{4}/\d{1,2}/\d{1,2})',''.join(row_re.findall(s)))
        if d and ymd(d.group(1))<newest: p0-=1
        else: break
    for page in range(p0,80):
        s=fetch(f'https://finance.yahoo.co.jp/quote/{c}.T/history?styl=margin&page={page}'); time.sleep(float(os.environ.get('GAP','1.5')))
        if s is None: ok=False; break
        rows=[]
        for r in row_re.findall(s):
            d=re.search(r'(\d{4}/\d{1,2}/\d{1,2})',r)
            if not d: continue
            nums=[html.unescape(re.sub('<[^>]+>','',x)).replace(',','').strip() for x in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)]
            rows.append([c,d.group(1)]+nums[:5])
        if not rows: break
        buf+=[r for r in rows if ymd(r[1])<=newest]
        y,m,dd=map(int,rows[-1][1].split('/'))
        if f'{y:04d}-{m:02d}-{dd:02d}'<oldest: break
    if not ok:
        print('gave up',c,flush=True); gv[c]=gv.get(c,0)+1
        open(gp,'w').write(''.join(f'{k} {v}\n' for k,v in gv.items()))
        if gv[c]>=3: w.writerow([c,'あきらめた']); f.flush()
        else: left=True
        continue
    for r in (buf or [[c,'なし']]): w.writerow(r)
    f.flush()
f.close(); sys.exit(3 if left else 0)

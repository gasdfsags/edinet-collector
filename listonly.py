# 書類の一覧だけを取る（本文は取らない）。job.txt の行: OUT list START END 書類の種類（120 など、カンマで複数） -
# 出力 priv/OUT/list.csv（docID,submitDateTime,docTypeCode,secCode,filerName,edinetCode）、済んだ日は days.txt。1日1回、3秒あける。標準出力は件数だけ。
import os,sys,csv,json,time,datetime as dt,urllib.request
K=os.environ.get('EDINET_API_KEY',''); PRIV=os.environ.get('PRIV','priv'); OUT=os.path.join(PRIV,os.environ['OUT']); os.makedirs(OUT,exist_ok=True)
if not K: print('キーなし'); sys.exit(0)
S=dt.date.fromisoformat(os.environ['START']); E=dt.date.fromisoformat(os.environ['END']); TY=set(os.environ.get('TYPES','120').split(','))
DL=float(os.environ.get('DEADLINE','0') or 0)
done=set(open(f'{OUT}/days.txt').read().split()) if os.path.exists(f'{OUT}/days.txt') else set()
new=not os.path.exists(f'{OUT}/list.csv'); f=open(f'{OUT}/list.csv','a',newline='',encoding='utf-8'); w=csv.writer(f)
if new: w.writerow(['docID','submitDateTime','docTypeCode','secCode','filerName','edinetCode'])
# 投信の有報・半期（fundCode が有る 120・160）は別の funds.csv に（方針のレビュー 40 H18 の形の確かめ）
newf=not os.path.exists(f'{OUT}/funds.csv'); ff=open(f'{OUT}/funds.csv','a',newline='',encoding='utf-8'); wf=csv.writer(ff)
if newf: wf.writerow(['docID','submitDateTime','docTypeCode','ordinanceCode','formCode','fundCode','filerName','edinetCode','docDescription','xbrlFlag','csvFlag','periodEnd','parentDocID'])
d=S; n=0; bad=0; rows=0
while d<=E:
    s=d.isoformat()
    if s in done: d+=dt.timedelta(days=1); continue
    if DL>0 and time.time()>DL: break
    try:
        with urllib.request.urlopen(urllib.request.Request(f'https://api.edinet-fsa.go.jp/api/v2/documents.json?date={s}&type=2&Subscription-Key={K}',headers={'User-Agent':'numbers-collector (slow)'}),timeout=120) as r: j=json.loads(r.read())
        for x in j.get('results') or []:
            if x.get('docTypeCode') in TY and str(x.get('withdrawalStatus','0'))=='0':
                w.writerow([x['docID'],x.get('submitDateTime'),x['docTypeCode'],x.get('secCode') or '',x.get('filerName') or '',x.get('edinetCode') or '']); rows+=1
            if x.get('fundCode') and x.get('docTypeCode') in ('120','130','160') and str(x.get('withdrawalStatus','0'))=='0':
                wf.writerow([x['docID'],x.get('submitDateTime'),x['docTypeCode'],x.get('ordinanceCode') or '',x.get('formCode') or '',x.get('fundCode'),x.get('filerName') or '',x.get('edinetCode') or '',(x.get('docDescription') or '')[:80],x.get('xbrlFlag'),x.get('csvFlag'),x.get('periodEnd') or '',x.get('parentDocID') or ''])
        f.flush(); ff.flush(); open(f'{OUT}/days.txt','a').write(s+'\n'); n+=1
    except Exception as e:
        bad+=1; time.sleep(10)
        if bad>20: break
        continue
    time.sleep(3); d+=dt.timedelta(days=1)
f.close(); left=sum(1 for k in range((E-S).days+1) if (S+dt.timedelta(days=k)).isoformat() not in done)-n
print('日',n,'行',rows,'残りの日',max(left,0)); sys.exit(1 if bad>20 else (0 if left<=0 else 3))

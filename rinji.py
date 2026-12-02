# 臨時報告書（180）の試し。日ごとの件数、CSV の有無、根拠条文、議決権の結果らしい要素の名と値を非公開の側にだけ書く。標準出力は件数だけ。
import os,sys,io,csv,json,time,zipfile,urllib.request,datetime as dt
K=os.environ.get('EDINET_API_KEY',''); PRIV=os.environ.get('PRIV','priv'); OUT=os.path.join(PRIV,os.environ['OUT']); os.makedirs(OUT,exist_ok=True)
if not K: print('キーなし'); sys.exit(0)
DAYS=os.environ['START'].split(','); PER=int(os.environ.get('PERDAY','40'))
def get(u,binary=False):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'numbers-collector (slow)'}),timeout=120) as r:
        b=r.read(); ct=r.headers.get('Content-Type','')
    return b if binary else json.loads(b.decode('utf-8','replace')),ct
if os.path.exists(f'{OUT}/done.txt'): print('済み'); sys.exit(0)
dw=csv.writer(open(f'{OUT}/days.csv','w',newline='')); dw.writerow(['day','status','all_docs','rinji_listed','csv1','xbrl1'])
ew=csv.writer(open(f'{OUT}/docs.csv','w',newline='')); ew.writerow(['day','docID','code','csvFlag','clause','eid','ctx','value'])
n=0
for d in DAYS:
    try: j,_=get(f'https://api.edinet-fsa.go.jp/api/v2/documents.json?date={d}&type=2&Subscription-Key={K}')
    except Exception as e: dw.writerow([d,'読めない:'+str(getattr(e,'code','')),'','','','']); time.sleep(3); continue
    st=j.get('metadata',{}).get('status'); res=j.get('results',[]) or []
    rj=[r for r in res if str(r.get('docTypeCode'))=='180' and r.get('secCode')]
    dw.writerow([d,st,len(res),len(rj),sum(str(r.get('csvFlag'))=='1' for r in rj),sum(str(r.get('xbrlFlag'))=='1' for r in rj)]); time.sleep(3)
    for r in [x for x in rj if str(x.get('csvFlag'))=='1'][:PER]:
        try: b,ct=get(f'https://api.edinet-fsa.go.jp/api/v2/documents/{r["docID"]}?type=5&Subscription-Key={K}',binary=True)
        except Exception as e: ew.writerow([d,r['docID'],r['secCode'][:4],1,'読めない','','','']); time.sleep(5); continue
        rows=[]; clause=''
        try:
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                for nm in z.namelist():
                    if not nm.endswith('.csv') or 'XBRL_TO_CSV' not in nm: continue
                    for x in csv.reader(io.StringIO(z.read(nm).decode('utf-16','replace')),delimiter='\t'):
                        if len(x)<9: continue
                        e=x[0].split(':')[-1]
                        if e=='ClauseOfStipulationCoverPage': clause=x[8][:200]
                        elif not e.startswith(('Name','Address')) and 'CoverPage' not in e: rows.append([e,x[2][:60],x[8][:300].replace('\n',' ')])
        except Exception: clause='zipでない'
        for e,c,v in (rows or [['','','']]): ew.writerow([d,r['docID'],r['secCode'][:4],1,clause,e,c,v])
        n+=1; time.sleep(5)
open(f'{OUT}/done.txt','w').write('1')
print('臨時報告書の試し 書類',n)

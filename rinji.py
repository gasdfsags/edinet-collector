# 臨時報告書（180）の試し。日ごとの件数、CSV の有無、根拠条文、議決権の結果らしい要素の名と値を非公開の側にだけ書く。標準出力は件数だけ。
import os,sys,io,csv,json,time,zipfile,urllib.request,datetime as dt
K=os.environ.get('EDINET_API_KEY',''); PRIV=os.environ.get('PRIV','priv'); OUT=os.path.join(PRIV,os.environ['OUT']); os.makedirs(OUT,exist_ok=True)
if not K: print('キーなし'); sys.exit(0)
DAYS=os.environ['START'].split(','); PER=int(os.environ.get('PERDAY','40'))
def get(u,binary=False):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'numbers-collector (slow)'}),timeout=120) as r:
        b=r.read(); ct=r.headers.get('Content-Type','')
    return b if binary else json.loads(b.decode('utf-8','replace')),ct
if os.environ.get('END','-')!='-':
    # 取る形（12/2 23:50）: 期間の臨時報告書のうち、提出の理由に「第19条第2項第9号の2」があるもの（議決権行使の結果）から、議案の番号と % の数だけを残す。名前と文は残さない。
    import re,gzip,unicodedata
    start=dt.date.fromisoformat(os.environ['START']); end=dt.date.fromisoformat(os.environ['END'])
    done=set(l.split(',')[0] for l in open(f'{OUT}/docs.csv')) if os.path.exists(f'{OUT}/docs.csv') else set()
    daysdone=set(l.strip() for l in open(f'{OUT}/days.txt')) if os.path.exists(f'{OUT}/days.txt') else set()
    DL=float(os.environ.get('DEADLINE','0') or 0); n=0; MAX=int(os.environ.get('MAXDOCS','100'))
    d=start
    while d<=end:
        s=d.isoformat(); d+=dt.timedelta(days=1)
        if s in daysdone: continue
        if n>=MAX or (DL and time.time()>DL): print('臨時報告書 取った',n,'まだ続く'); sys.exit(3)
        j,_=get(f'https://api.edinet-fsa.go.jp/api/v2/documents.json?date={s}&type=2&Subscription-Key={K}'); time.sleep(3)
        if str(j.get('metadata',{}).get('status'))!='200': print('止めた'); sys.exit(1)
        stop=False
        for r in [x for x in (j.get('results') or []) if str(x.get('docTypeCode'))=='180' and x.get('secCode') and str(x.get('csvFlag'))=='1']:
            if r['docID'] in done: continue
            if n>=MAX or (DL and time.time()>DL): stop=True; break
            reason=res=''; msg='ok'
            try:
                b,_=get(f'https://api.edinet-fsa.go.jp/api/v2/documents/{r["docID"]}?type=5&Subscription-Key={K}',binary=True)
                with zipfile.ZipFile(io.BytesIO(b)) as z:
                    for nm in z.namelist():
                        if not nm.endswith('.csv') or 'XBRL_TO_CSV' not in nm: continue
                        for x in csv.reader(io.StringIO(z.read(nm).decode('utf-16','replace')),delimiter='\t'):
                            if len(x)<9: continue
                            e=x[0].split(':')[-1]
                            if e=='ReasonForFilingTextBlock': reason+=x[8]
                            elif e=='ResolutionOfShareholdersMeetingTextBlock': res+=x[8]
            except Exception as e: msg='読めない:'+str(getattr(e,'code',''))
            time.sleep(5)
            vote='第19条第2項第9号の2' in unicodedata.normalize('NFKC',reason).replace('第１９条','第19条') or '9号の2' in unicodedata.normalize('NFKC',reason)
            rows=[]
            if vote and res:
                t=unicodedata.normalize('NFKC',res)[:8000]; gian=''; kind=''
                def kindof(ti):
                    if '株主提案' in ti: return '株主提案'
                    for k in ('監査役','取締役','剰余金','定款'):
                        if k in ti: return '取締役' if k=='取締役' else k
                    return 'その他'
                for m in re.finditer(r'第(\d+)号議案|(\d{1,3}(?:\.\d{1,2})?)\s*%',t):
                    if m.group(1): gian=m.group(1); kind=kindof(t[m.end():m.end()+40])
                    else:
                        near=t[m.end():m.end()+30]; back=t[max(0,m.start()-30):m.start()]
                        res_=('否決' if '否決' in near else '可決' if '可決' in near else '否決' if '否決' in back else '可決' if '可決' in back else '')
                        rows.append([r['docID'],gian,kind,res_,m.group(2)])
            with open(f'{OUT}/docs.csv','a',newline='') as f: csv.writer(f).writerow([r['docID'],r['secCode'][:4],r.get('submitDateTime'),msg,int(vote),len(rows)])
            if rows:
                with gzip.open(f'{OUT}/pct_{s}.csv.gz','at',newline='',encoding='utf-8') as f: csv.writer(f).writerows(rows)
            done.add(r['docID']); n+=1
        if stop: print('臨時報告書 取った',n,'まだ続く'); sys.exit(3)
        with open(f'{OUT}/days.txt','a') as f: f.write(s+'\n')
    print('臨時報告書 取った',n,'この行は終わり'); sys.exit(0)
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

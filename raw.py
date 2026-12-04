# 決めた docID の書類を、そのまま（CSV の zip と、本文の zip）非公開側に置く。job.txt の行: OUT raw - - docIDの一覧のファイル -
# 1本ごとに5秒あける。標準出力は件数だけ。
import os,sys,time,urllib.request
K=os.environ.get('EDINET_API_KEY',''); PRIV=os.environ.get('PRIV','priv'); OUT=os.path.join(PRIV,os.environ['OUT']); os.makedirs(OUT,exist_ok=True)
if not K: print('キーなし'); sys.exit(0)
ids=[x.strip() for x in open(os.path.join(PRIV,os.environ['TARGETS'])) if x.strip() and not x.startswith('#')]
n=bad=0
if 'tab' in os.environ['OUT']:
    # 12/5 08:00 足し（確かめ役、H18、調査方針のレビュー 58）: 投信の有報の本文の zip（type=1）から、持ち株の表（「銘柄」と「株数・数量」を含む表）の行だけを抜いて置く。zip は置かない。
    # 列: docID, 本文のファイルの番, 表の番, 表の前の字（200字まで。（参考）マザーファンド の見分けに）, 行の番, 行の升（タブでつなぐ）。100本ごとに 3 で返して続ける。
    import csv,gzip,datetime as dt
    from h18tab import tables
    done=set(l.split(',')[0] for l in open(f'{OUT}/docs.csv')) if os.path.exists(f'{OUT}/docs.csv') else set()
    left=[d for d in ids if d not in done]; DL=float(os.environ.get('DEADLINE','0')); MAX=int(os.environ.get('MAXDOCS','100'))
    R=[]; D=[]
    for d in left[:MAX]:
        if DL and time.time()>DL-120: break
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://api.edinet-fsa.go.jp/api/v2/documents/{d}?type=1&Subscription-Key={K}',headers={'User-Agent':'numbers-collector (slow)'}),timeout=180) as r: b=r.read()
            if b[:2]==b'PK':
                T=tables(b); n+=1
                for f,k,bef,rows in T:
                    for i,row in enumerate(rows): R.append([d,f,k,bef,i,'\t'.join(row)])
                D.append([d,len(T),sum(len(t[3]) for t in T)])
            else: bad+=1; D.append([d,'zipでない',0])
        except Exception as e:
            bad+=1; c=getattr(e,'code','')
            if c in (403,429): print('止まった',c); break
            D.append([d,'失敗 '+str(c),0])
        time.sleep(5)
    if R:
        with gzip.open(f"{OUT}/tables_{dt.datetime.utcnow().strftime('%Y%m%d%H%M%S')}.csv.gz",'wt',newline='',encoding='utf-8') as f: csv.writer(f).writerows(R)
    with open(f'{OUT}/docs.csv','a',newline='') as f: csv.writer(f).writerows(D)
    rest=len(left)-len(D); print('取った',n,'取れない',bad,'残り',rest)
    sys.exit(3 if rest>0 and len(D)>0 else 0)
for d in ids:
    if d.startswith('URL '):   # キーの要らない公開の一覧（例 ファンドコードリスト）
        u=d[4:].strip(); fn=f'{OUT}/'+u.rsplit('/',1)[-1]
        if not os.path.exists(fn):
            try:
                with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'numbers-collector (slow)'}),timeout=180) as r: open(fn,'wb').write(r.read()); n+=1
            except Exception: bad+=1
            time.sleep(5)
        continue
    for ty,ext in ((5,'csv.zip'),(1,'xbrl.zip')):
        fn=f'{OUT}/{d}_{ext}'
        if os.path.exists(fn): continue
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://api.edinet-fsa.go.jp/api/v2/documents/{d}?type={ty}&Subscription-Key={K}',headers={'User-Agent':'numbers-collector (slow)'}),timeout=180) as r: b=r.read()
            if b[:2]==b'PK': open(fn,'wb').write(b); n+=1
            else: bad+=1
        except Exception: bad+=1
        time.sleep(5)
print('取った',n,'取れない',bad); sys.exit(0)

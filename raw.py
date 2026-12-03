# 決めた docID の書類を、そのまま（CSV の zip と、本文の zip）非公開側に置く。job.txt の行: OUT raw - - docIDの一覧のファイル -
# 1本ごとに5秒あける。標準出力は件数だけ。
import os,sys,time,urllib.request
K=os.environ.get('EDINET_API_KEY',''); PRIV=os.environ.get('PRIV','priv'); OUT=os.path.join(PRIV,os.environ['OUT']); os.makedirs(OUT,exist_ok=True)
if not K: print('キーなし'); sys.exit(0)
ids=[x.strip() for x in open(os.path.join(PRIV,os.environ['TARGETS'])) if x.strip() and not x.startswith('#')]
n=bad=0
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

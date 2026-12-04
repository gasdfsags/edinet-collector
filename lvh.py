# 公開の回の版（12/2 17:45、EDINET の回の持ち主が移した）: 書き先は非公開の側（PRIV/LVH_OUT）、push は外の手順、時間は DEADLINE、全部済めば 0・時間切れは 3 で終わる。標準出力は件数だけ。
# 大量保有報告書・変更報告書（350）の「保有割合」と「義務発生日」の数だけを抜く（大口の買いを捉えるスレッド、12/1）。
# 対象は lvh_targets.txt の docID（運用会社の出した物、でたらめの順）。中身は実行機の上で読んで捨てる。400本ごとに push。
# 12/2 03:30：取得資金の回（確かめ役の頼み）。LVH_TARGETS=lvh_fund_targets.txt、LVH_OUT=edinet_lvh_fund、上限90分。
# 12/2：児玉化学工業のスレッドの「変更報告書（短期大量譲渡）」1,784本を先頭に足した。1回の上限は LVH_MIN 分（既定 45）。
import os,sys,io,csv,json,time,zipfile,subprocess,datetime as dt,urllib.request
K=os.environ.get('EDINET_API_KEY',''); PRIV=os.environ.get('PRIV','priv'); OUT=os.path.join(PRIV,os.environ.get('LVH_OUT','edinet_lvh')); os.makedirs(OUT,exist_ok=True)
def log(*a):
    with open(f'{OUT}/log.csv','a',newline='') as f: csv.writer(f).writerow([dt.datetime.utcnow().isoformat()]+[str(x).replace(K,'***') if K else str(x) for x in a])
if not K: print('キーなし'); sys.exit(0)
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'numbers-collector (slow)'}),timeout=120) as r: return r.read()
def push(): pass   # 外の手順で push する
ids=[l.strip() for l in open(os.path.join(PRIV,os.environ.get('LVH_TARGETS','lvh_targets.txt'))) if l.strip()]
DL=float(os.environ.get('DEADLINE','0') or 0); MAX=int(os.environ.get('MAXDOCS','400'))
done=set(l.split(',')[0] for l in open(f'{OUT}/docs.csv')) if os.path.exists(f'{OUT}/docs.csv') else set()
KW=('保有割合','義務発生日','保有株券等の数','発行済株式等総数','取得資金','取得又は処分','自己資金','借入金',
    '根拠条文','新株予約権','株券又は投資証券','潜在株式','新株予約権付社債','対象有価証券カバードワラント','株券預託証券')   # 12/2 18:05 足し（調査方針のレビュー）: 特例かどうかと潜在株式の数
import re,unicodedata
# 12/3 足し（児玉のスレッド）: 最近60日間の取得又は処分の表から、日・株数・市場内外・取得処分だけを残す（名と単価は残さない）
R60=re.compile(r'(\d{4}年\d{1,2}月\d{1,2}日)[^\d]{0,20}?(\d{1,3}(?:,\d{3})*)\s*(?:\d{1,3}\.\d{1,2}|－|-)?\s*(市場内|市場外)\S{0,4}?\s*(取得|処分)')
def keepv(lab,v):
    if '根拠条文' in lab: return ' '.join(re.findall(r'第\d+条(?:の\d+)?(?:第\d+項)?',v))[:60]   # 条の番号だけ残す
    return v[:40]
t0=time.time(); n=0; bad=0
FULL='_full' in OUT or 'h32' in OUT
PROBE='probe' in OUT   # 12/3 試し: 60日間の取得・処分の欄の要素の名を見る（非公開の側だけ）
for d in ids:
    if d in done: continue
    if (DL>0 and time.time()>DL) or n>=MAX: break
    try:
        b=get(f"https://api.edinet-fsa.go.jp/api/v2/documents/{d}?type=5&Subscription-Key={K}"); rows=[]; prow=[]
        if b[:2]==b'PK':
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                for nm in z.namelist():
                    if not nm.endswith('.csv'): continue
                    for x in csv.reader(io.StringIO(z.read(nm).decode('utf-16','replace')),delimiter='\t'):
                        if FULL:   # 12/4 22:30 足し（大口の買い、H32）: 言葉で切らず、XBRL の CSV の行を全部、文のまま残す。非公開の側だけ
                            if len(x)>=9 and x[8]: rows.append([d,x[0].split(':')[-1],x[1],x[2],x[8]])
                            continue
                        if PROBE and len(x)>=9 and ('60' in x[1] or '取得又は処分' in x[1] or '市場' in x[1] or '60' in x[0]): prow.append([d,x[0].split(':')[-1][:120],x[1][:60],x[2][:80],len(x[8]),x[8][:600].replace('\n',' ')])
                        if len(x)>=9 and 'DuringLast60DaysTextBlock' in x[0] and len(x[8])>5:
                            for m in R60.finditer(unicodedata.normalize('NFKC',x[8])): rows.append([d,'Last60','60日間の取得又は処分',x[2][:60],f"{m.group(1)}|{m.group(2).replace(',','')}|{m.group(3)}|{m.group(4)}"])
                        if len(x)>=9 and 'PurposeOfHolding' in x[0] and len(x[8])>1: rows.append([d,'PurposeOfHolding','保有目的',x[2][:60],' '.join(x[8].split())[:800]]); continue   # 12/3 H9（調査方針のレビュー 29）: 保有目的の文。非公開の側だけ
                        if len(x)>=9 and 'TextBlock' not in x[0] and any(k in x[1] for k in KW): rows.append([d,x[0].split(':')[-1][:90],x[1][:50],x[2][:60],keepv(x[1],x[8])])
        else: bad+=1
        del b
        with open(f'{OUT}/docs.csv','a',newline='') as f: csv.writer(f).writerow([d,len(rows)])
        with open(f'{OUT}/numbers.csv','a',newline='') as f: csv.writer(f).writerows(rows)
        if prow:
            with open(f'{OUT}/probe.csv','a',newline='') as f: csv.writer(f).writerows(prow)
        n+=1
        if n%400==0 or n==45: log('途中',n,'zipでない',bad); push()
    except Exception as e:
        log(d,'失敗',getattr(e,'code',''),str(e)[:150]); bad+=1
        if bad>50: break
        time.sleep(10)
    time.sleep(1.2)
log('終わり',n,'zipでない・失敗',bad)
left=sum(1 for d in ids if d not in done)-n
print('取った件数',n,'残り',max(left,0)); sys.exit(1 if bad>50 else (0 if (left<=0 or n==0) else 3))   # 進まない時（読めない物だけ残る）は次の行へ

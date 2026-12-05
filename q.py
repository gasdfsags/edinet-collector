# EDINET の書類（既定は四半期報告書 140）から数だけを抜く。中身（ZIP の CSV）は実行機の上で読んで、すぐ捨てる。
# 書き先は非公開の側（PRIV、既定 priv）だけ。標準出力には件数しか出さない。キーは環境の EDINET_API_KEY だけ。
import re,os,sys,io,csv,gzip,json,time,zipfile,datetime as dt,urllib.request
K=os.environ.get('EDINET_API_KEY',''); PRIV=os.environ.get('PRIV','priv')
OUT=os.path.join(PRIV,os.environ['OUT']); os.makedirs(OUT,exist_ok=True)
DT=os.environ.get('DOCTYPE','140')
def log(*a):
    with open(f'{OUT}/log.csv','a',newline='') as f: csv.writer(f).writerow([dt.datetime.utcnow().isoformat()]+[str(x).replace(K,'***') if K else str(x) for x in a])
if not K: print('キーなし'); sys.exit(0)
def get(u,binary=False):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'numbers-collector (slow)'}),timeout=120) as r:
        b=r.read(); ct=r.headers.get('Content-Type','')
    return b if binary else json.loads(b.decode('utf-8','replace')),ct
# 抜く要素（日本基準・IFRS・米国基準の、経営成績の表と損益・貸借の主な行）
KEEP=('SummaryOfBusinessResults','KeyFinancialData','NetSales','Revenue','OperatingIncome','OperatingProfitLoss','OrdinaryIncome','ProfitLoss','NetIncome',
 'EarningsLossPerShare','GrossProfit','TotalAssets','NetAssets','EquityAttributableToOwnersOfParent','ShareholdersEquity','TotalNumberOfIssuedShares','NumberOfIssuedShares',
 'TreasuryShares','CashAndDeposits','CashAndCashEquivalents','NetCashProvidedByUsedIn','ForecastOf','Forecast',
 # 12/2 22:40 足し（調査方針のレビュー）: 貸借の数。受注・売掛・在庫・前受け・借入・株数
 'ContractLiabilities','AdvancesReceived','ContractAssets','Receivable','WorkInProcess','MerchandiseAndFinishedGoods','RawMaterials','Inventories',
 'LoansPayable','BondsPayable','Borrowings','Bonds','Liabilities','IssuedShares',
 'UncompletedConstruction','RealEstateForSale',
 'ExtraordinaryIncome','ExtraordinaryLoss','IncomeBeforeIncomeTaxes','ShareholdingRatio')   # 12/4 19:55 足し（確かめ役、H19・H25・H26 の損益の行）: 特別利益・特別損失・税引前当期純利益   # 未成工事支出金・未成工事受入金・販売用不動産・仕掛販売用不動産
# 12/2 23:30 足し（PLY さんの許し 12/2 23:28「残してよい」）: 有報（120）では文章の欄の一部を、非公開の側の texts_*.csv.gz にだけ書く。標準出力には出さない。
# H2: 「主要な顧客」の語から 3,000字、「相手先」の語の 300字前から 3,000字。H5: 「生産、受注及び販売の実績」の欄の頭から 6,000字。
TX3=any(k in os.environ['OUT'] for k in ('y2026','y2025','ytx_2023','ytx_2018'))
TX=os.environ.get('TEXT','1' if (DT=='120' or (DT=='160' and TX3)) else '0')=='1';   # 12/4 足し（H26）: y2026 の名の半期報告書（160）も文を残す
NUMS=os.environ.get('NUMS','0' if '_tx' in os.environ['OUT'] else '1')=='1'   # OUT に _tx がある行は文章の欄だけ
def snips(eid,v):
    e=eid.split(':')[-1]; out=[]
    for kw in ('生産、受注及び販売の実績','生産，受注及び販売の実績','受注及び販売の実績','生産、受注及び販売の状況','受注及び販売の状況','販売の実績','販売の状況'):
        i=v.find(kw)
        if i>=0: out.append([e,'生産受注販売',v[i:i+6000]]); break
    # 12/3 足し（PLYさんの許し 12/3 12:37「残してよい」、高配当成長株）: 事業の内容・経営方針・株主に対する特典の欄（各 20,000字・5,000字まで）。y2026・y2023・y2018 の行だけ
    if TX3:
        if e.startswith('DescriptionOfBusiness'): out.append([e,'事業の内容',v[:20000]])
        elif e.startswith('BusinessPolicyBusinessEnvironmentIssuesToAddress'): out.append([e,'経営方針',v[:20000]])
        # 12/4 19:25 足し（調査方針のレビュー、H25）: 経営者による分析の欄を頭から 30,000字（今の「生産受注販売」はそのまま別に残す）
        # 12/4 20:05 足し（調査方針のレビュー 48 の足し2、H28 の問8）: 役員の報酬等の欄を頭から 6,000字
        elif 'Remuneration' in e and ('Officer' in e or 'Director' in e) and not e.startswith('Individual'):
            out.append([e,'役員の報酬等',v[:6000]])
        elif e.startswith('ManagementAnalysisOfFinancialPosition'):
            out.append([e,'経営成績',v[:30000]])
            i=v.find('株主に対する特典')
            if i>=0: out.append([e,'株主に対する特典',v[i:i+5000]])
        else:
            i=v.find('株主に対する特典')
            if i>=0: out.append([e,'株主に対する特典',v[i:i+5000]])
    if 'Segment' in e or 'MainCustomers' in e:
        i=v.find('主要な顧客')
        if i>=0: out.append([e,'主要な顧客',v[max(0,i-50):i+3000]])
    return out
TXT=[]; SEGR=[]; SEG=(DT=='120'); OFFR=[]
# 12/5 足し（調査方針のレビュー 62、H36）: 有報（120）の役員の状況の要素（氏名・役職・生年月日・所有株式数・任期など）を、会社独自の member の ctx のまま、足し合わせずに officers_*.csv.gz に残す。非公開の側だけ。
# OUT に yaku がある回は役員の行だけ（数・文・セグメントは取らない）。
YAKU='yaku' in os.environ['OUT']
if YAKU: TX=False; NUMS=False; SEG=False
def numbers(docid):
    TXT.clear(); SEGR.clear(); OFFR.clear()
    b,ct=get(f'https://api.edinet-fsa.go.jp/api/v2/documents/{docid}?type=5&Subscription-Key={K}',binary=True)
    if 'zip' not in ct and not b[:2]==b'PK': return None,'zipでない'
    rows=[]
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for n in z.namelist():
            if not n.endswith('.csv') or 'XBRL_TO_CSV' not in n: continue
            if '/jpaud' in n or 'jpaud-' in n: continue   # 監査報告書は要らない
            t=z.read(n).decode('utf-16','replace')
            for r in csv.reader(io.StringIO(t),delimiter='\t'):
                if len(r)<9: continue
                eid=r[0]
                if TX and 'TextBlock' in eid and r[8]: TXT.extend(snips(eid,r[8]))
                # 12/3 足し（H8 稼ぎ頭が替わった会社、方針のレビュー 28 の C）: 有報（120）の、コンテキストに事業（セグメント）が入った数の行だけを segs_*.csv.gz に分けて残す。数だけ。
                if DT=='120' and 'InformationAboutDirectorsAndCorporateAuditors' in eid and 'TextBlock' not in eid and r[8]:
                    OFFR.append([docid,eid.split(':')[-1][:120],(r[2] or '')[:200],r[3],r[4],r[5],r[7],r[8][:200]])
                if SEG and 'Segment' in (r[2] or '') and 'TextBlock' not in eid:
                    try: float((r[8] or '').replace(',','')); SEGR.append([docid,eid,r[2][:160],r[3],r[4],r[5],r[7],r[8][:40]])
                    except ValueError: pass
                if not NUMS: continue
                if not any(k in eid for k in KEEP): continue
                if 'TextBlock' in eid or eid.split(':')[-1].startswith(('Name','Address')): continue
                if re.search(r'_E\d{5}', r[2] or ''): continue   # 会社ごとの独自の member（名前が入りうる）は残さない
                try: float((r[8] or '').replace(',',''))
                except ValueError: continue
                rows.append([docid,eid,r[2],r[3],r[4],r[5],r[7],r[8][:40]])
    del b
    return rows,'ok'
TF=os.environ.get('TARGETS','all'); targets=set(open(os.path.join(PRIV,TF)).read().split()) if TF!='all' else set()
EF=os.environ.get('EXCL','none'); EX=set(open(os.path.join(PRIV,EF)).read().split()) if EF!='none' else set()
start=dt.date.fromisoformat(os.environ['START']); end=dt.date.fromisoformat(os.environ['END'])
done=set(l.split(',')[0] for l in open(f'{OUT}/docs.csv')) if os.path.exists(f'{OUT}/docs.csv') else set()
dkey=f"{start}_{end}_{TF}_{EF}"
daysdone=set(l.strip() for l in open(f'{OUT}/days.txt')) if os.path.exists(f'{OUT}/days.txt') else set()
n=0; MAX=int(os.environ.get('MAXDOCS','100')); DL=float(os.environ.get('DEADLINE','0') or 0)
def late(): return DL>0 and time.time()>DL
d=start; fin=True
while d<=end:
    s=d.isoformat(); d+=dt.timedelta(days=1)
    if f'{s}|{dkey}' in daysdone: continue
    if n>=MAX or late(): fin=False; break
    try:
        j,_=get(f'https://api.edinet-fsa.go.jp/api/v2/documents.json?date={s}&type=2&Subscription-Key={K}')
        if str(j.get('metadata',{}).get('status'))!='200': log(s,'止めた',j.get('metadata',{}).get('status')); sys.exit(1)
        res=[r for r in j.get('results',[]) if str(r.get('docTypeCode'))==DT and r.get('secCode') and (not targets or r['secCode'][:4] in targets) and r['secCode'][:4] not in EX and str(r.get('csvFlag'))=='1']
        log(s,'書類',len(res)); time.sleep(3)
        stop=False
        for r in res:
            if r['docID'] in done: continue
            if n>=MAX or late(): stop=True; break
            try: rows,msg=numbers(r['docID'])
            except Exception as e: rows,msg=None,'読めない:'+str(getattr(e,'code',''))
            time.sleep(5)
            with open(f'{OUT}/docs.csv','a',newline='') as f: csv.writer(f).writerow([r['docID'],r['secCode'][:4],r.get('submitDateTime'),r.get('periodStart'),r.get('periodEnd'),r.get('docTypeCode'),msg,len(rows or [])])
            if TX and msg=='ok':
                with gzip.open(f'{OUT}/texts_{s}.csv.gz','at',newline='',encoding='utf-8') as f:
                    w=csv.writer(f)
                    seen=set()
                    for t in (TXT or [['','無し','']]):
                        if t[2] in seen: continue
                        seen.add(t[2]); w.writerow([r['docID'],r['secCode'][:4],r.get('submitDateTime')]+t)
            if SEGR:
                with gzip.open(f'{OUT}/segs_{s}.csv.gz','at',newline='',encoding='utf-8') as f: csv.writer(f).writerows(SEGR)
            if OFFR:
                with gzip.open(f'{OUT}/officers_{s}.csv.gz','at',newline='',encoding='utf-8') as f: csv.writer(f).writerows(OFFR)
            if rows:
                with gzip.open(f'{OUT}/numbers_{s}.csv.gz','at',newline='',encoding='utf-8') as f: csv.writer(f).writerows(rows)
            done.add(r['docID']); n+=1
        if stop: fin=False; break
        with open(f'{OUT}/days.txt','a') as f: f.write(f'{s}|{dkey}\n')
    except SystemExit: raise
    except Exception as e:
        log(s,'止めた',getattr(e,'code',''),type(e).__name__); sys.exit(1)
print('取った件数',n,'この行は終わり' if fin else 'まだ続く')
sys.exit(0 if fin else 3)

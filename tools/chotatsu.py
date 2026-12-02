# 調達ポータルの落札実績オープンデータ（政府標準利用規約＝CC BY 相当）を、非公開の側（priv/chotatsu）にだけ置く。標準出力は件数だけ。
# 年ごとの全件は無い年だけ取る（今の年度と前の年度は毎月取り直す）。毎日の差分は、まだ無い日を全部取る。EDINET コードの一覧（法人番号の列あり）も週1回取る。
import urllib.request,http.cookiejar,re,os,io,zipfile,gzip,time,datetime as dt
UA='numbers-collector (slow)'; P=os.path.join(os.environ.get('PRIV','priv'),'chotatsu'); os.makedirs(P+'/all',exist_ok=True); os.makedirs(P+'/diff',exist_ok=True)
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u):
    time.sleep(3)
    with op.open(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=180) as r: return r.read()
def save(z,dst):
    zf=zipfile.ZipFile(io.BytesIO(z)); n=0
    with gzip.open(dst,'wb') as f:
        for nm in zf.namelist(): b=zf.read(nm); f.write(b); n+=b.count(b'\n')
    return n
t=get('https://www.p-portal.go.jp/pps-web-biz/UAB02/OAB0201').decode('utf-8','replace')
base=re.search(r'uab02FileDownloadUrl\s*=\s*["\']([^"\']+)',t).group(1)
alls=sorted(set(re.findall(r"doDownload\('(successful_bid_record_info_all_\d{4}\.zip)'\)",t)))
diffs=sorted(set(re.findall(r"doDownload\('(successful_bid_record_info_diff_\d{8}\.zip)'\)",t)))
print('全件の年',len(alls),'差分の日',len(diffs))
now=dt.date.today(); fy=now.year if now.month>=4 else now.year-1
na=nd=0
for f in alls:
    y=int(f[-8:-4]); dst=f'{P}/all/{f[:-4]}.csv.gz'
    fresh=y>=fy-1 and (not os.path.exists(dst) or now.day==3)
    if os.path.exists(dst) and not fresh: continue
    try: n=save(get(base+f),dst); na+=1; print('全件',y,'行',n)
    except Exception as e: print('全件 読めない',y,getattr(e,'code',type(e).__name__))
for f in diffs:
    dst=f'{P}/diff/{f[:-4]}.csv.gz'
    if os.path.exists(dst): continue
    try: save(get(base+f),dst); nd+=1
    except Exception as e: print('差分 読めない',f[-12:-4],getattr(e,'code',type(e).__name__))
print('取った 全件',na,'差分',nd)
cl=f'{P}/edinet_codes.csv.gz'
if not os.path.exists(cl) or now.weekday()==0:
    try:
        z=get('https://disclosure2dl.edinet-fsa.go.jp/searchdocument/codelist/Edinetcode.zip'); zf=zipfile.ZipFile(io.BytesIO(z))
        b=zf.read(zf.namelist()[0]).decode('cp932','replace')
        with gzip.open(cl,'wt',encoding='utf-8') as f: f.write(b)
        print('EDINET コードの一覧 行',b.count('\n'),'法人番号の列', '法人番号' in b.split('\n')[1])
    except Exception as e: print('EDINET コードの一覧 読めない',getattr(e,'code',type(e).__name__))

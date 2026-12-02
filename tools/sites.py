# 政府調達のサイトの確かめ 6（落札実績の2025年の zip を実行機で開き、列の名と件数・法人番号の埋まり方だけ出す。中身は残さない）。
import urllib.request,http.cookiejar,re,io,zipfile,csv,collections
UA='numbers-collector (slow)'
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u):
    with op.open(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=180) as r: return r.read(),r.headers.get('Content-Type','')
B='https://www.p-portal.go.jp'
b,_=get(B+'/pps-web-biz/UAB02/OAB0201'); t=b.decode('utf-8','replace')
m=re.search(r'uab02FileDownloadUrl\s*=\s*["\']([^"\']+)',t); print('url の形',m.group(1) if m else None)
u=(m.group(1) if m.group(1).startswith('http') else B+m.group(1))+'successful_bid_record_info_all_2025.zip'
z,ct=get(u); print('型',ct,'大きさ',len(z))
zf=zipfile.ZipFile(io.BytesIO(z))
for n in zf.namelist():
    raw=zf.read(n); txt=raw.decode('utf-8-sig','replace'); rows=list(csv.reader(io.StringIO(txt)))
    print('ファイル',n,'行',len(rows),'列',len(rows[0]))
    print('一行目',rows[0][:30])
    w=len(rows[1]) if len(rows)>1 else 0
    for j in range(w):
        col=[r[j] for r in rows[1:] if len(r)>j]
        pat=collections.Counter(re.sub(r'[0-9]','9',re.sub(r'[^\x00-\x7f]','あ',x))[:12] for x in col[:3000]).most_common(2)
        print(' 列',j,'空でない',sum(1 for x in col if x.strip()),'形',pat)

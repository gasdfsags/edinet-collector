# Yahoo の適時開示の一覧の形と、PDF が1本取れるかの確かめ（件数と大きさだけ出す）
import urllib.request,urllib.robotparser,re,time
UA='Mozilla/5.0 (compatible; personal-research-bot)'
rp=urllib.robotparser.RobotFileParser(); rp.parse(urllib.request.urlopen(urllib.request.Request('https://finance.yahoo.co.jp/robots.txt',headers={'User-Agent':UA}),timeout=30).read().decode('utf-8','ignore').splitlines())
import sys
for c in ('7564.T','3038.T','9843.T'):
    u=f'https://finance.yahoo.co.jp/quote/{c}/disclosure'; time.sleep(5)
    try: r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=30); print(c,r.status)
    except Exception as e: print(c,'読めない',getattr(e,'code',''))
u='https://finance.yahoo.co.jp/quote/7564.T/disclosure'; print('robots 許し',rp.can_fetch(UA,u))
h=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=30).read().decode('utf-8','ignore')
print('頁の大きさ',len(h),'article',h.count('<article'),'h3',h.count('<h3'),'time',h.count('<time'))
pdfs=re.findall(r'https://finance-frontend-pc-dist[^"\']+\.pdf',h); print('PDF のリンク',len(pdfs))
print('月次の題',len(re.findall(r'月次|月度|速報',h)))
m=re.search(r'"(\d{4}-\d{2}-\d{2}T[^"]+)"',h); print('dateTime の形あり',bool(m))
if pdfs:
    time.sleep(3)
    try:
        r=urllib.request.urlopen(urllib.request.Request(pdfs[0],headers={'User-Agent':UA}),timeout=30); b=r.read(); print('PDF',r.status,r.headers.get('Content-Type'),len(b),b[:5])
    except Exception as e: print('PDF 読めない',getattr(e,'code',''),type(e).__name__)

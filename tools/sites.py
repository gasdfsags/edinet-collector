# 政府調達のサイトの確かめ 5（落札実績の zip を1つ実行機で開き、列の名と件数だけ出す）。
import urllib.request,urllib.parse,http.cookiejar,re,time,io,zipfile,csv
UA='numbers-collector (slow)'
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u,data=None):
    with op.open(urllib.request.Request(u,data=data,headers={'User-Agent':UA}),timeout=120) as r: return r.read(),r.headers.get('Content-Type',''),r.geturl()
B='https://www.p-portal.go.jp'
b,ct,_=get(B+'/pps-web-biz/UAB02/OAB0201'); t=b.decode('utf-8','replace')
i=t.find('doDownload'); 
for m in re.finditer(r'doDownload\s*[=(:]\s*function|function\s+doDownload',t): print('inline',t[m.start():m.start()+800])
js=re.findall(r'<script[^>]+src="([^"]+)"',t); print('scripts',js)
csrf=re.search(r'name="_csrf" value="([^"]+)"',t).group(1)
for s in js:
    if 'jquery' in s.lower() or 'bootstrap' in s.lower(): continue
    try: c=get(urllib.parse.urljoin(B+'/pps-web-biz/UAB02/OAB0201',s))[0].decode('utf-8','replace')
    except Exception as e: print('js読めない',s,e); continue
    for m in re.finditer(r'doDownload',c): print('js',s,c[max(0,m.start()-100):m.start()+700]); break
    time.sleep(2)

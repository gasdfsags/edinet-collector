# 政府調達のサイトの確かめ 4（落札実績の zip を1つ実行機で開き、列の名と件数だけ出す）。
import urllib.request,urllib.parse,http.cookiejar,re,time,io,zipfile,csv
UA='numbers-collector (slow)'
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u,data=None):
    with op.open(urllib.request.Request(u,data=data,headers={'User-Agent':UA}),timeout=120) as r: return r.read(),r.headers.get('Content-Type',''),r.geturl()
b,ct,_=get('https://www.p-portal.go.jp/pps-web-biz/UAB02/OAB0201'); t=b.decode('utf-8','replace')
i=t.find('successful_bid_record_info_all_2025.zip'); print('--- html'); print(t[max(0,i-1500):i+300])
for f in re.findall(r'<form[^>]*>',t): print('form',f)
for f in re.findall(r'<input[^>]*type="hidden"[^>]*>',t)[:20]: print('hid',re.sub(r'value="[^"]{20,}"','value=…',f))
for s in re.findall(r'function\s+\w*[Dd]own\w*\s*\([^)]*\)\s*\{[^}]{0,600}',t): print('js',s)

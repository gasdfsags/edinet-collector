# 政府調達のサイトの確かめ 2（リンクの名と、規約の要の文だけ）。数は出さない。
import urllib.request,re,time,html
UA='numbers-collector (slow)'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60) as r: return r.read(),r.headers.get('Content-Type','')
def links(u,pat):
    b,ct=get(u); t=b.decode('utf-8','replace'); print('==',u,ct)
    for h,x in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',t,re.S):
        x=re.sub(r'<[^>]+>|\s+',' ',x).strip()
        if re.search(pat,h+x): print('  link',h,'|',x[:60])
    return t
t=links('https://info.gbiz.go.jp/hojin/DownloadTop',r'(?i)csv|download|調達|規約|zip')
for kw in ('利用規約','クリエイティブ','二次利用','出典'):
    for m in re.finditer(kw,t): print('  文',re.sub(r'<[^>]+>|\s+',' ',t[max(0,m.start()-150):m.start()+200])[:300]); break
time.sleep(5)
links('https://www.p-portal.go.jp/pps-web-biz/UZA01/OZA0101',r'(?i)csv|download|ダウンロード|落札|実績|オープン')
time.sleep(5)
t=get('https://www.p-portal.go.jp/pps-web-biz/resources/app/html/sitepolicy.html')[0].decode('utf-8','replace')
for kw in ('政府標準利用規約','CC BY','クローラ','自動','機械'):
    for m in re.finditer(kw,t): print('  p文',kw,re.sub(r'<[^>]+>|\s+',' ',t[max(0,m.start()-150):m.start()+250])[:350]); break

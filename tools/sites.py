# 政府調達のサイトの確かめ 3（リンクの名・列の名・規約の要の文だけ）。数は出さない。
import urllib.request,re,time,io,zipfile,csv
UA='numbers-collector (slow)'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=120) as r: return r.read(),r.headers.get('Content-Type','')
def txt(t): return re.sub(r'<[^>]+>|\s+',' ',t)
b,ct=get('https://www.p-portal.go.jp/pps-web-biz/UAB02/OAB0201'); t=b.decode('utf-8','replace'); print('== 落札実績の一覧',ct,len(b))
for h,x in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',t,re.S):
    x=txt(x).strip()
    if re.search(r'(?i)csv|zip|download|ダウンロード|年度|全件',h+x): print('  link',h[:120],'|',x[:60])
for m in re.finditer(r'(?i)csv|zip',t): print('  前後',txt(t[max(0,m.start()-200):m.start()+150])[:300])
time.sleep(5)
b,ct=get('https://help.info.gbiz.go.jp/hc/ja/articles/4795140981406'); t=txt(b.decode('utf-8','replace')); print('== gBiz 規約',ct)
for kw in ('政府標準利用規約','CC BY','クリエイティブ','自動','クロール','禁止'):
    i=t.find(kw)
    if i>=0: print('  文',kw,t[max(0,i-150):i+250])
time.sleep(5)
b,ct=get('https://info.gbiz.go.jp/hojin/DownloadTop'); t=b.decode('utf-8','replace')
for m in re.finditer('調達',t): print('  gBiz 調達の前後',txt(t[max(0,m.start()-300):m.start()+300])[:500]); 
for f in re.findall(r'<form[^>]*>',t): print('  form',f[:200])
for f in re.findall(r'<(?:input|option|button)[^>]*>',t)[:80]:
    if re.search('(?i)chotatsu|調達|kind|type|zip|csv|value',f): print('  in',f[:160])

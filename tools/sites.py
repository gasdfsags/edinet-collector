# gBizINFO の一括ダウンロードの形の確かめ（リンクと form の名だけ）
import urllib.request,http.cookiejar,re
UA='numbers-collector (slow)'
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
t=op.open(urllib.request.Request('https://info.gbiz.go.jp/hojin/DownloadTop',headers={'User-Agent':UA}),timeout=60).read().decode('utf-8','replace')
for m in re.finditer(r'<form[^>]*>',t): print('form',m.group(0)[:200])
for m in re.finditer(r'<(?:input|select|option|button)[^>]*>',t): print(' ',m.group(0)[:180])
for m in re.finditer(r'(?:onclick|href)="([^"]*(?:ownload|zip|csv)[^"]*)"',t): print(' act',m.group(1)[:200])
for m in re.finditer(r'function\s+\w*[Dd]own\w*[^{]*\{[^}]{0,500}',t): print('js',m.group(0)[:500])
i=t.find('基本情報'); print(re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',t[max(0,i-500):i+1500]))[:1500])

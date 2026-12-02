# 政府調達の3つのサイトの確かめ（robots と、1ファイルの列の名だけ）。数は出さない。
import urllib.request,urllib.robotparser,re,io,csv,sys,time
UA='numbers-collector (slow)'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60) as r: return r.read(),r.headers.get('Content-Type','')
def ok(u):
    host=re.match(r'https?://[^/]+',u).group(0); rp=urllib.robotparser.RobotFileParser()
    try:
        b,_=get(host+'/robots.txt'); t=b.decode('utf-8','replace'); print('--- robots',host); print(t[:1500])
        rp.parse(t.splitlines())
    except Exception as e: print('robots なし',host,getattr(e,'code',e)); return True
    a=rp.can_fetch(UA,u); print('読んでよいか',u,a); return a
PAGES=['https://www.cas.go.jp/jp/seisaku/chotatsu/06tyoutasu/rakusatsu/1_buppin/1_buppin.html',
       'https://www.p-portal.go.jp/pps-web-biz/UZA01/OZA0101','https://www.p-portal.go.jp/pps-web-biz/resources/app/html/sitepolicy.html',
       'https://info.gbiz.go.jp/hojin/DownloadTop','https://info.gbiz.go.jp/common/docs/policy.pdf']
for u in PAGES:
    time.sleep(5)
    if not ok(u): continue
    try: b,ct=get(u)
    except Exception as e: print('読めない',u,getattr(e,'code',e)); continue
    print('==',u,ct,len(b))
    if 'html' in ct:
        t=b.decode('utf-8','replace')
        for l in sorted(set(re.findall(r'href="([^"]+\.(?:csv|xlsx|xls|zip|pdf))"',t)))[:40]: print('  file',l)
        for kw in ('利用規約','利用条件','クリエイティブ','CC BY','政府標準利用規約','二次利用','ダウンロード'):
            if kw in t: print('  語あり',kw)

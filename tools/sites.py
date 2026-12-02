# robots の確かめ（Yahoo の資料置き場）
import urllib.request,urllib.robotparser,datetime
UA='numbers-collector (slow)'
h='https://finance-frontend-pc-dist.west.edge.storage-yahoo.jp'
print('読んだ日時(UTC)',datetime.datetime.utcnow().isoformat())
try:
    r=urllib.request.urlopen(urllib.request.Request(h+'/robots.txt',headers={'User-Agent':UA}),timeout=30)
    t=r.read().decode('utf-8','replace'); print('status',r.status); print(t[:2000])
    rp=urllib.robotparser.RobotFileParser(); rp.parse(t.splitlines())
    for ua in (UA,'*','Googlebot'): print('読んでよいか',ua,rp.can_fetch(ua,h+'/disclosure/20261111/20261111572823.pdf'))
except Exception as e: print('robots 読めない',getattr(e,'code',''),type(e).__name__)

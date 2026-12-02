# robots の確かめ（文だけ出す）
import urllib.request,urllib.robotparser
UA='numbers-collector (slow)'
for h in ('https://www2.jpx.co.jp','https://www.jpx.co.jp'):
    try:
        t=urllib.request.urlopen(urllib.request.Request(h+'/robots.txt',headers={'User-Agent':UA}),timeout=30).read().decode('utf-8','replace')
        print('---',h); print(t[:1500])
        rp=urllib.robotparser.RobotFileParser(); rp.parse(t.splitlines()); print('disc を読んでよいか',rp.can_fetch(UA,h+'/disc/97630/140120240509587040.pdf'))
    except Exception as e: print(h,'robots なし',getattr(e,'code',e))

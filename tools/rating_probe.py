# レーティングの取り元の確かめ 段1（PLYさん許し 12/3 06:27）: robots.txt・最初のページ・規約のページだけを取り、非公開の置き場(investment-os 枝 rating-probe)へ送る。ログは大きさだけ。間隔3秒。
import urllib.request,os,base64,json,time,re,urllib.robotparser,urllib.parse
UA='Mozilla/5.0 (numbers-collector; slow)'
TOKEN=os.environ['TOKEN']
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60) as r: return r.status,r.read()
    except urllib.error.HTTPError as e: return e.code,e.read()
    except Exception as e: return 0,str(e).encode()
def put(path,data):
    u=f'https://api.github.com/repos/gasdfsags/investment-os/contents/rating_probe/{path}'
    sha=None
    try: sha=json.load(urllib.request.urlopen(urllib.request.Request(u+'?ref=rating-probe',headers={'Authorization':'token '+TOKEN})))['sha']
    except Exception: pass
    b={'message':'rating probe '+path,'content':base64.b64encode(data).decode(),'branch':'rating-probe'}
    if sha: b['sha']=sha
    urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(b).encode(),method='PUT',headers={'Authorization':'token '+TOKEN,'Content-Type':'application/json'}))
def name(p): return re.sub(r'[^A-Za-z0-9._-]','_',p)[:120]
HOSTS=['kabuyoho.jp','nikkeiyosoku.com','scouter.monex.co.jp','www.traders.co.jp','minkabu.jp']
KEY=re.compile(r'(kiyaku|terms|rule|policy|riyou|利用規約|ご利用|免責|disclaimer)',re.I)
for host in HOSTS:
    st,rb=get(f'https://{host}/robots.txt'); put(f'{host}/robots.txt',rb); print(host,'robots',st,len(rb))
    rp=urllib.robotparser.RobotFileParser(); rp.parse(rb.decode('utf-8','replace').splitlines())
    time.sleep(3); s,top=get(f'https://{host}/'); put(f'{host}/top.html',top); print(' top',s,len(top))
    links=set()
    for m in re.finditer(rb'<a[^>]+href="([^"]+)"[^>]*>(.{0,200}?)</a>',top,re.S):
        h=m.group(1).decode('utf-8','replace'); t=m.group(2).decode('utf-8','replace')
        if KEY.search(h) or KEY.search(t): links.add(urllib.parse.urljoin(f'https://{host}/',h))
    for u in sorted(links)[:6]:
        if urllib.parse.urlparse(u).netloc!=host: continue
        if st==200 and not rp.can_fetch(UA,u): print(' 禁止',u); continue
        time.sleep(3); s,b=get(u); print(' terms',s,len(b)); put(f'{host}/terms_'+name(urllib.parse.urlparse(u).path+'_'+urllib.parse.urlparse(u).query)+'.html',b)

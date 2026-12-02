# レーティングの取り元の確かめ 段1→段2（PLYさん許し 12/3 06:27）: robots.txt・最初のページ・規約のページだけを取り、非公開の置き場(investment-os 枝 rating-probe)へ送る。ログは大きさだけ。間隔3秒。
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
# 段2: 株予報・モネックス(アイフィス)は規約で機械的な大量アクセス禁止・crawl-delay 72000 → 取らない。トレーダーズは複製禁止 → 取らない。日経予想だけ、10秒おき。
H='nikkeiyosoku.com'
st,rb=get(f'https://{H}/robots.txt')
rp=urllib.robotparser.RobotFileParser(); rp.parse(rb.decode('utf-8','replace').splitlines())
# 段3: 証券会社ごとのページの形と遡れる深さ
for p in ['/stock/rating/company/5/','/stock/rating/company/5/?page=2','/stock/rating/company/5/?page=50','/stock/rating/company/']:
    u=f'https://{H}{p}'
    if not rp.can_fetch(UA,u): print(' 禁止',p); continue
    time.sleep(10); s_,b=get(u); print(' ',p,s_,len(b)); put(f'{H}/s3_'+name(p)+'.html',b)

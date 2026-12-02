# 投資の森(nikkeiyosoku.com)の銘柄ごとのレーティング表を集める。robots.txt に従い、10秒おき。PLYさんの許し 12/3 06:27。
# 会社の一覧と結果は非公開の investment-os 枝 rating-probe に置く。ログには件数だけ。
import urllib.request,urllib.parse,os,base64,json,time,re,sys,html,urllib.robotparser
UA='Mozilla/5.0 (numbers-collector; slow)'
TOKEN=os.environ['TOKEN']; PART=int(sys.argv[1]); NP=int(sys.argv[2])
API='https://api.github.com/repos/gasdfsags/investment-os/contents/rating_probe/'
def gh(path):
    r=urllib.request.Request(urllib.parse.urljoin(API,path)+'?ref=rating-probe',headers={'Authorization':'token '+TOKEN,'Accept':'application/vnd.github.raw'})
    return urllib.request.urlopen(r).read()
def put(path,data):
    sha=None
    try: sha=json.load(urllib.request.urlopen(urllib.request.Request(API+path+'?ref=rating-probe',headers={'Authorization':'token '+TOKEN})))['sha']
    except Exception: pass
    b={'message':'rating rows '+path,'content':base64.b64encode(data).decode(),'branch':'rating-probe'}
    if sha: b['sha']=sha
    for k in range(4):
        try: urllib.request.urlopen(urllib.request.Request(API+path,data=json.dumps(b).encode(),method='PUT',headers={'Authorization':'token '+TOKEN,'Content-Type':'application/json'})); return
        except Exception as e: time.sleep(10*(k+1))
def get(u):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60) as r: return r.status,r.read().decode('utf-8','replace')
        except urllib.error.HTTPError as e:
            if e.code==404: return 404,''
            time.sleep(30)
        except Exception: time.sleep(30)
    return 0,''
codes=[c for c in gh('../codes.txt').decode().split() if c]
codes=codes[PART::NP]
rp=urllib.robotparser.RobotFileParser(); rp.parse(get('https://nikkeiyosoku.com/robots.txt')[1].splitlines())
TB=re.compile(r'<table class="table table-striped table-bordered tb-st-rating">(.*?)</table>',re.S)
TR=re.compile(r'<tr>(.*?)</tr>',re.S); TD=re.compile(r'<td[^>]*>(.*?)</td>',re.S)
def clean(x): return html.unescape(re.sub(r'<[^>]+>','',x)).strip().replace(',',' ')
out=['code,date,broker_id,broker,eval_icons,week_after_icons,rating,target']; n=ok=0
for c in codes:
    u=f'https://nikkeiyosoku.com/stock/rating/{c}/'
    if not rp.can_fetch(UA,u): continue
    time.sleep(10); st,t=get(u); n+=1
    m=TB.search(t)
    if st==200 and m:
        ok+=1
        for tr in TR.findall(m.group(1)):
            td=TD.findall(tr)
            if len(td)<6 or not re.match(r'\d{4}/\d+/\d+',clean(td[0])): continue
            bid=re.search(r'/company/(\d+)/',td[1]); new='|'.join(re.findall(r'class="(ic-[a-z-]+)"',td[2]))
            ar='|'.join(re.findall(r'class="(ic-[a-z-]+)"',td[3]))
            out.append(','.join([c,clean(td[0]),bid.group(1) if bid else '',clean(td[1]),new,ar,clean(td[4]),clean(td[5])]))
    if n%300==0:
        put(f'rows_part{PART}.csv','\n'.join(out).encode()); print('途中',n,ok,len(out)-1,flush=True)
put(f'rows_part{PART}.csv','\n'.join(out).encode()); print('終わり',n,ok,len(out)-1)

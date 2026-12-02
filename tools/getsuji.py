# GitHub Actions の実行機で回す（PLYさんの許し 12/01 19:46「各社のIRの頁から月次の数を GitHub Actions で集めてよい」）。12/2 H6 の試し: 入出力は非公開の側（OUTDIR）、PDF と HTML の別を記録。
# 入力: urls.csv（code,url）。出力: getsuji_numbers.csv（数だけ。文と PDF は残さない）、getsuji_log.csv（どこまで行けたか）
# 決まり: robots.txt で断られた所は読まない。1回の読みの間は2秒。1社で読む頁は最大15、月次の資料は最大3。
import csv,re,os,sys
OD=os.environ.get('OUTDIR','.'); os.makedirs(OD,exist_ok=True); CODES=os.environ.get('CODES','codes.csv')
import csv,time,urllib.error,subprocess,tempfile,unicodedata,urllib.request,urllib.parse,urllib.robotparser
UA='Mozilla/5.0 (compatible; personal-research-bot)'
def norm(s): return unicodedata.normalize('NFKC',s)
_rp={}
def allowed(u):
    p=urllib.parse.urlparse(u); base=f'{p.scheme}://{p.netloc}'
    if base not in _rp:
        rp=urllib.robotparser.RobotFileParser(); rp.set_url(base+'/robots.txt')
        try:
            time.sleep(2); rp.parse(urllib.request.urlopen(urllib.request.Request(base+'/robots.txt',headers={'User-Agent':UA}),timeout=20).read().decode('utf-8','ignore').splitlines())
        except Exception: rp.parse([])   # robots.txt が無い＝断りなし
        _rp[base]=rp
    return _rp[base].can_fetch(UA,u)
def get(u):
    time.sleep(2); r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=30)
    return r.read(8_000_000), r.headers.get('Content-Type','')
def links(html,base):
    out=[]
    for m in re.finditer(r'<a\s[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>',html,re.S|re.I):
        txt=norm(re.sub('<[^>]+>','',m.group(2))).strip(); out.append((urllib.parse.urljoin(base,m.group(1)),txt))
    return out
def text_of(body,ctype,url):
    if 'pdf' in ctype.lower() or url.lower().endswith('.pdf'):
        fd,f=tempfile.mkstemp(suffix='.pdf'); os.write(fd,body); os.close(fd)
        try: return subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True,timeout=60).stdout
        finally: os.remove(f)
    h=body.decode('utf-8','ignore')
    h=re.sub(r'(?is)<(script|style).*?</\1>','',h); h=re.sub(r'(?i)</(tr|p|div|li|h\d)>','\n',h); h=re.sub(r'(?i)</t[dh]>','\t',h)
    return re.sub('<[^>]+>','',h)
NUM=re.compile(r'-?\d{1,3}(?:\.\d{1,2})?')
MON=re.compile(r'(\d{1,2})月')
def numbers_only(txt):
    """既存店・客数・客単価・全店の行と、その近くの月の並びの行だけを、数と月の番号に直して返す（文は返さない）"""
    rows=[]; lines=[norm(l) for l in txt.splitlines()]
    for k,l in enumerate(lines):
        lab=None
        for key,name in (('既存店','既存店'),('客数','客数'),('客単価','客単価'),('全店','全店'),('前年同月比','前年同月比'),('前年比','前年比'),('売上高','売上高')):
            if key in l: lab=name; break
        if not lab: continue
        sub='客数' if '客数' in l and lab=='既存店' else ('客単価' if '客単価' in l and lab=='既存店' else '')
        nums=[x for x in NUM.findall(re.sub(r'\d{4}年|\d{1,2}月|第\d', ' ', l))]
        mon=[]
        for b in range(max(0,k-12),k):
            ms=MON.findall(lines[b])
            if len(ms)>=1: mon=ms   # 1か月だけの表（今月と累計）も月を残す
        yr=re.findall(r'(20\d{2})年',' '.join(lines[max(0,k-30):k+1]))
        if len(nums)>=2: rows.append((lab+(('_'+sub) if sub else ''),' '.join(mon),' '.join(nums),yr[-1] if yr else ''))
    return rows

def urls_from_wikidata():
    """urls.csv が無い時: codes.csv（code の列）の会社の公式サイトを Wikidata（東証の銘柄コード P414/P249 と 公式サイト P856）から引く"""
    import json
    codes={r['code'][:4] for r in csv.DictReader(open(CODES,encoding='utf-8-sig'))}
    q='SELECT ?code ?site WHERE { ?c p:P414 ?st . ?st ps:P414 wd:Q217475 ; pq:P249 ?code . ?c wdt:P856 ?site . }'
    u='https://query.wikidata.org/sparql?format=json&query='+urllib.parse.quote(q)
    for k in range(8):   # Wikidata が 429（1分に1回まで）を返したら、75秒あけて8回まで聞き直す
        try: d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA,'Accept':'application/sparql-results+json'}),timeout=120).read()); break
        except urllib.error.HTTPError as e:
            if e.code!=429 or k==7: raise
            print('Wikidata 429、待つ',k+1); time.sleep(75)
    m={}
    for b in d['results']['bindings']:
        c=b['code']['value'].strip()[:4]
        if c in codes and c not in m: m[c]=b['site']['value']
    with open(f'{OD}/urls.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['code','url'])
        for c in sorted(m): w.writerow([c,m[c]])
    print('Wikidata で URL が見つかった',len(m),'/',len(codes))
    names={r['code'][:4]:re.sub(r'株式会社|（株）|\(株\)','',r.get('提出者名','') or '').strip() for r in csv.DictReader(open(CODES,encoding='utf-8-sig'))}
    for c in sorted(codes-set(m)):
        nm=names.get(c,'')
        if not nm: continue
        try:
            time.sleep(1)
            u='https://ja.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=3&srsearch='+urllib.parse.quote(f'{nm} {c}')
            hits=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=30).read())['query']['search']
            for h in hits:
                time.sleep(1)
                u2='https://ja.wikipedia.org/w/api.php?action=query&prop=pageprops&format=json&titles='+urllib.parse.quote(h['title'])
                pp=list(json.loads(urllib.request.urlopen(urllib.request.Request(u2,headers={'User-Agent':UA}),timeout=30).read())['query']['pages'].values())[0].get('pageprops',{})
                q=pp.get('wikibase_item')
                if not q: continue
                time.sleep(1)
                e=json.loads(urllib.request.urlopen(urllib.request.Request(f'https://www.wikidata.org/wiki/Special:EntityData/{q}.json',headers={'User-Agent':UA}),timeout=30).read())['entities'][q]['claims']
                tick=[x['qualifiers'].get('P249',[{}])[0].get('datavalue',{}).get('value','') for x in e.get('P414',[]) if 'qualifiers' in x]
                site=[x['mainsnak'].get('datavalue',{}).get('value') for x in e.get('P856',[])]
                if site and (c in [str(t)[:4] for t in tick] or nm[:4] in h['title']):
                    m[c]=site[0]; break
        except Exception: pass
    with open(f'{OD}/urls.csv','w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['code','url'])
        for c in sorted(m): w.writerow([c,m[c]])
    print('Wikipedia で足した後',len(m),'/',len(codes))

def main():
    if not os.path.exists(f'{OD}/urls.csv'): urls_from_wikidata()
    out=open(f'{OD}/getsuji_numbers.csv','w',newline='',encoding='utf-8'); w=csv.writer(out); w.writerow(['code','source_url','label','months_header','numbers','year_hint'])
    lg=open(f'{OD}/getsuji_log.csv','w',newline='',encoding='utf-8'); L=csv.writer(lg); L.writerow(['code','top','status','n_docs','n_rows','pdf_rows','html_rows','docs'])
    for r in csv.DictReader(open(f'{OD}/urls.csv',encoding='utf-8-sig')):
        code,top=r['code'],r['url'].strip(); seen=set(); docs=[]; pages=0; st='ok'
        try:
            if not allowed(top): L.writerow([code,top,'robots で断り',0,0]); continue
            IRK=r'IR|ir/|investor|投資家|株主|ライブラリ|library|news|ニュース|お知らせ|業績|決算|財務'
            MK=r'月次|既存店|売上速報|営業速報|monthly|getsuji|sales_?report|tsukiji'
            def page(u):
                nonlocal pages
                if pages>=15 or u in seen or not allowed(u): return None
                seen.add(u)
                try: b,ct=get(u); pages+=1
                except Exception: return None
                return b.decode('utf-8','ignore') if 'html' in ct.lower() or not ct else None
            seen.discard(top); html=page(top)
            if html is None: L.writerow([code,top,'トップが読めない',0,0]); continue
            dom=urllib.parse.urlparse(top).netloc.split('.')[-2:]
            def same(u): return urllib.parse.urlparse(u).netloc.split('.')[-2:]==dom
            def take(lk):
                for u,t in lk:
                    if re.search(MK,u+t,re.I) and u not in docs and len(docs)<3 and same(u) and allowed(u): docs.append(u)
            take(links(html,top))
            # sitemap.xml
            try:
                sm=page(f"{urllib.parse.urlparse(top).scheme}://{urllib.parse.urlparse(top).netloc}/sitemap.xml")
                if sm: take([(u,'') for u in re.findall(r'<loc>([^<]+)</loc>',sm)])
            except Exception: pass
            lv1=[u for u,t in links(html,top) if re.search(IRK,u+t,re.I) and same(u)][:4]
            for u1 in lv1:
                if len(docs)>=3: break
                h1=page(u1)
                if not h1: continue
                lk1=links(h1,u1); take(lk1)
                for u2 in [u for u,t in lk1 if re.search(IRK,u+t,re.I) and same(u)][:3]:
                    if len(docs)>=3: break
                    h2=page(u2)
                    if h2: take(links(h2,u2))
            nrow=0; npdf=0
            for u in docs:
                try: b,ct=get(u)
                except Exception: continue
                txt=text_of(b,ct,u)
                if 'html' in ct.lower():
                    pdfs=[x for x,t in links(b.decode('utf-8','ignore'),u) if x.lower().endswith('.pdf') and re.search(r'月次|monthly|getsuji|既存店|\d{4}',x+t,re.I) and allowed(x)][:1]
                    for x in pdfs:
                        try: b3,c3=get(x); txt+='\n'+text_of(b3,c3,x); u=u+' | '+x
                        except Exception: pass
                if not MON.search(txt) and 'html' in ct:   # 月次の一覧の頁なら、その中の PDF を1つ
                    pass
                for lab,mon,nums,yr in numbers_only(txt): w.writerow([code,u,lab,mon,nums,yr]); nrow+=1; npdf+=('.pdf' in u.lower())
                del txt,b
            if not docs: st='月次の頁が見つからない'
            L.writerow([code,top,st,len(docs),nrow,npdf,nrow-npdf,' '.join(docs)])
        except Exception as e:
            L.writerow([code,top,'読めない: '+type(e).__name__,len(docs),0])
        out.flush(); lg.flush()
if __name__=="__main__": main()

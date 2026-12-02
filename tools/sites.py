# 政府調達のサイトの確かめ 7: 落札実績の全件（2013〜2026年度）を実行機で開き、上場会社の名と合う件数だけを出す。中身は残さず、行も出さない。
import urllib.request,re,io,zipfile,csv,collections,time,unicodedata
UA='numbers-collector (slow)'
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=180) as r: return r.read()
def norm(s):
    s=unicodedata.normalize('NFKC',s).replace(' ','').replace('　','')
    for w in ('株式会社','(株)','有限会社','合同会社'): s=s.replace(w,'')
    return s
names={}
for r in csv.DictReader(open('names.csv',encoding='utf-8')): names[norm(r['提出者名'])]=r['証券コード'][:4]
print('上場の名',len(names))
U='https://api.p-portal.go.jp/pps-web-biz/UAB03/OAB0301?fileversion=v001&filename=successful_bid_record_info_all_'
for y in range(2013,2027):
    try: z=zipfile.ZipFile(io.BytesIO(get(U+f'{y}.zip')))
    except Exception as e: print(y,'読めない',getattr(e,'code',e)); continue
    n=hit=0; cos=set(); hb=0
    for nm in z.namelist():
        for r in csv.reader(io.StringIO(z.read(nm).decode('utf-8-sig','replace'))):
            if len(r)<8: continue
            n+=1; hb+=bool(r[7].strip()); c=names.get(norm(r[6]))
            if c: hit+=1; cos.add(c)
    print(y,'件',n,'法人番号あり',hb,'上場の名と合う件',hit,'会社',len(cos))
    time.sleep(5)

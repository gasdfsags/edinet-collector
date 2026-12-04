# 投信の有報（xbrl の zip）の本文から、持ち株の表（「銘柄」と「株数」を含む表）の行を抜く。
import zipfile,io,re,html
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s): super().__init__(); s.T=[]; s.cur=None; s.row=None; s.cell=None; s.txt=[]; s.depth=0
    def handle_starttag(s,t,a):
        if t=='table':
            s.depth+=1
            if s.depth==1: s.cur={'before':re.sub(r'\s+',' ',''.join(s.txt))[-200:],'rows':[]}
        elif t=='tr' and s.depth==1: s.row=[]
        elif t in('td','th') and s.row is not None: s.cell=[]
        elif t=='br' and s.cell is not None: s.cell.append(' ')
    def handle_endtag(s,t):
        if t=='table':
            if s.depth==1 and s.cur: s.T.append(s.cur); s.cur=None
            s.depth-=1
        elif t=='tr' and s.row is not None and s.depth==1:
            if any(c for c in s.row): s.cur['rows'].append(s.row)
            s.row=None
        elif t in('td','th') and s.cell is not None and s.row is not None:
            s.row.append(re.sub(r'\s+',' ',''.join(s.cell)).strip()); s.cell=None
    def handle_data(s,d):
        if s.cell is not None: s.cell.append(d)
        elif s.depth==0: s.txt.append(d); 
        if len(s.txt)>400: s.txt=s.txt[-200:]
def tables(zb):
    out=[]
    with zipfile.ZipFile(io.BytesIO(zb)) as z:
        for n in sorted(z.namelist()):
            if '/PublicDoc/' not in n or not n.endswith('.htm'): continue
            p=P(); p.feed(z.read(n).decode('utf-8','replace'))
            for k,t in enumerate(p.T):
                head=' '.join(' '.join(r) for r in t['rows'][:3])
                if '銘柄' in head and ('株数' in head or '株式数' in head or '数量' in head):
                    out.append((n.split('/')[-1][:7],k,t['before'],t['rows']))
    return out
if __name__=="__main__":
    import sys
    for f in sys.argv[1:]:
        T=tables(open(f,'rb').read())
        print(f.split('/')[-1],'表',len(T),'行',sum(len(t[3]) for t in T))
        for t in T[:4]: print('  ',t[0],t[1],'|',t[2][-80:],'|',t[3][:3])

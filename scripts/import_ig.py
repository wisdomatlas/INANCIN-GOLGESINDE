from pathlib import Path
import argparse, sqlite3, json, re, hashlib, unicodedata
import fitz

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.lower().replace('ı','i')) if c.isalnum())

GROUPS={1:{'tevhiddelilleriveyaratilisgayeleri':32,'ruhmelekcinveseytan':76,'kazakaderveatauzerinemulahazalar':224},2:{'peygamberimizinnubuvveti':20,'kuranikerim':120,'metafizikgerilimcemaatlesmesuurucihadvebazidusturlar':174}}

def entries(d,n):
    buf=''; result=[]; group=None; main=None; letter=None; number=None
    bookmarks={p for _,_,p in d.get_toc()[3:]}
    for page in list(d)[5: d.get_toc()[2][2]-1]:
        for line in page.get_text().splitlines():
            line=line.strip()
            if not line or line.isdigit() or line=='İçindekiler' or re.fullmatch(r'İnancın Gölgesinde\s*-\s*\d',line): continue
            buf=(buf[:-1]+line if buf.endswith('-') else (buf+' '+line).strip())
            if norm(buf) in GROUPS[n]:
                result.append((buf,GROUPS[n][norm(buf)],1,'group')); group=True; main=letter=number=None; buf=''; continue
            m=re.fullmatch(r'(.*?)\s*\.{3,}\s*(\d+)',buf)
            if not m: continue
            title=m[1].strip(); start=int(m[2])+1; buf=''
            if title=='Takdim': level=1; kind='preface'
            elif title=='BAŞLARKEN': level=1; kind='chapter'
            elif title=='Karma İndeks' or title.startswith('Kaynakların Tespitinde'): level=1; kind='index' if title=='Karma İndeks' else 'sources'
            elif start in bookmarks and (not re.match(r'^(\d+[.\-]|[a-zçğıöşü][.)])',title)) and (not result or result[-1][1]!=start or result[-1][3]=='group'):
                level=2 if group else 1; kind='chapter'; main=level; letter=number=None
            elif re.match(r'^[A-ZÇĞİÖŞÜ][.)]',title): level=(main or 2)+1; kind='section'; letter=level; number=None
            elif re.match(r'^\d+[.\-]',title): level=(letter or main or 2)+1; kind='section'; number=level
            elif re.match(r'^[a-zçğıöşü][.)]',title): level=(number or letter or main or 2)+1; kind='section'
            else: level=(number or letter or main or 2)+1; kind='section'
            result.append((title,start,level,kind))
    if buf: raise ValueError(f'Unparsed TOC: {buf}')
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('--source',type=Path,default=Path('.')); p.add_argument('--output',type=Path,default=Path('.')); a=p.parse_args(); root=a.output
    for folder in ['database','reports','public/covers']: (root/folder).mkdir(parents=True,exist_ok=True)
    tmp=root/'database/ig.tmp.sqlite'; tmp.unlink(missing_ok=True); c=sqlite3.connect(tmp); report=[]
    c.executescript('CREATE TABLE books(id INTEGER PRIMARY KEY,filename TEXT,pages INTEGER,sha256 TEXT); CREATE TABLE pages(book_id INTEGER,pdf_page INTEGER,printed_page INTEGER,raw_text TEXT,clean_text TEXT,PRIMARY KEY(book_id,pdf_page)); CREATE TABLE sections(id TEXT PRIMARY KEY,book_id INTEGER,level INTEGER,title TEXT,start_page INTEGER,end_page INTEGER,parent_id TEXT,kind TEXT,body TEXT);')
    try:
        for n in (1,2):
            matches=[f for f in a.source.glob('*.pdf') if norm(f.stem).startswith('inancingolgesinde'+str(n))]
            if len(matches)!=1: raise ValueError(f'Cilt {n}: {matches}')
            f=matches[0]
            with fitz.open(f) as d:
                assert len(d)==[328,289][n-1]
                c.execute('INSERT INTO books VALUES(?,?,?,?)',(n,f.name,len(d),hashlib.sha256(f.read_bytes()).hexdigest())); texts=[]
                for i,page in enumerate(d,1):
                    raw=page.get_text(); clean='\n'.join(l for l in raw.splitlines() if not re.fullmatch(r'İnancın Gölgesinde\s*-\s*\d',l.strip())).strip(); texts.append(clean)
                    c.execute('INSERT INTO pages VALUES(?,?,?,?,?)',(n,i,i-1 if i>=2 else None,raw,clean))
                es=entries(d,n); stack=[]; review=[]
                assert all(1<=e[1]<=len(d) for e in es)
                assert all(x[1]<=y[1] for x,y in zip(es,es[1:])), 'TOC order'
                for j,(title,start,level,kind) in enumerate(es):
                    while stack and stack[-1][0]>=level: stack.pop()
                    sid=f'ig-{n}-{j+1:03}'; parent=stack[-1][1] if stack else None
                    nxt=next((e[1] for e in es[j+1:] if e[2]<=level),len(d)+1); end=max(start,nxt-1)
                    if nxt==start: review.append(sid)
                    c.execute('INSERT INTO sections VALUES(?,?,?,?,?,?,?,?,?)',(sid,n,level,title,start,end,parent,kind,'\n\n'.join(texts[start-1:end]))); stack.append((level,sid))
                d[0].get_pixmap(matrix=fitz.Matrix(1.2,1.2),alpha=False).save(root/f'public/covers/{n}.png')
                report.append(dict(volume=n,pages=len(d),sections=len(es),groups=sum(e[3]=='group' for e in es),same_page_review=review,empty_pages=sum(not t for t in texts)))
        c.commit(); assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    finally: c.close()
    tmp.replace(root/'database/ig.sqlite'); (root/'reports/import-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8'); print(json.dumps(report,ensure_ascii=False,indent=2)); print('OK: SQLite integrity_check passed')
if __name__=='__main__': main()

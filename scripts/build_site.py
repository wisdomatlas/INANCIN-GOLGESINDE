from pathlib import Path
import pymupdf
import sqlite3,html,re,shutil,collections,unicodedata,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'dist'; BASE='/INANCIN-GOLGESINDE/'; SITE='İnancın Gölgesinde'; URL='https://arefozden.github.io'+BASE
E=lambda s:html.escape(str(s),quote=True)
def link(p,t):return f'<a href="{BASE}{p}">{E(t)}</a>'
NAV=[('','Ana Sayfa'),('kitaplar/','Kitaplar'),('bolumler/','Bölümler'),('konular/','Konular'),('kavramlar/','Kavramlar'),('indeksler/','İndeksler'),('kesfet/','Keşfet'),('arama/','Arama'),('okuma-listem/','Okuma Listem'),('notlarim/','Notlarım'),('istatistikler/','İstatistikler'),('hakkinda/','Hakkında')]
def page(p,t,b,reader=False):
 f=OUT/p/'index.html';f.parent.mkdir(parents=True,exist_ok=True);f.write_text(f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(t)} | {SITE}</title><meta name="description" content="{E(t)} – {SITE} dijital kütüphanesi"><link rel="canonical" href="{URL}{p}"><link rel="stylesheet" href="{BASE}style.css"><script defer src="{BASE}site.js"></script></head><body><header><div class="wrap"><a class="brand" href="{BASE}">{SITE}<small>DİJİTAL KÜTÜPHANE</small></a><button id="theme" aria-label="Tema değiştir">◐</button><nav>'+ ' '.join(link(*x) for x in NAV)+f'</nav></div></header><main class="wrap {"reading-page" if reader else ""}">{b}</main><footer><div class="wrap">{SITE} · M. Fethullah Gülen · <a href="https://arefozden.github.io/">JAO</a></div></footer></body></html>',encoding='utf-8')
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower().replace('ı','i')) if c.isalnum())
def source_breaks(book, texts):
 # Align geometry with the database's original extraction order.
 result={}
 with pymupdf.open(ROOT/book['filename']) as doc:
  for p,text in texts.items():
   raw=[]
   for block in doc[p-1].get_text('dict')['blocks']:
    for line in block.get('lines',[]):
     t=''.join(span['text'] for span in line['spans']).strip()
     if t and not re.fullmatch(r'İnancın Gölgesinde\s*-\s*\d',t):
      raw.append((t,line['bbox'],line['spans'][0]['size']))
   lines=text.splitlines(); result[p]=raw if [x[0] for x in raw]==[l.strip() for l in lines] else [(l.strip(),None,0) for l in lines]
 return result

def render_flow(records,title,strip_title,preserve=False):
 groups=[]; current=[]; prev=None; pages=[]; out=[]
 def flush():
  if not current:return
  text=current[0]
  for line in current[1:]:
   if re.search(r'[^\W\d_]-$',text) and re.match(r'[a-zçğıöşüâîû]',line):
    text=text[:-1]+line
   else:text+=' '+line
  out.append('<p dir="auto">'+E(re.sub(r'\s+',' ',text))+'</p>');current.clear()
 records=[(p,t,b,s) for p,t,b,s in records if t and not (b and b[1]<53 and t==str(p-1))]
 if strip_title:
  for k in range(1,min(4,len(records))+1):
   if norm(' '.join(r[1] for r in records[:k]))==norm(title):records=records[k:];break
 for p,t,b,size in records:
  if p not in pages:pages.append(p)
  arabic=bool(re.search(r'[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]',t))
  if preserve or arabic:
   flush();out.append('<p class="source-lines" dir="auto">'+E(t)+'</p>');prev=None;continue
  if prev:
   pp,pt,pb,ps=prev
   if b and pb:
    indent=b[0]>60 and b[0]<90
    gap=p==pp and b[1]-pb[3]>8
    sizechange=abs(size-ps)>1.8
    # Indented first lines, vertical gaps and footnote font changes mark paragraphs.
    if indent or gap or sizechange:flush()
   elif re.search(r'[.!?…]$',pt):flush()
  current.append(t);prev=(p,t,b,size)
 flush()
 if not out:return ''
 label=f'PDF {pages[0]}' if len(pages)==1 else f'PDF {pages[0]}–{pages[-1]}'
 return '<small class="pdf-source" data-pagefind-ignore>'+label+'</small>'+''.join(out)

def main():
 db=sqlite3.connect(ROOT/'database/ig.sqlite');db.row_factory=sqlite3.Row
 books=[dict(x) for x in db.execute('select * from books order by id')]; rows=[dict(x) for x in db.execute('select * from sections order by book_id,id')]; byid={x['id']:x for x in rows}; children=collections.defaultdict(list)
 for x in rows:children[x['parent_id']].append(x)
 assert len(rows)==313 and len(books)==2
 if OUT.exists():shutil.rmtree(OUT)
 OUT.mkdir();shutil.copytree(ROOT/'public/covers',OUT/'covers');shutil.copytree(ROOT/'web',OUT,dirs_exist_ok=True)
 def al(x):return link('bolum/'+x['id']+'/',x['title'])
 def tree(items):return '<ul class="tree">'+''.join('<li>'+al(x)+f' <small>PDF {x["start_page"]}</small>'+ ('<details><summary>Alt başlıklar</summary>'+tree(children[x['id']])+'</details>' if children[x['id']] else '')+'</li>' for x in items)+'</ul>'
 cards=''.join(f'<a class="book" href="{BASE}kitap/{b["id"]}/"><img src="{BASE}covers/{b["id"]}.png" alt="Cilt {b["id"]} kapağı"><strong>{SITE} {b["id"]}</strong><small>{b["pages"]} PDF sayfası</small></a>' for b in books)
 groups=[x for x in rows if x['kind']=='group']; groupcards='<div class="books">'+''.join('<div class="book">'+al(x)+f'<small>Cilt {x["book_id"]}</small></div>' for x in groups)+'</div>'
 page('','Ana Sayfa',f'<section class="hero"><p class="eyebrow">2 KİTAP · 6 ANA KONU · 617 PDF SAYFASI</p><h1>{SITE}</h1><p>M. Fethullah Gülen · Dijital Kütüphane</p>{link("konular/","Konuları keşfet")} · {link("arama/","Metinlerde ara")}</section><h2>Kitaplar</h2><div class="books">{cards}</div><h2>Konu atlası</h2>{groupcards}<h2>Okumaya devam et</h2><div id="resume">Henüz okuma geçmişi yok.</div>')
 page('kitaplar/','Kitaplar','<h1>Kitaplar</h1><div class="books">'+cards+'</div>');page('konular/','Konular','<h1>Konu atlası</h1>'+groupcards);page('bolumler/','Bölümler','<h1>İçindekiler</h1>'+''.join(f'<h2>Cilt {b["id"]}</h2>'+tree([x for x in children[None] if x['book_id']==b['id']]) for b in books))
 review=[]
 for b in books:
  n=b['id']; rr=[x for x in rows if x['book_id']==n]; page(f'kitap/{n}/',f'Cilt {n}',f'<h1>{SITE} {n}</h1><div class="bookhead"><img src="{BASE}covers/{n}.png" alt="Kapak"><p>{b["pages"]} PDF sayfası</p></div>'+tree([x for x in rr if not x['parent_id']]))
  texts={p:t for p,t in db.execute('select pdf_page,clean_text from pages where book_id=?',(n,))}; positions={}; breaks=source_breaks(b,texts)
  for x in rr:
   p=x['start_page']; lines=texts[p].splitlines(); target=norm(x['title']); matches=[i for i in range(len(lines)) for k in range(1,min(4,len(lines)-i)+1) if norm(' '.join(lines[i:i+k]))==target];positions[x['id']]=matches[0] if matches else None
  for i,x in enumerate(rr):
   sid=x['id']; start=x['start_page']; end=x['end_page']; nxt=rr[i+1] if i+1<len(rr) else None; a=positions[sid]; z=positions[nxt['id']] if nxt else None
   # Each heading owns text up to the next heading, including its boundary page.
   stop=nxt['start_page'] if nxt else b['pages']; uncertain=a is None or (nxt is not None and z is None) or (stop==start and z is not None and a is not None and z<=a)
   if uncertain:review.append(sid)
   chunks=[]; records=[]
   for p in range(start,stop+1):
    lines=texts[p].splitlines(); lo=a if p==start and a is not None and not uncertain else 0; hi=z if p==stop and nxt and z is not None and not uncertain else len(lines)
    records.extend((p,*r) for r in breaks[p][lo:hi])
   rendered=render_flow(records,x['title'],not uncertain,x['kind'] in ('index','sources'))
   if rendered:chunks.append(rendered)
   warning='<p class="notice">Başlık sınırı otomatik doğrulanamadı; komşu başlıkların metni de görünebilir.</p>' if uncertain else ''
   tools='<div class="tools" data-pagefind-ignore><button id="save">Kaydet</button><button id="done">Okundu</button><button id="smaller">A−</button><button id="larger">A+</button><button id="speak">Sesli oku</button><button id="stop">Durdur</button><label>Genişlik <select id="width"><option value="650">Dar</option><option value="850">Normal</option><option value="1100">Geniş</option></select></label><label>Satır aralığı <select id="spacing"><option value="1.5">Sık</option><option value="1.75">Normal</option><option value="2">Geniş</option></select></label><button id="focus">Odak modu</button><button id="cite">Kaynakçayı kopyala</button></div><div class="read-progress" role="progressbar" aria-label="Okuma ilerlemesi"><span></span></div>'
   parent=al(byid[x['parent_id']]) if x['parent_id'] else ''; title=E(x['title']); body=f'<p>{link(f"kitap/{n}/",f"Cilt {n}")} / {parent}</p><h1>{title}</h1>'+warning+tools+(tree(children[sid]) if children[sid] else '')+f'<article id="reader" data-pagefind-body data-id="{sid}" data-title="{title}" data-book="{n}" data-cite="{E(SITE+" – "+x["title"]+", PDF "+str(start))}"><span hidden data-pagefind-meta="title">{title}</span><span hidden data-pagefind-filter="Cilt">Cilt {n}</span>'+''.join(chunks)+'</article><label for="note">Kişisel not</label><textarea id="note" rows="4"></textarea><p>'+ (al(rr[i-1]) if i else '')+' · '+(al(nxt) if nxt else '')+'</p>';page('bolum/'+sid+'/',x['title'],body,True)
 page('indeksler/','İndeksler','<h1>Orijinal indeksler ve kaynakça</h1>'+tree([x for x in rows if x['kind'] in ('index','sources')]))
 page('kavramlar/','Kavramlar','<h1>Başlık dizini</h1><p>Orijinal bölüm başlıklarından oluşturulmuştur.</p><input id="filter" aria-label="Başlık ara" placeholder="Başlık ara"><ul id="filterlist" class="entries">'+''.join('<li>'+al(x)+'</li>' for x in sorted(rows,key=lambda x:x['title'].casefold()))+'</ul>')
 page('kesfet/','Keşfet','<h1>Keşfet</h1>'+groupcards+tree([x for x in rows if x['kind']=='chapter'][:12]))
 page('arama/','Arama',f'<h1>Metinlerde ara</h1><link rel="stylesheet" href="{BASE}pagefind/pagefind-ui.css"><div id="search"></div><script src="{BASE}pagefind/pagefind-ui.js"></script><script>if(window.PagefindUI)new PagefindUI({{element:"#search",showImages:false,baseUrl:"{BASE}"}})</script>')
 page('okuma-listem/','Okuma Listem','<h1>Okuma Listem</h1><div id="library"></div>');page('notlarim/','Notlarım','<h1>Notlarım</h1><button id="exportnotes">JSON yedekle</button><label>Yedekten birleştir <input type="file" id="importnotes" accept=".json"></label><div id="notes"></div>');page('istatistikler/','İstatistikler',f'<h1>İstatistikler</h1><p>2 kitap · 617 PDF sayfası · 313 içindekiler kaydı · 6 ana konu · {len(review)} otomatik sınır kontrolü gereken kayıt</p>');page('hakkinda/','Hakkında','<h1>Hakkında</h1><p>Metinler kaynak PDF dosyalarından otomatik aktarılmıştır. Başlık sınırları ve Arapça metinler kontrol gerektirebilir. PDF numaraları kaynak dosyaya aittir.</p>')
 (ROOT/'reports').mkdir(exist_ok=True);(ROOT/'reports/heading-review.txt').write_text('\n'.join(review),encoding='utf-8');(OUT/'.nojekyll').touch(); ns='http://www.sitemaps.org/schemas/sitemap/0.9';ET.register_namespace('',ns);root=ET.Element('{'+ns+'}urlset');
 for p in sorted(OUT.rglob('index.html')):ET.SubElement(ET.SubElement(root,'{'+ns+'}url'),'{'+ns+'}loc').text=URL+('' if p.parent==OUT else p.parent.relative_to(OUT).as_posix()+'/')
 ET.ElementTree(root).write(OUT/'sitemap.xml',encoding='utf-8',xml_declaration=True);print('Built',len(list(OUT.rglob('index.html'))),'pages;',len(review),'heading reviews')
if __name__=='__main__':main()

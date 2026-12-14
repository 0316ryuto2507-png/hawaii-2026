import json, re, urllib.request, urllib.parse, concurrent.futures
from html.parser import HTMLParser
from pathlib import Path
class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images={}
    def handle_starttag(self, tag, attrs):
        if tag=='meta':
            a=dict(attrs)
            key=a.get('property',a.get('name','')).lower()
            if key in ('og:image','og:image:secure_url','twitter:image','twitter:image:src') and a.get('content'):
                self.images.setdefault(key,a['content'])
class Cards(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active=False
        self.query=None
        self.urls={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='article':
            self.active=True
            self.query=None
        if self.active and tag=='img' and a.get('data-gallery-query'):
            self.query=a['data-gallery-query']
        if self.active and self.query and tag=='a':
            u=a.get('href','')
            host=urllib.parse.urlparse(u).hostname or ''
            if u.startswith('https://') and not ('google.' in host or host.endswith('goo.gl') or 'hibustrolley' in host):
                self.urls[self.query]=u
    def handle_endtag(self,tag):
        if tag=='article':
            self.active=False
def fetch(pair):
    query,url=pair
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; OahuTravelGuide/1.0)'})
        with urllib.request.urlopen(req,timeout=15) as r:
            p=Parser()
            p.feed(r.read(2000000).decode(r.headers.get_content_charset() or 'utf-8',errors='replace'))
            for key in ('og:image:secure_url','og:image','twitter:image','twitter:image:src'):
                if key in p.images:
                    img=urllib.parse.urljoin(r.url,p.images[key])
                    if urllib.parse.urlparse(img).scheme=='https':
                        return query,{'image':img,'source':url}
    except Exception as e:
        print(query, str(e)[:150])
    return query,None
c=Cards()
c.feed(Path('index.html').read_text(encoding='utf-8'))
path=Path('official-photos.json')
try:
    old=json.loads(path.read_text())
except Exception:
    old={}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    for q,result in pool.map(fetch,c.urls.items()):
        if result:
            old[q]=result
path.write_text(json.dumps({q:v for q,v in old.items() if q in c.urls},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Photos:',len(old),'/',len(c.urls))

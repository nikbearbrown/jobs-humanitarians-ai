import sys,json,re,urllib.request as req, urllib.robotparser as rp, urllib.parse as u, concurrent.futures as cf
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
base=Path(sys.argv[1])/'data'
read=lambda p:json.loads(p.read_text())
companies=read(base/'companies.json')
policy=read(base/'source-policy.json')
host=lambda s: (u.urlsplit(s).hostname or '').lower().removeprefix('www.')
denied={host(p['url']) for p in policy if p['status']=='held'}
denied.add('dmat.com')
agent='PublicJobsResearchBot/1.0 (+https://github.com/nikbearbrown/jobs-humanitarians-ai)'
def permitted(url):
    p=u.urlsplit(url)
    h=host(url)
    return p.scheme=='https' and not p.username and '.' in h and not re.fullmatch(r'[0-9.]+',h) and not any(h==x or h.endswith('.'+x) for x in denied)
class Stop(req.HTTPRedirectHandler):
    def redirect_request(self,*args): return None
def load(url,robots=True):
    op=req.build_opener(Stop)
    for i in range(5):
        if not permitted(url): return None,None,'policy_hold'
        if robots and not allowed(url): return None,None,'robots_hold'
        try:
            with op.open(req.Request(url,headers={'User-Agent':agent,'Accept':'text/html,text/plain'}),timeout=7) as f:
                return f.read(1500000).decode('utf-8','replace'),url,'ok'
        except req.HTTPError as e:
            if e.code in (301,302,303,307,308) and e.headers.get('Location'):
                url=u.urljoin(url,e.headers['Location']); continue
            return None,None,'http_'+str(e.code)
        except Exception: return None,None,'unreachable'
    return None,None,'redirect_limit'
@lru_cache(maxsize=1200)
def robots_for(origin):
    data,_,s=load(origin+'/robots.txt',False)
    if s=='http_404' or s=='http_410': return True
    if data is None: return False
    p=rp.RobotFileParser()
    p.parse(data.splitlines())
    return p
def allowed(url):
    p=u.urlsplit(url); rules=robots_for(p.scheme+'://'+p.netloc)
    return rules if isinstance(rules,bool) else rules.can_fetch(agent,url)
class Page(HTMLParser):
    def __init__(self,html):
        super().__init__(); self.links=[]; self.anchors=set(); self.words=[]; self.silent=False; self.feed(html)
    def handle_starttag(self,t,a):
        a=dict(a); self.anchors.update(x for x in (a.get('id'), a.get('name') if t=='a' else None) if x); self.silent=self.silent or t in ('script','style')
        if t=='a' and a.get('href'): self.links.append(a['href'])
        if t=='meta': self.words.append(a.get('content') or '')
    def handle_endtag(self,t):
        if t in ('script','style'): self.silent=False
    def handle_data(self,s):
        if not self.silent:self.words.append(s)
norm=lambda s:re.sub('[^a-z0-9]','',s.casefold())
key=lambda s:(host(s),u.unquote(u.urlsplit(s).path).rstrip('/'),u.urlsplit(s).query,u.unquote(u.urlsplit(s).fragment))
def mentions(p,name):
    # A company name must appear as words in the visible content or metadata.
    tokens=re.findall('[a-z0-9]+',name.casefold()); words=' '.join(re.findall('[a-z0-9]+',' '.join(p.words).casefold()))
    return bool(tokens and re.search(r'(?<!\w)'+r'\s*'.join(tokens)+r'(?!\w)',words))
def verify(c):
    oid=c['id']; website=c['website']; name=c['name']
    out={'id':oid,'status':'not_reviewed','routes':[]}
    if c['review_status']!='reviewed':return out
    if not permitted(website) or any(p['status']=='held' and (p['source'].casefold()==name.casefold() or p['source'].casefold().startswith(name.casefold()+' ')) for p in policy):
        out['status']='policy_hold'; return out
    html,w,status=load(website)
    out['status']=status
    if not html:return out
    main=Page(html)
    if host(website)!=host(w) or not mentions(main,name):
        out['status']='identity_not_reconfirmed';return out
    out.update(status='verified',website=w)
    for r in c.get('hiring_routes',[]):
        target,source=r['url'],r['source_url']
        rr=dict(url=target,status='not_eligible'); out['routes'].append(rr)
        if r['target_status']!='fetched' or r['scope']!='company' or r.get('via_entity_id') or host(source)!=host(w) or not permitted(target):continue
        if not re.search(r'career|jobs|hiring|join|work-with',target,re.I):continue
        if key(source)==key(w):
            page,src=main,w
        else:
            sh,src,st=load(source)
            if not sh or host(src)!=host(w):rr['status']='source_'+st;continue
            page=Page(sh)
        if key(target) not in {key(u.urljoin(src,a)) for a in page.links}:
            rr['status']='navigation_not_reconfirmed';continue
        th,tr,st=load(target)
        if not th:rr['status']='target_'+st;continue
        if key(tr)[:3]!=key(target)[:3]:
            rr['status']='target_redirect_changed';continue
        tp=Page(th)
        fragment=u.unquote(u.urlsplit(target).fragment)
        if fragment and fragment not in tp.anchors:
            rr['status']='anchor_not_reconfirmed';continue
        if fragment: tr=tr.split('#',1)[0]+'#'+u.urlsplit(target).fragment
        if not mentions(tp,name) and host(target)==host(w):
            rr['status']='target_identity_not_reconfirmed';continue
        visible=' '.join(tp.words).lower()
        if re.search(r'(?i)(?:page not found|application not found|site not found|this domain is for sale|this page doesn.t exist)',visible):
            rr['status']='not_a_recruiting_page';continue
        rr.update(status='verified',url=tr,source=src)
    return out
def main():
    with cf.ThreadPoolExecutor(max_workers=16) as pool:
        results=list(pool.map(verify,companies))
    for item in results:
        for route in item["routes"]:
            if route["status"] != "verified":
                route.pop("url",None)
    Path(sys.argv[2]).write_text(json.dumps(results,indent=2)+"\n")
    print(Counter(x["status"] for x in results), Counter(r["status"] for x in results for r in x["routes"]))

if __name__ == "__main__":
    main()

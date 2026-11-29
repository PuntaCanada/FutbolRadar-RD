"""Read-only live SEO diagnostic; never enables indexing or executes browser JS."""
import json
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from html.parser import HTMLParser

HOST="futbolradar-rd.pages.dev"
ORIGIN="https://"+HOST
NS="{http://www.sitemaps.org/schemas/sitemap/0.9}"

class SEO(HTMLParser):
    def __init__(self):
        super().__init__()
        self.noindex=False
        self.canonical=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="meta" and a.get("name","").lower()=="robots":
            self.noindex="noindex" in a.get("content","").lower()
        if tag=="link" and a.get("rel")=="canonical":
            self.canonical=a.get("href")

def fetch(path):
    try:
        with urlopen(Request(ORIGIN+path,headers={"User-Agent":"FutbolRadarSEOAudit/1.0"}),timeout=20) as r:
            raw=r.read(2000001)
            if len(raw)>2000000: raise ValueError("oversize")
            return {"status":r.status,"url":r.geturl(),"type":r.headers.get("Content-Type",""),"robots_header":r.headers.get("X-Robots-Tag","")},raw
    except HTTPError as e:
        return {"status":e.code,"url":e.geturl(),"type":e.headers.get("Content-Type","")},b""
    except Exception as e:
        return {"error":type(e).__name__},b""

def classify(results):
    sm,raw=results["sitemap"]
    rb,robots=results["robots"]
    pg,page=results["page"]
    parser=SEO()
    parser.feed(page.decode("utf-8",errors="replace"))
    text=robots.decode("utf-8",errors="replace")
    blocked=any(line.strip().lower()=="disallow: /" for line in text.splitlines())
    advertised=any(line.strip()=="Sitemap: "+ORIGIN+"/sitemap.xml" for line in text.splitlines())
    urls=[]
    kind="unavailable"
    if sm.get("status")==200:
        try:
            root=ET.fromstring(raw)
            if root.tag!=NS+"urlset": raise ValueError("wrong root")
            urls=[x.text or "" for x in root.findall(NS+"url/"+NS+"loc")]
            kind="xml_valid" if urls and all(urlsplit(u).scheme=="https" and urlsplit(u).netloc==HOST for u in urls) else "xml_invalid_urls"
        except (ET.ParseError,ValueError):
            kind="html_instead_of_xml" if b"<html" in raw[:4096].lower() or b"<!doctype html" in raw[:4096].lower() else "invalid_xml"
    same_host=all(urlsplit(meta.get("url","")).netloc==HOST for meta,_ in results.values())
    confirmed=same_host and all(meta.get("status")==200 for meta,_ in results.values()) and kind=="xml_valid" and advertised and not blocked and not parser.noindex and "noindex" not in pg.get("robots_header","").lower() and parser.canonical==ORIGIN+"/es/" and ORIGIN+"/es/" in urls
    return {"responses":{k:v[0] for k,v in results.items()},"sitemap_kind":kind,"url_count":len(urls),"robots_blocks_all":blocked,"robots_advertises_sitemap":advertised,"page_noindex":parser.noindex,"page_canonical":parser.canonical,"confirmed":confirmed}

if __name__=="__main__":
    print(json.dumps(classify({k:fetch(p) for k,p in {"sitemap":"/sitemap.xml","robots":"/robots.txt","page":"/es/"}.items()}),indent=2))

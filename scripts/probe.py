import urllib.request, xml.etree.ElementTree as ET, csv, io, sys, re
from datetime import date
from urllib.parse import urlsplit

feeds=['https://www.fedofutbol.do/feed/','https://www.futboltotalrd.com/feed/']
# Only repair bare ampersands in XML text/attributes, not CDATA, comments,
# processing instructions or existing entity references.
TOKEN = re.compile(rb'<!\[CDATA\[.*?\]\]>|<!--.*?-->|<\?.*?\?>|&(?!(?:amp|lt|gt|apos|quot|#[0-9]+|#x[0-9a-fA-F]+);)', re.S)

def parse_feed(raw):
 if re.search(rb'<!DOCTYPE', raw, re.I):
  raise ValueError('DOCTYPE not accepted in RSS audit')
 try:
  root=ET.fromstring(raw)
  repairs=0
 except ET.ParseError as original:
  fixed, repairs=TOKEN.subn(lambda m: b'&amp;' if m.group()==b'&' else m.group(),raw)
  repairs=fixed.count(b'&amp;')-raw.count(b'&amp;')
  if not repairs:
   raise
  try:
   root=ET.fromstring(fixed)
  except ET.ParseError as exc:
   raise ValueError(f'RSS remains invalid after {repairs} bare ampersand repairs: {exc}') from original
 if root.tag!='rss':
  raise ValueError('Expected RSS root')
 items=root.findall('./channel/item')
 def valid_link(item):
  try:
   link=urlsplit((item.findtext('link') or '').strip())
   return link.scheme in ('http','https') and bool(link.hostname)
  except ValueError:
   return False
 if not items or not any(valid_link(x) for x in items):
  raise ValueError('RSS has no items with valid HTTP(S) links')
 return items, repairs

def self_test():
 base=b'<rss><channel><item><title>A &amp; B</title><link>https://example.com/?a=1&amp;b=2</link></item></channel></rss>'
 assert parse_feed(base)[1]==0
 broken=base.replace(b'A &amp; B',b'A & B')
 items,n=parse_feed(broken)
 assert n==1 and items[0].findtext('title')=='A & B'
 cdata=base.replace(b'A &amp; B',b'<![CDATA[A & B]]>')
 assert parse_feed(cdata)[1]==0
 mixed=cdata.replace(b'a=1&amp;b=2',b'a=1&b=2')
 items,n=parse_feed(mixed)
 assert n==1 and items[0].findtext('title')=='A & B'
 for bad in [b'<html/>',b'<rss><channel/></rss>',base.replace(b'</item>',b'</wrong>'),base.replace(b'https://example.com/',b'javascript:'),b'<!DOCTYPE rss><rss/>']:
  try:
   parse_feed(bad)
  except (ET.ParseError,ValueError):
   continue
  raise AssertionError('Invalid feed unexpectedly accepted')
 print('RSS parser regression tests passed')

def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'FutbolRadarRD source audit'}),timeout=20) as r: return r.read(20_000_000)

def main():
 self_test()
 failed=False
 for url in feeds:
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'FutbolRadarRD source audit','Accept':'application/rss+xml, application/xml, text/xml;q=0.9'}),timeout=20) as response:
    raw=response.read(20_000_001)
    media=response.headers.get_content_type()
    final=response.geturl()
    print(url,'HTTP',response.status,'Content-Type',media,'final URL',final,flush=True)
    if len(raw)>20_000_000:
     raise ValueError('RSS response exceeds size limit')
    if media in ('text/html','application/xhtml+xml') or re.match(rb'\s*(?:<!doctype\s+html|<html\b)',raw,re.I):
     raise ValueError('Expected RSS/XML but received HTML; external source unavailable')
    if urlsplit(final).hostname not in (urlsplit(url).hostname, urlsplit(url).hostname.removeprefix('www.')):
     raise ValueError('Unexpected RSS redirect host')
   items,repairs=parse_feed(raw)
   if repairs:
    print(f'WARNING {url}: repaired {repairs} bare XML ampersands; source remains malformed')
   print(url,'items',len(items),'latest',items[0].findtext('pubDate'))
  except Exception as e: failed=True; print(url,type(e).__name__,str(e))
 try:
  url='https://raw.githubusercontent.com/martj42/international_results/master/results.csv'; rows=list(csv.DictReader(io.StringIO(get(url).decode('utf-8-sig')))); matches=[r for r in rows if 'Dominican Republic' in (r['home_team'],r['away_team'])]; assert matches; dates=[date.fromisoformat(r['date']) for r in matches]; print('National team candidate rows:',len(matches),min(dates),max(dates)); print('Audit only; no automatic publication before license and scope validation.')
 except Exception as e: failed=True; print('National dataset',type(e).__name__,str(e))
 return int(failed)

if __name__=='__main__':
 if sys.argv[1:]==['--self-test']:
  self_test()
 elif not sys.argv[1:]:
  sys.exit(main())
 else:
  sys.exit('Usage: probe.py [--self-test]')

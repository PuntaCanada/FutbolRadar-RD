"""Verify both opt-in indexing and default noindex builds without networking."""
import os, subprocess, sys, unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'public'
HOST='https://futbolradar-rd.pages.dev'
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'

def build(origin):
    subprocess.run([sys.executable,str(ROOT/'scripts/build.py')],cwd=ROOT,env={**os.environ,'SITE_URL':origin},check=True)

class SEO(unittest.TestCase):
    def test_production_and_reset(self):
        try:
            build(HOST)
            root=ET.parse(OUT/'sitemap.xml').getroot()
            self.assertEqual(root.tag,NS+'urlset')
            urls=[x.text for x in root.findall(NS+'url/'+NS+'loc')]
            self.assertGreater(len(urls),30)
            self.assertEqual(len(urls),len(set(urls)))
            titles=set()
            for url in urls:
                self.assertTrue(url.startswith(HOST+'/'))
                page=OUT/url[len(HOST):].strip('/')/'index.html'
                text=page.read_text(encoding='utf-8')
                self.assertIn('rel="canonical" href="'+url+'"',text)
                self.assertIn('hreflang="x-default"',text)
                title=text.split('<title>',1)[1].split('</title>',1)[0]
                self.assertNotIn(title,titles)
                titles.add(title)
                self.assertIn('name="description"',text)
                self.assertNotIn('FútbolRadar RD | FútbolRadar RD',title)
            self.assertIn('Sitemap: '+HOST+'/sitemap.xml',(OUT/'robots.txt').read_text())
        finally:
            build('')
        self.assertFalse((OUT/'sitemap.xml').exists())
        self.assertIn('Disallow: /',(OUT/'robots.txt').read_text())
        self.assertIn('content="noindex"',(OUT/'es/index.html').read_text())
    def test_invalid_origin(self):
        for origin in ('http://example.org','https://example.org/path','https://user@example.org','https://example.org?x=1'):
            result=subprocess.run([sys.executable,str(ROOT/'scripts/build.py')],cwd=ROOT,env={**os.environ,'SITE_URL':origin},capture_output=True)
            self.assertNotEqual(result.returncode,0)

if __name__=='__main__':
    unittest.main()

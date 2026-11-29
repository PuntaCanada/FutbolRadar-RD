import unittest
from production_seo_audit import classify,ORIGIN

def sample():
    def response(path,body):
        return ({"status":200,"url":ORIGIN+path},body.encode())
    return {
        "sitemap":response("/sitemap.xml",'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'+ORIGIN+'/es/</loc></url></urlset>'),
        "robots":response("/robots.txt","User-agent: *\nAllow: /\nSitemap: "+ORIGIN+"/sitemap.xml"),
        "page":response("/es/",'<html><link rel="canonical" href="'+ORIGIN+'/es/"></html>')
    }

class TestAudit(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(classify(sample())["confirmed"])
    def test_html(self):
        s=sample()
        s["sitemap"]=(s["sitemap"][0],b"<!doctype html><html>fallback</html>")
        r=classify(s)
        self.assertEqual(r["sitemap_kind"],"html_instead_of_xml")
        self.assertFalse(r["confirmed"])
    def test_noindex(self):
        s=sample()
        s["page"]=(s["page"][0],s["page"][1]+b'<meta name="robots" content="noindex">')
        self.assertFalse(classify(s)["confirmed"])
    def test_blocked(self):
        s=sample()
        s["robots"]=(s["robots"][0],b"User-agent: *\nDisallow: /")
        self.assertFalse(classify(s)["confirmed"])

import unittest,json,os
from unittest.mock import patch, MagicMock
from import_national import get
from import_national import parse
from national_integrity import validate_current, preserve, load
from copy import deepcopy
from pathlib import Path
p=Path(__file__).resolve().parents[1]
class Tests(unittest.TestCase):
 def test_import_auth(self):
  with patch.dict(os.environ, {'GITHUB_TOKEN':'test-token'}), patch('urllib.request.urlopen') as open_url:
   open_url.return_value.__enter__.return_value.read.return_value=b'fixture'
   get('https://api.github.com/repos/martj42/international_results')
   request=open_url.call_args.args[0]
   self.assertEqual(request.unredirected_hdrs.get('Authorization'),'Bearer test-token')
   self.assertNotIn('Authorization',request.headers)
   get('https://raw.githubusercontent.com/martj42/international_results/rev/results.csv')
   self.assertIsNone(open_url.call_args.args[0].get_header('Authorization'))
 def test_pages(self):
  for l in ['es','en','de','fr','it']:
   for s in ['', 'seleccion','liga','academias','fuentes','patrocinio']:
    text=(p/'public'/l/s/'index.html').read_text();self.assertIn(f'lang="{l}"',text);self.assertIn('/theme.js',text);self.assertNotIn('affiliate_id=',text)
 def test_analytics_scope(self):
  # The same suite supports both local noindex builds and production builds.
  header=(p/'public/_headers').read_text()
  page=(p/'public/de/index.html').read_text()
  production='href="https://futbolradar-rd.pages.dev/de/"' in page
  self.assertEqual('https://static.cloudflareinsights.com/beacon.min.js' in header,production)
  self.assertEqual('https://cloudflareinsights.com/cdn-cgi/rum' in header,production)
  self.assertEqual('class="analytics-info"' in page,production)
  self.assertNotIn("'unsafe-inline'",header)
  self.assertIn('name="robots" content="noindex"',(p/'public/index.html').read_text())
 def test_sponsor(self):
  s=json.loads((p/'data/sponsorship.json').read_text());self.assertFalse(s['enabled']);self.assertFalse(s['affiliateLinks']);self.assertEqual(s['placements'],[]);self.assertIn('youth',s['excludedSections'])
 def test_sources(self):
  sources=json.loads((p/'data/sources.json').read_text())
  self.assertEqual([x['id'] for x in sources if x['publish']],['national'])
  payload=json.loads((p/'data/national.json').read_text())
  if isinstance(payload,dict):
   self.assertEqual(payload,validate_current())
   baseline=load(p/'data/national-baseline.json')['matches']
   self.assertEqual(len(baseline),164)
   self.assertEqual((sum(x['gf']>x['ga'] for x in baseline),sum(x['gf']==x['ga'] for x in baseline),sum(x['gf']<x['ga'] for x in baseline)),(65,26,73))
   self.assertEqual((sum(x['gf'] for x in baseline),sum(x['ga'] for x in baseline)),(274,267))
   for l in ['es','en','de','fr','it']:
    self.assertIn('id="national-rows"',(p/'public'/l/'seleccion/index.html').read_text())
  else: self.fail('Committed national snapshot missing')
 def test_integrity(self):
  old=load(p/'data/national-baseline.json')
  new=deepcopy(old)
  self.assertEqual(preserve(old,new),0)
  new['matches'].pop()
  with self.assertRaises(ValueError): preserve(old,new)
  new=deepcopy(old); new['matches'][0]['gf']+=1
  with self.assertRaises(ValueError): preserve(old,new)
  new=deepcopy(old); new['matches'].append(deepcopy(new['matches'][-1]))
  with self.assertRaises(ValueError): preserve(old,new)
  new=deepcopy(old); row=deepcopy(new['matches'][-1]); row['opponent']='ZZ Test'; new['matches'].append(row)
  new['matches'].sort(key=lambda m:(m['date'],m['opponent']))
  self.assertEqual(preserve(old,new),1)
 def test_ldf(self):
  from ldf_view import D
  self.assertEqual(len(D['clubs']),8)
  self.assertEqual(len({x[0] for x in D['clubs']}),8)
  self.assertEqual(D['regularMatches'],8*14//2)
  self.assertEqual(len(D['champions']),11)
  self.assertEqual(D['matches'],[])
  self.assertEqual(D['standings'],[])
  self.assertFalse(D['embedEnabled'])
  self.assertEqual(set(D['clubFacts']),{slug for slug,name in D['clubs']})
  for fact in D['clubFacts'].values():
   self.assertTrue(fact['city'] and fact['stadium'] and fact['sources'])
   self.assertTrue(all(url.startswith('https://') for url in fact['sources']))
  for lang in ['es','en','de','fr','it']:
   overview=(p/'public'/lang/'liga/index.html').read_text()
   self.assertIn('id="ldf-season"',overview)
   for slug,name in D['clubs']:
    self.assertIn(f'/{lang}/liga/{slug}/',overview)
    profile=(p/'public'/lang/'liga'/slug/'index.html').read_text()
    self.assertIn(f'<html lang="{lang}">',profile)
    self.assertIn('id="club-facts"',profile)
    self.assertIn(D['clubFacts'][slug]['city'],profile)
    self.assertIn(D['stadiumReferenceSeason'],profile)
    self.assertNotIn('<iframe',profile)
 def test_players(self):
  from players_view import D,P
  self.assertEqual(len(P),18)
  self.assertEqual(len({x['id'] for x in P}),18)
  self.assertEqual(sum(x['source']=='fed' for x in P),17)
  for lang in ['es','en','de','fr','it']:
   page=(p/'public'/lang/'legionarios/index.html').read_text()
   self.assertEqual(page.count('class="player-card"'),18)
   for player in P:
    profile=(p/'public'/lang/'legionarios'/player['id']/'index.html').read_text()
    self.assertIn('id="player-profile"',profile)
    self.assertIn(D['sources'][player['source']]['date'],profile)
    self.assertNotIn('<img',profile)
 def test_player_careers(self):
  from players_view import CAREERS,P
  self.assertEqual(set(CAREERS['profiles']),{'junior-firpo','xavier-valdez','pablo-rosario','heinz-morschel','peter-gonzalez','noah-dollenmayer','edison-azcona','mariano-diaz'})
  for player in P:
   career=CAREERS['profiles'].get(player['id'])
   for lang in ['es','en','de','fr','it']:
    profile=(p/'public'/lang/'legionarios'/player['id']/'index.html').read_text()
    self.assertEqual('id="player-career"' in profile,bool(career))
    if career:
     self.assertEqual(set(career['text']),{'es','en','de','fr','it'})
     for url in career['sources']:
      self.assertIn(url,profile)
     self.assertIn(CAREERS['checked'],profile)
 def test_academies(self):
  from academies_view import A,D
  self.assertEqual(len(A),7)
  self.assertEqual(len({a['id'] for a in A}),7)
  for lang in ['es','en','de','fr','it']:
   overview=(p/'public'/lang/'academias/index.html').read_text()
   self.assertEqual(overview.count('class="academy-card"'),7)
   for a in A:
    self.assertIn('/'+lang+'/academias/'+a['id']+'/',overview)
    profile=(p/'public'/lang/'academias'/a['id']/'index.html').read_text()
    self.assertIn('id="academy-profile"',profile)
    self.assertIn(D['checked'],profile)
    self.assertIn(a['contact'],profile)
    self.assertNotIn('<img',profile)
 def test_women(self):
  from women_view import D
  self.assertEqual([(m['gf'],m['ga']) for m in D['matches']],[(2,2),(6,1),(8,0),(1,1)])
  for lang in ['es','en','de','fr','it']:
   profile=(p/'public'/lang/'femenino/index.html').read_text()
   self.assertIn('id="women-results"',profile)
   for m in D['matches']:
    self.assertIn(m['source'],profile)
   for y in D['youth']:
    self.assertIn(y['source'],profile)
 def test_parser(self):
  raw=b'date,home_team,away_team,home_score,away_score,tournament,city,country,neutral\n2000-01-01,Dominican Republic,Test,1,1,Friendly,City,Country,TRUE\n'
  shoot=b'date,home_team,away_team,winner\n2000-01-01,Dominican Republic,Test,Dominican Republic\n'
  m=parse(raw,shoot)[0];self.assertEqual((m['venue'],m['gf'],m['ga'],m['shootout']),('neutral',1,1,'win'))
  with self.assertRaises(ValueError): parse(raw+raw.splitlines()[1]+b'\n',shoot)
if __name__=='__main__':unittest.main(verbosity=2)

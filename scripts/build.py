import json, html, os
from national_view import render
from women_view import render_women, L as WOMEN_LABELS, D as WOMEN
from academies_view import render_academies, A
from players_view import render_players, P, L as PLAYER_LABELS
from ldf_view import render_ldf, D as LDF
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[1]
out=root/'public'; out.mkdir(exist_ok=True)
langs=json.loads((root/'data/translations.json').read_text()); sources=json.loads((root/'data/sources.json').read_text()); sponsor=json.loads((root/'data/sponsorship.json').read_text())
assert sponsor['enabled'] is False and not sponsor['placements'] and not sponsor['affiliateLinks']
sections=['','seleccion','liga','academias','fuentes','patrocinio']; base=os.getenv('SITE_URL','').rstrip('/')
if base:
 parsed=urlsplit(base)
 if parsed.scheme!='https' or not parsed.hostname or parsed.netloc!=parsed.hostname or parsed.path or parsed.query or parsed.fragment:
  raise ValueError('SITE_URL must be an HTTPS origin without a path, credentials or query')

# Only the explicitly approved public production origin receives the RUM allowance.
analytics_enabled = base == 'https://futbolradar-rd.pages.dev'
analytics_labels = {"es":"Privacidad","en":"Privacy","de":"Datenschutz","fr":"Confidentialité","it":"Privacy"}
analytics_notes = {"es":"Cloudflare Web Analytics mide visitas y rendimiento de las páginas públicas para estadísticas agregadas.","en":"Cloudflare Web Analytics measures public page visits and performance for aggregate statistics.","de":"Cloudflare Web Analytics misst Besuche und Leistungsdaten öffentlicher Seiten für aggregierte Statistiken.","fr":"Cloudflare Web Analytics mesure les visites et les performances des pages publiques pour des statistiques agrégées.","it":"Cloudflare Web Analytics misura le visite e le prestazioni delle pagine pubbliche per statistiche aggregate."}
(out/'_headers').write_text("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n  Content-Security-Policy: default-src 'self'; script-src 'self' https://static.cloudflareinsights.com/beacon.min.js; connect-src 'self' https://cloudflareinsights.com/cdn-cgi/rum; object-src 'none'; frame-ancestors 'none'; base-uri 'none'\n" if analytics_enabled else "/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n  Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'\n", encoding='utf-8')
def analytics_notice(lang):
 return ('<p class="analytics-info">'+html.escape(analytics_notes[lang])+' <a href="https://www.cloudflare.com/privacypolicy/" rel="noopener noreferrer">'+html.escape(analytics_labels[lang])+'</a>.</p>') if analytics_enabled else ''

def social_meta(title,description,url):
 if not base:return ''
 image=base+'/social-card.png'
 tags={'og:type':'website','og:site_name':'FútbolRadar RD','og:title':html.unescape(title),'og:description':description,'og:url':url,'og:image':image,'og:image:type':'image/png','og:image:width':'1200','og:image:height':'630','og:image:alt':'FútbolRadar RD','twitter:card':'summary_large_image','twitter:title':html.unescape(title),'twitter:description':description,'twitter:image':image,'twitter:image:alt':'FútbolRadar RD'}
 return ''.join('<meta '+('property' if k.startswith('og:') else 'name')+'="'+k+'" content="'+html.escape(v,quote=True)+'">' for k,v in tags.items())

SEO={"es":["Fútbol de República Dominicana","Archivo de partidos de la selección dominicana, clubes de la LDF, futbolistas en el extranjero, academias y fútbol femenino.","Selección de República Dominicana: resultados históricos","Resultados históricos de la selección masculina dominicana, con filtros por rival, torneo, fecha y sede.","Liga Dominicana de Fútbol (LDF)","Clubes de la LDF, formato de competición, palmarés y enlaces oficiales para consultar resultados y clasificación.","Academias de fútbol de República Dominicana","Directorio de academias de fútbol con ubicación, contacto oficial y fuentes.","Futbolistas dominicanos en el extranjero","Perfiles de futbolistas dominicanos, clubes documentados, posiciones y trayectoria.","Fútbol femenino de República Dominicana","Resultados documentados de la selección femenina y referencias a competiciones juveniles.","Perfil de","Fuentes y datos de fútbol dominicano","Información sobre las fuentes y el estado de validación de los datos.","Publicidad y patrocinio","Información sobre la política de publicidad y patrocinios."],"en":["Football in the Dominican Republic","Explore the Dominican national team match archive, LDF clubs, players abroad, football academies and women's football.","Dominican Republic national football team: historic results","Historical men's national team results, with filters for opponent, tournament, date and venue.","Dominican Football League (LDF)","LDF clubs, competition format, champions and official links to results and standings.","Football academies in the Dominican Republic","Directory of football academies with locations, official contacts and sources.","Dominican footballers abroad","Dominican football player profiles, documented clubs, positions and careers.","Dominican Republic women's football","Documented women's national team results and youth competition references.","Profile of","Dominican football data sources","Information about data sources and verification status.","Advertising and sponsorship","Information about advertising and sponsorship policy."],"de":["Fußball in der Dominikanischen Republik","Archiv der Nationalmannschaft, LDF-Vereine, Auslandsprofis, Fußballakademien und Frauenfußball.","Dominikanische Fußballnationalmannschaft: historische Ergebnisse","Historische Ergebnisse der Herren-Nationalmannschaft, filterbar nach Gegner, Wettbewerb, Datum und Spielort.","Dominikanische Fußballliga (LDF)","LDF-Vereine, Wettbewerbsformat, Meister und offizielle Links zu Ergebnissen und Tabellen.","Fußballakademien in der Dominikanischen Republik","Verzeichnis von Fußballakademien mit Standort, offiziellen Kontakten und Quellen.","Dominikanische Fußballprofis im Ausland","Spielerprofile mit dokumentierten Vereinen, Positionen und Karrierestationen.","Frauenfußball in der Dominikanischen Republik","Dokumentierte Ergebnisse des Frauen-Nationalteams und Hinweise zu Nachwuchswettbewerben.","Profil von","Quellen zum dominikanischen Fußball","Informationen zu Datenquellen und ihrem Prüfstatus.","Werbung und Sponsoring","Informationen zur Werbe- und Sponsoringrichtlinie."],"fr":["Football en République dominicaine","Archives des matchs de la sélection, clubs de LDF, joueurs à l'étranger, académies et football féminin.","Équipe nationale dominicaine de football : résultats historiques","Résultats historiques de la sélection masculine, filtrables par adversaire, compétition, date et lieu.","Ligue dominicaine de football (LDF)","Clubs de LDF, format, palmarès et liens officiels vers résultats et classements.","Académies de football en République dominicaine","Annuaire des académies de football avec lieux, contacts officiels et sources.","Footballeurs dominicains à l'étranger","Profils de joueurs dominicains, clubs documentés, postes et parcours.","Football féminin en République dominicaine","Résultats documentés de la sélection féminine et références aux compétitions de jeunes.","Profil de","Sources du football dominicain","Informations sur les sources et leur état de vérification.","Publicité et sponsoring","Informations sur la politique publicitaire et de sponsoring."],"it":["Calcio nella Repubblica Dominicana","Archivio della nazionale, club della LDF, giocatori all'estero, accademie e calcio femminile.","Nazionale dominicana di calcio: risultati storici","Risultati storici della nazionale maschile, filtrabili per avversario, torneo, data e sede.","Lega dominicana di calcio (LDF)","Club della LDF, formato, albo d'oro e collegamenti ufficiali a risultati e classifiche.","Accademie di calcio nella Repubblica Dominicana","Elenco delle accademie con sede, contatti ufficiali e fonti.","Calciatori dominicani all'estero","Profili dei calciatori dominicani, club documentati, ruoli e carriera.","Calcio femminile nella Repubblica Dominicana","Risultati documentati della nazionale femminile e riferimenti alle competizioni giovanili.","Profilo di","Fonti sul calcio dominicano","Informazioni sulle fonti e sullo stato di verifica.","Pubblicità e sponsorizzazioni","Informazioni sulle regole pubblicitarie e di sponsorizzazione."]}
urls=[]
for lang,t in langs.items():
 for i,section in list(enumerate(sections))+[(2,'liga/'+slug) for slug,name in LDF['clubs']]+[(0,'legionarios')]+[(0,'legionarios/'+p['id']) for p in P]+[(3,'academias/'+a['id']) for a in A]+[(0,'femenino')]:
  path=f'/{lang}/'+(section+'/' if section else ''); dest=out/path.strip('/');dest.mkdir(parents=True,exist_ok=True)
  nav=''.join(f'<a href="/{lang}/{s+"/" if s else ""}">{html.escape(t[j])}</a>' for j,s in enumerate(sections))
  nav+=f'<a href="/{lang}/legionarios/">{html.escape(PLAYER_LABELS[lang][0])}</a>'
  nav+=f'<a href="/{lang}/femenino/">{html.escape(WOMEN_LABELS[lang][0])}</a>'
  menu_label={'es':'Menú','en':'Menu','de':'Menü','fr':'Menu','it':'Menu'}[lang]
  nav_short={'es':['Inicio','Selección','LDF','Academias','Fuentes','Patrocinio','Legionarios','Femenino'],'en':['Home','National team','LDF','Academies','Sources','Sponsorship','Players abroad','Women'],'de':['Start','Nationalteam','LDF','Akademien','Quellen','Sponsoring','Auslandsprofis','Frauenfußball'],'fr':['Accueil','Sélection','LDF','Académies','Sources','Sponsoring','Joueurs expatriés','Football féminin'],'it':['Home','Nazionale','LDF','Accademie','Fonti','Sponsor','Giocatori all’estero','Femminile']}[lang]
  nav_paths=sections+['legionarios','femenino']
  nav=''.join(f'<a href="/{lang}/{key+"/" if key else ""}"'+(' aria-current="page"' if section==key or (key and section.startswith(key+'/')) else '')+'>'+html.escape(label)+'</a>' for key,label in zip(nav_paths,nav_short))
  switch=' '.join(f'<a hreflang="{l}" href="/{l}/{section+"/" if section else ""}">{l.upper()}</a>' for l in langs)
  alternate=''.join(f'<link rel="alternate" hreflang="{l}" href="{base}/{l}/{section+"/" if section else ""}">' for l in langs) if base else ''
  canonical=f'<link rel="canonical" href="{base}{path}">' if base else '<meta name="robots" content="noindex">'
  content=html.escape(t[8] if i==5 else t[7]); title=html.escape(t[i])
  if i==1: content=render(lang) or content
  if i==2:
   club=next((name for slug,name in LDF['clubs'] if section=='liga/'+slug),None)
   content=render_ldf(lang,club)
   if club: title=html.escape(club)
  if i==3:
   academy=next((a for a in A if section=='academias/'+a['id']),None)
   content=render_academies(lang,academy)
   if academy:title=html.escape(academy['name'])
  if i==4: content='<ul>'+''.join(f'<li><a href="{html.escape(s["url"],quote=True)}">{html.escape(s["id"])}</a> — {html.escape(s["status"])}</li>' for s in sources)+'</ul>'
  if section=='':
   title='FútbolRadar RD'
   labels={'es':['Partidos históricos','Legionarios','Academias','Clubes LDF'],'en':['Historical matches','Players abroad','Academies','LDF clubs'],'de':['Historische Spiele','Auslandsprofis','Akademien','LDF-Vereine'],'fr':['Matchs historiques','Joueurs à l’étranger','Académies','Clubs LDF'],'it':['Partite storiche','Giocatori all’estero','Accademie','Club LDF']}[lang]
   snapshot=json.loads((root/'data/national.json').read_text())
   matches=snapshot if isinstance(snapshot,list) else snapshot.get('matches',[])
   content='<div class="home-stats">'+''.join(f'<a href="/{lang}/{url}/"><strong>{n}</strong><span>{html.escape(label)}</span></a>' for n,label,url in zip([len(matches),len(P),len(A),len(LDF['clubs'])],labels,['seleccion','legionarios','academias','liga']))+'</div>'
   headings={'es':['Últimos partidos del archivo','Legionarios destacados','Clubes de la LDF','Selección femenina','Ver todos','Fecha del informe'],'en':['Latest archived matches','Featured players abroad','LDF clubs','Women’s national team','View all','Report date'],'de':['Neueste Archivspiele','Ausgewählte Auslandsprofis','LDF-Vereine','Frauen-Nationalteam','Alle ansehen','Berichtsdatum'],'fr':['Derniers matchs archivés','Joueurs à l’étranger','Clubs LDF','Sélection féminine','Tout voir','Date du rapport'],'it':['Ultime partite in archivio','Giocatori all’estero','Club LDF','Nazionale femminile','Vedi tutti','Data del resoconto']}[lang]
   def panel(title,body,url):
    return '<article class="home-panel"><h2>'+html.escape(title)+'</h2>'+body+'<a class="panel-link" href="/'+lang+'/'+url+'/">'+html.escape(headings[4])+' →</a></article>'
   recent=''.join('<div class="match-line"><small>'+html.escape(m['date'])+'</small><span>'+html.escape(m['opponent'])+'</span><strong>'+str(m['gf'])+':'+str(m['ga'])+'</strong></div>' for m in sorted(matches,key=lambda m:m['date'],reverse=True)[:4])
   featured=''.join('<a class="feature-player" href="/'+lang+'/legionarios/'+p['id']+'/"><strong>'+html.escape(p['name'])+'</strong><small>'+html.escape(p['club'])+'</small></a>' for p in P if p['id'] in ['junior-firpo','pablo-rosario','xavier-valdez','mariano-diaz'])
   clubs='<div class="club-links">'+''.join('<a href="/'+lang+'/liga/'+slug+'/">'+html.escape(name)+'</a>' for slug,name in LDF['clubs'])+'</div>'
   women=''.join('<div class="match-line"><small>'+html.escape(m['report'])+'</small><span>'+html.escape(m['opponent'][lang])+'</span><strong>'+str(m['gf'])+':'+str(m['ga'])+'</strong></div>' for m in reversed(WOMEN['matches']))
   content+='<div class="home-panels">'+panel(headings[0],recent,'seleccion')+panel(headings[1],featured,'legionarios')+panel(headings[2],clubs,'liga')+panel(headings[3],'<small>'+html.escape(headings[5])+'</small>'+women,'femenino')+'</div>'

  if section=='legionarios' or section.startswith('legionarios/'):
   player=next((p for p in P if section=='legionarios/'+p['id']),None)
   title=html.escape(player['name'] if player else PLAYER_LABELS[lang][0]); content=render_players(lang,player)
  if section=='femenino':
   title=html.escape(WOMEN_LABELS[lang][0]); content=render_women(lang)
  m=SEO[lang]
  group=section.split('/')[0]
  n={'':0,'seleccion':2,'liga':4,'academias':6,'legionarios':8,'femenino':10,'fuentes':13,'patrocinio':15}[group]
  seo_title=m[n]
  description=m[n+1]
  if '/' in section:
   seo_title=html.unescape(title)+' – '+m[n]
   description=m[12]+' '+html.unescape(title)+'. '+description
  alternate+=f'<link rel="alternate" hreflang="x-default" href="{base}/es/{section+"/" if section else ""}">' if base else ''
  page_title=html.escape(seo_title)+' | FútbolRadar RD'
  if '/' not in section: title=html.escape(m[n])
  (dest/'index.html').write_text(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{page_title}</title><meta name="description" content="{html.escape(description,quote=True)}">{canonical}{alternate}{social_meta(page_title,description,base+path)}<link rel="stylesheet" href="/style.css"><script defer src="/theme.js"></script></head><body><header><a class="brand" href="/{lang}/">⚽ FútbolRadar <b>RD</b></a><div>{switch} <button id="theme" aria-label="Light / dark">◐</button></div></header><nav aria-label="{menu_label}">{nav}</nav><main><div class="hero"><p>FÚTBOLRADAR RD</p><h1>{title}</h1><p>{html.escape(description)}</p></div><section>{content}</section></main><footer>FútbolRadar RD · <a href="/{lang}/fuentes/">{html.escape(t[4])}</a>{analytics_notice(lang)}</footer></body></html>',encoding='utf-8')
  urls.append(base+path)
(out/'index.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=/es/"><a href="/es/">FútbolRadar RD</a></html>')
(out/'robots.txt').write_text('User-agent: *\nDisallow: /\n' if not base else 'User-agent: *\nAllow: /\nSitemap: '+base+'/sitemap.xml\n')
if base:
 ns='http://www.sitemaps.org/schemas/sitemap/0.9'
 ET.register_namespace('',ns)
 sitemap=ET.Element('{'+ns+'}urlset')
 for url in sorted(set(urls)):
  ET.SubElement(ET.SubElement(sitemap,'{'+ns+'}url'),'{'+ns+'}loc').text=url
 ET.ElementTree(sitemap).write(out/'sitemap.xml',encoding='utf-8',xml_declaration=True)
elif (out/'sitemap.xml').exists(): (out/'sitemap.xml').unlink()

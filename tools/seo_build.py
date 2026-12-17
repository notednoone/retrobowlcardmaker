#!/usr/bin/env python3
"""Behind-the-scenes SEO for retrobowlcardmaker.com. Run from the repo root after cards are added or changed:
    python3 tools/seo_build.py [--ping]
It (1) makes a lossless .webp next to every card .png (checked pixel-for-pixel), (2) points the manifest at the .webp files,
(3) writes the hidden crawlable card list into album/1/index.html and the structured data into the home, album and about pages, (4) writes sitemap.xml and llms.txt,
and with --ping (5) tells IndexNow search engines (Bing and others) that the site changed. Nothing visible on the page changes."""
import os, re, sys, json, html, datetime, urllib.request
from PIL import Image
SITE='https://retrobowlcardmaker.com'
INDEXNOW_KEY='7aa548398a295e9adc90515eb69a24a9'
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
esc=lambda t: html.escape(str(t), quote=True)

def webp_all():
    made=0
    for d in ('data/thumbs','data/img'):
        for f in os.listdir(d):
            if not f.endswith('.png'): continue
            p=os.path.join(d,f); w=p[:-4]+'.webp'
            if os.path.exists(w) and os.path.getmtime(w)>=os.path.getmtime(p): continue
            im=Image.open(p); im.load(); im.save(w,'WEBP',lossless=True,method=6,exact=True)
            if Image.open(p).convert('RGBA').tobytes()!=Image.open(w).convert('RGBA').tobytes():
                os.remove(w); print('webp mismatch, kept png only:',p); continue
            made+=1
    return made

def fix_manifest():
    m=json.load(open('data/manifest.json'))
    for c in m['cards']:
        for k in ('thumb','front','back'):
            v=c.get(k)
            if v and v.endswith('.png') and os.path.exists('data/'+v[:-4]+'.webp'): c[k]=v[:-4]+'.webp'
    json.dump(m,open('data/manifest.json','w'),indent=1); return m

def stat_line(c):
    s=c.get('stats') or {}; p=c['position']; f=lambda n:f'{n:,}'
    parts=[f"{s['g']} games"] if s.get('g') else []
    if p=='QB': keys=[('yds','passing yards'),('td','TD passes'),('cmp','completions')]
    elif p=='RB': keys=[('ryds','rushing yards'),('rtd','rushing TDs'),('recyds','receiving yards')]
    elif p in ('WR','TE'): keys=[('rec','catches'),('yds','receiving yards'),('td','touchdowns')]
    elif p=='OL': keys=[('blk','blocks')]
    else: keys=[('tck','tackles'),('sck','sacks'),('int','interceptions')]
    parts+=[f'{f(s[k])} {l}' for k,l in keys if s.get(k)]
    if c.get('rings'): parts.append(f"{c['rings']} Retro Bowl ring{'s' if c['rings']>1 else ''}")
    if s.get('mvp'): parts.append(f"{s['mvp']} MVP")
    return ', '.join(parts)

def kind(c): return 'League Record Holder card' if c.get('kind')=='record' else 'Record Breaker card' if c.get('records') else 'Standard card'

def faq(page):
    out=[]
    for q,a in re.findall(r'<details name="faq"><summary>(.*?)</summary>(.*?)</details>',page,re.S):
        txt=' '.join(html.unescape(re.sub('<[^>]+>','',x)).strip() for x in re.findall(r'<p class="ans">(.*?)</p>',a,re.S))
        out.append({'@type':'Question','name':html.unescape(q),'acceptedAnswer':{'@type':'Answer','text':txt}})
    return out

def main():
    made=webp_all(); m=fix_manifest(); cards=m['cards']
    img=lambda p: f'{SITE}/data/{p}'
    rd=lambda f: open(f).read()
    def put(f,ld=None,cards_html=None):
        page=rd(f)
        if cards_html is not None:
            page=re.sub(r'<!--SEO:CARDS-->.*?<!--/SEO:CARDS-->',lambda _:f'<!--SEO:CARDS-->{cards_html}<!--/SEO:CARDS-->',page,flags=re.S)
        if ld is not None:
            j=json.dumps({'@context':'https://schema.org','@graph':ld},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
            page=re.sub(r'<!--SEO:LD-->.*?<!--/SEO:LD-->',lambda _:f'<!--SEO:LD--><script type="application/ld+json">{j}</script><!--/SEO:LD-->',page,flags=re.S)
        open(f,'w').write(page)
    A1='/album/1/'
    # hidden crawlable list, same cards the album shows
    li=''.join(f'<li><a href="{A1}#card-{esc(c["id"])}">{esc(c["name"])}, {esc(c["position_name"])}, {esc(c["team"])} ({kind(c)})</a>: {esc(stat_line(c))}</li>' for c in cards)
    lst=f'<ul class="seo-cards" aria-label="All cards">{li}</ul>'
    person={'@type':'Person','@id':SITE+'/#mike','name':'Mike','email':'mailto:mike@retrobowlcardmaker.com'}
    game={'@type':'VideoGame','name':'Retro Bowl','gamePlatform':'Nintendo Switch','publisher':{'@type':'Organization','name':'New Star Games'}}
    desc=lambda f: re.search(r'<meta name="description" content="([^"]*)"',rd(f)).group(1)
    site={'@type':'WebSite','@id':SITE+'/#site','url':SITE+'/','name':'Retro Bowl Card Maker','description':desc('index.html'),'inLanguage':'en','creator':{'@id':SITE+'/#mike'}}
    mod=m.get('updated') or datetime.date.today().isoformat()
    put('index.html',[site,person,{'@type':'WebPage','@id':SITE+'/#page','url':SITE+'/','name':'Retro Bowl Card Maker','isPartOf':{'@id':SITE+'/#site'},'about':game,'author':{'@id':SITE+'/#mike'},'primaryImageOfPage':SITE+'/og-image.png','dateModified':mod}])
    put('album/1/index.html',[site,person,
      {'@type':['WebPage','CollectionPage'],'@id':SITE+A1+'#page','url':SITE+A1,'name':'The Open Road (Album 1)','description':desc('album/1/index.html'),'isPartOf':{'@id':SITE+'/#site'},'about':game,
       'keywords':'Retro Bowl, player cards, pixel art, fan project, Nintendo Switch','author':{'@id':SITE+'/#mike'},'dateModified':mod,
       'mainEntity':{'@type':'ItemList','name':'The Open Road card album','numberOfItems':len(cards),'itemListElement':[
         {'@type':'ListItem','position':i+1,'item':{'@type':'ImageObject','name':f"{c['name']} ({c['position']}, {c['team']}) {kind(c)}",'contentUrl':img(c['front']),'thumbnailUrl':img(c.get('thumb') or c['front']),'caption':stat_line(c),'creator':{'@id':SITE+'/#mike'}}}
         for i,c in enumerate(cards)]}}],cards_html=lst)
    put('about/index.html',[site,person,{'@type':'FAQPage','@id':SITE+'/about/#faq','url':SITE+'/about/','mainEntity':faq(rd('about/index.html'))}])
    imgs=''.join(f'<image:image><image:loc>{esc(img(c["front"]))}</image:loc></image:image>' for c in cards)
    urls=f'<url><loc>{SITE}/</loc><lastmod>{mod}</lastmod></url>\n<url><loc>{SITE}{A1}</loc><lastmod>{mod}</lastmod>{imgs}</url>\n<url><loc>{SITE}{A1}rules/</loc></url>\n<url><loc>{SITE}/about/</loc></url>\n'
    open('sitemap.xml','w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n{urls}</urlset>\n')
    teams=sorted({c['team'] for c in cards})
    open('llms.txt','w').write(f'''# Retro Bowl Card Maker

> A fan project by Mike (mike@retrobowlcardmaker.com): photos of a player from the game Retro Bowl (Nintendo Switch) go in, and a two-sided pixel-art player card comes out.

How it works: Mike takes two photos of the TV, one of the player's profile and one of his stats screen, and asks for the card. The card maker reads the stats, rebuilds the player's face from the game's own pixels, dresses him in his team's colors, renders the front and back, and publishes the card to the site. The cards come from one long save in which one coach takes over a new team every four seasons.

The site is organised into albums, one per Retro Bowl save. Album 1, The Open Road, has {len(cards)} cards (teams: {", ".join(teams)}), leaderboards, an All-Stars lineup and the save's team-by-team history. It is not affiliated with New Star Games, and nothing is for sale.

## Pages
- [Home]({SITE}/): the albums, the latest cards and every update
- [The Open Road, Album 1]({SITE}/album/1/): the card binder, leaderboards, All-Stars and the save
- [House Rules]({SITE}/album/1/rules/): how the save is played and who gets a card
- [About]({SITE}/about/): why the project exists, how a card is made, FAQ
- [Card list (JSON)]({SITE}/data/manifest.json): every card with its stats

## Cards
''' + ''.join(f'- [{c["name"]}, {c["position_name"]}, {c["team"]} ({kind(c)})]({img(c["front"])}): {stat_line(c)}\n' for c in cards))
    print(f'webp made: {made}; cards: {len(cards)}; wrote page data, sitemap.xml, llms.txt')
    if '--ping' in sys.argv:
        body=json.dumps({'host':'retrobowlcardmaker.com','key':INDEXNOW_KEY,'keyLocation':f'{SITE}/{INDEXNOW_KEY}.txt','urlList':[SITE+'/',SITE+'/album/1/',SITE+'/album/1/rules/',SITE+'/about/',SITE+'/llms.txt',SITE+'/sitemap.xml']}).encode()
        try:
            r=urllib.request.urlopen(urllib.request.Request('https://api.indexnow.org/indexnow',data=body,headers={'Content-Type':'application/json; charset=utf-8'}),timeout=20)
            print('IndexNow:',r.status)
        except Exception as e: print('IndexNow ping failed (fine to ignore):',e)

if __name__=='__main__': main()

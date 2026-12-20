#!/usr/bin/env python3
# LekkeBru: downloads every named cafe / coffee shop with a map pin in Alicante (Spain) from OpenStreetMap
# and saves them to cafes-alicante.json (the app loads this file). Run on the Mac from the lekkebru folder.
import json, subprocess, sys, re, math
BOX='38.30,-0.56,38.42,-0.40'   # Alicante city and its nearby beaches
QUERY='[out:json][timeout:180];(nwr["amenity"="cafe"](%s);nwr["shop"="coffee"](%s);nwr["cuisine"="coffee_shop"](%s););out center tags;'%(BOX,BOX,BOX)
MIRRORS=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']
data=None
for m in MIRRORS:
    print('Asking',m,'(can take a minute or two)...',flush=True)
    r=subprocess.run(['curl','-s','-m','240','-A','LekkeBru-import/1.0 (lekkebru.com)','--data-urlencode','data='+QUERY,m],capture_output=True,text=True)
    try: data=json.loads(r.stdout); break
    except Exception: print('  no luck, trying the next one')
if not data: sys.exit('Could not reach OpenStreetMap. Try again in a few minutes.')
rows=[]
for e in data.get('elements',[]):
    t=e.get('tags',{});name=(t.get('name') or '').strip()
    lat=e.get('lat') or (e.get('center') or {}).get('lat');lng=e.get('lon') or (e.get('center') or {}).get('lon')
    if not name or lat is None or lng is None: continue   # named and pinned only
    if not re.search(r'[A-Za-zÀ-ÿ]{3}',name) or name.startswith('+'): continue   # drop phone numbers and symbols
    coffee_tag=(t.get('shop')=='coffee' or t.get('cuisine','').lower().find('coffee')>-1)
    coffee_name=re.search(r'caf[eéè]|coffee|espresso|roast|brew|cafeter|tea|bakery|pastry|bagel|brunch|kaffee|specialty|speciality|cafe',name,re.I)
    if not (coffee_tag or coffee_name): continue   # bars and restaurants tagged as cafes are left out
    if re.search(r'\bbar\b|sports|pub\b|restaurante?\b|pizzeria|hamburger',name,re.I) and not coffee_tag: continue
    sub=(t.get('addr:suburb') or t.get('addr:neighbourhood') or '').strip()
    street=' '.join(x for x in [t.get('addr:housenumber',''),t.get('addr:street','')] if x).strip()
    rows.append({'id':e['type'][0]+str(e['id']),'name':name,'lat':round(lat,5),'lng':round(lng,5),'area':sub or 'Alicante','street':street,'sub':sub,'web':(t.get('website') or t.get('contact:website') or '')})
seen=set();out=[]
for r in rows:
    k=(re.sub(r'[^a-z0-9]','',r['name'].lower()),round(r['lat'],3),round(r['lng'],3))
    if k in seen: continue
    seen.add(k)
    addr=', '.join(x for x in [r['street'],r['sub']] if x)
    out.append([r['id'],r['name'],r['lat'],r['lng'],r['area'],addr,r['web']])
out.sort(key=lambda x:(x[4],x[1]))
json.dump(out,open('cafes-alicante.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('\nSaved %d coffee spots to cafes-alicante.json'%len(out))
for n in [x[1] for x in out[:15]]: print('  ',n)

#!/usr/bin/env python3
# LekkeBru: downloads every named cafe / coffee shop with a map location in Gauteng (Johannesburg, Pretoria, Ekurhuleni)
# from OpenStreetMap and saves them to cafes-gauteng.json (the app loads this file).
import json, subprocess, re, sys, math
BOXES=['-26.55,27.60,-25.95,28.60','-26.00,27.80,-25.35,28.75']   # Johannesburg and Ekurhuleni, then Pretoria and Tshwane
def QRY(b): return '[out:json][timeout:180];(nwr["amenity"="cafe"](%s);nwr["shop"="coffee"](%s);nwr["cuisine"="coffee_shop"](%s););out center tags;'%(b,b,b)
MIRRORS=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']
elements=[]
for b in BOXES:
    data=None
    for m in MIRRORS:
        print('Asking',m,'for area',b,'(can take a minute or two)...',flush=True)
        r=subprocess.run(['curl','-s','-m','240','-A','LekkeBru-import/1.0 (lekkebru.com)','--data-urlencode','data='+QRY(b),m],capture_output=True,text=True)
        try: data=json.loads(r.stdout); break
        except Exception: print('  no luck, trying the next one')
    if not data: sys.exit('Could not reach OpenStreetMap. Try again in a few minutes.')
    elements+=data.get('elements',[])
data={'elements':elements}
ALIAS={'tshwane':'Pretoria','city of tshwane':'Pretoria','city of johannesburg':'Johannesburg','ekurhuleni':'Ekurhuleni'}
def clean(a): return ALIAS.get(a.strip().lower(),a.strip())
rows=[]
for e in data.get('elements',[]):
    t=e.get('tags',{});name=(t.get('name') or '').strip()
    lat=e.get('lat') or (e.get('center') or {}).get('lat');lng=e.get('lon') or (e.get('center') or {}).get('lon')
    if not name or lat is None or lng is None: continue
    sub=t.get('addr:suburb') or t.get('addr:city_district') or ''
    city=t.get('addr:city') or ''
    area=clean(sub) if sub else (clean(city) if city else '')
    street=' '.join(x for x in [t.get('addr:housenumber',''),t.get('addr:street','')] if x).strip()
    rows.append({'id':e['type'][0]+str(e['id']),'name':name,'lat':round(lat,5),'lng':round(lng,5),'area':area,'street':street,'sub':sub,'web':(t.get('website') or t.get('contact:website') or '')})
def d(a,b): return math.hypot((a['lat']-b['lat'])*111,(a['lng']-b['lng'])*92)
tagged=[r for r in rows if r['area']]
for r in rows:  # no suburb tag: borrow the nearest tagged neighbour's area (within 2 km)
    if not r['area']:
        best=min(tagged,key=lambda x:d(r,x),default=None)
        r['area']=best['area'] if best and d(r,best)<=2 else ('Pretoria' if r['lat']>-26.0 else 'Johannesburg')
seen=set();out=[]
for r in rows:  # drop exact duplicates (same name within 100 m)
    k=(re.sub(r'[^a-z0-9]','',r['name'].lower()),round(r['lat'],3),round(r['lng'],3))
    if k in seen: continue
    seen.add(k)
    addr=', '.join(x for x in [r['street'],r['sub']] if x)
    out.append([r['id'],r['name'],r['lat'],r['lng'],r['area'],addr,r['web']])
out.sort(key=lambda x:(x[4],x[1]))
json.dump(out,open('cafes-gauteng.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
from collections import Counter
print('\nSaved %d coffee spots to cafes-gauteng.json'%len(out))
for a,n in Counter(x[4] for x in out).most_common(12): print('  ',a,n)

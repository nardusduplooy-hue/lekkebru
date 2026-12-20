#!/usr/bin/env python3
# LekkeBru: gives each Gauteng spot its suburb, looked up from its map pin (OpenStreetMap Nominatim).
# Run from the lekkebru folder on the Mac: python3 suburbs_gauteng.py
# Only spots that already have a pin are kept. Spots with a real suburb are left alone.
# Spots still under a generic area (Johannesburg / Pretoria) get their suburb from the pin.
import json, time, subprocess, os
F='cafes-gauteng.json'
CACHE=os.path.expanduser('~/lekkebru-suburb-cache.json')  # outside the repo, so it is never committed
GENERIC={'johannesburg','pretoria','pritoria','tshwane','city of johannesburg','city of tshwane','ekurhuleni',''}
ALIAS={'pritoria':'Pretoria','tshwane':'Pretoria','city of tshwane':'Pretoria','city of johannesburg':'Johannesburg'}
KEYS=['suburb','neighbourhood','city_district','quarter','village','hamlet','town','city']
cache=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
def save_cache():
    json.dump(cache,open(CACHE,'w'))
def rev(lat,lng):
    k='%.4f,%.4f'%(lat,lng)
    if k in cache: return cache[k]
    url='https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=16&addressdetails=1&lat=%s&lon=%s'%(lat,lng)
    out=''
    for _ in range(3):
        out=subprocess.run(['curl','-s','-m','30','-A','LekkeBru-suburbs/1.0 (lekkebru.com)',url],capture_output=True,text=True).stdout
        if out.strip(): break
        time.sleep(3)
    try: a=json.loads(out).get('address',{})
    except Exception: return None   # failed lookup: not cached, spot keeps its area
    res=''
    for key in KEYS:
        if a.get(key): res=a[key]; break
    cache[k]=res
    time.sleep(1.1)                 # Nominatim allows about one request per second
    return res
rows=json.load(open(F,encoding='utf-8'))
rows=[r for r in rows if r[2] is not None and r[3] is not None]   # pins only
todo=[r for r in rows if r[4].strip().lower() in GENERIC]
print('Spots to look up: %d'%len(todo),flush=True)
changed=failed=0
for i,r in enumerate(todo,1):
    res=rev(r[2],r[3])
    if res is None: failed+=1
    elif res and res!=r[4]:
        r[4]=ALIAS.get(res.lower(),res); changed+=1
    if i%25==0: save_cache(); print('  %d/%d'%(i,len(todo)),flush=True)
save_cache()
for r in rows:   # tidy the lowercase duplicates ("johannesburg" -> "Johannesburg")
    a=r[4].strip()
    a=ALIAS.get(a.lower(),a)
    if a and a==a.lower(): a=a[0].upper()+a[1:]
    r[4]=a
rows.sort(key=lambda x:(x[4],x[1]))
json.dump(rows,open(F,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
from collections import Counter
print('\nSaved %d spots. Changed %d, failed lookups %d.'%(len(rows),changed,failed))
for a,n in Counter(x[4] for x in rows).most_common(40): print('  ',a,n)

#!/usr/bin/env python3
# LekkeBru: fills in map pins for spots that have none, using OpenStreetMap.
import re, json, time, subprocess, urllib.parse, shutil, sys
F='index.html'
src=open(F,encoding='utf-8').read()
shutil.copy(F,'index.before-pins.html')
BOX=(-34.5,-33.5,18.3,19.3)  # Strand / Gordon's Bay / Somerset West region
def geo(q):
    url='https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=za&q='+urllib.parse.quote(q)
    try:
        out=subprocess.run(['curl','-s','-A','LekkeBru-pin-helper/1.0 (lekkebru.com)',url],capture_output=True,text=True,timeout=30).stdout
        r=json.loads(out)
    except Exception: return None
    time.sleep(1.2)
    if not r: return None
    la,lo=float(r[0]['lat']),float(r[0]['lon'])
    if BOX[0]<=la<=BOX[1] and BOX[2]<=lo<=BOX[3]: return round(la,5),round(lo,5),r[0].get('display_name','')
    return None
lines=src.split('\n');done=[];miss=[]
for i,l in enumerate(lines):
    if 'lat:null,lng:null' not in l or not l.lstrip().startswith(',{id:'): continue
    name=re.search(r"name:(\"[^\"]*\"|'[^']*')",l).group(1)[1:-1]
    addr=(re.search(r"addr:(\"[^\"]*\"|'[^']*')",l) or [None,"''"])[1][1:-1]
    area=re.search(r"area:(\"[^\"]*\"|'[^']*')",l).group(1)[1:-1]
    tries=[]
    if re.search(r'\d',addr): tries.append(addr+', South Africa')
    tries.append(name+', '+area+', South Africa')
    res=None
    for q in tries:
        res=geo(q)
        if res: break
    if res:
        lines[i]=l.replace('lat:null,lng:null','lat:%s,lng:%s'%(res[0],res[1]),1)
        done.append((name,res))
    else: miss.append(name)
open(F,'w',encoding='utf-8').write('\n'.join(lines))
print('\nPINNED (%d). Tap each link to check it is the right place:'%len(done))
for n,r in done: print(' -',n,'->','https://www.google.com/maps?q=%s,%s'%(r[0],r[1]))
print('\nNOT FOUND (%d), these still need a hand-dropped pin:'%len(miss))
for n in miss: print(' -',n)

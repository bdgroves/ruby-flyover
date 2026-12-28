"""A seventh place to stand, and what the Van Allen Probes heard that night."""
import re
src=open('iceland/ground3.py').read(); exec(src[:src.index("glo=[")])     # the same helpers as before
import shutil,subprocess
OV=('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter')
def osm(Q):
    for ep in OV:
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(ep,data=('data='+urllib.parse.quote(Q)).encode(),headers=H),timeout=170).read())
        except Exception as e: print('  ',ep[8:30],str(e)[:80]); time.sleep(3)
j=osm('[out:json][timeout:90];(nwr(63.9,-22.2,64.25,-21.4)[amenity=prison];nwr(63.9,-22.2,64.25,-21.4)[name~"IKEA"];);out center tags;') or {'elements':[]}
for e in j['elements']: print(e.get('tags',{}).get('name'),e.get('tags',{}).get('amenity') or e.get('tags',{}).get('shop'),e.get('center') or (e.get('lat'),e.get('lon')))
k,la,lo='holmsheidi',64.0996,-21.6962
Q=f'[out:json][timeout:120];(way(around:3500,{la},{lo})[building];relation(around:3500,{la},{lo})[building];way(around:9000,{la},{lo})[natural=water];relation(around:14000,{la},{lo})[natural=water];way(around:6000,{la},{lo})[waterway];way(around:6000,{la},{lo})[highway];);out geom;'
q=osm(Q); json.dump(q,open(f'{O}/osm_{k}.json','w')); print(k,len(q['elements']))
x,y=tr.transform(lo,la); R=3200; x0=round((x-R)/2)*2; y1=round((y+R)/2)*2; z=read(arctic(la,lo,R,2),x0,y1,3200,3200,2,Resampling.bilinear)[0]; print('2 m',np.isfinite(z).mean(),np.nanpercentile(z,[0,50,100])); np.savez_compressed(f'{O}/dem2_{k}.npz',z=np.where(np.isfinite(z),np.round(z*20),-32000).astype('int16'),x0=x0,y1=y1)
print('== Van Allen Probes'); import cdflib; B='https://spdf.gsfc.nasa.gov/pub/data/rbsp/'
def ls(u):
    h=(get(u,60) or b'').decode('utf8','ignore'); return re.findall(r'href="([^"/?][^"]*)"',h),h
for s in 'ab':
    for d in ('waveform-continuous-burst','waveform','spectral-matrix-diagonal','spectral-matrix-diagonal-merged'):
        L,h=ls(f'{B}rbsp{s}/l2/emfisis/wfr/{d}/2017/'); M=[f for f in L if re.search('2017030[12]',f)]
        for f in M: m=re.search(re.escape(f)+r'.*?(\d[\d.]*[KMG])',h,re.S); print(s,d,f,m.group(1) if m else '')
    for d in ('ephemeris/ect-mageph/def-1min-t89q/2017/','ephemeris/ect-mageph/def-1min-op77q/2017/'):
        L,h=ls(f'{B}rbsp{s}/{d}'); M=[f for f in L if re.search('2017030[12]',f)]; print(s,d,M,len(L),L[:6])
        for f in M:
            open('/tmp/e.cdf','wb').write(get(f'{B}rbsp{s}/{d}{f}',120)); c=cdflib.CDF('/tmp/e.cdf'); v=c.cdf_info().zVariables
            if f==M[0]: print(v)
            t=cdflib.cdfepoch.to_datetime(c.varget('Epoch')) if 'Epoch' in v else None
            nm=[n for n in v if re.search(r'^(CDMAG_MLT|EDMAG_MLT|Lm_eq|Lstar|ED_MLT|Rgeo_LatLonRad|Pfn_geod_LatLon|L|Kp|Pfn_CD_MLAT|InvLat_eq)$',n)]
            np.savez(f'{O}/eph_{s}_{f.split("_")[-2] if "_v" in f else f[-20:-4]}.npz',t=np.array(t).astype('datetime64[s]').astype('int64') if t is not None else 0,**{n:np.asarray(c.varget(n)) for n in nm}); print(nm)
        if M: break

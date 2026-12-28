"""What was measured over Iceland, Feb 27 to Mar 4, 2017."""
import urllib.request, urllib.parse, re, json, os, sys, time
O='out'; os.makedirs(O,exist_ok=True); H={'User-Agent':'map-data-fetch/1.0'}
def get(u,t=90):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=t).read()
        except Exception as e: err=e; time.sleep(2)
    print('  FAIL',u[:140],err); return None
def save(n,b):
    if b: open(f'{O}/{n}','wb').write(b); print('  saved',n,len(b))
    return b
def ls(u,pat='.'):
    b=get(u,40); 
    if not b: return []
    L=[x for x in re.findall(r'href="([^"?]+)"',b.decode('utf8','ignore')) if re.search(pat,x)]; return L
print('== magnetometers'); B='https://spdf.gsfc.nasa.gov/pub/data/themis/thg/l2/mag/'
S=ls(B); print(len(S),' '.join(x.strip('/') for x in S)[:1500])
for st in ('lrv','hll','amk','sco','tjo','hus','aey','faro','ler','snk'):
    L=ls(f'{B}{st}/2017/','201703|201702'); 
    if L: print(st,len(L),L[:1])
    for f in L:
        if re.search('2017(0228|030[1-4])',f): save(f.split('/')[-1],get(f'{B}{st}/2017/{f}'))
print('== solar wind'); 
for m in ('201702','201703'):
    b=get(f'https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/monthly_1min/omni_min{m}.asc',200)
    if b: 
        t=[l for l in b.decode().split('\n') if l[:4]=='2017' and 58<=int(l.split()[1])<=63]; open(f'{O}/omni_{m}.txt','w').write('\n'.join(t)); print('  omni',m,len(t))
print('== Kp'); save('kp.json',get('https://kp.gfz.de/app/json/?start=2017-02-26T00:00:00Z&end=2017-03-05T23:59:59Z&index=Kp') or get('https://kp.gfz-potsdam.de/app/json/?start=2017-02-26T00:00:00Z&end=2017-03-05T23:59:59Z&index=Kp'))
print('== DMSP SSUSI')
for b in ('https://cdaweb.gsfc.nasa.gov/pub/data/dmsp/','https://spdf.gsfc.nasa.gov/pub/data/dmsp/'):
    print(b,ls(b)[:30])
for sc in ('f16','f17','f18','f19'):
    for doy in ('059','060','061','062'):
        for u in (f'https://cdaweb.gsfc.nasa.gov/pub/data/dmsp/dmsp{sc}/ssusi/level2/edr-aurora/2017/{doy}/',f'https://spdf.gsfc.nasa.gov/pub/data/dmsp/dmsp{sc}/ssusi/data/edr-aurora/2017/{doy}/',f'https://ssusi.jhuapl.edu/data_products?spc={sc}&type=edr-aur&year=2017&Doy={doy}'):
            try: b=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read().decode('utf8','ignore'); L=re.findall(r'href="([^"]+)"',b); print(sc,doy,u[:60],len(b),[x for x in L if 'NC' in x.upper()][:2],len(L)); break
            except Exception as e: print(sc,doy,u[8:40],str(e)[:60])
print('== GIBS night images'); W='https://gibs.earthdata.nasa.gov/wms/epsg3413/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&SRS=EPSG:3413&FORMAT=image/png&WIDTH=2000&HEIGHT=2000&STYLES=&BBOX='
# Iceland in 3413 is near x=970000..1900000 y=-2700000..-2100000
cap=get('https://gibs.earthdata.nasa.gov/wms/epsg3413/best/wms.cgi?SERVICE=WMS&REQUEST=GetCapabilities',200)
if cap:
    c=cap.decode('utf8','ignore'); N=sorted(set(re.findall(r'<Name>([^<]*(?:DayNight|Night|DNB)[^<]*)</Name>',c))); print(N)
    for n in N:
        i=c.find(f'<Name>{n}</Name>'); m=re.search(r'<Dimension name="time"[^>]*>([^<]*)<',c[i:i+4000]) or re.search(r'<Extent name="time"[^>]*>([^<]*)<',c[i:i+4000]); print('  ',n,(m[1][:200] if m else ''))
    for n in N:
        if 'SNPP' in n and 'Day' in n:
            for d in ('2017-02-28','2017-03-01','2017-03-02','2017-03-03'): save(f'gibs_{n}_{d}.png',get(W+'600000,-3100000,2100000,-1600000'+f'&LAYERS={n}&TIME={d}'))
for n in ('MODIS_Terra_CorrectedReflectance_TrueColor','VIIRS_SNPP_CorrectedReflectance_TrueColor'):
    for d in ('2017-02-28','2017-03-01','2017-03-02','2017-03-03'): save(f'gibs_{n}_{d}.png',get(W+'600000,-3100000,2100000,-1600000'+f'&LAYERS={n}&TIME={d}'))
print('== weather')
P={'thingvellir':(64.2555,-21.128),'gullfoss':(64.325,-20.124),'geysir':(64.312,-20.301),'langjokull':(64.644,-20.562),'hraunfossar':(64.702,-20.978),'reykjavik':(64.148,-21.94)}
for k,(a,b) in P.items():
    save(f'era5_{k}.json',get(f'https://archive-api.open-meteo.com/v1/archive?latitude={a}&longitude={b}&start_date=2017-02-28&end_date=2017-03-03&hourly=temperature_2m,cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,wind_speed_10m,wind_direction_10m,snow_depth,snowfall,relative_humidity_2m&timezone=UTC'))
for st in ('BIRK','BIKF','BIAR','BIEG'):
    save(f'metar_{st}.csv',get(f'https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station={st}&data=all&year1=2017&month1=2&day1=28&year2=2017&month2=3&day2=4&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&trace=T&direct=no&report_type=3&report_type=4'))
print('== Japanese all-sky cameras in Iceland')
for u in ('http://pc115.seg20.nipr.ac.jp/www/AQVN/evs1.html','http://pc115.seg20.nipr.ac.jp/www/opt/index.html','http://pc115.seg20.nipr.ac.jp/www/','http://polaris.nipr.ac.jp/~aurora/','http://iugonet0.nipr.ac.jp/data/','http://iugonet0.nipr.ac.jp/data/asi/','http://www.norduria.is/','http://pc115.seg20.nipr.ac.jp/www/AQVN/index.html'):
    try: b=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=25).read(); print(u,len(b),re.sub(r'\s+',' ',b.decode('utf8','ignore'))[:500])
    except Exception as e: print(u,str(e)[:90])
print('== terrain and winter pictures')
for u in ('https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1.json','https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/2m.json'):
    b=get(u,60); print(u[-30:],len(b or b''))
q={"collections":["sentinel-2-l1c"],"bbox":[-22.8,63.9,-19.6,65.0],"datetime":"2017-02-20T00:00:00Z/2017-04-10T00:00:00Z","limit":100}
for col in ('sentinel-2-l1c','sentinel-2-l2a','landsat-c2-l2'):
    q['collections']=[col]
    try:
        r=json.loads(urllib.request.urlopen(urllib.request.Request('https://earth-search.aws.element84.com/v1/search',data=json.dumps(q).encode(),headers={**H,'content-type':'application/json'}),timeout=60).read())
        for f in sorted(r['features'],key=lambda f:f['properties'].get('eo:cloud_cover',100))[:14]: print(col,f['id'],f['properties']['datetime'][:16],round(f['properties'].get('eo:cloud_cover',-1)),f['properties'].get('grid:code'))
    except Exception as e: print(col,str(e)[:120])

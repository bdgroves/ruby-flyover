"""Terrain, snow, places and more aurora scans for southwest Iceland."""
import os, json, re, time, urllib.request, urllib.parse, numpy as np, rasterio, warnings
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_origin
from rasterio.enums import Resampling
from rasterio.merge import merge
from pyproj import Transformer
warnings.simplefilter('ignore')
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',AWS_NO_SIGN_REQUEST='YES',GDAL_HTTP_MAX_RETRY='6',GDAL_HTTP_RETRY_DELAY='2',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif,.vrt,.jp2',GDAL_HTTP_MULTIRANGE='YES')
O='out'; os.makedirs(O,exist_ok=True); H={'User-Agent':'map-data-fetch/1.0'}
S={'thingvellir':(64.2555,-21.1279),'gullfoss':(64.32538,-20.12433),'geysir':(64.31243,-20.3007),'langjokull':(64.64447,-20.5624),'hraunfossar':(64.70243,-20.97837),'reykjavik':(64.1476,-21.9223)}
U='EPSG:32627'; tr=Transformer.from_crs(4326,U,always_xy=True)
def get(u,t=120,data=None,h={}):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={**H,**h},data=data),timeout=t).read()
        except Exception as e: err=e; time.sleep(4*(k+1))
    print('  FAIL',u[:140],err)
def read(srcs,x0,y1,w,h,r,rs=Resampling.average,bands=1,nod=None,dt='float32'):
    out=np.full((bands,h,w),np.nan,dt) if dt=='float32' else np.zeros((bands,h,w),dt); T=from_origin(x0,y1,r,r)
    for s in srcs:
        try:
            with rasterio.open(s) as d:
                with WarpedVRT(d,crs=U,transform=T,width=w,height=h,resampling=rs,nodata=nod if nod is not None else d.nodata) as v:
                    a=v.read(list(range(1,bands+1)),masked=True)
                    if dt=='float32': m=np.isnan(out)&~np.ma.getmaskarray(a); out[m]=a.data[m]
                    else: m=(out.max(0)==0)&(a.data.max(0)>0); out[:,m]=a.data[:,m]
        except Exception as e: print('   miss',s[-60:],str(e)[:90])
    return out
print('== ArcticDEM'); idx=json.loads(get('https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/2m.json'))
print(list(idx.keys())[:9],str(idx)[:300]); t34=Transformer.from_crs(4326,3413,always_xy=True)
def arctic(lat,lon,R,res):
    x,y=t34.transform(lon,lat); L=set()
    for dx in (-R,0,R):
        for dy in (-R,0,R):
            X=x+dx; Y=y+dy; c=int(np.floor((X+4000000)/100000))+1; rw=int(np.floor((Y+4000000)/100000))+1; q=int((X+4000000)%100000>=50000)+1; p=int((Y+4000000)%100000>=50000)+1; L.add((rw,c,q,p))
    b='/vsicurl/https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/'
    if res==2: return [f'{b}2m/{r:02d}_{c:02d}/{r:02d}_{c:02d}_{q}_{p}_2m_v4.1_dem.tif' for r,c,q,p in sorted(L)]
    return [f'{b}10m/{r:02d}_{c:02d}/{r:02d}_{c:02d}_10m_v4.1_dem.tif' for r,c in sorted({(r,c) for r,c,_,_ in L})]
META={}
for k,(la,lo) in S.items():
    x,y=tr.transform(lo,la); R=3200; x0=round((x-R)/2)*2; y1=round((y+R)/2)*2; n=R
    a=read(arctic(la,lo,R*1.2,2),x0,y1,n,n,2)[0]; print(k,round(x),round(y),'2 m filled',round(float(np.isfinite(a).mean()),3),'range',np.nanmin(a),np.nanmax(a))
    np.savez_compressed(f'{O}/dem2_{k}.npz',z=np.where(np.isfinite(a),np.round(a*20),-32768).clip(-32768,32767).astype('int16'),x0=x0,y1=y1); META[k]=dict(x=x,y=y,lat=la,lon=lo)
json.dump(META,open(f'{O}/stops.json','w'))
print('== region 20 m'); X0,Y0,X1,Y1=420000,7085000,560000,7215000; r=20; w=(X1-X0)//r; h=(Y1-Y0)//r
srcs=set()
for la in np.arange(63.85,65.1,.15):
    for lo in np.arange(-22.7,-19.6,.3): srcs|=set(arctic(la,lo,20000,10))
a=read(sorted(srcs),X0,Y1,w,h,r)[0]; print('10 m tiles',len(srcs),'filled',np.isfinite(a).mean())
glo=[f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{la:02d}_00_W{lo:03d}_00_DEM/Copernicus_DSM_COG_10_N{la:02d}_00_W{lo:03d}_00_DEM.tif' for la in range(63,67) for lo in range(13,26)]
g=read(glo,X0,Y1,w,h,r,Resampling.bilinear)[0]; g=np.where(np.isfinite(g),g,0); d=np.nanmedian((a-g)[np.isfinite(a)&(g>5)]); print('ellipsoid minus geoid here',d)
m=np.where(np.isfinite(a)&(np.abs(a-d-g)<60),a-d,g); np.savez_compressed(f'{O}/dem20.npz',z=np.round(m*10).clip(-300,32000).astype('int16'),x0=X0,y1=Y1,r=r,geoid=d)
print('== all Iceland 250 m'); x0,y1,x1,y0=270000,7420000,790000,7010000; w=(x1-x0)//250; h=(y1-y0)//250
g=read(glo,x0,y1,w,h,250)[0]; np.savez_compressed(f'{O}/iceland250.npz',z=np.round(np.where(np.isfinite(g),g,0)*8).astype('int16'),x0=x0,y1=y1,r=250); print(w,h,np.nanmax(g))
print('== Sentinel-2, March 3, 2017')
q=json.loads(get('https://earth-search.aws.element84.com/v1/search',data=json.dumps({"collections":["sentinel-2-l2a"],"bbox":[-22.8,63.85,-19.4,65.1],"datetime":"2017-03-02T00:00:00Z/2017-03-04T00:00:00Z","limit":60}).encode(),h={'content-type':'application/json'}))
F=sorted(q['features'],key=lambda f:(f['properties']['datetime'][:10]!='2017-03-03',f['properties'].get('eo:cloud_cover',100)))
for f in F: print(f['id'],f['properties']['datetime'],round(f['properties'].get('eo:cloud_cover',-1),1),list(f['assets'])[:30] if f is F[0] else '')
r=10; w=(X1-X0)//r; h=(Y1-Y0)//r
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
B=[]
for b in ('red','green','blue','nir'):
    u=[('/vsicurl/'+f['assets'][b]['href']) for f in F if f['properties']['datetime'][:10]=='2017-03-03' and b in f['assets']]
    v=read(u,X0,Y1,w,h,r,Resampling.bilinear,1,0,'uint16')[0]; print(b,'filled',(v>0).mean(),np.percentile(v[v>0],[1,50,99])); B.append(v)
p=np.stack([np.clip(np.sqrt(np.clip((v.astype('float32')-0)/11000,0,1.2))*255,0,255).astype('uint8') for v in B[:3]],-1)   # square root, so shadows keep detail
Image.fromarray(p).save(f'{O}/s2_rgb.jpg',quality=88,subsampling=0); Image.fromarray(np.clip(np.sqrt(np.clip(B[3].astype('float32')/11000,0,1.2))*255,0,255).astype('uint8')).save(f'{O}/s2_nir.jpg',quality=80); json.dump(dict(x0=X0,y1=Y1,r=r),open(f'{O}/s2.json','w'))
del B,p
print('== satellite pictures of all Iceland')
W='https://gibs.earthdata.nasa.gov/wms/epsg3413/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&SRS=EPSG:3413&FORMAT=image/png&STYLES=&'
def gibs(layer,day,box,size,name):
    b=get(W+f'WIDTH={size}&HEIGHT={size}&BBOX={box}&LAYERS={layer}&TIME={day}',200)
    if b: open(f'{O}/{name}.png','wb').write(b); print('  ',name,len(b))
cap=get('https://gibs.earthdata.nasa.gov/wms/epsg3413/best/wms.cgi?SERVICE=WMS&REQUEST=GetCapabilities',200).decode('utf8','ignore')
N=sorted(set(re.findall(r'<Name>([^<]*(?:Orbit|Black_Marble|CityLights|M_Band)[^<]*)</Name>',cap))); print(N)
box='800000,-2850000,1900000,-1750000'
for day in ('2017-03-01','2017-03-02','2017-03-03'):
    for l in ('VIIRS_SNPP_DayNightBand','VIIRS_SNPP_DayNightBand_ENCC'): gibs(l,day,box,2200,f'dnb_{"encc" if "ENCC" in l else "dnb"}_{day}')
    for l in [n for n in N if 'NPP' in n and 'Orbit' in n]: gibs(l,day,'0,-3600000,2800000,-800000',1400,f'orbit_{l}_{day}')
gibs('VIIRS_Black_Marble','2016-01-01',box,2200,'blackmarble')
for l in ('MODIS_Terra_CorrectedReflectance_TrueColor','VIIRS_SNPP_CorrectedReflectance_TrueColor','MODIS_Aqua_CorrectedReflectance_TrueColor'): gibs(l,'2017-03-03',box,2200,'day_'+l.split('_')[0]+l.split('_')[1])
print('== DMSP aurora scans'); import netCDF4
for sc in ('f17','f18'):
    for doy in ('060','061'):
        u=f'https://spdf.gsfc.nasa.gov/pub/data/dmsp/dmsp{sc}/ssusi/data/edr-aurora/2017/{doy}/'; L=re.findall(r'href="([^"]+\.nc)"',(get(u,60) or b'').decode())
        for f in L:
            hh=int(f.split('_')[3][8:10]); 
            if (doy=='060' and hh>=15) or (doy=='061' and hh<=9):
                b=get(u+f,200)
                if not b: continue
                open('/tmp/x.nc','wb').write(b); d=netCDF4.Dataset('/tmp/x.nc')
                if not META.get('ssusi'): META['ssusi']=1; print(f,len(b)); print({k:v.shape for k,v in d.variables.items()})
                keep={k:np.ma.filled(v[:],np.nan) for k,v in d.variables.items() if re.search(r'(DISK_RADIANCEDATA_INTENSITY_NORTH|LATITUDE_GEOMAGNETIC_GRID|LONGITUDE_GEOMAGNETIC_NORTH|MLT_GRID|UT_N|ENERGY_FLUX_NORTH_MAP|ELECTRON_MEAN_NORTH_ENERGY_MAP|HEMISPHERE_POWER_NORTH|IN_TRACK|CROSS_TRACK)',k) and v.size<4e6}
                np.savez_compressed(f'{O}/ssusi_{sc}_{f.split("_")[3][:15]}.npz',**keep); d.close()
print('== places')
for k,(la,lo) in S.items():
    Q=f'[out:json][timeout:120];(way(around:3500,{la},{lo})[building];relation(around:3500,{la},{lo})[building];way(around:9000,{la},{lo})[natural=water];relation(around:14000,{la},{lo})[natural=water];way(around:6000,{la},{lo})[waterway];way(around:6000,{la},{lo})[highway];way(around:3000,{la},{lo})[natural=cliff];node(around:3000,{la},{lo})[tourism];node(around:3000,{la},{lo})[historic];);out geom;'
    for ep in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter'):
        try: b=urllib.request.urlopen(urllib.request.Request(ep,data=('data='+urllib.parse.quote(Q)).encode(),headers=H),timeout=150).read(); j=json.loads(b); open(f'{O}/osm_{k}.json','wb').write(b); print(k,len(j['elements']),len(b)); break
        except Exception as e: print(k,ep[8:30],str(e)[:80])
    time.sleep(3)

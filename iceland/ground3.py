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
def read(srcs,x0,y1,w,h,r,rs=Resampling.average,bands=1,nod=None,dt='float32',zero=False):
    out=np.full((bands,h,w),np.nan,dt) if dt=='float32' else np.zeros((bands,h,w),dt); T=from_origin(x0,y1,r,r)
    for s in srcs:
        try:
            with rasterio.open(s) as d:
                with WarpedVRT(d,crs=U,transform=T,width=w,height=h,resampling=rs,nodata=nod if nod is not None else d.nodata) as v:
                    a=v.read(list(range(1,bands+1)),masked=True)
                    if dt=='float32': m=np.isnan(out)&~np.ma.getmaskarray(a)&(a.data!=0 if zero else True)&(a.data>-900); out[m]=a.data[m]
                    else: m=(out.max(0)==0)&(a.data.max(0)>0); out[:,m]=a.data[:,m]
        except Exception as e: print('   miss',s[-60:],str(e)[:90])
    return out
print('== ArcticDEM'); idx=json.loads(get('https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/2m.json'))
print(list(idx.keys())[:9],str(idx)[:300]); t34=Transformer.from_crs(4326,3413,always_xy=True)
def arctic(lat,lon,R,res):
    x,y=t34.transform(lon,lat); L=set()
    for dx in (-R,0,R):
        for dy in (-R,0,R):
            X=x+dx; Y=y+dy; c=int(np.floor((X+4000000)/100000))+1; rw=int(np.floor((Y+4000000)/100000))+1; q=int((X+4000000)%100000>=50000)+1; p=int((Y+4000000)%100000>=50000)+1; L.add((rw,c,p,q))
    b='/vsicurl/https://pgc-opendata-dems.s3.us-west-2.amazonaws.com/arcticdem/mosaics/v4.1/'
    if res==2: return [f'{b}2m/{r:02d}_{c:02d}/{r:02d}_{c:02d}_{q}_{p}_2m_v4.1_dem.tif' for r,c,q,p in sorted(L)]
    return [f'{b}10m/{r:02d}_{c:02d}/{r:02d}_{c:02d}_10m_v4.1_dem.tif' for r,c in sorted({(r,c) for r,c,_,_ in L})]
glo=[f'/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N{la:02d}_00_W{lo:03d}_00_DEM/Copernicus_DSM_COG_10_N{la:02d}_00_W{lo:03d}_00_DEM.tif' for la in range(63,67) for lo in range(13,26)]
from pyproj import CRS
print('== all Iceland 250 m'); x0,y1,x1,y0=270000,7420000,880000,7010000; w=(x1-x0)//250; h=(y1-y0)//250
g=read(glo,x0,y1,w,h,250,zero=True)[0]; np.savez_compressed(f'{O}/iceland250.npz',z=np.round(np.where(np.isfinite(g),g,0)*8).astype('int16'),x0=x0,y1=y1,r=250); print(w,h,np.nanmax(g))
print('== Landsat 8, March 2 and 4, 2017')
T=json.loads(get('https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2'))['token']
q=json.loads(get('https://planetarycomputer.microsoft.com/api/stac/v1/search',data=json.dumps({"collections":["landsat-c2-l2"],"bbox":[-24.6,63.3,-13.4,66.6],"datetime":"2017-02-27T00:00:00Z/2017-03-05T00:00:00Z","limit":100,"query":{"platform":{"eq":"landsat-8"}}}).encode(),h={'content-type':'application/json'}))
F=sorted(q['features'],key=lambda f:f['properties'].get('eo:cloud_cover',100))
for f in F: print(f['id'],f['properties']['datetime'][:16],f['properties'].get('eo:cloud_cover'))
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
def ls(days,x0,y1,w,h,r):
    B=[]
    for b in ('red','green','blue'):
        u=['/vsicurl/'+f['assets'][b]['href']+'?'+T for f in F if f['properties']['datetime'][:10] in days and f['properties'].get('eo:cloud_cover',100)<45]
        v=read(u,x0,y1,w,h,r,Resampling.average if r>60 else Resampling.bilinear,1,0,'uint16')[0]; ref=np.where(v>0,v*0.0000275-0.2,np.nan); print(b,'filled',(v>0).mean(),np.nanpercentile(ref,[1,50,99])); B.append(ref)
    return np.stack([np.nan_to_num(np.clip(np.sqrt(np.clip(c/1.1,0.0,1.0))*254+1,1,255),nan=0).astype('uint8') for c in B],-1)
Image.fromarray(ls(('2017-03-02','2017-03-04','2017-03-01','2017-02-28','2017-02-27'),x0,y1,w,h,250)).save(f'{O}/landsat250.png')

W='https://gibs.earthdata.nasa.gov/wms/epsg3413/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&SRS=EPSG:3413&FORMAT=image/png&STYLES=&'
for day in ('2017-03-01','2017-03-02','2017-03-03'):
    for l,q_ in (('VIIRS_SNPP_DayNightBand','dnb'),):
        b=get(W+f'WIDTH=3400&HEIGHT=3400&BBOX=500000,-3200000,2200000,-1500000&LAYERS={l}&TIME={day}',200)
        if b: open(f'{O}/{q_}w_{day}.png','wb').write(b); print(l,day,len(b))
for l in ('MODIS_Terra_CorrectedReflectance_TrueColor','VIIRS_SNPP_CorrectedReflectance_TrueColor','MODIS_Aqua_CorrectedReflectance_TrueColor'):
    b=get(W+f'WIDTH=2200&HEIGHT=2200&BBOX=800000,-2850000,1900000,-1750000&LAYERS={l}&TIME=2017-03-04',200)
    if b: open(f'{O}/day4_{l.split("_")[0]+l.split("_")[1]}.png','wb').write(b)

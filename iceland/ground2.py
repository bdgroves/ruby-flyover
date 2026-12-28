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
g=read(glo,X0,Y1,w,h,r,Resampling.bilinear,zero=True)[0]; g=np.where(np.isfinite(g),g,0); d=np.nanmedian((a-g)[np.isfinite(a)&(g>30)]); print('ellipsoid minus geoid here',d)
m=np.where(np.isfinite(a)&(np.abs(a-d-g)<60),a-d,g); np.savez_compressed(f'{O}/dem20.npz',z=np.round(m*10).clip(-300,32000).astype('int16'),x0=X0,y1=Y1,r=r,geoid=d)
from pyproj import CRS
print('== all Iceland 250 m'); x0,y1,x1,y0=270000,7420000,790000,7010000; w=(x1-x0)//250; h=(y1-y0)//250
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
Image.fromarray(ls(('2017-03-02',),X0,Y1,(X1-X0)//20,(Y1-Y0)//20,20)).save(f'{O}/landsat20.jpg',quality=90,subsampling=0)
Image.fromarray(ls(('2017-03-02','2017-03-04','2017-03-01','2017-02-28','2017-02-27'),x0,y1,w,h,250)).save(f'{O}/landsat250.png')
print('== lights of Iceland')
b=get('https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&SRS=EPSG:4326&FORMAT=image/png&STYLES=&WIDTH=2600&HEIGHT=1500&BBOX=-25,63,-13,67&LAYERS=VIIRS_Black_Marble&TIME=2016-01-01',200)
if b: open(f'{O}/lights4326.png','wb').write(b); print(len(b))

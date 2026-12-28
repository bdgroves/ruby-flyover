"""What the two Van Allen Probes heard, 18:00 March 1 to 07:00 March 2, 2017 (EMFISIS Waves, University of Iowa / NASA)."""
import os,re,time,json,urllib.request,numpy as np,cdflib
from scipy import signal
O='out'; os.makedirs(O,exist_ok=True); B='https://spdf.gsfc.nasa.gov/pub/data/rbsp/'
def get(u,t=300):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'map-data-fetch/1.0'}),timeout=t).read()
        except Exception as e: err=e; time.sleep(4*(k+1))
    print('FAIL',u[-90:],err)
def ls(u): return re.findall(r'href="([^"/?][^"]*)"',(get(u,60) or b'').decode('utf8','ignore'))
for s in 'ab':
    for d in ('4sec/sm','1sec/sm','4sec/gsm'):
        u=f'{B}rbsp{s}/l3/emfisis/magnetometer/{d}/2017/'; L=[f for f in ls(u) if re.search('2017030[12]',f)]
        if L: break
    print(s,d,L); T=[];P=[];M=[]
    for f in L:
        open('/tmp/m.cdf','wb').write(get(u+f)); c=cdflib.CDF('/tmp/m.cdf'); v=c.cdf_info().zVariables
        if f==L[0]: print(v)
        t=(cdflib.cdfepoch.unixtime(c.varget('Epoch'))); T.append(np.array(t)[::15]); P.append(c.varget('coordinates')[::15]); M.append(c.varget('Magnitude')[::15])
    np.savez(f'{O}/pos_{s}.npz',t=np.concatenate(T),xyz=np.concatenate(P),b=np.concatenate(M))
    u=f'{B}rbsp{s}/l2/emfisis/wfr/waveform-continuous-burst/2017/'
    F=sorted(f for f in ls(u) if re.search(r'20170301t(18|19|2\d)|20170302t0[0-6]',f)); first=True
    for f in F:
        b=get(u+f)
        if not b: continue
        open('/tmp/w.cdf','wb').write(b); c=cdflib.CDF('/tmp/w.cdf')
        if first:
            first=False; I=c.cdf_info(); print(I.zVariables)
            for n in I.zVariables:
                q=c.varinq(n); print('  ',n,q.Data_Type_Description,q.Dim_Sizes,q.Last_Rec)
        t=np.array(cdflib.cdfepoch.unixtime(c.varget('Epoch'))); W=[c.varget(n).astype('float32') for n in ('BuSamples','BvSamples','BwSamples')]
        n=len(t); fs=35000.; X=np.stack(W); k=int(np.argmax([np.median(np.abs(np.diff(x[:, :60000]))) for x in X])); a=[]; S=[]; sc=[]
        for i in range(n):
            y=signal.sosfilt(signal.butter(3,[180,7000],'bandpass',fs=fs,output='sos'),X[k,i]-X[k,i].mean()); y=signal.resample_poly(y,16,35); m=np.percentile(np.abs(y),99.9)+1e-9; sc.append(m); a.append(np.clip(y/m*24000,-32767,32767).astype('int16'))
            ff,tt,Z=signal.spectrogram(y,16000,nperseg=1024,noverlap=1024-320,scaling='density'); S.append(np.clip((10*np.log10(Z[:480]+1e-12)+110)*2,0,255).astype('uint8'))
        h=f.split('_')[3]; np.savez_compressed(f'{O}/w_{s}_{h}.npz',t=t,a=np.stack(a),sc=np.array(sc),comp=k); np.savez_compressed(f'{O}/s_{s}_{h}.npz',S=np.stack(S),t=t)
        print(s,h,n,X.shape,'comp',k,'gaps',np.round(np.diff(t)[:4],2),'level',np.round(np.percentile(sc,[10,50,90]),4),flush=True); del X,W,c

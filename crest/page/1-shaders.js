/* The Ruby Crest: a live 3D flight along the whole Ruby Crest Trail, Nevada. Needs THREE r128 and the baked files.
   World units are km: x east, y up, z south. Origin: UTM 11N 632000 E, 4484000 N. Heights are true, not stretched. */
(function () {
'use strict';
var $ = function (i) { return document.getElementById(i); }, clamp = function (v, a, b) { return Math.max(a, Math.min(b, v)); }, mixn = function (a, b, t) { return a + (b - a) * t; };
var ss = function (a, b, x) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
var still = matchMedia('(prefers-reduced-motion: reduce)').matches, small = Math.min(innerWidth, innerHeight) < 620, D, R, scene, cam, U, seed = 7;
function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
function world(lon, lat) { // WGS84 to UTM 11N to world km
  var a = 6378137, e2 = .00669438, k0 = .9996, p = lat * Math.PI / 180, l = (lon + 117) * Math.PI / 180, ep = e2 / (1 - e2), s = Math.sin(p), c = Math.cos(p), n = a / Math.sqrt(1 - e2 * s * s), t = s * s / (c * c), q = ep * c * c, A = c * l;
  var M = a * ((1 - e2 / 4 - 3 * e2 * e2 / 64) * p - (3 * e2 / 8 + 3 * e2 * e2 / 32) * Math.sin(2 * p) + (15 * e2 * e2 / 256) * Math.sin(4 * p));
  var E = k0 * n * (A + (1 - t + q) * A * A * A / 6) + 500000, N = k0 * (M + n * s / c * (A * A / 2 + (5 - t + 9 * q) * Math.pow(A, 4) / 24)); return [(E - 632000) / 1000, -(N - 4484000) / 1000];
}

/* ---------- shaders ---------- */
var COMMON = `
precision highp float;precision highp sampler2D;
uniform vec3 uSun,uMoon;uniform float uEl,uT,uDusk,uDim,uNight,uClip,uStorm,uRaw;uniform sampler2D tN;
vec3 sky(vec3 d){
  float h=max(d.y,0.),s=max(dot(d,uSun),0.);vec2 f=normalize(d.xz+1e-5),g=normalize(uSun.xz+1e-5);float to=clamp(dot(f,g)*.5+.5,0.,1.);
  vec3 z=mix(vec3(.050,.165,.45),vec3(.040,.070,.20),uDusk),hz=mix(vec3(.50,.68,.86),mix(vec3(.34,.33,.47),vec3(1.02,.43,.17),pow(to,2.6)),uDusk);
  float tw=1.-smoothstep(-5.,2.5,uEl);z=mix(z,vec3(.070,.125,.34),tw);vec3 c=mix(hz,z,pow(clamp(h*mix(1.25,4.2,tw),0.,1.),mix(.5,.62,tw)));
  c+=mix(vec3(1.,.9,.7)*.30,vec3(1.1,.40,.09)*.9,uDusk)*pow(s,mix(mix(14.,8.,uDusk),22.,tw))*.5;
  c+=vec3(.42,.20,.26)*uDusk*(1.-to)*smoothstep(.0,.10,h)*(1.-smoothstep(.10,.34,h))*.35;                       // the pink belt opposite the sun
  float day=smoothstep(-11.,3.,uEl);c*=mix(.04,1.,day*day*.65+.35*day);
  vec3 n=mix(vec3(.011,.016,.034),vec3(.0045,.0075,.020),pow(clamp(h*1.4,0.,1.),.5));                                 // night
  n+=vec3(.34,.15,.06)*exp(-h*16.)*pow(to,4.)*smoothstep(-18.,-6.,uEl)*.34+vec3(.05,.08,.15)*exp(-h*4.)*pow(to,2.)*smoothstep(-18.,-6.,uEl)*.35;
  return mix(c,n,uNight);}
vec3 sunc(){return mix(vec3(2.72,2.52,2.22),vec3(3.9,1.62,.52),uDusk)*smoothstep(-1.2,2.4,uEl);}
vec3 moonc(){return vec3(.030,.040,.062)*uNight;}
vec3 amb(){return mix(mix(vec3(.36,.47,.63),vec3(.20,.215,.33),uDusk)*mix(.16,1.,smoothstep(-7.,4.,uEl)),vec3(.020,.028,.050),uNight);}
vec3 haze(vec3 c,vec3 p){vec3 v=p-cameraPosition;float L=length(v);vec3 d=v/L;float a=1.-exp(-L*mix(.0080,.0070,uDusk)*exp(-max(min(p.y,cameraPosition.y)-1.7,0.)*.36));vec3 f=sky(normalize(vec3(d.x,max(d.y,0.)+.035,d.z)));return mix(c,f*.92,clamp(a,0.,1.));}
vec3 film(vec3 x){if(uRaw>.5)return sqrt(max(x,0.)/(1.+max(x,0.)));x*=1.04*uDim;x=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);return pow(clamp(x,0.,1.),vec3(1./2.2));}
float cs(vec2 p){vec2 q=p*.045+vec2(-uT*.00035,uT*.0001);float n=texture2D(tN,q).a*.62+texture2D(tN,q*2.7+.3).a*.38;return 1.-smoothstep(.58-.1*uStorm,.74,n)*.52*uStorm;}
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
`;
var HFN = 'uniform highp sampler2D tH;uniform vec4 uB;uniform vec3 uG;float hAt(ivec2 p){p=clamp(p,ivec2(0),ivec2(uG.xy)-1);vec2 t=floor(texelFetch(tH,p,0).rg*255.+.5);return(t.x*256.+t.y)/16000.;}\n';
var TERR_V = HFN + `uniform float uSk;varying vec3 vP;varying vec2 vUv;
void main(){ivec2 p=ivec2(position.xy);p=min(p,ivec2(uG.xy)-1);float y=hAt(p)-position.z*uSk;vP=vec3(uB.x+min(float(p.x)*uG.z,uB.z),y,uB.y+min(float(p.y)*uG.z,uB.w));vUv=(vP.xz-uB.xy)/uB.zw;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
/* sun shadow: how high the skyline stands toward the sun, stored for nine compass directions and blended */
var SHADE = `uniform sampler2D tZ0,tZ1,tZ2;uniform vec4 uM;uniform vec3 uW0,uW1,uW2;
float skyline(vec2 p){vec2 q=clamp((p-uM.xy)/uM.zw,.0005,.9995);return(dot(texture2D(tZ0,q).rgb,uW0)+dot(texture2D(tZ1,q).rgb,uW1)+dot(texture2D(tZ2,q).rgb,uW2))*63.75;}`;
var TERR_F = COMMON + SHADE + `
uniform sampler2D tC,tX,tS,tK,tI;uniform vec4 uKb,uLamp[3],uIb;uniform float uBare,uFine,uFade,uFall,uSnow,uRa,uHasS,uIce;varying vec3 vP;varying vec2 vUv;
float iceH(vec2 p){vec2 q=(p-uIb.xy)/uIb.zw;if(uIce<.001||q.x<0.||q.y<0.||q.x>1.||q.y>1.)return 0.;vec3 t=texture2D(tI,q).rgb;t*=t*.4;float u=uIce*3.;return u<1.?t.b*u:u<2.?mix(t.b,t.g,u-1.):mix(t.g,t.r,u-2.);}
void main(){
  if(vP.y<uClip)discard;
  float dn=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
  if(uFine<.5){vec2 k=(vP.xz-uKb.xy)/uKb.zw;if(k.x>0.&&k.y>0.&&k.x<1.&&k.y<1.&&texture2D(tK,k).r>dn+.002)discard;}else if(uFade<=dn)discard;
  vec3 X=texture2D(tX,vUv).rgb;vec2 s=(X.rg*255.-127.5)/127.5;s/=sqrt(max(1.-s*s,vec2(.02)));vec3 n=normalize(vec3(-s.x,1.,-s.y));float ao=X.b;
  vec3 V=vP-cameraPosition;float L=length(V);vec2 p=vP.xz;float y=vP.y;
  vec3 al=pow(texture2D(tC,vUv).rgb,vec3(2.2));{float l0=dot(al,vec3(.3,.6,.1));al=max(mix(vec3(l0),al,1.04),0.)*vec3(.97,.99,1.10);float yl=smoothstep(.10,.45,l0)*smoothstep(.0,.03,min(al.r,al.g)-al.b);al.b=mix(al.b,(al.r+al.g)*.485,yl*.55);al.r*=1.-.03*yl;al*=.48/(1.+.80*l0);}float lum=dot(al,vec3(.3,.6,.1)),green=smoothstep(.02,.22,(al.g-max(al.r,al.b)*.96)/max(lum,.002)+.06);
  // close up, add grit the photo can't hold: stone on steep ground, grass on gentle
  float st=1.-n.y,f=1.-smoothstep(.12,1.5,L);vec2 pr=mat2(.8,.6,-.6,.8)*p;float a=texture2D(tN,p*11.).a*.5+texture2D(tN,pr*37.).a*.5,b=texture2D(tN,pr*140.).a,cg=texture2D(tN,p*2.1).a;
  al*=mix(1.,.60+.52*a+.28*b,f*(1.-uBare));{float fn=1.-smoothstep(.05,.55,L);float h=texture2D(tN,pr*610.).a*.6+texture2D(tN,p*1730.).a*.4;al*=mix(1.,.55+.90*h,fn*(1.-uBare)*(.55+.45*smoothstep(.0,.3,st+green*.5)));}al*=.90+.20*cg;
  vec2 e=vec2(.0016,0.);vec2 g=vec2(texture2D(tN,(pr+e.xy)*37.).a,texture2D(tN,(pr+e.yx)*37.).a)-texture2D(tN,pr*37.).a;n=normalize(n-vec3(g.x,0.,g.y)*(.6+1.6*smoothstep(.05,.35,st))*f*(1.-uBare));
  // the seasons, from satellite pictures of the same ground
  if(uHasS>.5&&(uFall>.001||uSnow>.001)){vec2 q=(p-uM.xy)/uM.zw;vec4 S=texture2D(tS,q);vec3 r=S.rgb*2.;al*=mix(vec3(1.),r*r,max(uFall,uSnow*.85));
    float w=smoothstep(.22,.62,S.a+(a-.5)*.35-st*.30);float dark=1.-smoothstep(.012,.040,lum);al=mix(al,mix(vec3(.47,.505,.56)*(.90+.18*cg),al*.9+.03,clamp(dark*.75*green+smoothstep(.42,.62,st)*.7,0.,1.)),w*uSnow);}
  else if(uSnow>.001)al=mix(al,vec3(.55,.58,.63),uSnow*smoothstep(1.72,2.25,y+cg*.2)*.8);
  vec3 hy=mix(vec3(.17,.20,.18),vec3(.40,.32,.21),smoothstep(1.75,2.25,y));hy=mix(hy,vec3(.56,.40,.30),smoothstep(2.25,2.75,y));hy=mix(hy,vec3(.58,.40,.33),smoothstep(2.75,3.10,y));hy=mix(hy,vec3(.88,.84,.80),smoothstep(3.10,3.42,y));hy*=(1.-.45*smoothstep(.05,.50,st))*.44*mix(.55,1.1,ao);al=mix(al,hy,uBare);
  float ih=iceH(p);if(ih>.004){al=mix(al,vec3(.16,.18,.20),smoothstep(.004,.02,ih)*.6);}
  float hz=skyline(p),sh=smoothstep(hz-.55,hz+.65,uEl)*cs(p);float nl=max(dot(n,uSun),0.);
  float occ=mix(1.,ao*ao*1.15,.72);vec3 bounce=sunc()*.045*(1.-n.y*.5)*ao;
  vec3 c=al*(sunc()*nl*sh+amb()*(.46+.54*n.y)*occ*1.08+bounce+moonc()*(max(dot(n,uMoon),0.)*1.2+.25));
  for(int i=0;i<3;i++){vec4 q=uLamp[i];vec3 d=q.xyz-vP;float r2=dot(d,d);c+=al*vec3(1.25,1.12,.86)*q.w*.00042/(r2+.00016)*max(dot(n,normalize(d)),.12);}
  gl_FragColor=vec4(film(haze(c,vP)),1.);}`;

/* lakes: a real mirror for the nearest one, sky for the rest */
var LAKE_V = 'attribute float aL;varying vec3 vP;varying vec4 vR;varying float vL;uniform mat4 uRM;void main(){vP=position;vL=aL;vR=uRM*vec4(position,1.);gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}';
var LAKE_F = COMMON + SHADE + `uniform sampler2D tR;uniform float uRL,uWind,uSnow,uBare;varying vec3 vP;varying vec4 vR;varying float vL;
void main(){vec3 V=normalize(vP-cameraPosition);float L=distance(vP,cameraPosition);vec2 p=vP.xz;vec2 w=(texture2D(tN,p*19.+vec2(uT*.020,uT*.008)).rg-.5)*.7+(texture2D(tN,p*61.+vec2(-uT*.04,uT*.034)).rg-.5)*.7;
  float amp=uWind*.8/(1.+L*1.6);vec3 n=normalize(vec3(-w.x*amp,1.,-w.y*amp));float F=.025+.975*pow(1.-max(dot(-V,n),0.),5.);vec3 r=reflect(V,n);r.y=abs(r.y);vec3 c=sky(r);
  if(abs(vL-uRL)<.5&&vR.w>0.){vec2 q=vR.xy/vR.w+w*amp*vec2(.55,1.5)*.20;vec3 t=texture2D(tR,clamp(q,.002,.998)).rgb;t*=t;c=t/max(1.-t,.02);}
  float hz=skyline(p),sh=smoothstep(hz-.5,hz+.6,uEl);vec3 h=normalize(uSun-V);float sp=pow(max(dot(n,h),0.),900.)*18.;vec3 deep=vec3(.012,.042,.052);vec3 body=deep*(sunc()*sh*.55*max(uSun.y,.05)+amb()*.8);
  vec3 o=mix(body,c,clamp(F*1.35+.10,0.,1.))+sunc()*sp*sh*.25;float al=mix(.80,.97,F);
  if(uSnow>.5){o=vec3(.62,.70,.78)*(sunc()*.35*sh*max(uSun.y,.05)+amb()*.8);al=.96;}
  gl_FragColor=vec4(film(haze(o,vP)),al*(1.-uBare*.55));}`;

/* ice of the last ice age, and the lake that filled Ruby Valley */
var ICE_V = HFN + `uniform sampler2D tI;uniform float uIce;varying vec3 vP;varying vec2 vUv;varying float vT;
float th(vec2 q){vec3 t=texture2D(tI,q).rgb;t*=t*.4;float u=uIce*3.;return u<1.?t.b*u:u<2.?mix(t.b,t.g,u-1.):mix(t.g,t.r,u-2.);}
void main(){ivec2 p=ivec2(position.xy);vUv=vec2(p)/(uG.xy-1.);float t=th(vUv);vT=t;vP=vec3(uB.x+vUv.x*uB.z,hAt(p)+t-.012*(1.-smoothstep(.0,.03,t)),uB.y+vUv.y*uB.w);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
var ICE_F = COMMON + SHADE + `varying vec3 vP;varying vec2 vUv;varying float vT;
void main(){vec2 p=vP.xz;float g=texture2D(tN,p*1.7).a*.6+texture2D(tN,p*6.).a*.4;if(vT<.006+.014*g||vP.y<uClip)discard;vec3 fx=dFdx(vP),fy=dFdy(vP);vec3 n=normalize(cross(fx,fy));if(n.y<0.)n=-n;float L=distance(vP,cameraPosition);
  float st=1.-n.y,f=1.-smoothstep(1.,14.,L);vec2 fl=normalize(n.xz+1e-4);float cr=abs(fract((dot(p,fl)*16.+texture2D(tN,p*1.3).a*3.2))-.5)*2.;float cv=smoothstep(.13,.0,cr)*smoothstep(.010,.045,st)*f;float band=texture2D(tN,vec2(dot(p,vec2(fl.y,-fl.x))*2.4,dot(p,fl)*.22)).a;
  vec3 al=mix(vec3(.86,.90,.95),vec3(.55,.74,.88),smoothstep(.02,.16,st)*.6);float low=1.-smoothstep(2.45,2.85,vP.y);al=mix(al,vec3(.62,.66,.68),low*.55*g*1.4);float edge=1.-smoothstep(.02,.07,vT);al=mix(al,vec3(.42,.40,.38),edge*.55*low);al*=(.72+.24*g+.24*band)*.42;al=mix(al,al*vec3(.80,.90,1.04),smoothstep(.45,.75,band)*.6);al=mix(al,vec3(.10,.27,.42),cv*.75);
  float hz=skyline(p),sh=smoothstep(hz-.6,hz+.7,uEl);n=normalize(n*vec3(1.9,1.,1.9));vec3 c=al*(sunc()*max(dot(n,uSun)*.94+.06,0.)*sh*.95+amb()*(.6+.4*n.y)*1.05+moonc()*.7);gl_FragColor=vec4(film(haze(c,vP)),1.);}`;
var SEA_F = COMMON + `uniform sampler2D tM;uniform vec4 uMb;uniform float uLev;varying vec3 vP;
void main(){vec2 q=(vP.xz-uMb.xy)/uMb.zw;if(q.x<0.||q.y<0.||q.x>1.||q.y>1.||texture2D(tM,q).r<.5||uLev<.01)discard;vec3 V=normalize(vP-cameraPosition);float L=distance(vP,cameraPosition);vec2 p=vP.xz;vec2 w=(texture2D(tN,p*.7+vec2(uT*.004,uT*.002)).rg-.5)+(texture2D(tN,p*3.1+vec2(-uT*.01,uT*.008)).rg-.5)*.6;vec3 n=normalize(vec3(-w.x*.10,1.,-w.y*.10)/(1.));float F=.03+.97*pow(1.-max(dot(-V,n),0.),5.);vec3 r=reflect(V,n);r.y=abs(r.y);vec3 c=mix(vec3(.030,.105,.135)*(sunc()*.4*max(uSun.y,.05)+amb()),sky(r),clamp(F*1.2+.06,0.,1.));gl_FragColor=vec4(film(haze(c,vP)),.94*uLev);}`;

/* trees where the laser hit trees */
var TREE_V = HFN + SHADE + `attribute vec4 aI;attribute vec3 aC;uniform float uT,uEl,uGrow,uFall,uSnow,uNear;varying vec3 vP,vC,vN;varying float vS,vH;
void main(){float dec=step(.5,aI.w),r=fract(aI.w*1.0001+aI.x*7.3);vec2 q=aI.xy/uG.z;ivec2 i=ivec2(q);vec2 f=fract(q);float y=mix(mix(hAt(i),hAt(i+ivec2(1,0)),f.x),mix(hAt(i+ivec2(0,1)),hAt(i+ivec2(1,1)),f.x),f.y);vec3 o=vec3(uB.x+aI.x,y,uB.y+aI.y);
  float d=distance(o,cameraPosition),k=uGrow*(1.-smoothstep(uNear*.72,uNear,d));float h=aI.z*k,wd=mix(h*.20,min(h*.36,.0045),dec);vec3 p=position;if(k<.02){gl_Position=vec4(3.,3.,3.,1.);vP=o;vC=vec3(0.);vN=vec3(0.,1.,0.);vS=vH=0.;return;}
  float a=r*6.28,c=cos(a),s=sin(a);p.xz=mat2(c,-s,s,c)*p.xz;vN=normal;vN.xz=mat2(c,-s,s,c)*vN.xz;p.x+=sin(uT*1.3+r*40.)*.03*p.y*p.y;vP=o+vec3(p.x*wd,p.y*h-.0004,p.z*wd);vH=p.y;vC=aC;vS=smoothstep(-.5,.6,uEl-skyline(o.xz));gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
var TREE_F = COMMON + `uniform float uFall,uSnow,uBare;varying vec3 vP,vC,vN;varying float vS,vH;
void main(){if(vP.y<uClip)discard;vec3 al=pow(vC,vec3(2.2))*.50;vec3 n=normalize(vN);float g=texture2D(tN,vP.xz*60.+vP.y*40.).a;al*=.50+.85*g;al=mix(al,vec3(.55,.59,.65),uSnow*smoothstep(.35,.9,n.y*.8+g*.4)*.75);float nl=max(dot(n,uSun)*.75+.25,0.);vec3 c=al*(sunc()*nl*vS*1.1+amb()*(.35+.65*vH)*1.05+moonc()*.7);vec3 V=normalize(vP-cameraPosition);c+=al*sunc()*pow(max(dot(V,uSun),0.),4.)*.5*vS;gl_FragColor=vec4(film(haze(c,vP)),1.);}`;

/* the trail: a ribbon always turned to the camera */
var PATH_V = 'attribute vec3 aP,aN;attribute float aS,aSide;uniform float uPx,uWd;uniform vec2 uRes;varying float vS,vE;varying vec3 vP;void main(){vec3 c=cameraPosition;vP=aP;vec3 v=c-aP;float L=length(v);vec3 p=aP+v/L*min(L*.010+.004,.12);vec3 q=aP+aN*.02;q+=(c-q)/length(c-q)*min(L*.010+.004,.12);vec4 a=projectionMatrix*viewMatrix*vec4(p,1.),b=projectionMatrix*viewMatrix*vec4(q,1.);vec2 d=(b.xy/max(b.w,1e-4)-a.xy/max(a.w,1e-4))*uRes;d=length(d)>1e-6?normalize(d):vec2(1.,0.);float w=clamp(.0034*uPx/L,1.5,4.2)*uWd;a.xy+=vec2(-d.y,d.x)*aSide*w/uRes*2.*a.w;vS=aS;vE=aSide;gl_Position=a;}';
var PATH_F = 'precision highp float;uniform float uHead,uAll,uT,uDim2,uShowT;varying float vS,vE;varying vec3 vP;void main(){float d=uHead-vS;float on=max(smoothstep(-.02,.02,d),uAll);float hot=exp(-max(d,0.)*1.1)*step(0.,d);float e=1.-smoothstep(.45,1.,abs(vE));float a=e*mix(.0,.92,on)*uShowT;if(a<.01)discard;vec3 c=mix(mix(vec3(.93,.27,.05),vec3(1.,.60,.30),uDim2),vec3(1.,.93,.78),hot);float rim=smoothstep(.40,.72,abs(vE));c=mix(c,vec3(.10,.03,.01),rim*.55*(1.-uDim2));gl_FragColor=vec4(c,a);}';

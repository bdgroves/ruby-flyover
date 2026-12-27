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
uniform vec3 uSun,uMoon;uniform float uEl,uT,uDusk,uDim,uNight,uClip,uStorm,uRaw;uniform sampler2D tN;uniform highp sampler2D tSh;uniform mat4 uSM0,uSM1;uniform vec4 uSp;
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
/* sun shadows of trees, boulders and cliffs near the camera: two depth pictures from the sun, side by side */
float shadowAt(vec3 p,vec3 n,float r){
  if(uSp.z<1e-6)return 1.;
  vec3 a=(uSM0*vec4(p+n*uSp.x*1.5,1.)).xyz;vec3 e=abs(a-.5);float s=0.,b=uSp.x*1.1,k=1.;
  if(max(e.x,e.y)<.485&&uSp.w>1.5){s=0.;}else{a=(uSM1*vec4(p+n*uSp.y*1.5,1.)).xyz;e=abs(a-.5);float m=max(e.x,e.y);if(m>.495)return 1.;k=1.-smoothstep(.40,.49,m);s=.5;b=uSp.y*1.1;}
  a.x=a.x*.5+s;b/=14.;float t=0.,g=r*6.2832;for(int i=0;i<9;i++){float f=sqrt((float(i)+.5)/9.),h=g+float(i)*2.39996;vec2 o=vec2(cos(h)*.5,sin(h))*f*uSp.z*1.9;t+=step(a.z-b*(1.+f),texture2D(tSh,a.xy+o).r);}
  return mix(1.,t/9.,k);}
`;
var HFN = 'uniform highp sampler2D tH;uniform vec4 uB,uHo;uniform vec3 uG;float hAt(ivec2 p){p=clamp(p,ivec2(0),ivec2(uG.xy)-1)+ivec2(uHo.xy);vec2 t=floor(texelFetch(tH,p,0).rg*255.+.5);return uHo.w+(t.x*256.+t.y)*uHo.z;}\n';
var TERR_V = HFN + `uniform float uSk;varying vec3 vP;varying vec2 vUv;
void main(){ivec2 p=ivec2(position.xy);p=min(p,ivec2(uG.xy)-1);float y=hAt(p)-position.z*uSk;vP=vec3(uB.x+min(float(p.x)*uG.z,uB.z),y,uB.y+min(float(p.y)*uG.z,uB.w));vec2 o=vec2(p.x==0?-1.:p.x==int(uG.x)-1?1.:0.,p.y==0?-1.:p.y==int(uG.y)-1?1.:0.);vP.xz+=o*position.z*uSk*.6;vUv=(vP.xz-uB.xy)/uB.zw;gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
/* sun shadow: how high the skyline stands toward the sun, stored for nine compass directions and blended */
var SHADE = `uniform sampler2D tZ0,tZ1,tZ2;uniform vec4 uM;uniform vec3 uW0,uW1,uW2;
float skyline(vec2 p){vec2 q=clamp((p-uM.xy)/uM.zw,.0005,.9995);return(dot(texture2D(tZ0,q).rgb,uW0)+dot(texture2D(tZ1,q).rgb,uW1)+dot(texture2D(tZ2,q).rgb,uW2))*63.75;}`;
var MASKED = `vec4 mk(vec2 p){vec2 k=(p-uKb.xy)/uKb.zw;return k.x>0.&&k.y>0.&&k.x<1.&&k.y<1.?texture2D(tK,k):vec4(0.);}
vec4 mi(vec2 p,float w){return min(min(mk(p+w),mk(p-w)),min(mk(p+vec2(w,-w)),mk(p+vec2(-w,w))));} // the coarser ground runs a few meters under the finer one, so no gap opens between them
bool gone(vec2 p,float dn){vec4 k=uFine>1.5?vec4(0.):mi(p,uFine<.5?.014:.007);float t=min(dn+.002,.99);if(uFine<.5)return k.r>t||k.g>t;if(uFade<=min(dn,.99))return true;return uFine<1.5&&k.g>t;}`;
var TERR_D = 'precision highp float;uniform sampler2D tK;uniform vec4 uKb;uniform float uFine,uFade;varying vec3 vP;varying vec2 vUv;' + MASKED + 'void main(){if(gone(vP.xz,.5))discard;gl_FragColor=vec4(1.);}';
var TERR_F = COMMON + SHADE + `
precision highp sampler2DArray;uniform sampler2DArray tD;
uniform sampler2D tC,tX,tS,tK,tI;uniform vec4 uKb,uLamp[3],uIb;uniform float uBare,uFine,uFade,uFall,uSnow,uRa,uHasS,uIce,uDet;varying vec3 vP;varying vec2 vUv;
` + MASKED + `
float iceH(vec2 p){vec2 q=(p-uIb.xy)/uIb.zw;if(uIce<.001||q.x<0.||q.y<0.||q.x>1.||q.y>1.)return 0.;vec3 t=texture2D(tI,q).rgb;t*=t*.4;float u=uIce*3.;return u<1.?t.b*u:u<2.?mix(t.b,t.g,u-1.):mix(t.g,t.r,u-2.);}
/* scanned stone and grass. x = lightness against its surroundings, yz = surface direction, w = height */
vec4 dt(vec2 u,vec2 a,vec2 b,float l){vec4 t=textureGrad(tD,vec3(u,l),a,b);return vec4(t.r*t.r*4.02,(t.gb-.502)*2.,t.a);}
void main(){
  if(vP.y<uClip)discard;
  float dn=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));if(gone(vP.xz,dn))discard;
  vec3 X=texture2D(tX,vUv).rgb;vec2 s=(X.rg*255.-127.5)/127.5;s/=sqrt(max(1.-s*s,vec2(.02)));vec3 n=normalize(vec3(-s.x,1.,-s.y)),n0=n;float ao=X.b;
  vec3 V=vP-cameraPosition;float L=length(V);vec2 p=vP.xz;float y=vP.y;V/=L;
  vec3 al=pow(texture2D(tC,vUv).rgb,vec3(2.2));float l0=dot(al,vec3(.3,.6,.1));
  float green=smoothstep(.0,.20,(al.g-max(al.r*.94,al.b*1.08))/max(l0,.004)+.03),dry=smoothstep(.02,.22,(al.r-al.b)/max(l0,.004)-.12);
  // the photo's midday glare off: pale stone comes down, greens and dark ground keep their weight
  al=max(mix(vec3(l0),al,1.0),0.);al*=vec3(.98,.985,1.10);al*=.460/(1.+1.65*l0);
  float st=1.-n.y,cg=texture2D(tN,p*2.1).a,cav=1.,gl=0.;vec2 pr=mat2(.8,.6,-.6,.8)*p,ps=mat2(.36,.93,-.93,.36)*p;
  float f=uDet*(1.-smoothstep(1.4,4.2,L))*(1.-uBare);
  if(f>.004){
    vec2 ax=dFdx(p),ay=dFdy(p);float yx=dFdx(y),yy=dFdy(y);mat2 M1=mat2(.8,.6,-.6,.8),M2=mat2(.36,.93,-.93,.36);
    float a=texture2D(tN,p*9.).a,cl=smoothstep(.26,.44,st+(a-.5)*.10)*(1.-green*.75),gr=max(green,dry*.45)*(1.-cl),sc=(1.-gr)*(1.-cl);
    float tl=smoothstep(.030,.115,st+(a-.5)*.09)*(1.-dry*.55);float ws=sc*tl,wf=sc*(1.-tl);                         // talus on slopes, broken turf and gravel on the flats
    float r=0.,h=0.;vec3 dN=vec3(0.);
    if(cl>.01){vec3 w=pow(abs(n),vec3(3.));w.y*=.35;w/=w.x+w.y+w.z;vec2 u=vec2(p.y,-y),v=vec2(p.x,-y),ux=vec2(ax.y,-yx),uy=vec2(ay.y,-yy),vx=vec2(ax.x,-yx),vy=vec2(ay.x,-yy);vec4 A=vec4(0.),B=A,C=A;
      if(w.x>.03)A=dt(u*21.+.31,ux*21.,uy*21.,0.)*.55+dt(u.yx*83.,ux.yx*83.,uy.yx*83.,0.)*.45;if(w.z>.03)B=dt(v*21.,vx*21.,vy*21.,0.)*.55+dt(v.yx*83.+.4,vx.yx*83.,vy.yx*83.,0.)*.45;if(w.y>.03)C=dt(pr*31.,M1*ax*31.,M1*ay*31.,0.);
      vec4 t=A*w.x+B*w.z+C*w.y;r+=cl*t.x;h+=cl*t.w;dN+=cl*1.7*(vec3(0.,A.z,A.y)*w.x+vec3(B.y,B.z,0.)*w.z+vec3(C.y,0.,-C.z)*w.y);}
    if(ws>.01){vec4 A=dt(pr*47.,M1*ax*47.,M1*ay*47.,1.),B=dt(ps*171.,M2*ax*171.,M2*ay*171.,1.);float k=.38+.24*a;vec4 t=mix(A,B,k);r+=ws*t.x;h+=ws*t.w;dN+=ws*1.45*(vec3(A.y*.8-A.z*.6,0.,-A.y*.6-A.z*.8)*(1.-k)+vec3(B.y*.36-B.z*.93,0.,-B.y*.93-B.z*.36)*k);}
    if(wf>.01){vec4 A=dt(p*17.,ax*17.,ay*17.,3.),B=dt(pr*97.,M1*ax*97.,M1*ay*97.,3.);vec4 t=mix(A,B,.45);r+=wf*mix(1.,t.x,.8);h+=wf*t.w;dN+=wf*(vec3(A.y,0.,-A.z)*.5+vec3(B.y*.8-B.z*.6,0.,-B.y*.6-B.z*.8)*.4);}
    if(gr>.01){vec4 A=dt(pr*61.,M1*ax*61.,M1*ay*61.,2.),B=dt(ps*260.,M2*ax*260.,M2*ay*260.,2.);vec4 t=mix(A,B,.5);r+=gr*t.x;h+=gr*(.35+.65*t.w);dN+=gr*.8*(vec3(A.y,0.,-A.z)+vec3(B.y,0.,-B.z))*.5;}
    r=mix(1.,r*1.07,f*.92);al*=clamp(r,.20,2.3);cav=mix(1.,.40+.90*h,f);n=normalize(n+dN*f);
  } else {float a=texture2D(tN,p*11.).a;al*=mix(1.,.80+.40*a,1.-smoothstep(3.,9.,L));}
  al*=.90+.20*cg;ao*=clamp(cav,.3,1.12);float lum=dot(al,vec3(.3,.6,.1));
  // the seasons, from satellite pictures of the same ground
  if(uHasS>.5&&(uFall>.001||uSnow>.001)){vec2 q=(p-uM.xy)/uM.zw;vec4 S=texture2D(tS,q);vec3 r=S.rgb*2.;al*=mix(vec3(1.),r*r,max(uFall,uSnow*.85));
    float a=texture2D(tN,p*11.).a,w=smoothstep(.22,.62,S.a+(a-.5)*.35-st*.30);float dark=1.-smoothstep(.012,.040,lum);al=mix(al,mix(vec3(.47,.505,.56)*(.90+.18*cg),al*.9+.03,clamp(dark*.75*green+smoothstep(.42,.62,st)*.7,0.,1.)),w*uSnow);n=normalize(mix(n,n0,w*uSnow*.75));ao=mix(ao,X.b,w*uSnow*.8);}
  else if(uSnow>.001)al=mix(al,vec3(.55,.58,.63),uSnow*smoothstep(1.72,2.25,y+cg*.2)*.8);
  vec3 hy=mix(vec3(.17,.20,.18),vec3(.40,.32,.21),smoothstep(1.75,2.25,y));hy=mix(hy,vec3(.56,.40,.30),smoothstep(2.25,2.75,y));hy=mix(hy,vec3(.58,.40,.33),smoothstep(2.75,3.10,y));hy=mix(hy,vec3(.88,.84,.80),smoothstep(3.10,3.42,y));hy*=(1.-.45*smoothstep(.05,.50,st))*.44*mix(.55,1.1,ao);al=mix(al,hy,uBare);
  float ih=iceH(p);if(ih>.004){al=mix(al,vec3(.16,.18,.20),smoothstep(.004,.02,ih)*.6);}
  float hz=skyline(p),sh=smoothstep(hz-.55,hz+.65,uEl)*cs(p);if(L<5.)sh*=shadowAt(vP,n0,dn);float nl=max(dot(n,uSun),0.);nl=nl*smoothstep(-.02,.16,dot(n0,uSun)+.10);
  float occ=mix(1.,ao*ao*1.15,.68);vec3 bounce=sunc()*vec3(.078,.072,.062)*(1.-n.y*.5)*(.4+.6*ao)*smoothstep(-.05,.35,uSun.y);
  vec3 c=al*(sunc()*nl*sh*mix(1.,min(ao*1.15,1.),.45)+amb()*(.50+.50*n.y)*occ*1.36+bounce+moonc()*(max(dot(n,uMoon),0.)*1.2+.25));
  for(int i=0;i<3;i++){vec4 q=uLamp[i];vec3 d=q.xyz-vP;float r2=dot(d,d);c+=al*vec3(1.25,1.12,.86)*q.w*.00042/(r2+.00016)*max(dot(n,normalize(d)),.12);}
  gl_FragColor=vec4(film(haze(c,vP)),1.);}`;

/* lakes: a real mirror for the nearest one, sky for the rest */
var LAKE_V = 'attribute float aL;varying vec3 vP;varying vec4 vR;varying float vL;uniform mat4 uRM;void main(){vP=position;vL=aL;vR=uRM*vec4(position,1.);gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}';
var LAKE_F = COMMON + SHADE + `uniform sampler2D tR,tDs;uniform float uRL,uWind,uSnow,uBare,uTrees;uniform vec4 uLb[LN];varying vec3 vP;varying vec4 vR;varying float vL;
void main(){vec3 V=normalize(vP-cameraPosition);float L=distance(vP,cameraPosition);vec2 p=vP.xz;int li=int(vL+.5);vec4 b=uLb[li];vec2 u=clamp((p-b.xy)/b.zw,.01,.99);float sd=texture2D(tDs,(vec2(mod(vL+.5,8.)-.5,floor((vL+.5)/8.))+u)/8.).r;sd=sd*sd*.120;                       // km to the nearest shore
  vec2 w=(texture2D(tN,p*19.+vec2(uT*.020,uT*.008)).rg-.5)*.7+(texture2D(tN,p*61.+vec2(-uT*.04,uT*.034)).rg-.5)*.7+(texture2D(tN,p*173.+vec2(uT*.09,-uT*.06)).rg-.5)*.45;
  float gust=.35+1.3*smoothstep(.30,.72,texture2D(tN,p*1.7+vec2(uT*.006,0.)).a);float amp=uWind*gust*smoothstep(.0,.05,sd+.012)/(1.+L*.9);vec3 n=normalize(vec3(-w.x*amp,1.,-w.y*amp));float cv=max(dot(-V,n),0.);
  float F=.02+.98*pow(1.-cv,5.);F*=1.-.45*uWind*gust*(1.-cv);vec3 r=reflect(V,n);r.y=abs(r.y);vec3 c=sky(normalize(r+vec3(0.,.10*uWind*gust,0.)));
  if(abs(vL-uRL)<.5&&vR.w>0.){vec2 q=vR.xy/vR.w+w*amp*vec2(.55,1.6)*.24;vec3 t=texture2D(tR,clamp(q,.002,.998),uWind*gust*2.6).rgb;t*=t;c=t/max(1.-t,.02);}
  float hz=skyline(p),sh=smoothstep(hz-.5,hz+.6,uEl);sh*=shadowAt(vP,vec3(0.,1.,0.),h1(gl_FragCoord.xy*.013));vec3 h=normalize(uSun-V);float sp=pow(max(dot(n,h),0.),mix(1400.,320.,uWind))*mix(16.,5.,uWind);
  // clear snowmelt: you see the stones by the shore, then green, then blue
  float dp=max(sd*1000.*.30,.02);vec3 li3=sunc()*sh*max(uSun.y,.05)*.9+amb()*.9;vec3 deep=mix(vec3(.013,.040,.034),vec3(.0035,.0135,.024),smoothstep(1.,9.,dp));vec3 body=deep*li3*1.1;float see=exp(-dp*.62);
  vec3 o=mix(body,c,clamp(F,0.,1.))+sunc()*sp*sh*.22;float al=1.-see*(1.-F)*.93;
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

/* trees where the laser hit trees: photographs of scanned trees from 12 sides and 3 heights, each with its surface direction */
var TREE_V = `precision highp float;uniform vec4 uB;uniform vec3 uEye;uniform float uT,uGrow,uNear,uSun1,uFall;uniform vec4 uTv[8];attribute vec4 aI,aJ;attribute vec3 aC;
varying vec2 vQ;varying vec3 vP;flat varying vec4 vF;flat varying vec3 vC,vR,vU,vD;flat varying vec4 vK;
void main(){vP=vec3(uB.x+aI.x,aI.w,uB.y+aI.y);vC=aC;float far=distance(vP,uEye),k=uGrow*(1.-smoothstep(uNear*.78,uNear,far));vec4 T=uTv[int(aJ.x*255.+.5)];float h=aI.z*k;if(k<.03){gl_Position=vec4(3.,3.,3.,1.);return;}
  float R=h*T.x*(.84+.42*aJ.z);vec3 c=vP+vec3(0.,h*.5,0.),d=cameraPosition-c;d/=length(d);float ph=atan(d.x,d.z),e=asin(clamp(d.y,-1.,1.))*57.3+(aJ.y-.5)*7.;float el=e<16.?0.:e<39.?1.:2.,er=radians(el<.5?6.:el<1.5?26.:52.);
  float fa=mod((ph/6.28318+fract(aJ.y*7.13))*12.+24.,12.),a0=floor(fa);vec3 r=vec3(cos(ph),0.,-sin(ph)),u=cross(d,r);float hx=R*1.03,hy=(h*.5*cos(er)+R*sin(er))*1.02;
  float sw=sin(uT*1.4+aJ.y*40.)*.012*position.y;vP=c+r*(position.x*hx+sw*h)+u*position.y*hy+d*R*.35*uSun1;vP.y-=.00025;vQ=position.xy;vF=vec4(a0,mod(a0+1.,12.),el,smoothstep(.22,.78,fa-a0));vR=r;vU=u;vD=d;vK=vec4(aJ.x*255.+.5,aJ.y,R,h);gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`;
var TREE_A = `uniform sampler2D tA;varying vec2 vQ;flat varying vec4 vF;flat varying vec4 vK;
vec2 fuv(float a){float v=floor(vK.x);vec2 b=vec2(mod(v,2.)*12.+a,floor(v/2.)*3.+vF.z);return(b+.5+vec2(vQ.x,-vQ.y)*.492)/vec2(24.,12.);}
vec4 leaf(out vec2 a,out vec2 b,out float m){a=fuv(vF.x);b=fuv(vF.y);m=vF.w;vec4 A=texture2D(tA,a),B=texture2D(tA,b);float w=A.a*(1.-m),x=B.a*m;vec2 q=dFdx(a)*3072.,r=dFdy(a)*3072.;float lod=max(0.,.5*log2(max(dot(q,q),dot(r,r))));return vec4((A.rgb*w+B.rgb*x)/max(w+x,.004),(w+x)*(1.+lod*.20));}`;
var TREE_D = 'precision highp float;' + TREE_A + 'void main(){vec2 a,b;float m;if(leaf(a,b,m).a<.42)discard;gl_FragColor=vec4(1.);}';
var TREE_F = COMMON + SHADE + TREE_A + `uniform sampler2D tB;uniform float uFall,uSnow,uBare,uMs;varying vec3 vP;flat varying vec3 vC,vR,vU,vD;
void main(){if(vP.y<uClip)discard;vec2 a,b;float m;vec4 A=leaf(a,b,m);float v=floor(vK.x),lf=step(5.5,v);
  vec3 al=pow(A.rgb,vec3(2.2));float mx=max(al.r,max(al.g,al.b)),sat=(mx-min(al.r,min(al.g,al.b)))/max(mx,.01),lv=lf*smoothstep(.35,.62,sat);
  A.a*=1.-lv*step(.35,uSnow)*.96;float cov=clamp((A.a-.5)/max(fwidth(A.a),.001)+.5,0.,1.);if(cov<mix(.5,.04,uMs))discard;
  vec3 B=mix(texture2D(tB,a).rgb,texture2D(tB,b).rgb,m);vec3 q=vec3(B.rg*2.-1.,0.);q.z=sqrt(max(1.-dot(q.xy,q.xy),.04));vec3 n=normalize(vR*q.x+vU*q.y+vD*q.z);float ao=B.b*B.b;
  vec3 tc=pow(vC,vec3(2.2));float tl=dot(tc,vec3(.3,.6,.1));
  if(v>4.5&&v<5.5){float lm=dot(al,vec3(.3,.6,.1))/.16;al=mix(tc*.86,vec3(tl*.9),.12)*lm*(.8+.4*fract(vK.y*13.7));al=mix(al,al*vec3(2.3,1.05,.55),uFall*smoothstep(.0,.35,(tc.g-tc.r)/max(tl,.01)+.15)*.8);}
  else if(lf<.5){al=al*vec3(.80,1.04,1.02)*.74;al*=mix(vec3(1.),clamp(tc/max(tl,.004),.6,1.25),.25)*(.74+.52*fract(vK.y*13.7));}
  else{float r=fract(vK.y*17.3),lm=dot(al,vec3(.3,.6,.1))/.36;vec3 su=mix(vec3(.052,.105,.020),vec3(.080,.125,.027),r),fa=mix(vec3(.52,.285,.026),vec3(.56,.17,.016),smoothstep(.72,1.,r));fa=mix(fa,vec3(.22,.24,.035),step(r,.12));su=mix(su,tc*vec3(.95,1.05,.8),.45)*(.66+.68*fract(vK.y*29.1));al=mix(al*.85,mix(su,fa,uFall)*lm,lv);}
  al=mix(al,vec3(.55,.59,.65),uSnow*smoothstep(.30,.85,n.y*.8+ao*.4)*.70*(1.-lf*.8));
  vec3 g=vec3(vP.x,vP.y,vP.z);float hz=skyline(vP.xz),sh=smoothstep(hz-.5,hz+.6,uEl)*cs(vP.xz);sh*=shadowAt(vP+uSun*vK.z*1.25,vec3(0.),fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))));
  float nl=dot(n,uSun),d=max((nl+.22)/1.22,0.);vec3 V=normalize(vP-cameraPosition);float th=pow(max(dot(V,uSun),0.),3.);
  vec3 c=al*(sunc()*sh*(d*(.38+.72*ao)+(.16+.75*th)*(.4+.6*ao)*max(.35-nl*.4,0.)*mix(.26,1.9,lf))+amb()*(.16+.92*ao)*(.55+.45*n.y)*1.12+moonc()*.7)*mix(.50,1.12,smoothstep(-.95,.75,vQ.y));
  gl_FragColor=vec4(film(haze(c,vP)),mix(1.,cov,uMs));}`;

/* the trail: a ribbon always turned to the camera */
var PATH_V = 'attribute vec3 aP,aN;attribute float aS,aSide;uniform float uPx,uWd;uniform vec2 uRes;varying float vS,vE;varying vec3 vP;void main(){vec3 c=cameraPosition;vP=aP;vec3 v=c-aP;float L=length(v);vec3 p=aP+v/L*min(L*.013+.005,.16);vec3 q=aP+aN*.02;q+=(c-q)/length(c-q)*min(L*.013+.005,.16);vec4 a=projectionMatrix*viewMatrix*vec4(p,1.),b=projectionMatrix*viewMatrix*vec4(q,1.);vec2 d=(b.xy/max(b.w,1e-4)-a.xy/max(a.w,1e-4))*uRes;d=length(d)>1e-6?normalize(d):vec2(1.,0.);float w=clamp(.0022*uPx/L,1.6,2.8)*uWd;a.xy+=vec2(-d.y,d.x)*aSide*w/uRes*2.*a.w;vS=aS;vE=aSide;gl_Position=a;}';
var PATH_F = 'precision highp float;uniform float uHead,uAll,uT,uDim2,uShowT;varying float vS,vE;varying vec3 vP;void main(){float d=uHead-vS;float on=max(smoothstep(-.02,.02,d),uAll);float hot=exp(-max(d,0.)*1.1)*step(0.,d);float e=1.-smoothstep(.45,1.,abs(vE));float a=e*mix(.0,.92,on)*uShowT;if(a<.01)discard;vec3 c=mix(mix(vec3(.93,.27,.05),vec3(1.,.60,.30),uDim2),vec3(1.,.93,.78),hot);float rim=smoothstep(.40,.72,abs(vE));c=mix(c,vec3(.10,.03,.01),rim*.55*(1.-uDim2));gl_FragColor=vec4(c,a);}';

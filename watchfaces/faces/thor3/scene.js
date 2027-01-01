import * as T from 'three';
const {PI,sin,cos,abs,min,max,exp,floor,hypot,atan2,sqrt}=Math,RAD=PI/180,clamp=(x,a=0,b=1)=>min(b,max(a,x)),mix=(a,b,t)=>a+(b-a)*t,smooth=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)},bell=(x,a,b,c)=>smooth(a,b,x)*(1-smooth(b,c,x));
const fr=x=>x-floor(x),h1=n=>fr(sin(n*127.1+311.7)*43758.5453),vn=x=>{const i=floor(x),f=x-i;return mix(h1(i),h1(i+1),f*f*(3-2*f))*2-1},rng=s=>()=>{s=s*1664525+1013904223>>>0;return s/4294967296};
const [glyphs,parts]=await Promise.all(['../../engine/digits.json','art/parts.json'].map(u=>fetch(u.replace('art/','../thor2/art/')).then(r=>r.json())));await Promise.all(['900 40px Rubik','700 20px Saira','500 20px Saira'].map(f=>document.fonts.load(f)));
const R=new T.WebGLRenderer({antialias:false,alpha:false,preserveDrawingBuffer:true});R.autoClear=false;document.getElementById('stage').append(R.domElement);
const load=(u,c)=>new T.TextureLoader().loadAsync('../thor2/art/'+u+'.png').then(t=>{if(c)t.colorSpace=T.SRGBColorSpace;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=8;return t});
const TX={};await Promise.all(Object.keys(parts).map(async n=>{TX[n]=await Promise.all([load(n,1),load(n+'_n'),load(n+'_m')])}));
const F=new T.Scene(),cam=new T.PerspectiveCamera(2*Math.atan(225/1100)*180/PI,1,300,2400);
const canvas=(w,h=w)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return[c,c.getContext('2d',{willReadFrequently:true})]};

/* ================= light shared by everything ================= */
const V3=()=>new T.Vector3(),U={T:{value:0},uP:{value:[V3(),V3(),V3()]},uC:{value:[0,1,2].map(()=>new T.Color(0))},uAod:{value:0},uWave:{value:new T.Vector3()},uCh:{value:0},uChG:{value:0},uDim:{value:1},uSky:{value:0},uFade:{value:new T.Vector2(-64,-112)}};
const NOISE=`float h21(vec2 q){q=fract(q*vec2(123.34,456.21));q+=dot(q,q+45.32);return fract(q.x*q.y);}
float ns(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 q){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*ns(q);q=mat2(1.6,1.2,-1.2,1.6)*q;a*=.5;}return s;}`;
const GL=`uniform float T,uAod,uCh,uChG,uDim,uSky;uniform vec3 uWave,uP[3],uC[3];uniform vec2 uFade;varying vec3 wp;
float asleep(){return uAod*smoothstep(-10.,10.,length(wp.xy-uWave.xy)-uWave.z);}
float front(){float d=length(wp.xy-uWave.xy)-uWave.z;return uAod*(exp(-d*d/26.)+.35*exp(-d*d/420.))*step(1.,uWave.z);}
float fade(){return smoothstep(uFade.y,uFade.x,wp.y);}
vec3 envm(vec3 r){                                       // overcast sky through trees: big soft top light, dark trunks, a little warm ground
 vec3 c=mix(vec3(.030,.030,.027),vec3(.34,.37,.38),smoothstep(-.25,.95,r.y));
 c+=vec3(1.75,1.78,1.76)*smoothstep(.46,.06,length((r.xy-vec2(-.46,.56))*vec2(.8,1.)));
 c*=.62+.38*smoothstep(.1,.3,abs(fract(r.x*2.7+.2)-.5));
 c+=vec3(.70,.80,.95)*smoothstep(.10,.0,abs(r.x-.66+r.y*.15))*smoothstep(-.6,.2,r.y);
 c+=vec3(.25,.45,.95)*uSky*smoothstep(-.1,.9,r.y);return c;}
vec3 shade(vec3 al,vec3 n,float metal,float soft){
 vec3 V=vec3(0.,0.,1.),r=reflect(-V,n);float k=max(dot(n,normalize(vec3(-.52,.62,.66))),0.),k2=max(dot(n,normalize(vec3(.85,.22,.24))),0.),f=pow(1.-clamp(n.z,0.,1.),3.);
 k=mix(k,smoothstep(-.25,1.,k)*.95,soft);
 vec3 c=al*(vec3(.070,.080,.088)*(.6+.8*max(n.y,0.))+vec3(1.06,1.02,.96)*k*1.08+vec3(.24,.32,.42)*k2*.8+vec3(.12,.22,.5)*uSky*max(n.y,0.));
 c=mix(c,c*.42+al*envm(r)*1.55+envm(r)*.05,metal);
 c+=f*(vec3(.19,.22,.25)*(.2+.9*max(n.y,0.)+.6*max(n.x,0.))+vec3(.20,.17,.13)*max(-n.x,0.))*.8;
 for(int i=0;i<3;i++){vec3 L=uP[i]-wp;float d=length(L);L/=d;float a=1./(1.+d*d/5200.),q=max(dot(n,L),0.);
  c+=uC[i]*a*(al*1.15*q+al*.07+(metal*.55+.08)*pow(max(dot(n,normalize(L+V)),0.),mix(14.,34.,metal))*(al+.10)+f*.22);}
 return c*uDim;}`;

/* ================= his parts: relief pictures on fine meshes ================= */
const at=(x,y)=>[x-337,150-y];
const VS=`uniform sampler2D nm;uniform float uDep,uZ;uniform vec4 box,tx;varying vec2 sp;varying vec3 wp;varying mat3 rt;
void main(){sp=box.xy+vec2(uv.x,1.-uv.y)*box.zw;vec2 q=clamp((sp-tx.xy)/tx.zw,0.,1.);float d=texture2D(nm,vec2(q.x,1.-q.y)).b;vec3 p=position;p.z+=d*uDep+uZ;vec4 w=modelMatrix*vec4(p,1.);wp=w.xyz;rt=mat3(modelMatrix);gl_Position=projectionMatrix*viewMatrix*w;}`;
const face={uBlink:{value:0},uLook:{value:new T.Vector2()},uJaw:{value:0},uBrow:{value:0},uEye:{value:0}};
const HEADGL=`uniform float uBlink,uJaw,uBrow,uEye;uniform vec2 uLook;float eyeGlow;
float mouthY(float x){return 82.1+.034*(x-350.8)*(x-350.8);}
vec2 warpFace(vec2 p,out float gap){gap=0.;
 float b=uBrow*(exp(-pow((p.x-347.)/8.,2.)-pow((p.y-50.)/4.5,2.))+exp(-pow((p.x-362.)/6.,2.)-pow((p.y-52.)/4.,2.)));p.y-=b*1.5;
 float ym=mouthY(p.x),mm=max(0.,1.-pow((p.x-351.3)/7.6,2.)),o=uJaw*sqrt(mm);
 if(p.y>ym){if(p.y-ym<o)gap=(p.y-ym)/max(o,.01)+.001;float c=uJaw*smoothstep(318.,338.,p.x);p.y-=mix(o,c,smoothstep(0.,9.,p.y-ym));}return p;}
vec3 eye(vec3 c,vec2 p,vec2 a,vec2 b,float hu,float hl,vec2 ic,float rI,sampler2D map){
 float t=(p.x-a.x)/(b.x-a.x);if(t<-.06||t>1.06)return c;float tt=clamp(t,0.,1.),ar=pow(max(4.*tt*(1.-tt),0.),.62),base=mix(a.y,b.y,tt),yU=base-hu*ar,yL=base+hl*ar,yl=mix(yU,yL-.15,uBlink),side=smoothstep(-.04,.05,t)*smoothstep(1.04,.95,t);
 float open=smoothstep(yl-.10,yl+.16,p.y)*(1.-smoothstep(yL-.16,yL+.10,p.y))*side;
 vec2 q=(vec2(mix(a.x,b.x,.30+.4*tt),max(a.y,b.y)+hl+2.6)-tx.xy)/tx.zw;vec3 lid=texture2D(map,vec2(q.x,1.-q.y),4.5).rgb;lid=pow(lid,vec3(1.28,1.34,1.36))*vec3(1.08,.95,.86);
 float lidm=smoothstep(yU-.5,yU+.1,p.y)*(1.-smoothstep(yl-.1,yl+.1,p.y))*side;{float v=clamp((p.y-yU)/max(yl-yU,.3),0.,1.);lid*=(.50+.42*sin(min(v*1.9,2.2)))*(.90+.10*sin(tt*3.14))*(.94+.12*ns(p*7.));}c=mix(c,lid,lidm*step(.02,uBlink));
 vec2 e=p-ic-uLook;float d=length(e)/rI,an=atan(e.y,e.x);
 vec3 s=vec3(.40,.385,.39)*(.45+.55*sqrt(ar));s=mix(s,vec3(.36,.17,.14),smoothstep(.28,.5,abs(t-.5))*.75);
 vec3 ir=mix(vec3(.028,.070,.115),vec3(.14,.28,.40),smoothstep(.95,.35,d)*(.65+.5*ns(vec2(an*5.,d*2.))));ir*=1.-.75*smoothstep(.78,1.,d);ir=mix(ir,vec3(.004),smoothstep(.46,.36,d));s=mix(s,ir,smoothstep(1.05,.93,d));
 s*=.18+.82*smoothstep(-.1,1.9,p.y-yl);s+=vec3(1.5)*smoothstep(.34,.12,length(e-vec2(-.62,-.62)))+vec3(.20,.30,.45)*smoothstep(.5,.2,length(e-vec2(.6,.7)));
 c=mix(c,s,open);c=mix(c,vec3(.035,.016,.010),.92*exp(-pow((p.y-yl)/.34,2.))*side*(.6+.4*ar));c=mix(c,c*.55,.6*exp(-pow((p.y-yL)/.25,2.))*side);
 c=mix(c,c*.62,.55*exp(-pow((p.y-(yU-1.25))/.35,2.))*side*(1.-uBlink));
 eyeGlow+=open+.18*exp(-dot(p-ic,p-ic)/12.)*(1.-.7*uBlink);return c;}`;
const STRAPGL=`vec2 stN;float stA,stH;
void strap(vec2 p,vec2 a,vec2 b,float w){vec2 d=normalize(b-a),q=p-a;float u=dot(q,d),v=dot(q,vec2(-d.y,d.x)),L=length(b-a);float e=max(abs(v)-w,max(-u,u-L));if(e>3.2)return;vec2 nn=vec2(-d.y,d.x)*sign(v);
 if(e>0.){stA*=mix(.30,1.,smoothstep(0.,3.2,e));return;}
 float bv=smoothstep(-1.5,-.15,e);stN=nn*vec2(1.,-1.)*bv*.95;stA=1.-.35*smoothstep(-.5,0.,e);stH=.35+.9*bv*max(dot(nn,normalize(vec2(-.6,-.8))),0.);
 float gr=abs(abs(v)-w*.52);stN+=nn*vec2(1.,-1.)*.5*(smoothstep(.55,.0,abs(abs(v)-w*.52-.45))-smoothstep(.55,.0,abs(abs(v)-w*.52+.45)));stA*=1.-.45*smoothstep(.5,.1,gr);
 float sx=fract(u/2.9),sd=max(abs(sx-.5)*2.9-.85,abs(abs(v)-w*.80)-.30);stA*=1.-.5*smoothstep(.6,.1,sd);stH+=1.3*smoothstep(.25,-.15,sd);}
void straps(vec2 p){stN=vec2(0.);stA=1.;stH=0.;
 strap(p,vec2(276.,246.),vec2(349.,330.),5.2);strap(p,vec2(278.,218.),vec2(350.,296.),5.);strap(p,vec2(352.,226.),vec2(282.,322.),4.6);strap(p,vec2(284.,176.),vec2(338.,246.),5.2);strap(p,vec2(303.,166.),vec2(351.,232.),4.6);
 strap(p,vec2(404.,200.),vec2(371.,262.),3.);strap(p,vec2(402.,240.),vec2(370.,302.),3.);}`;
const SCALEGL=`uniform vec4 uAx;
vec3 scaleN;float scaleA;vec3 scaleC;
void scales(vec2 p){vec2 ax=normalize(uAx.zw-uAx.xy),d=p-uAx.xy;float v=dot(d,ax),u=dot(d,vec2(-ax.y,ax.x));u=asin(clamp(u/31.,-.96,.96))*31.;u+=.6*sin(v*.09);vec2 g=vec2(u/9.4,v/10.6);
 float row=floor(g.y*2.)-1.;float f=g.y-row*.5,off=mod(row,2.)*.5,cx=floor(g.x-off+.5)+off,x=g.x-cx,edge=(1.-f)-abs(x);float ao=1.;
 if(edge<0.){ao=.22+.78*smoothstep(0.,.20,-edge);row+=1.;f=g.y-row*.5;off=mod(row,2.)*.5;cx=floor(g.x-off+.5)+off;x=g.x-cx;edge=(1.-f)-abs(x);}
 float id=h21(vec2(cx*3.1,row*1.7)+uAx.xy),rid=smoothstep(.10,.0,abs(x)),bev=smoothstep(.10,.02,edge);
 vec2 n2=vec2(sign(x)*(.26*smoothstep(0.,.08,abs(x)))+(id-.5)*.20,-.20+(fract(id*7.)-.5)*.22);n2+=vec2(sign(x),-1.)*-.45*bev;n2+=(vec2(ns(p*1.4),ns(p*1.4+40.))-.5)*.16;
 float sc=smoothstep(.93,1.,ns(vec2(p.x*.9+p.y*3.,p.y*.4-p.x*2.)*1.7));vec2 w=vec2(-ax.y,ax.x)*n2.x+ax*n2.y;scaleN=vec3(w.x,-w.y,1.);scaleA=ao*(.72+.28*smoothstep(.0,.5,f));
 scaleC=mix(vec3(.10,.104,.108),vec3(.235,.24,.245),id)*(.62+.66*ns(p*.9+id*9.))+vec3(.24)*bev+.09*rid+.16*sc;}`;
let ORD=10;
function part(n,o={}){const[x,y,w,h,dep]=parts[n],pad=o.head?[0,0,0,7]:[0,0,0,0],box=[x,y,w,h+pad[3]];
 const m=new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,side:T.DoubleSide,uniforms:{...U,...(o.head?face:{}),map:{value:TX[n][0]},nm:{value:TX[n][1]},mm:{value:TX[n][2]},uDep:{value:dep*(o.dep??1)},uZ:{value:o.z??0},box:{value:new T.Vector4(...box)},tx:{value:new T.Vector4(x,y,w,h)},uDisc:{value:0},uTint:{value:new T.Color(o.tint??'#fff')},uLate:{value:o.late??0},uAx:{value:new T.Vector4(265,148,233,238)}},vertexShader:VS,
 fragmentShader:`uniform sampler2D map,nm,mm;uniform vec4 box,tx;uniform float uDisc,uLate;uniform vec3 uTint;varying vec2 sp;varying mat3 rt;${GL}${NOISE}${o.head?HEADGL:''}${o.arm?SCALEGL:''}${n==='torso'?STRAPGL:''}
 void main(){vec2 p=sp;${o.head?'eyeGlow=0.;float gap;p=warpFace(p,gap);':''}vec2 q=(p-tx.xy)/tx.zw;q.y=1.-q.y;if(q.x<0.||q.y<0.||q.x>1.||q.y>1.)discard;vec4 t=texture2D(map,q);if(t.a<.01)discard;
  vec3 n;n.xy=texture2D(nm,q).xy*2.-1.;n.z=sqrt(max(1.-dot(n.xy,n.xy),.02));n=normalize(rt*n);if(n.z<0.)n.z=-n.z;vec3 m=texture2D(mm,q).rgb;float metal=m.g,glow=m.r;
  vec3 al=t.rgb*uTint;float lu=dot(al,vec3(.3,.6,.1));
  ${o.head?`{float sk=(1.-smoothstep(.02,.35,m.b));al=pow(al,vec3(1.28,1.34,1.36))*mix(vec3(1.04,1.,.96),vec3(1.10,.98,.90),sk);al*=1.-.20*sk*(ns(p*.9)*.5+ns(p*2.1)*.5);al=mix(al,mix(vec3(dot(al,vec3(.3,.55,.15))),al,.70)*vec3(1.0,.965,.94),sk);float L=dot(t.rgb,vec3(.35,.55,.1)),bd=smoothstep(60.,72.,p.y);vec3 hc=mix(vec3(.032,.018,.008),vec3(.33,.205,.092),smoothstep(.02,.30,L))+vec3(.44,.33,.18)*smoothstep(.26,.66,L);hc*=mix(1.,.66,bd);al=mix(al,hc,smoothstep(.12,.55,m.b));}al=eye(al,p,vec2(338.2,57.0),vec2(348.9,57.1),2.15,1.55,vec2(344.1,56.55),2.35,map);al=eye(al,p,vec2(356.8,58.2),vec2(365.3,57.8),1.95,1.55,vec2(361.5,57.75),2.2,map);
  if(gap>0.){float te=smoothstep(.36,.28,gap)*smoothstep(7.,5.6,abs(p.x-351.5));al=mix(vec3(.05,.008,.008),vec3(.72,.69,.64)*(.75+.25*cos(p.x*4.2)),te);al=mix(al,vec3(.55,.52,.48),.6*smoothstep(.84,.92,gap)*smoothstep(5.,3.5,abs(p.x-351.5)));n=vec3(0.,0.,1.);}`
  :n==='axe'?`vec2 cq=(vu2()-vec2(136.,505.))/vec2(24.,11.);if(sp.y>505.&&length(cq)>1.)discard;al=pow(al,vec3(1.35))*1.05;`:o.arm?`{vec3 n0;n0.xy=texture2D(nm,q,4.).xy*2.-1.;n0.z=sqrt(max(1.-dot(n0.xy,n0.xy),.05));scales(p);vec3 k=normalize(vec3(n0.xy*1.05+scaleN.xy,n0.z));n=normalize(rt*k);if(n.z<0.)n.z=-n.z;al=scaleC*scaleA*vec3(.93,.97,1.02);metal=.86;m.r*=.0;glow=smoothstep(.55,.25,scaleA)*.55;lu=dot(al,vec3(.33));}`
  :o.skin?`al=pow(al,vec3(1.22,1.26,1.26))*vec3(1.0,.965,.94);al=mix(vec3(dot(al,vec3(.3,.55,.15))),al,.70)*(.90+.20*ns(p*1.1));`
  :`{float lw=1.-metal;vec2 pr=mat2(.8,.6,-.6,.8)*p;float gr=fb(pr*.55)*.7+ns(pr*1.5)*.3;al=mix(pow(al,vec3(1.18))*vec3(1.0,.95,.88)*(.62+.72*gr),al*vec3(.50,.50,.49)*(.66+.62*fb(pr*.4)),metal);n=normalize(n+rt*vec3((ns(pr*1.3)-.5)*.42*lw,(ns(pr*1.3+31.)-.5)*.42*lw,0.));
   float wr=smoothstep(.50,.80,fb(pr*.11+7.))*smoothstep(.45,.7,fb(pr*.8))*lw;al+=vec3(.040,.033,.026)*wr;${n==='torso'?'if(p.y>160.){straps(p);al=mix(al,(al*.9+vec3(.016,.012,.009)*stH*2.2+vec3(.030,.024,.018)*stH)*stA,lw);n=normalize(n+rt*vec3(stN,0.)*lw);glow*=mix(1.,.5,lw);}':''}}`}
  ${n==='torso'?'{float sh=1.-.62*exp(-dot((p-vec2(336.,112.))/vec2(24.,15.),(p-vec2(336.,112.))/vec2(24.,15.)));sh*=1.-.5*exp(-pow((p.x-287.)/9.,2.))*smoothstep(150.,190.,p.y)*smoothstep(300.,230.,p.y);sh*=1.-.55*exp(-dot((p-vec2(300.,172.))/vec2(20.,14.),(p-vec2(300.,172.))/vec2(20.,14.)))-.45*exp(-dot((p-vec2(384.,172.))/vec2(16.,13.),(p-vec2(384.,172.))/vec2(16.,13.)));al*=sh;}':''}
  vec3 c=shade(al,n,metal*.92,${o.head||o.skin?'.75':'0.'});${o.head||o.skin?"{float kd=dot(n,normalize(vec3(-.52,.62,.66)))*.5+.5;c+=al*(1.-m.b)*vec3(.13,.022,.008)*smoothstep(.15,.45,kd)*smoothstep(.85,.5,kd)*uDim;vec3 hv=normalize(vec3(-.3,.5,1.2));c+=(1.-m.b)*.055*pow(max(dot(normalize(n+vec3(ns(p*2.)-.5,ns(p*2.+9.)-.5,0.)*.5),hv),0.),22.)*uDim;}":''}
  ${o.head?'c+=m.b*pow(max(dot(n,normalize(vec3(-.35,.7,.62))),0.),9.)*al*1.1;':''}
  float run=.55+.45*sin(length(wp.xy-vec2(0.,30.))*.11-T*9.),sp2=ns(wp.xy*.12+T*3.);
  float side2=smoothstep(.42,.58,ns(wp.xy*.045-T*.9));c+=glow*(vec3(.035,.26,1.35)*uCh*(.35+1.3*run*sp2)*(1.-.85*side2*uChG)+vec3(1.35,.52,.05)*uChG*(.25+1.3*sp2)*side2)*.6;
  ${n==='axe'?'c+=glow*vec3(.42,.34,1.5)*(.20+.10*sin(T*1.7))+metal*lu*vec3(.04,.16,.6)*uCh*.35;':''}
    ${o.head?'c*=1.-.6*uEye*0.;c+=uEye*eyeGlow*vec3(1.1,2.6,5.6);':''}
  float e=pow(clamp(1.-n.z,0.,1.),1.2),sl=asleep();
  vec3 a=vec3(.20,.36,.62)*smoothstep(.16,.62,e)*(.35+.65*smoothstep(-.7,.5,n.y-n.x*.6))*.9+glow*vec3(.06,.16,.34)*.8;
  ${o.skin?'a+=al*vec3(.09,.11,.17)*(.2+.9*max(dot(n,normalize(vec3(-.5,.6,.5))),0.));':''}${o.head?'a+=al*vec3(.08,.105,.16)*(.25+.9*max(dot(n,normalize(vec3(-.5,.6,.5))),0.))+m.b*al*vec3(.42,.26,.16)*pow(max(dot(n,normalize(vec3(-.4,.7,.6))),0.),4.);a+=uEye*eyeGlow*vec3(.9,2.1,4.4);':''}
  c=mix(c,a*(1.-uLate*.3),sl)+front()*vec3(.35,.9,2.4)*(.25+lu*2.+glow*2.);gl_FragColor=vec4(c,t.a*fade());}`.replace('vu2()','sp')});
 const g=new T.PlaneGeometry(box[2],box[3],max(8,floor(w/2.2)),max(8,floor(h/2.2))),o3=new T.Mesh(g,m);const[cx,cy]=at(x+w/2,y+box[3]/2);o3.userData.c=[cx,cy];o3.frustumCulled=false;o3.renderOrder=o.ord??ORD++;return o3}
const hang=(o,g,px,py)=>{const[a,b]=at(px,py),c=o.userData.c;o.position.x=c[0]-a;o.position.y=c[1]-b;g.add(o);return o},G=(p,px,py,qx,qy,z=0)=>{const g=new T.Group(),a=at(px,py),b=qx===undefined?[0,0]:at(qx,qy);g.position.set(a[0]-b[0],a[1]-b[1],z);p.add(g);return g};
const hero=new T.Group(),chest=new T.Group();F.add(hero);hero.add(chest);chest.position.set(...at(335,300),0);const CH=[335,300];
const SH=[265,153],EL=[233,238],WR=[236,326],GR=[236,349];
function arm(mir,ord,z,tint){const root=new T.Group();root.scale.set(mir?-1:1,1,1);chest.add(root);
 const sh=new T.Group(),u=part('uarmR',{arm:1,ord:ord+1,tint,late:mir?1:0}),el=G(sh,...EL,...SH,4),f=part('farmR',{ord:ord+2,tint,z:2,late:mir?1:0}),wr=G(el,...WR,...EL,3),hnd=part('handR',{ord:ord+4,tint,z:5,skin:1,late:mir?1:0}),gr=G(wr,...GR,...WR,0);
 root.add(sh);hang(u,sh,...SH);hang(f,el,...EL);hang(hnd,wr,...WR);hnd.scale.x=-1;hnd.position.x*=-1;return{root,sh,el,wr,gr,hnd,u,f}}
const armL=arm(1,10,-22,'#c9d2e4'),torso=part('torso',{ord:20}),headG=G(chest,331,97,...CH,10),head=part('head',{ord:21,head:1,z:-16,dep:1.15}),armR=arm(0,30,16);
hang(torso,chest,...CH);hang(head,headG,331,97);
{const a=at(...SH),b=at(...CH);armR.root.position.set(0,0,0);armR.sh.position.set(a[0]-b[0],a[1]-b[1],14);const c=at(387,154);armL.root.position.set(c[0]-b[0],c[1]-b[1],-22);armL.sh.position.set(0,0,0);armL.root.scale.set(-.94,.94,.94)}
const axeG=new T.Group(),axe=part('axe',{ord:13,dep:1.6});axe.position.set(128-136,258-262-0+0,0);axe.userData.grip=[136,318];axeG.add(axe);axe.position.set(128-136,-(258-300),0);axeG.scale.setScalar(.53);armL.gr.add(axeG);

/* ================= the hammer: real 3D, engraved steel, leather grip ================= */
const pm=new T.PMREMGenerator(R),env=(()=>{const s=new T.Scene();s.background=new T.Color('#0b0f18');for(const[x,y,z,w,h,c,k]of[[-3,6,3,7,3,'#f4f8ff',6],[-7,2,1,2.4,6,'#e6eeff',4],[6.5,1,2,.8,8,'#b4cdf5',4],[-4,2.5,8,4.5,3.4,'#eef0f4',1.5],[2.5,-1,9,2.2,4,'#cfd6e2',.55],[-1.5,1.5,9.5,5,4,'#e6e8ea',.8],[0,-5,3,5,.5,'#ffc48a',1.6],[2,1.5,8,5,.5,'#fff',2],[-3,0,8,.5,5,'#dfe9ff',3],[3,7,-3,5,1.6,'#8fb0f5',1.6]]){const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k),side:T.DoubleSide}));m.position.set(x,y,z);m.lookAt(0,0,0);s.add(m)}return pm.fromScene(s,.02).texture})();F.environment=env;
const LT=[0,1,2].map(()=>{const l=new T.PointLight('#fff',0,0,1.2);F.add(l);return l}),keyL=new T.DirectionalLight('#fff',1.3);keyL.position.set(-160,260,300);F.add(keyL);
function normalOf(c,k){const w=c.width,h=c.height,d=c.getContext('2d').getImageData(0,0,w,h).data,[o,x]=canvas(w,h),q=x.createImageData(w,h),H=(i,j)=>d[((j+h)%h*w+(i+w)%w)*4];for(let j=0;j<h;j++)for(let i=0;i<w;i++){const a=(H(i-1,j)-H(i+1,j))*k/255,b=(H(i,j+1)-H(i,j-1))*k/255,l=hypot(a,b,1),p=(j*w+i)*4;q.data[p]=127.5+127.5*a/l;q.data[p+1]=127.5+127.5*b/l;q.data[p+2]=127.5+127.5/l;q.data[p+3]=255}x.putImageData(q,0,0);return o}
const texOf=(c,s)=>{const t=new T.CanvasTexture(c);if(s)t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;t.wrapS=t.wrapT=T.RepeatWrapping;return t};
function engrave(W,H,kind){const[hc,h]=canvas(W,H),[ec,e]=canvas(W,H),[rc,r]=canvas(W,H),[ac,a]=canvas(W,H),q=rng(kind.length*77+5),soft=(k,n,lo,hi,al,cols)=>{for(let i=0;i<n;i++){const x=q()*W,y=q()*H,s=(lo+q()*hi)*H/580,g=k.createRadialGradient(x,y,0,x,y,s),v=cols[floor(q()*cols.length)];g.addColorStop(0,`rgba(${v},${al})`);g.addColorStop(1,`rgba(${v},0)`);k.fillStyle=g;k.fillRect(x-s,y-s,2*s,2*s)}};a.fillStyle='#cfd0d0';a.fillRect(0,0,W,H);soft(a,500,20,150,.16,['40,40,42','205,205,200','96,88,78','70,76,84']);soft(a,2600,1,9,.5,['38,38,40','60,58,56','190,190,188']);h.fillStyle='#808080';h.fillRect(0,0,W,H);e.fillStyle='#000';e.fillRect(0,0,W,H);r.fillStyle='#5a5a5a';r.fillRect(0,0,W,H);
 for(let i=0;i<260;i++){const x=q()*W,y=q()*H,s=8+q()*46,g=h.createRadialGradient(x,y,0,x,y,s),v=q()<.5?0:255;g.addColorStop(0,`rgba(${v},${v},${v},.10)`);g.addColorStop(1,`rgba(${v},${v},${v},0)`);h.fillStyle=g;h.fillRect(x-s,y-s,2*s,2*s)}
 soft(h,2600,1.2,7,.55,['20,20,20','40,40,40','175,175,175']);soft(h,5200,.8,2.6,.7,['10,10,10','160,160,160']);soft(r,1500,3,30,.25,['255,255,255','20,20,20']);
 for(let i=0;i<620;i++){const x=q()*W,y=q()*H,a=(q()-.5)*1.4+(q()<.3?1.5:0),l=q()**3*230+12,w=.5+q()*1.1;for(const[k,c]of[[h,`rgba(20,20,20,${.25+.5*q()})`],[r,`rgba(190,190,190,${.2+.5*q()})`],[ac.getContext('2d'),q()<.5?`rgba(215,217,220,${.10+.35*q()})`:`rgba(30,30,32,${.10+.3*q()})`]]){k.strokeStyle=c;k.lineWidth=w;k.beginPath();k.moveTo(x,y);k.lineTo(x+cos(a)*l,y+sin(a)*l);k.stroke()}}
 const both=(f,w,d='#101010')=>{for(const[k,c]of[[a,'rgba(22,22,24,.78)'],[h,d],[e,'#fff'],[r,'#c8c8c8']]){k.strokeStyle=c;k.lineWidth=k===e?w*.7:w;k.lineJoin=k.lineCap='round';k.beginPath();f(k);k.stroke()}};
 const m=H*.07;both(k=>k.rect(m,m,W-2*m,H-2*m),H*.014);both(k=>k.rect(m*3.3,m*3.3,W-6.6*m,H-6.6*m),H*.014);
 const band=(x0,y0,x1,y1,n)=>{for(const s of[1,-1])both(k=>{for(let i=0;i<=n*16;i++){const u=i/(n*16),x=mix(x0,x1,u),y=mix(y0,y1,u),o=s*sin(u*n*PI)*m*.72,L=hypot(x1-x0,y1-y0);k[i?'lineTo':'moveTo'](x-(y1-y0)/L*o,y+(x1-x0)/L*o)}},H*.013,'#1c1c1c')};
 const c=m*2.15,nx=floor((W-2*c)/(m*1.9)),ny=floor((H-2*c)/(m*1.9));band(c,c,W-c,c,nx);band(c,H-c,W-c,H-c,nx);band(c,c,c,H-c,ny);band(W-c,c,W-c,H-c,ny);
 const X=W/2,Y=H/2,s=H*.215;                                                                                     // three woven arcs inside a ring
 for(let i=0;i<3;i++){const a=-PI/2+i*2*PI/3;for(const w of[1,.80])both(k=>{const b=a+PI/3,cx=X+cos(b)*s*.50,cy=Y+sin(b)*s*.50;k.arc(cx,cy,s*.90*w,b+PI*.66,b+PI*1.34)},H*.013)}both(k=>k.arc(X,Y,s*.58,0,7),H*.012);both(k=>k.arc(X,Y,s*.72,0,7),H*.010);
 for(const sx of[-1,1])for(const sy of[-1,1]){const x=X+sx*(W/2-m*5.2),y=Y+sy*(H/2-m*5.2);both(k=>{k.moveTo(x,y);k.lineTo(x-sx*m*2.6,y);k.moveTo(x,y);k.lineTo(x,y-sy*m*2.6);k.moveTo(x-sx*m*.9,y-sy*m*.9);k.lineTo(x-sx*m*2.6,y-sy*m*.9);k.moveTo(x-sx*m*.9,y-sy*m*.9);k.lineTo(x-sx*m*.9,y-sy*m*2.6)},H*.011)}
 for(let i=0;i<4;i++){a.save();a.lineWidth=H*.020*(1-i*.22);a.strokeStyle=`rgba(225,228,232,${.16+.10*i})`;a.strokeRect(0,0,W,H);a.restore()}a.lineCap='round';for(let i=0;i<150;i++){const o=q()<.5,x=o?q()*W:(q()<.5?0:W),y=o?(q()<.5?0:H):q()*H,l=q()*40*H/580;a.strokeStyle=`rgba(240,242,245,${.3+.5*q()})`;a.lineWidth=(1+4*q())*H/580;a.beginPath();a.moveTo(x,y);a.lineTo(x+(o?l:(q()-.5)*9),y+(o?(q()-.5)*9:l));a.stroke()}
 return{map:texOf(ac,1),normalMap:texOf(normalOf(hc,3.4)),emissiveMap:texOf(ec),roughnessMap:texOf(rc)}}
const steel=(o={})=>new T.MeshStandardMaterial({color:'#d9dadb',metalness:.66,roughness:.95,envMapIntensity:1.25,emissive:'#1c62ff',emissiveIntensity:0,transparent:true,...o}),E1=engrave(1600,906,'side'),E2=engrave(906,906,'face!'),mSideH=steel(E1),mFaceH=steel(E2),mPlain=steel({map:E2.map,normalMap:E2.normalMap,roughnessMap:E2.roughnessMap,normalScale:new T.Vector2(.5,.5),color:'#dfe0e1',roughness:.85,metalness:.7});
const edge=(m,skin)=>{m.onBeforeCompile=s=>{s.uniforms.uAod=U.uAod;s.uniforms.uWave=U.uWave;s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform float uAod;uniform vec3 uWave;').replace('#include <opaque_fragment>',`float nz=clamp(normal.z,0.,1.),eg=0.;
#ifdef USE_EMISSIVEMAP
eg=texture2D(emissiveMap,vEmissiveMapUv).g;
#endif
vec2 wq=-vViewPosition.xy*1100./vViewPosition.z;float dd=length(wq-uWave.xy)-uWave.z,sl=uAod*smoothstep(-10.,10.,dd);
outgoingLight=mix(outgoingLight,vec3(.10,.20,.38)*(.10+.5*pow(1.-nz,1.5))*${skin?'.6':'1.'}+eg*vec3(.07,.20,.44),sl)+uAod*exp(-dd*dd/26.)*step(1.,uWave.z)*vec3(.35,.9,2.4)*.35;
#include <opaque_fragment>`)};m.customProgramCacheKey=()=>'edge'+(skin?1:0);return m};
let strap;const ham=new T.Group();
{const L=47,S=27,c=8.5,cut=9,sec=[[-L,.74],[-L+cut,1],[L-cut,1],[L,.74]],oct=k=>{const a=S*k,b=(S-c)*k;return[[-b,a],[b,a],[a,b],[a,-b],[b,-a],[-b,-a],[-a,-b],[-a,b]]},groups={side:[[],[]],plain:[[],[]],face:[[],[]]};
 const quad=(g,a,b,c2,d,uv=[[0,0],[1,0],[1,1],[0,1]])=>{for(const i of[0,1,2,0,2,3]){groups[g][0].push(...[a,b,c2,d][i]);groups[g][1].push(...uv[i])}};
 for(let s=0;s<3;s++){const A=oct(sec[s][1]),B=oct(sec[s+1][1]);for(let i=0;i<8;i++){const j=(i+1)%8,p=(o,k,x)=>[x,o[k][1],o[k][0]];quad(s===1&&i%2===0?'side':'plain',p(A,i,sec[s][0]),p(B,i,sec[s+1][0]),p(B,j,sec[s+1][0]),p(A,j,sec[s][0]))}}
 for(const e of[0,3]){const o=oct(sec[e][1]),x=sec[e][0],q=S*.74;for(let i=1;i<7;i++){const t=e?[0,i+1,i]:[0,i,i+1];for(const k of t){groups.face[0].push(x,o[k][1],o[k][0]);groups.face[1].push(o[k][0]/q/2+.5,o[k][1]/q/2+.5)}}}
 for(const[n,m]of[['side',mSideH],['plain',mPlain],['face',mFaceH]]){const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(groups[n][0],3));g.setAttribute('uv',new T.Float32BufferAttribute(groups[n][1],2));g.computeVertexNormals();
  {const P=g.attributes.position,N=g.attributes.normal;for(let i=0;i<P.count;i++){if(P.getX(i)*(abs(N.getX(i))>.3?N.getX(i):0)+P.getY(i)*N.getY(i)+P.getZ(i)*N.getZ(i)<0)m.side=T.DoubleSide}}const k=new T.Mesh(g,m);ham.add(k)}
 /* grip: dark leather wound with silver bands, and a leather strap */
 const gw=512,gh=1024,[lc,l]=canvas(gw,gh),[cc,c1]=canvas(gw,gh),[mc,m1]=canvas(gw,gh),q=rng(5);l.fillStyle='#606060';l.fillRect(0,0,gw,gh);c1.fillStyle='#2a1c14';c1.fillRect(0,0,gw,gh);m1.fillStyle='rgb(0,170,0)';m1.fillRect(0,0,gw,gh);
 const turn=(k,y,w,st)=>{k.fillStyle=st;k.beginPath();k.moveTo(-4,y);k.lineTo(gw/2,y+70);k.lineTo(gw+4,y);k.lineTo(gw+4,y+w);k.lineTo(gw/2,y+70+w);k.lineTo(-4,y+w);k.closePath();k.fill()};
 for(let i=-1;i<32;i++){const y=i*34;const g=l.createLinearGradient(0,y,0,y+34);g.addColorStop(0,'#1a1a1a');g.addColorStop(.25,'#9a9a9a');g.addColorStop(.75,'#808080');g.addColorStop(1,'#1a1a1a');turn(l,y,34,g);turn(c1,y+30,5,'rgba(8,5,3,.8)')}
 for(let i=0;i<14000;i++){const x=q()*gw,y=q()*gh,v=q()<.5?0:255;l.fillStyle=`rgba(${v},${v},${v},.10)`;l.fillRect(x,y,2+q()*3,2+q()*3);c1.fillStyle=q()<.5?'rgba(0,0,0,.12)':'rgba(140,96,64,.10)';c1.fillRect(x,y,2+q()*4,2+q()*3)}
 for(let i=0;i<6;i++){const y=20+i*172;turn(l,y-5,34,'#202020');turn(l,y,24,'#f4f4f4');turn(l,y+10,4,'#909090');turn(c1,y-5,34,'#090706');turn(c1,y,24,'#c9ccd0');turn(c1,y+10,4,'#55585c');turn(m1,y,24,'rgb(0,95,255)')}
 const mt=texOf(mc),grip=new T.Mesh(new T.CylinderGeometry(4.7,5.3,72,28,1),new T.MeshStandardMaterial({map:texOf(cc,1),roughness:1,metalness:1,roughnessMap:mt,metalnessMap:mt,normalMap:texOf(normalOf(lc,6)),envMapIntensity:1.1,transparent:true}));grip.position.y=-27-42;ham.add(grip);
 const ringM=steel({map:E2.map,normalMap:E2.normalMap,normalScale:new T.Vector2(.4,.4),roughness:.6}),cyl=(r1,r2,h,y)=>{const m=new T.Mesh(new T.CylinderGeometry(r1,r2,h,32),ringM);m.position.y=y;ham.add(m)};cyl(10.5,9,5,-29);cyl(8.2,6.4,5,-34);cyl(6.4,6.4,2,-38);cyl(6.2,6.2,2.2,-102);cyl(6.6,8,5,-106);cyl(8,5.4,6,-111.5);
 const pts=[[0,-113,0],[6,-126,2],[8.5,-146,3],[5,-163,2],[0,-167,0],[-5,-162,-2],[-7.5,-144,-3],[-5,-126,-2]].map(a=>new T.Vector3(...a)),tb=new T.TubeGeometry(new T.CatmullRomCurve3(pts,true),60,1.9,8,true);strap=new T.Group();strap.position.y=-113;const sm=new T.Mesh(tb,new T.MeshStandardMaterial({color:'#2b1b12',roughness:.62,normalMap:texOf(normalOf(lc,2)),transparent:true}));sm.position.y=113;strap.add(sm);ham.add(strap)}
ham.traverse(o=>{if(o.isMesh){edge(o.material);o.renderOrder=33;o.frustumCulled=false}});const wipe=o=>{o.onBeforeRender=()=>{R.state.buffers.depth.setMask(true);R.clearDepth()}};
const wiper=(ord)=>{const m=new T.Mesh(new T.PlaneGeometry(.01,.01),new T.MeshBasicMaterial({transparent:true,opacity:0,depthTest:false,depthWrite:false}));m.renderOrder=ord;m.frustumCulled=false;wipe(m);F.add(m)};wiper(32.5);wiper(79);wiper(1.5);
const hamG=new T.Group();F.add(hamG);hamG.add(ham);ham.position.y=62;

/* ================= brass: engraved domes on chest and shoulders ================= */
const DISC=[];{const n=640,[hc,h]=canvas(n),[ec,e]=canvas(n),[ac,a]=canvas(n),[rc,ro]=canvas(n),q=rng(31),C=n/2;h.fillStyle='#808080';h.fillRect(0,0,n,n);e.fillStyle='#000';e.fillRect(0,0,n,n);ro.fillStyle='#6a6a6a';ro.fillRect(0,0,n,n);
 const g=a.createRadialGradient(C*.8,C*.7,20,C,C,C);g.addColorStop(0,'#b9a070');g.addColorStop(.6,'#94794a');g.addColorStop(1,'#6a5430');a.fillStyle=g;a.fillRect(0,0,n,n);
 for(let i=0;i<1500;i++){const x=q()*n,y=q()*n,s=3+q()*q()*40,v=q();for(const[k,c]of[[h,v<.5?'0,0,0,.10':'255,255,255,.10'],[a,v<.55?'40,30,16,.16':'225,205,160,.13'],[ro,v<.5?'0,0,0,.12':'255,255,255,.14']]){const z=k.createRadialGradient(x,y,0,x,y,s);z.addColorStop(0,`rgba(${c})`);z.addColorStop(1,`rgba(${c.replace(/[^,]*$/,'0')})`);k.fillStyle=z;k.fillRect(x-s,y-s,2*s,2*s)}}
 for(let i=0;i<260;i++){const x=q()*n,y=q()*n,t=q()*7,l=6+q()*60;for(const[k,c]of[[h,'rgba(30,30,30,.4)'],[a,q()<.5?'rgba(235,220,180,.30)':'rgba(30,22,12,.35)']]){k.strokeStyle=c;k.lineWidth=.6+q();k.beginPath();k.moveTo(x,y);k.lineTo(x+cos(t)*l,y+sin(t)*l);k.stroke()}}
 const cutl=(f,w)=>{for(const[k,c]of[[h,'#0c0c0c'],[e,'#fff'],[a,'rgba(22,15,7,.85)'],[ro,'#c0c0c0']]){k.strokeStyle=c;k.lineWidth=k===e?w*.7:w;k.lineCap=k.lineJoin='round';k.beginPath();f(k);k.stroke()}};
 for(const k of[.90,.70,.64,.30])cutl(x=>x.arc(C,C,C*k,0,7),5);for(const sg of[1,-1])cutl(k=>{for(let i=0;i<=480;i++){const t=i/480*2*PI,R=C*(.80+.055*sg*sin(t*15));k[i?'lineTo':'moveTo'](C+cos(t)*R,C+sin(t)*R)}},6);
 for(let i=0;i<3;i++){const b=-PI/2+PI/3+i*2*PI/3;for(const w of[.50,.41])cutl(k=>k.arc(C+cos(b)*C*.27,C+sin(b)*C*.27,C*w,b+PI*.66,b+PI*1.34),5)}for(let i=0;i<24;i++){const t=i/24*2*PI;cutl(k=>{k.moveTo(C+cos(t)*C*.94,C+sin(t)*C*.94);k.lineTo(C+cos(t)*C*.985,C+sin(t)*C*.985)},4)}
 const tx={map:texOf(ac,1),normalMap:texOf(normalOf(hc,3.6)),emissiveMap:texOf(ec),roughnessMap:texOf(rc)},pr=[[0,.34],[.22,.33],[.44,.28],[.60,.21],[.66,.15],[.69,.16],[.74,.22],[.84,.21],[.90,.16],[.93,.12],[.97,.12],[1,0]].reverse().map(([x,y])=>new T.Vector2(max(x,1e-4),y)),geo=new T.LatheGeometry(pr,56),P=geo.attributes.position,uv=geo.attributes.uv;for(let i=0;i<P.count;i++)uv.setXY(i,P.getX(i)*.5+.5,-P.getZ(i)*.5+.5);geo.rotateX(PI/2);
 for(const[x,y,rr,w,z,ord]of[[329.2,263.3,13.4,1,30,20.3],[385.4,262,13,.42,16,20.3],[332.6,200.6,14.6,1,32,20.3],[386.4,200.2,14.2,.48,18,20.3],[292,143,15,.93,34,31.8],[377,143,14,.74,26,20.9]]){const m=new T.Mesh(geo,edge(new T.MeshStandardMaterial({...tx,color:'#fff',metalness:.95,roughness:.95,envMapIntensity:1.35,emissive:'#1c62ff',emissiveIntensity:0,transparent:true,depthTest:false,depthWrite:false}))),a=at(x,y),b=at(...CH);m.position.set(a[0]-b[0],a[1]-b[1],z);m.scale.setScalar(rr);m.rotation.set(-.10,Math.acos(w)*(x>360?1:-1),0);m.renderOrder=ord;m.frustumCulled=false;chest.add(m);DISC.push(m)}}

const CLOTH=(ed,wx,wy)=>`varying vec2 vu;varying vec3 vn;varying float vd;${GL}${NOISE}void main(){vec3 n=normalize(vn);if(n.z<0.)n=-n;vec2 w=vu*vec2(${wx.toFixed(1)},${wy.toFixed(1)});float tw=ns(w*vec2(.55,.16)),th=ns(w*vec2(.16,.55)),fz=fb(vu*vec2(${(wx/14).toFixed(1)},${(wy/16).toFixed(1)})),fz2=ns(w*.62);
  n=normalize(n+vec3((fz-.5)*.30+(tw-.5)*.16,(fz2-.5)*.14+(th-.5)*.16,0.));float ed=${ed},hem=exp(-pow((ed-6.)/1.2,2.));
  vec3 al=mix(vec3(.25,.007,.012),vec3(.34,.014,.020),smoothstep(.25,.75,fz))*(.72+.28*tw+.28*th);al*=1.-.35*hem;float deep=smoothstep(.10,.95,n.z);
  vec3 c=shade(al,n,0.,.18)*mix(.07,1.25,pow(deep,2.4))*vd;c+=pow(1.-n.z,2.5)*vec3(.17,.035,.035)*(.4+.6*fz2)*uDim*vd;c+=hem*(vec3(.05,.28,1.3)*uCh*(1.-uChG*.8)+vec3(1.2,.5,.07)*uChG)*.45;
  float sl=asleep();vec3 a=vec3(.30,.012,.02)*smoothstep(.35,.9,1.-n.z)*.35;c=mix(c,a,sl)+front()*vec3(.5,.7,2.)*(.3+deep*.3);gl_FragColor=vec4(c,smoothstep(0.,2.,ed)*fade());}`;
/* ================= cape: travelling folds, woven cloth ================= */
const capeU={uWind:{value:.4},uT2:{value:0}},cape=new T.Mesh(new T.PlaneGeometry(1,1,260,150),new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,side:T.DoubleSide,uniforms:{...U,...capeU},
 vertexShader:`uniform float uWind,uT2;varying vec3 wp,vn;varying vec2 vu;varying float vd;
 vec3 cl(vec2 q){float u=q.x*2.-1.,v=q.y,s=sign(u),a=abs(u),t=uT2;
  float w=mix(97.,158.+62.*uWind,pow(v,.8))*(u<0.?1.06:1.14);float ph=t*2.1;
  float warp=.55*sin(v*3.1-ph*.8+u*2.)+.30*sin(v*6.3-ph*1.3+u*5.);
  float f=u*17.+warp*(.4+v)+u*u*3.*s;float am=pow(v,.55);
  float z=am*(17.*(1.-pow(abs(sin(f*.5)),.72))+7.*sin(f*.83+2.1+v*2.)+3.*(1.-pow(abs(sin(f*1.31+v*2.6-ph*.5)),.6)))+am*uWind*22.*sin(v*5.2-ph*1.15+u*1.7);
  float x=-10.+u*w+uWind*(12.*sin(v*4.4-ph+1.3*u)*v+(30.+26.*max(u,0.))*v*v)+am*2.5*cos(f);
  float y=34.-30.*pow(a,2.4)-v*(262.-46.*uWind*a*v)+7.*v*uWind*sin(ph*1.1+u*3.+v*2.);return vec3(x,y,z-46.);}
 void main(){vu=uv;vd=smoothstep(.02,.45,1.-uv.y)*.75+.25;vec2 q=vec2(uv.x,1.-uv.y);vec3 p=cl(q),dx=cl(q+vec2(.004,0.))-cl(q-vec2(.004,0.)),dy=cl(q-vec2(0.,.006))-cl(q+vec2(0.,.006));vec3 n=normalize(cross(dx,dy));vn=normalize(mat3(modelMatrix)*n);vec4 W=modelMatrix*vec4(p,1.);wp=W.xyz;gl_Position=projectionMatrix*viewMatrix*W;}`,
 fragmentShader:CLOTH(`min(vu.x,1.-vu.x)*420.`,620.,420.)}));cape.renderOrder=5;cape.frustumCulled=false;hero.add(cape);

const mantU=[];const mantle=(F,B,ord,ph)=>{const u={uLift:{value:0}},o=at(...CH),L=a=>a.map(p=>{const q=at(...p);return new T.Vector2(q[0]-o[0],q[1]-o[1])}),m=new T.Mesh(new T.PlaneGeometry(1,1,70,46),new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,side:T.DoubleSide,uniforms:{...U,...capeU,...u,F:{value:L(F)},B:{value:L(B)}},
 vertexShader:`uniform float uWind,uT2,uLift;uniform vec2 F[4],B[4];varying vec3 wp,vn;varying vec2 vu;varying float vd;
 vec2 bz(vec2 a,vec2 b,vec2 c,vec2 d,float t){float i=1.-t;return i*i*i*a+3.*i*i*t*b+3.*i*t*t*c+t*t*t*d;}
 vec3 cl(vec2 q){float u=q.x,v=q.y,t=uT2;vec2 f=bz(F[0],F[1],F[2],F[3],u),b=bz(B[0],B[1],B[2],B[3],u);float o=v*7.6+${ph.toFixed(1)}+.9*sin(u*2.6+${ph.toFixed(1)})+.18*sin(t*1.2+u*4.);float fo=(1.-pow(abs(sin(o)),.60))*smoothstep(0.,.25,u)+.35*(1.-pow(abs(sin(o*1.9+u*2.+1.)),.7));
  vec2 p=mix(f,b,v);p.y+=uLift*15.*u*u+fo*.8+uWind*.5*sin(t*3.3+u*5.);float z=20.+13.*sin(min(v*2.6,2.2))*sin(min(u*2.2+.5,2.4))+fo*4.6*(1.-.4*u)-9.*v*v-10.*u*u;return vec3(p,z);}
 void main(){vec2 q=vec2(uv.x,1.-uv.y);vu=vec2(q.x,q.y);vec3 p=cl(q),dx=cl(q+vec2(.008,0.))-cl(q-vec2(.008,0.)),dy=cl(q+vec2(0.,.012))-cl(q-vec2(0.,.012));vec3 n=normalize(cross(dx,dy));if(n.z<0.)n=-n;vn=normalize(mat3(modelMatrix)*n);vd=mix(.55,1.,smoothstep(0.,.22,q.y))*mix(.62,1.,smoothstep(.0,.20,q.x));vec4 W=modelMatrix*vec4(p,1.);wp=W.xyz;gl_Position=projectionMatrix*viewMatrix*W;}`,
 fragmentShader:CLOTH('min(vu.y,1.-vu.y)*46.+3.',150,70)}));m.renderOrder=ord;m.frustumCulled=false;chest.add(m);mantU.push(u);return m};
const mantR=mantle([[297,158],[276,152],[252,152],[233,176]],[[306,108],[282,108],[238,112],[229,172]],31.5,.4),mantL=mantle([[372,158],[388,156],[412,154],[428,178]],[[358,110],[378,108],[418,110],[433,174]],20.7,1.9);

/* ================= hair: long strands in locks, each strand lit along its own direction ================= */
const hairM=new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,side:T.DoubleSide,uniforms:{...U,...capeU},vertexShader:`uniform float uWind,uT2;attribute vec4 b0,b1,k;attribute vec2 st;varying vec3 wp;varying vec2 v,tg;varying float vs,vh,vf;
 vec2 pa(float s){float i=1.-s;vec2 p=i*i*i*b0.xy+3.*i*i*s*b0.zw+3.*i*s*s*b1.xy+s*s*s*b1.zw;float t=uT2;p+=vec2(cos(k.y),.25)*k.z*sin(s*8.5+k.y*3.)*s*(1.2-s*.5);p+=s*s*vec2((uWind*9.)*(.55+.45*sin(t*2.3+k.y*.35))+2.2*sin(t*1.7+k.y*.5+s*2.),1.2*sin(t*2.1+k.y*.7+s*3.)+uWind*2.2);return p;}
 void main(){float s=st.x;vec2 p=pa(s),d=normalize(pa(s+.02)-pa(s-.02)+1e-4);float w=k.x*(k.x<.7?1.:(.45+.75*smoothstep(0.,.35,s))*(1.-.72*smoothstep(.55,1.,s)));p+=vec2(-d.y,d.x)*st.y*w;v=vec2(st.y,s);tg=d;vs=k.y;vh=k.w;vf=k.x<.7?.55:1.;vec4 W=modelMatrix*vec4(p,(1.-st.y*st.y)*2.+k.w*3.,1.);wp=W.xyz;tg=normalize((modelMatrix*vec4(d,0.,0.)).xy);gl_Position=projectionMatrix*viewMatrix*W;}`,
 fragmentShader:`varying vec2 v,tg;varying float vs,vh,vf;${GL}${NOISE}void main(){float x=v.x*.5+.5,s=v.y,f1=ns(vec2(x*3.2+vs*37.,s*.9+vs)),f2=ns(vec2(x*6.5+vs*11.,s*1.3)),st=f1*.6+f2*.4;float a=smoothstep(0.,.10+.25*s,1.-abs(v.x)-.30*(f1-.25)*s)*smoothstep(0.,.16,s)*(1.-smoothstep(.72+.28*f2,1.02,s));a*=vf;if(a<.02)discard;
  vec2 pp=vec2(-tg.y,tg.x);vec3 n=normalize(vec3(pp*(v.x*.75+(f2-.5)*.9),.62)),T3=normalize(vec3(tg,.05));vec3 al=mix(vec3(.052,.030,.014),vec3(.38,.245,.115),smoothstep(.22,.78,st));al+=vec3(.27,.20,.11)*smoothstep(.62,.9,f2)*(.4+.6*s);al*=mix(.52,1.,vh)*mix(.55,1.,smoothstep(0.,.3,s));
  vec3 L=normalize(vec3(-.52,.62,.66)),H=normalize(L+vec3(0.,0.,1.));float td=dot(T3,normalize(H+vec3(0.,0.,.25*(st-.5)))),sp=pow(sqrt(max(1.-td*td,0.)),42.),df=sqrt(max(1.-pow(dot(T3,L),2.),0.));
  vec3 c=shade(al,n,0.,.5)*(.45+.65*df)+(vec3(.30,.245,.155)*sp*smoothstep(.15,.85,st)+vec3(.20,.23,.26)*pow(abs(v.x),3.)*.22)*uDim*mix(.45,1.,vh);float sl=asleep();c=mix(c,al*vec3(.10,.10,.11)+vec3(.05,.07,.10)*sp*st,sl)+front()*vec3(.35,.9,2.4)*.5*st;gl_FragColor=vec4(c,a);}`});
function locks(list,ord,par){const V=[],I=[],A={b0:[],b1:[],k:[],st:[]},N=26;for(const[b,w,am,sh,ph]of list){const o=V.length/3;for(let i=0;i<=N;i++)for(const y of[-1,1]){V.push(0,0,0);A.b0.push(...b.slice(0,4));A.b1.push(...b.slice(4));A.k.push(w,ph,am,sh);A.st.push(i/N,y)}for(let i=0;i<N;i++){const a=o+i*2;I.push(a,a+1,a+2,a+1,a+3,a+2)}}const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(V,3));for(const n in A)g.setAttribute(n,new T.Float32BufferAttribute(A[n],n==='st'?2:4));g.setIndex(I);const m=new T.Mesh(g,hairM);m.renderOrder=ord;m.frustumCulled=false;par.add(m);return m}
const hq=(x,y)=>[x-331,97-y],bz=(...p)=>{const o=[];for(let i=0;i<8;i+=2)o.push(...hq(p[i],p[i+1]));return o};
{const q=rng(2024),j=a=>(q()-.5)*2*a,near=[],back=[],far=[];
 for(let i=0;i<84;i++){const u=i/83,x=mix(293,316,q()),y=mix(40,84,q());back.push([bz(x+8,y,x-6,y+22,x-10+j(6),y+44,mix(286,326,q())+j(3),mix(118,150,q())),mix(1.3,2.7,q()),mix(1,3.6,q()),mix(.10,.75,q()),q()*40])}
 for(let i=0;i<54;i++){const x=mix(350,364,q()),y=mix(44,86,q());far.push([bz(x-4,y,x+5,y+16,x+9+j(5),y+40,mix(356,388,q())+j(3),mix(112,146,q())),mix(1.1,2.3,q()),mix(1,3.4,q()),mix(.1,.65,q()),q()*40])}
 const edgeX=y=>y<50?302.5+(50-y)*.05:y<70?303+(y-50)*.28:308.6+(y-70)*.62;
 for(let i=0;i<78;i++){const u=i/77,ry=mix(86,34,u)+j(3),rx=edgeX(ry)+mix(2.5,5.5,q()),e=mix(325,287,u)+j(7);near.push([bz(rx,ry,edgeX(ry+12)+mix(-.5,2.5,q()),ry+mix(10,16,u),mix(307,293,u)+j(4),mix(108,92,u)+j(5),e,mix(124,154,q())),mix(1.4,2.9,q()),mix(.8,2.6,q()),mix(.5,1.,q()),q()*40])}
 for(let i=0;i<40;i++){const u=q(),ry=mix(82,36,u),rx=edgeX(ry)+mix(1,7,q());near.push([bz(rx,ry,edgeX(ry+14)+j(3),ry+16,mix(306,290,u)+j(9),102+j(12),mix(328,282,u)+j(12),mix(124,160,q())),.62,mix(1,4.5,q()),1,q()*40])}
 locks(back,20.5,headG);locks(far,20.45,headG);locks(near,31.9,headG)}

/* ================= storm behind him, floating stones, embers ================= */
const skyU={g0:{value:V3()},g1:{value:V3()},pull:{value:0},uStorm:{value:0},pan:{value:new T.Vector2()}},sky=new T.Mesh(new T.PlaneGeometry(480,480),new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{...U,...skyU},vertexShader:'varying vec3 wp;void main(){vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',
 fragmentShader:`uniform vec3 g0,g1;uniform float pull,uStorm;uniform vec2 pan;${GL}${NOISE}void main(){vec2 p0=wp.xy-pan*.15,c0=p0-vec2(0.,58.);float r=length(c0),a=atan(c0.y,c0.x);
  vec3 fog=mix(vec3(.022,.029,.029),vec3(.150,.178,.170),smoothstep(-110.,190.,p0.y))*(.75+.55*fb(p0/95.+T*.03));vec3 c=fog;
  for(int i=0;i<4;i++){float d=float(i)/3.,sc=mix(21.,74.,d),x=p0.x-pan.x*mix(.2,1.5,d)+float(i)*37.3+19.,k=floor(x/sc),f=fract(x/sc)-.5,h=h21(vec2(k,float(i)*7.+1.)),h2=h21(vec2(k+9.,float(i)+3.)),of=(h-.5)*.55,w=mix(.055,.135,h2)*(1.+.35*smoothstep(-20.,-130.,p0.y)),nx=(f-of-.03*sin(p0.y*.016+h*9.))/w,e=(abs(nx)-1.)*w*sc,sf=mix(2.2,1.3,d);
   float al=smoothstep(sf,-sf,e)*step(.18,h);vec2 bq=vec2(nx*w*sc*.55+h*40.,p0.y*.055);float bark=ns(bq*vec2(1.6,1.))*.6+ns(bq*vec2(4.,2.6))*.4;
   float br=smoothstep(1.2,.0,abs(fract(p0.y*.018+h*5.)-.5+nx*.02)*30.-1.)*smoothstep(3.2,1.,abs(nx))*step(.5,h2)*step(0.,p0.y)*.6;
   vec3 tr=mix(vec3(.010,.011,.010),vec3(.080,.082,.074),bark*smoothstep(1.1,-1.,nx))+vec3(.05,.055,.055)*smoothstep(-.55,-.95,nx);tr=mix(tr,fog,mix(.80,.16,d));c=mix(c,tr,max(al,br*(1.-d*.5)));
   float fg=fb(vec2(p0.x/74.+T*.05*(1.+d)+float(i)*3.,p0.y/36.-T*.02));c=mix(c,fog*1.45,smoothstep(.30,.80,fg)*.55*smoothstep(110.,-70.,p0.y));}
  float sh=pow(ns(vec2((p0.x*.9+p0.y*.55)*.030-T*.03,T*.06+2.)),2.5)*smoothstep(-60.,200.,p0.y);c+=vec3(.20,.215,.19)*sh*.55;
  /* his storm: clouds wind up over the trees only when he calls them */
  float b=0.,rel=0.;if(uStorm>.01){float tw=1.9*exp(-r/120.)+T*.035+pull*exp(-r/90.);vec2 q=mat2(cos(tw),-sin(tw),sin(tw),cos(tw))*c0/78.,w=vec2(fb(q*1.1+vec2(T*.05,3.1)),fb(q*1.2-vec2(7.7,T*.04)));float d=fb(q*1.15+2.1*w),e=fb(q*1.15+2.1*w+vec2(.055,-.085)),fine=fb(q*4.+4.*w);rel=clamp((d-e)*6.+.45,0.,1.);b=smoothstep(.30,.80,d);
   vec3 st=mix(vec3(.006,.010,.018),vec3(.18,.23,.33),b*rel*(.65+.9*fine));c=mix(c,st,uStorm*smoothstep(-60.,70.,p0.y)*.88);}
  float lt=.25+.9*mix(.5,b*rel*1.4,uStorm);for(int i=0;i<2;i++){vec3 g=i==0?g0:g1;float l=length(wp.xy-g.xy);vec3 k=i==0?vec3(.35,.70,1.8):vec3(1.7,.95,.34);c+=g.z*k*(exp(-l*l/2600.)*.8+exp(-l*l/16000.)*.32)*lt*(.22+length(c)*.95);}
  float v=smoothstep(212.,96.,length(wp.xy-vec2(0.,18.)));c*=smoothstep(-175.,-40.,p0.y)*.8+.2;gl_FragColor=vec4(c*v*1.9*uDim*(1.-asleep())+front()*vec3(.05,.16,.5)*v,1.);}`}));sky.position.z=-60;
const skyS=new T.Scene(),skyT=new T.WebGLRenderTarget(360,360,{type:T.HalfFloatType,depthBuffer:false}),skyQ=new T.Mesh(new T.PlaneGeometry(450,450),new T.MeshBasicMaterial({map:skyT.texture,depthTest:false,depthWrite:false}));skyS.add(sky);skyQ.renderOrder=0;F.add(skyQ);
const rocks=[];{const q=rng(99),mk=new T.MeshStandardMaterial({color:'#5a5750',roughness:.95,metalness:.15,flatShading:true,transparent:true,envMapIntensity:.9});for(let i=0;i<15;i++){const g=new T.IcosahedronGeometry(1,3),p=g.attributes.position;for(let k=0;k<p.count;k++){const v=new T.Vector3().fromBufferAttribute(p,k),s=.85+.30*(vn(v.x*1.5+i*9)*.5+vn(v.y*1.7+i*5)*.5+vn(v.z*1.6+i)*.35);v.multiplyScalar(s*(1+.05*vn((v.x+v.y*3+v.z*7)*2+i)));p.setXYZ(k,v.x*1.25,v.y*.8,v.z)}g.computeVertexNormals();const m=new T.Mesh(g,mk),sd=i%2?1:-1,a=mix(-.75,1.05,q());m.userData={x:sd*(118+78*q())*cos(a),y:20+190*sin(a)*.9,s:2.2+q()**2*9,p:q()*9,w:(q()-.5)*1.1};m.renderOrder=2;rocks.push(m);F.add(m)}}
const NP=190,pg=new T.BufferGeometry(),pa=new Float32Array(NP*3),pb=new Float32Array(NP*4);pg.setAttribute('position',new T.BufferAttribute(pa,3));pg.setAttribute('k',new T.BufferAttribute(pb,4));
const dust=new T.Points(pg,new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,blending:T.AdditiveBlending,uniforms:{...U,px:{value:2}},vertexShader:'attribute vec4 k;varying vec4 vk;varying vec3 wp;uniform float px;void main(){vk=k;vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;gl_PointSize=max(1.,k.x*px*4.);}',
 fragmentShader:`varying vec4 vk;${GL}void main(){vec2 p=gl_PointCoord*2.-1.;p=mat2(cos(vk.w),sin(vk.w),-sin(vk.w),cos(vk.w))*p;float d=length(p*vec2(1.,3.2));float a=exp(-d*d*5.)*1.5+.15*exp(-dot(p,p)*3.);gl_FragColor=vec4(mix(vec3(.35,.85,2.4),vec3(2.4,1.15,.30),vk.z)*a*vk.y*(1.-asleep())*smoothstep(214.,170.,length(wp.xy)),1.);}`}));dust.renderOrder=45;dust.frustumCulled=false;F.add(dust);

/* ================= lightning ================= */
class Bolt{constructor(ord){[this.c,this.x]=canvas(900);this.t=new T.CanvasTexture(this.c);this.t.colorSpace=T.SRGBColorSpace;this.t.generateMipmaps=false;this.t.minFilter=T.LinearFilter;this.m=new T.Mesh(new T.PlaneGeometry(450,450),new T.MeshBasicMaterial({map:this.t,transparent:true,blending:T.AdditiveBlending,depthTest:false,depthWrite:false}));this.m.renderOrder=ord;this.m.visible=false;F.add(this.m);this.empty=true}
 begin(){const x=this.x;x.setTransform(1,0,0,1,0,0);x.globalCompositeOperation='source-over';if(!this.empty){x.fillStyle='#000';x.fillRect(0,0,900,900)}x.setTransform(2,0,0,-2,450,450);x.globalCompositeOperation='lighter';x.lineCap=x.lineJoin='round';this.n=0}
 end(k=1){this.m.visible=this.n>0;if(this.n||!this.empty)this.t.needsUpdate=true;this.empty=!this.n;this.m.material.color.setScalar(3.2*k)}
 jag(r,a,b,ro,d=7){let p=[a,b];for(let n=0;n<d;n++){const q=[p[0]];for(let i=1;i<p.length;i++){const[x,y]=p[i-1],[X,Y]=p[i],o=(r()-.5)*ro;q.push([(x+X)/2-(Y-y)*o,(y+Y)/2+(X-x)*o],[X,Y])}p=q}return p}
 line(p,w,k,g,tp=.6){this.n++;const x=this.x,n=p.length,S=5;for(const[lw,c]of g?[[5.5,`rgba(255,110,10,${.10*k})`],[2.4,`rgba(255,150,30,${.38*k})`],[.95,`rgba(255,226,150,${k})`]]:[[5.5,`rgba(20,80,255,${.12*k})`],[2.4,`rgba(60,140,255,${.38*k})`],[.95,`rgba(208,232,255,${k})`]]){x.strokeStyle=c;for(let s=0;s<S;s++){const a=floor((n-1)*s/S),b=min(n-1,floor((n-1)*(s+1)/S));x.lineWidth=max(.28,w*lw*(1-tp*s/S));x.beginPath();x.moveTo(...p[a]);for(let i=a+1;i<=b;i++)x.lineTo(...p[i]);x.stroke()}}}
 fork(sd,a,b,w,o={}){const r=rng(floor(sd*7919)+17),L=hypot(b[0]-a[0],b[1]-a[1]),d=o.d??(L>90?7:5),p=this.jag(r,a,b,o.ro??.36,d),g=o.gold,k=o.k??1;this.line(p,w,k,g,o.tp??.45);const gr=(q,an,len,wd,dep)=>{const e=[q[0]+cos(an)*len,q[1]+sin(an)*len],z=this.jag(r,q,e,.42,d-2);this.line(z,wd,k*.8,g,.8);if(dep>0)for(let i=0;i<2;i++)if(r()<.75)gr(z[floor(z.length*(.3+.6*r()))],an+(r()-.5)*1.6,len*(.35+.3*r()),wd*.6,dep-1)};
  const an=atan2(b[1]-a[1],b[0]-a[0]);for(let i=0;i<(o.br??5);i++)gr(p[floor((.06+.85*r())*p.length)],an+(r()<.5?-1:1)*(.3+.65*r()),L*(.12+.26*r()),w*.45,o.dep??1)}}
const back=new Bolt(3),arcs=new Bolt(40),front=new Bolt(95);

/* ================= energy: orb, wave, shock, glass ================= */
const fxU={orb:{value:new T.Vector4()},cres:{value:new T.Vector4()},cresA:{value:0},ring:{value:new T.Vector4()},ringG:{value:0},tr:{value:[0,1,2,3,4,5,6,7].map(()=>new T.Vector4())},trOn:{value:0},spin:{value:new T.Vector4()},spA:{value:0},wisp:{value:[V3(),V3()]},flare:{value:new T.Vector4()}},energy=new T.Mesh(new T.PlaneGeometry(450,450),new T.ShaderMaterial({transparent:true,blending:T.AdditiveBlending,depthTest:false,depthWrite:false,uniforms:{...U,...fxU},vertexShader:'varying vec3 wp;void main(){wp=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}',
 fragmentShader:`uniform vec4 orb,cres,ring,tr[8],spin,flare;uniform float cresA,ringG,trOn,spA;uniform vec3 wisp[2];${GL}${NOISE}
 void main(){vec2 p=wp.xy;vec3 c=vec3(0.);
  if(orb.w>.001){vec2 q=(p-orb.xy)/orb.z;float r=length(q),a=atan(q.y,q.x);if(r<3.2){float z=sqrt(max(1.-r*r,0.)),f=fb(q/max(r,.05)*(1.5+r*1.8)-vec2(T*2.1,T*1.3)),big=min(1.,46./orb.z),f2=fb(q*3.1+vec2(-T*2.,T*1.3)+z),te=pow(1.-abs(f2*2.-1.),9.);
   float bd=smoothstep(1.06,.86,r);c+=orb.w*bd*(vec3(.02,.13,.72)*(.10+.9*f*f)*mix(.55,1.,big)+vec3(.30,.88,2.1)*te*mix(.62,1.25,big)+vec3(1.7,.68,.08)*pow(1.-abs(f*2.-1.),9.)*mix(.10,1.1,big))+orb.w*vec3(.9,1.25,1.7)*exp(-r*r*16.)*min(1.,30./orb.z)+orb.w*vec3(.10,.42,1.7)*mix(.5,1.,big)*exp(-pow((r-.95)/.05,2.))*(.4+f)+orb.w*vec3(.015,.07,.34)*exp(-max(r-1.,0.)*2.6)*(.4+f);}}
  if(cresA>.001){vec2 q=p-cres.xy;float s=sin(cres.w),k=cos(cres.w);q=mat2(k,-s,s,k)*q/cres.z;float r=length(q-vec2(-.55,0.)),th=atan(q.y,q.x+.55),d=r-1.,en=smoothstep(1.15,.3,abs(th)),fl=fb(vec2(th*5.,d*5.+T*6.)),body=smoothstep(.0,-.05,d)*exp(d*(5.6-2.6*fl))*en;
   float f3=fb(vec2(th*9.-T*2.,d*16.+T*9.)),rb=pow(1.-abs(f3*2.-1.),6.);c+=cresA*(vec3(2.6,1.7,.65)*exp(-pow((d+.012*(f3-.5))/.016,2.))*en+vec3(1.25,.46,.04)*body*(.06+1.5*pow(fl,2.4))+vec3(1.7,.85,.18)*rb*body*.75+vec3(.10,.38,1.5)*pow(1.-abs(fl*2.-1.),10.)*body*.9+vec3(.26,.10,.01)*exp(-abs(d)*7.)*en);}
  if(ring.w>.001){float r=length((p-ring.xy)*vec2(1.,1.)),a=atan(p.y-ring.y,p.x-ring.x),f=fb((p-ring.xy)/max(r,1.)*4.+vec2(T*3.,r*.03)),d=(r-ring.z)/(5.+ring.z*.06);float gg=smoothstep(.40,.60,f)*step(.01,ringG);c+=ring.w*(mix(vec3(.16,.62,2.1),vec3(2.1,.86,.12),gg)*exp(-d*d*7.)*(.25+1.1*f)+mix(vec3(.03,.13,.55),vec3(.55,.2,.02),gg)*exp(-abs(d)*1.1)*smoothstep(1.,-1.,d)*.5*f);}
  if(trOn>.001)for(int i=0;i<7;i++){vec2 a=tr[i].xy,b=tr[i+1].xy,ab=b-a;float l=max(dot(ab,ab),1e-3),t=clamp(dot(p-a,ab)/l,0.,1.),w=mix(tr[i].z,tr[i+1].z,t),d=length(p-a-ab*t)/w,k=mix(tr[i].w,tr[i+1].w,t);c+=trOn*k*(vec3(.12,.42,1.5)*exp(-d*d*2.2)*.55+vec3(.9,1.5,2.6)*exp(-d*d*14.)*.6);}
  if(spin.w>.001){vec2 q=(p-spin.xy)/spin.z;float r=length(q),a=atan(q.y,q.x),bh=mod(a-spA,6.2831853),tr2=exp(-bh*.75)*smoothstep(0.,.25,bh),st=pow(ns(vec2(r*30.,bh*1.6)),2.),bn=smoothstep(.34,.60,r)*smoothstep(1.10,1.0,r);
   c+=spin.w*(bn*tr2*(vec3(.03,.17,.80)*(.35+2.4*st)+vec3(1.3,.55,.07)*pow(st,2.)*1.6)+vec3(.12,.50,1.8)*exp(-pow((r-1.04)/.018,2.))*(.15+tr2*1.4)+vec3(.05,.22,.9)*exp(-pow((r-.56)/.015,2.))*tr2);}
  for(int i=0;i<2;i++)if(wisp[i].z>.001){vec2 q=p-wisp[i].xy;float f=fb(vec2(q.x*.16+T*3.4,q.y*.22-T*1.3)),d=exp(-pow((q.y-(-q.x*.16)-(f-.5)*6.)/(1.2+max(-q.x,0.)*.10),2.))*smoothstep(3.,-1.,q.x)*exp(q.x*.075);c+=wisp[i].z*(vec3(.10,.48,1.8)*d*1.0+vec3(.10,.42,1.4)*exp(-dot(q,q)/12.)+vec3(.010,.055,.24)*exp(-dot(q,q)/110.));}
  if(flare.w>.001){vec2 q=p-flare.xy;float r=length(q),a=atan(q.y,q.x),st=pow(abs(cos(a*2.)),60.)+.5*pow(abs(cos(a*3.+.6)),50.)+.25*pow(ns(vec2(a*14.,T*9.)),4.)*3.;c+=flare.w*(vec3(2.6,3.,3.6)*exp(-r*r/(flare.z*flare.z*.10))+vec3(.4,.85,2.1)*exp(-r/flare.z*2.2)*.8+vec3(1.,1.3,2.)*st*exp(-r/flare.z*1.7)*.8);}
  gl_FragColor=vec4(c*smoothstep(222.,196.,length(p)),1.);}`}));energy.renderOrder=42;energy.frustumCulled=false;F.add(energy);

/* ================= numbers: forged steel with an engraved line that carries the current ================= */
const DH=78,DTOP=-75,DY=DTOP-DH/2,clock=new T.Group();F.add(clock);const SD={},SC=2.4,PAD=10;
function sdf(ch){return SD[ch]??=(()=>{const g=glyphs[ch],w=Math.ceil((g.w*DH+2*PAD)*SC),h=Math.ceil((DH+2*PAD)*SC),[c,x]=canvas(w,h);x.fillStyle='#fff';x.beginPath();for(const o of[...g.o,...g.h]){o.forEach(([a,b],i)=>x[i?'lineTo':'moveTo']((a*DH+PAD)*SC,(b*DH+PAD)*SC));x.closePath()}x.fill('evenodd');
 const d=x.getImageData(0,0,w,h).data,INF=1e9,f=new Float64Array(w*h);for(let i=0;i<w*h;i++)f[i]=d[i*4]>127?INF:0;const pass=(n,get,set)=>{const v=new Int32Array(n),z=new Float64Array(n+1),a=new Float64Array(n);for(let i=0;i<n;i++)a[i]=get(i);let k=0;v[0]=0;z[0]=-INF;z[1]=INF;for(let q=1;q<n;q++){let s;do{s=(a[q]+q*q-a[v[k]]-v[k]*v[k])/(2*q-2*v[k])}while(s<=z[k]&&--k>=0);k++;v[k]=q;z[k]=s;z[k+1]=INF}k=0;for(let q=0;q<n;q++){while(z[k+1]<q)k++;set(q,(q-v[k])**2+a[v[k]])}};
 for(let i=0;i<w;i++)pass(h,j=>f[j*w+i],(j,v)=>f[j*w+i]=v);for(let j=0;j<h;j++){const o=j*w,row=f.slice(o,o+w);pass(w,i=>row[i],(i,v)=>f[o+i]=v)}const H=new Uint16Array(w*h);for(let i=0;i<w*h;i++)H[i]=T.DataUtils.toHalfFloat(min(60,sqrt(f[i])/SC));const t=new T.DataTexture(H,w,h,T.RedFormat,T.HalfFloatType);t.minFilter=t.magFilter=T.LinearFilter;t.needsUpdate=true;return{t,w:w/SC,h:h/SC}})()}
function numMat(u,side){const m=new T.MeshPhysicalMaterial(side?{color:'#23262b',metalness:.95,roughness:.36,envMapIntensity:1.3,transparent:true}:{color:'#dcdfe3',metalness:.72,roughness:.36,clearcoat:.35,clearcoatRoughness:.2,envMapIntensity:.95,transparent:true});
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,u,{T:U.T,uAod:U.uAod,uWave:U.uWave});s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 lp;varying vec3 wq;').replace('#include <begin_vertex>','#include <begin_vertex>\nlp=position;wq=(modelMatrix*vec4(position,1.)).xyz;');
  s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec3 lp;varying vec3 wq;uniform sampler2D uS;uniform vec2 uSz;uniform float uK,uH,uE,uG,T,uAod,uSeed;uniform vec3 uWave;float sd,gv;${NOISE}`)
  .replace('#include <map_fragment>',`float awk=1.-uAod*smoothstep(-10.,10.,length(wq.xy-uWave.xy)-uWave.z);if(awk<.02)discard;
   float dn=fb(lp.xy*.075+uSeed)*.75+ns(lp.xy*.5+uSeed*3.)*.25,dk=uK*1.25-.12-dn;if(dk<0.)discard;float hot=exp(-dk*16.)*(1.-step(.999,uK));
   sd=texture2D(uS,(lp.xy+uSz*.5)/uSz).r;gv=exp(-pow((sd-4.3)/.55,2.));float gl2=exp(-pow((sd-6.6)/.35,2.));
   float br=ns(vec2(lp.x*.35,lp.y*9.))*.6+ns(vec2(lp.x*.12,lp.y*22.))*.4,pit=fb(lp.xy*.22+3.),sc=smoothstep(.965,1.,ns(vec2(lp.x*.22+lp.y*.9,lp.y*.05-lp.x*.9)*vec2(1.,7.)));
   ${side?'':`float gy=lp.y/78.+.5;float dw=lp.y*.55+lp.x*.10+17.*fb(lp.xy*vec2(.045,.055)+uSeed*.1),dm=sin(dw*3.1)*.6+sin(dw*6.7+1.3)*.4,cr=smoothstep(7.2,8.2,sd);float hz=.56+.010*(pit-.5),up=smoothstep(hz,1.05,gy),lo=smoothstep(hz,-.05,gy);vec3 st=mix(mix(vec3(.42,.43,.45),vec3(1.14,1.15,1.16),pow(up,.8)),mix(vec3(1.04,1.04,1.04),vec3(.20,.205,.215),pow(lo,.7)),smoothstep(hz+.05,hz-.05,gy));st=mix(st,vec3(1.15),exp(-pow((gy-hz+.02)/.05,2.))*.35);st*=mix(1.,.90+.17*smoothstep(-.5,.6,dm)-.13*exp(-pow((dm+.15)/.10,2.)),cr*.55);
   float lip=smoothstep(5.2,3.4,sd);st=mix(st,mix(vec3(.52,.53,.55),vec3(1.2),smoothstep(0.,1.,gy)),lip*.75);diffuseColor.rgb*=st*(.84+.24*br)*(.66+.62*pit)*(1.-.30*smoothstep(.66,.76,fb(lp.xy*.85+uSeed*2.)))*(1.-.88*gv)*(1.-.45*gl2)*(1.+.30*sc);`}`)
  .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>\n${side?'':`{vec2 gd=vec2(dFdx(sd),dFdy(sd));gd/=max(length(gd),1e-4);float sl=-2.*(sd-4.3)/.55*gv*.55-2.*(sd-6.6)/.35*gl2*.25;normal=normalize(normal-vec3(gd*sl,0.)+vec3((ns(lp.xy*.5)-.5)*.10,(br-.5)*.10+dm*.045*cr,0.));}`}`)
  .replace('#include <emissivemap_fragment>',`float fl=pow(ns(vec2(wq.x*.045-T*1.1,wq.y*.05+T*.35)),2.);vec3 hotc=mix(vec3(2.2,.55,.06),vec3(3.2,2.3,1.2),clamp(uH*1.2-.2+hot,0.,1.));
   totalEmissiveRadiance+=hot*vec3(3.4,1.5,.30)*1.4+uH*uH*.62*hotc*${side?'.16':'(.45+.6*pit)'};${side?'totalEmissiveRadiance+=vec3(.04,.16,.60)*(.012+.8*uE);':'totalEmissiveRadiance+=gv*(vec3(.14,.48,1.7)*(.02+.75*fl*fl+1.9*uE)+vec3(2.2,1.05,.22)*uG*(1.2+2.*fl))+diffuseColor.rgb*.16+uE*vec3(.03,.10,.34)*.4;'}
   {float d=length(wq.xy-uWave.xy)-uWave.z;totalEmissiveRadiance+=uAod*exp(-d*d/60.)*vec3(1.,2.,4.5);}`)};m.customProgramCacheKey=()=>'num'+(side?1:0);return m}
const GC={},geo=ch=>GC[ch]??=(()=>{const g=glyphs[ch],v=p=>new T.Vector2(p[0]*DH,p[1]*DH),sh=g.o.map((c,i)=>{const s=new T.Shape(c.map(v));if(!i)s.holes=g.h.map(h=>new T.Path(h.map(v)));return s}),e=new T.ExtrudeGeometry(sh,{depth:30,bevelEnabled:true,bevelThickness:5,bevelSize:3,bevelOffset:-3,bevelSegments:5,curveSegments:10});e.translate(-g.w*DH/2,-DH/2,-17);return e})();
const slots=[...Array(8)].map((_,i)=>{const u={uS:{value:null},uSz:{value:new T.Vector2()},uK:{value:1},uH:{value:0},uE:{value:0},uG:{value:0},uSeed:{value:i*7.3}},m=new T.Mesh(geo('0'),[numMat(u),numMat(u,1)]);m.renderOrder=80;clock.add(m);return{u,m,ch:''}});
const adv=ch=>glyphs[ch].w*DH*.965,lay=s=>{const w=[...s].map(adv);let x=-w.reduce((a,b)=>a+b,0)/2;return w.map(a=>(x+=a)-a/2)};
const setSlot=(i,ch,x,o)=>{const s=slots[i];s.m.visible=!!ch&&o.k>0;if(!s.m.visible)return;if(s.ch!==ch){s.ch=ch;s.m.geometry=geo(ch);const q=sdf(ch);s.u.uS.value=q.t;s.u.uSz.value.set(q.w,q.h)}s.m.position.set(x,DY+(o.y??0),o.z??0);s.m.rotation.set(o.rx??0,o.ry??0,0);s.u.uK.value=o.k;s.u.uH.value=o.h??0;s.u.uE.value=o.e??0;s.u.uG.value=o.g??0};
const overlay=(n,ord)=>{const[c,x]=canvas(n);x.scale(n/450,n/450);x.translate(225,225);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;const u={map:{value:t},uOn:{value:1},uInv:{value:0}},m=new T.Mesh(new T.PlaneGeometry(450,450),new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:{...U,...u},vertexShader:'varying vec2 vu;varying vec3 wp;void main(){vu=uv;wp=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}',fragmentShader:`uniform sampler2D map;uniform float uOn,uInv;varying vec2 vu;${GL}void main(){vec4 t=texture2D(map,vu);float s=asleep();gl_FragColor=vec4(t.rgb/max(t.a,.001)*t.a*1.02,t.a)*mix(1.-s,s,uInv)*uOn;}`,blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneMinusSrcAlphaFactor}));m.renderOrder=ord;m.frustumCulled=false;F.add(m);return{x,t,m,u,key:''}};
const aodO=overlay(1024,90),hud=overlay(1024,70);
function drawAod(str){if(aodO.key===str)return;aodO.key=str;const x=aodO.x;x.clearRect(-225,-225,450,450);const X=lay(str);for(const[w,c]of[[1.7,'#d4dfee']]){x.strokeStyle=c;x.lineWidth=w;x.lineJoin='round';[...str].forEach((ch,i)=>{const g=glyphs[ch];for(const o of[...g.o,...g.h]){x.beginPath();o.forEach(([a,b],j)=>x[j?'lineTo':'moveTo'](X[i]+(a-g.w/2)*DH,-(DY-DH/2+b*DH)));x.closePath();x.stroke()}})}aodO.t.needsUpdate=true}
const ICO={bolt:'M2-11L-7 2H-1L-3 11L7-3H1Z',heart:'M0 9C-14-1-9-10-4-9C-1-9 0-6 0-5C0-6 1-9 4-9C9-10 14-1 0 9Z',step:'M-5-10C-1-10 0-6-1-2L-7-1C-9-6-8-10-5-10ZM-7 2L-2 1C-1 5-6 6-7 2ZM5-6C9-6 9-2 8 3L2 2C1-2 2-6 5-6ZM2 5L7 6C6 10 1 9 2 5Z'};
function drawHud(d){const k=JSON.stringify(d);if(hud.key===k)return;hud.key=k;const x=hud.x;x.clearRect(-225,-225,450,450);x.textAlign='center';x.textBaseline='alphabetic';const ic=(n,a,b,s,c)=>{x.save();x.translate(a,b);x.scale(s,s);x.fillStyle=c;x.fill(new Path2D(ICO[n]));x.restore()},tx=(s,a,b,z,c,f=700)=>{x.font=`${f} ${z}px Saira`;x.fillStyle=c;x.fillText(s,a,b)};
 ic('heart',-93,166.5,.72,'#ff5b4d');tx(d.hr,-71,173,20,'#fff');tx(d.day,-14,173,20,'#ffc27a');tx(d.date,20,173,20,'#fff');ic('step',57,166.5,.72,'#6fc0ff');tx(d.steps,91,173,20,'#fff');ic('bolt',-18,191,.55,'#6fc0ff');tx(d.bat+'%',5,197,16,'#dfe8f5',700);
 x.strokeStyle='rgba(120,160,220,.35)';x.lineWidth=1;for(const a of[-45,45]){x.beginPath();x.moveTo(a,158);x.lineTo(a,175);x.stroke()}hud.t.needsUpdate=true}
/* seconds: 60 steel studs, a plasma comet runs over them */
const ringU={sec:{value:0},hit:{value:0}},ringM=new T.Mesh(new T.PlaneGeometry(450,450),new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:{...U,...ringU},vertexShader:'varying vec3 wp;void main(){wp=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}',fragmentShader:`uniform float sec,hit;${GL}${NOISE}
 void main(){vec2 p=wp.xy;float r=length(p);if(r<186.||r>225.)discard;float a=atan(p.x,p.y)/6.2831853;a=fract(a+1.);float i=floor(a*60.+.5),big=step(mod(i,5.),.5),da=(a*60.-i)*6.2831853/60.*r,w=mix(1.15,2.,big),h=mix(4.6,7.,big);vec2 q=vec2(da,r-213.5);float d=max(abs(q.x)-w,abs(q.y)-h),in1=smoothstep(.5,-.3,d);
  float lit=step(i,sec+.01)*step(.5,i+step(sec,60.)*1.);if(i<.5||i>59.5)lit=1.;vec3 n=normalize(vec3(smoothstep(w-1.,w+.2,abs(q.x))*sign(q.x),smoothstep(h-1.2,h+.2,abs(q.y))*sign(q.y),.7));vec2 dr=p/r;vec2 tg=vec2(dr.y,-dr.x);vec3 N=normalize(vec3(tg*n.x+dr*n.y,n.z));vec3 st=vec3(.34,.38,.45)*envm(reflect(vec3(0.,0.,-1.),N))*.8+vec3(.03,.04,.06);
  float age=sec-a*60.;if(age<0.)age+=60.;float tail=exp(-age/5.5),fl=fb(vec2(a*190.,T*5.));
  vec3 c=st*in1+in1*lit*vec3(.10,.40,1.35)*(.16+tail*2.6)+in1*lit*vec3(.10,.11,.12)+in1*big*lit*vec3(.55,.42,.20)*.5;float al=in1;
  float wv=(fl-.5)*9.*tail,ln=exp(-pow((r-213.5-wv)/1.0,2.))*tail*step(age,24.),hd=length(p-213.5*vec2(sin(sec*.10471976),cos(sec*.10471976)));vec3 e=vec3(.35,.95,2.8)*ln*1.5*(.4+fl)+vec3(1.9,2.6,3.6)*exp(-hd*hd/9.)*2.+vec3(.12,.42,1.4)*exp(-hd*hd/130.)+hit*vec3(1.3,.5,.06)*exp(-pow((r-213.5)/3.,2.))*fl*2.;
  float s=1.-asleep();gl_FragColor=vec4((c+e)*s,al*s);}`,blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneMinusSrcAlphaFactor}));ringM.renderOrder=60;ringM.frustumCulled=false;F.add(ringM);
/* mist in front of his waist, where he melts into the numbers */
const mist=new T.Mesh(new T.PlaneGeometry(450,160),new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:{...U},vertexShader:'varying vec3 wp;void main(){vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}',fragmentShader:`${GL}${NOISE}void main(){vec2 q=wp.xy/vec2(70.,38.);float f=fb(q+vec2(T*.10,-T*.05)+1.5*fb(q*1.3-T*.06));float a=smoothstep(-40.,-92.,wp.y)*smoothstep(-175.,-110.,wp.y)*smoothstep(205.,90.,abs(wp.x));gl_FragColor=vec4(mix(vec3(.018,.023,.024),vec3(.15,.175,.17),f)+uC[0]*.03+uC[1]*.03,a*smoothstep(.25,.75,f)*.75*(1.-asleep()));}`}));mist.position.set(0,-100,0);mist.renderOrder=46;F.add(mist);

/* ================= acting ================= */
const POSE={idle:{uR:238,fR:133,wR:12,hR:-2,hY:.62,uL:241,fL:126,wL:8,xL:7,s:.86,x:2,y:50,yaw:0,lean:0,hy:0,ht:0,hp:0,jaw:0,brow:.15,lx:0,ly:0,wind:.45}};       // hR, xL: weapon angle added to its natural angle in the fist
const pose=(n,b,o)=>POSE[n]={...POSE[b],...o};
pose('coil','idle',{uR:250,fR:122,wR:14,uL:252,fL:121,wL:12,s:.88,y:44,hp:.14,brow:1,ly:-.3,wind:.25});
pose('sky','idle',{uR:140,fR:112,wR:34,hR:2,hY:.9,uL:138,fL:112,wL:32,xL:2,s:.60,x:0,y:-8,hp:-.16,jaw:3.6,brow:1,ly:-.55,wind:1});
pose('skyhold','sky',{jaw:2.2,s:.615});
pose('windup','idle',{uR:205,fR:112,wR:24,hR:10,hY:1.2,uL:246,fL:127,lean:5,hy:-.16,s:.86,y:50,brow:1,wind:.6,x:16});
pose('throw','idle',{uR:286,fR:-20,wR:0,hR:20,uL:232,fL:132,lean:-7,hy:.16,s:.96,y:42,x:-8,brow:1,jaw:3.2,wind:1});
pose('empty','idle',{uR:258,fR:38,wR:0,lean:-2,hy:-.10,lx:-.7,brow:.5,wind:.7});
pose('catch','idle',{uR:216,fR:128,wR:18,hR:8,lean:4,s:.85,brow:.7,wind:.8});
pose('apart','idle',{uR:176,fR:128,wR:30,hR:14,hY:1.1,uL:176,fL:128,wL:30,xL:14,s:.66,y:4,jaw:1,brow:1,hp:-.05,ly:-.2,wind:.8});
pose('clash','idle',{uR:132,fR:84,wR:18,hR:4,hY:.55,uL:130,fL:84,wL:18,xL:6,s:.66,y:-22,jaw:3.8,brow:1,hp:.05,wind:1});
pose('clashhold','clash',{jaw:3,s:.68});
pose('sl0','idle',{uL:158,fL:104,wL:14,xL:62,uR:246,fR:130,lean:-8,hy:.18,s:.72,y:-4,x:-26,brow:1,wind:.8});
pose('sl1','idle',{uL:276,fL:16,wL:-8,xL:36,uR:234,fR:132,lean:8,hy:-.14,s:.88,y:46,x:4,jaw:3.4,brow:1,wind:1});
const EASE={io:u=>u*u*(3-2*u),in:u=>u*u*u,out:u=>1-(1-u)**3,snap:u=>u<.5?8*u**4:1-8*(1-u)**4,back:u=>1+2.2*(u-1)**3+1.2*(u-1)**2,lin:u=>u};
function act(t,keys){let i=0;while(i<keys.length-1&&t>=keys[i+1][0])i++;const a=keys[i],b=keys[min(i+1,keys.length-1)],u=b===a?1:clamp((t-a[0])/(b[0]-a[0])),e=EASE[b[2]??'io'](u),A=POSE[a[1]],B=POSE[b[1]],o={};for(const k in A)o[k]=mix(A[k],B[k],e);return o}
const num=(t,...k)=>{let i=0;while(i<k.length-1&&t>=k[i+1][0])i++;const a=k[i],b=k[min(i+1,k.length-1)];return a===b?a[1]:mix(a[1],b[1],EASE[b[2]??'io'](clamp((t-a[0])/(b[0]-a[0]))))};
/* the film: every moment is a plain function of time, so frames can be drawn in any order */
const FILM={wake:1.7,strike:9.4,throw:15.0,clash:19.6,slash:24.6,sleep:28.4,end:31},TM=FILM.strike+1.05,S0=60-TM;
const Z={};const flick=(t,f=20)=>.62+.38*h1(floor(t*f)),W=(o,x=0,y=0,z=0)=>{const v=new T.Vector3(x,y,z);o.localToWorld(v);return[v.x*(1100/(1100-v.z)),v.y*(1100/(1100-v.z)),v.z]};
function setTime(t,sub=0){
 U.T.value=t;const sec=((t+S0)%60+60)%60,mn=t<TM?8:9;let P={...POSE.idle};const X={blink:0,eye:0,ch:0,chG:0,disc:3.28,sky:.0,hamOut:0,shake:0,rad:0,ca:0,flash:0,flashG:0,expo:1,ring:[0,0,0,0],ringG:0,orb:[0,0,0,0],cres:[0,0,0,0],cresA:0,fl:[0,0,0,0],spin:[0,0,0,0],lift:0,zk:0,dE:0,dG:0,pull:0,hit:0,fo:[0,0]};
 back.begin();arcs.begin();front.begin();const tick=floor(t*18),r=rng(tick*131+7);skyU.g0.value.set(-80,110,0);skyU.g1.value.set(90,90,0);for(let i=0;i<3;i++){U.uC.value[i].set(0);U.uP.value[i].set(0,0,90)}fxU.trOn.value=0;
 const light=(i,p,c,k,z=70)=>{U.uP.value[i].set(p[0],p[1],z);U.uC.value[i].set(c).multiplyScalar(k)},BL='#6fb2ff',GO='#ffae45';
 /* blinking and looking round, all the time */
 for(const b of[3.5,5.05,5.32,7.55,13.6,18.35,23.4,23.68,27.5])X.blink=max(X.blink,bell(t,b-.07,b+.03,b+.19));
 P.hy=num(t,[0,0],[4.1,0],[4.65,.24],[5.7,.24],[6.25,-.20],[7.3,-.20],[7.9,0],[99,0]);P.lx=num(t,[4.0,0],[4.25,.62],[5.6,.62],[5.95,-.75],[7.2,-.75],[7.6,0]);P.ht=num(t,[4.1,0],[4.7,-.035],[5.7,-.035],[6.3,.05],[7.3,.05],[7.9,0]);
 /* idle: hammer twirl */
 if(t>6.3&&t<8.9){const u=EASE.io(clamp((t-6.9)/1.15));X.twirl=u;P.fR+=-9*bell(t,6.5,7.3,8.5);P.hR+=-360*u}
 const calm=Math.max(0,1-['strike','throw','clash','slash'].reduce((m,k,i)=>Math.max(m,bell(t,FILM[k]-.1,FILM[k]+.4,FILM[k]+[4.2,3.7,4.3,3][i])),0))*(t<FILM.wake?0:smooth(FILM.wake,FILM.wake+1.6,t))*(1-smooth(FILM.sleep-.6,FILM.sleep+.2,t));
 {const a=sin(t*1.05),c=sin(t*.78+1.1),k=calm;P.x+=5*a*k;P.lean+=2.2*a*k;P.yaw+=.085*sin(t*.66+.4)*k;P.uR+=5*c*k;P.fR+=(7*sin(t*1.05-.9)+2*sin(t*2.3))*k;P.wR+=4*sin(t*1.05-1.5)*k;P.uL+=4*sin(t*.9+2)*k;P.fL+=(6*sin(t*.9+1.1)+2*sin(t*2.1+1))*k;P.wL+=3*sin(t*.9+.4)*k;P.ht-=.02*a*k;P.s*=1+.012*sin(t*.5)*k;P.wind+=k*(.55*bell(t,4.9,5.9,7.4)+.5*bell(t,12.9,13.8,15)+.4*bell(t,26.6,27.3,28.6)+.10*vn(t*.9))}
 for(const[a,b]of[[13.35,14.35]]){const u=EASE.io(clamp((t-a)/(b-a)));P.xL-=360*u;P.fL+=8*bell(t,a-.3,a+.4,b+.3)}
 const idleArc=bell(t,5.2,5.5,6.1)+bell(t,8.2,8.5,8.95)+bell(t,13.2,13.5,14.1)+bell(t,26.9,27.2,27.9);X.ch+=.55*idleArc;
 X.sky+=.5*bell(t,4.3,4.45,4.9)*flick(t)+.5*bell(t,7.9,8.0,8.5)*flick(t);skyU.g0.value.z=X.sky;if(t>4.3&&t<4.62){back.fork(3+floor(t*12),[-70,214],[-150,60],1.25,{br:6})}skyU.g1.value.z=.9*bell(t,7.9,8.0,8.5)*flick(t,24);if(t>7.9&&t<8.2)back.fork(41+floor(t*12),[78,212],[150,66],1.25,{br:6,gold:1});
 const after=[];
 /* ---- new minute: both weapons take the lightning, the number is forged again ---- */
 let u=t-FILM.strike;if(u>0&&u<4.2){const q=act(u,[[0,'idle'],[.48,'coil'],[.98,'sky','snap'],[1.12,'skyhold','out'],[2.35,'sky','io'],[3.15,'idle','io']]);const hk=P;P=q;const s=u-1.05,on=s>0?1:0;X.ch=max(X.ch,smooth(.25,1,u)*(1-smooth(2.4,3.6,u)));X.chG=smooth(.9,1.2,u)*(1-smooth(2.0,3.2,u));X.eye=smooth(.35,.8,u)*(1-smooth(2.6,3.3,u));X.disc=mix(3.28,4,smooth(.3,.9,u)*(1-smooth(2.9,3.6,u)));X.lift=smooth(.1,1.,u)*(1-smooth(2.5,4.1,u));X.pull=2.4*bell(u,.2,1.05,3);
  X.flash=.42*on*exp(-s*9);X.expo=1-.35*bell(u,.5,.95,1.06);X.shake=on*5*exp(-s*4.5);X.fo=[0,.82];X.rad=on*.10*exp(-s*7);X.ca=on*3.5*exp(-s*5);X.sky+=smooth(.5,1,u)*(1-smooth(2.2,3.3,u))*flick(t)*(.5+on*.9);skyU.g0.value.set(-70,130,X.sky*1.2);skyU.g1.value.set(80,125,X.sky*.9);X.zk=on*9*exp(-s*5)*cos(s*22);X.dE=on*exp(-s*1.4);X.dG=on*exp(-s*1.1);X.hit=on*exp(-s*1.6);
  after.push(()=>{const H=W(ham,0,0),A=W(axe,0,180);if(on&&s<1.25){const k=s<.5?1:flick(t,26)*(1-smooth(.7,1.25,s)),sd=floor(s*15);back.fork(sd*3+1,[H[0]-46,236],[H[0],H[1]+20],3.1*k+.3,{br:8,dep:2,ro:.30,tp:.05,k});back.fork(sd*3+2,[A[0]+52,236],[A[0],A[1]+26],3.0*k+.3,{br:8,dep:2,ro:.30,tp:.05,gold:1,k});if(s<.45)back.fork(sd*3+9,[H[0]+70,236],[H[0]+10,H[1]+12],1.3,{br:5,ro:.3});
     arcs.fork(sd+70,[H[0]+20,H[1]+14],[A[0]-20,A[1]+10],1.3*k,{br:5,ro:.42});arcs.fork(sd+90,[H[0]+10,H[1]-6],[A[0]-12,A[1]-8],1.0*k,{br:4,ro:.45,gold:1})}
    if(s>-.25&&s<1.9){const k=(1-smooth(1.2,1.9,s))*.9;for(let i=0;i<5;i++){const a=r()*6.28,l=24+40*r();arcs.fork(tick*3+i,H,[H[0]+cos(a)*l,H[1]+sin(a)*l],.8,{br:2,ro:.5,k});arcs.fork(tick*5+i,A,[A[0]+cos(a+2)*l,A[1]+sin(a+2)*l],.8,{br:2,ro:.5,gold:1,k})}for(const[m,g]of[[armR,0],[armL,1]]){const a=W(m.gr),b=W(m.el),c=W(m.sh);arcs.fork(tick+g*50,a,b,.8,{br:3,ro:.5,gold:g,k});arcs.fork(tick+g*70+3,b,c,.8,{br:3,ro:.5,gold:g,k})}}
    const k=(.4+on*2.2*exp(-s*1.2))*flick(t)*smooth(.4,1,u)*(1-smooth(2.1,3,u));light(0,H,BL,4.6*k,80);light(1,A,GO,4.2*k,80);light(2,[0,-60],'#ffb65a',on*1.8*exp(-s*1.8),110);
    if(on&&s<.7){for(let i=0;i<5;i++){const x0=-165+i*66;front.fork(tick+i*31,[x0,DY+(r()-.5)*60],[x0+66,DY+(r()-.5)*60],1.1*(1-s/.7)+.2,{br:4,ro:.5,gold:i%2,k:1-s/.7})}}
    if(on)X.ring=[0,DY+34,20+s*330,max(0,1.3-s*1.7)];if(on)X.ringG=.55})}
 /* ---- tap 1: spin it up, throw it at the glass, catch it ---- */
 u=t-FILM.throw;if(u>0&&u<3.7){P=act(u,[[0,'idle'],[.35,'windup'],[1.02,'windup'],[1.20,'throw','in'],[1.42,'throw','out'],[1.85,'empty'],[2.38,'empty'],[2.56,'catch','in'],[2.72,'catch'],[3.3,'idle']]);const sp=smooth(.25,.5,u)*(1-smooth(.98,1.12,u));X.ch=max(X.ch,smooth(.2,.9,u)*(1-smooth(1.3,1.9,u))+.9*bell(u,2.45,2.58,3.3));X.eye=.9*bell(u,.3,1.1,2.2);
  P.hR-=360*(3.6*Math.max(0,u-.25)**2.2)*(u<1.1?1:0);const f=(u-1.11)/1.45;X.shake+=6.5*exp(-abs(u-1.63)*13)*(u>1.6?1:.2)+4*exp(-(u-2.56)*9)*(u>2.56?1:0);X.fo=[-.03,.08];X.rad=.11*exp(-abs(u-1.63)*10)+.04*bell(u,1.1,1.2,1.4);X.ca=4.5*exp(-abs(u-1.64)*9);X.flash=.45*exp(-abs(u-1.66)*(u>1.66?8:30));X.sky+=.7*bell(u,1.5,1.66,2.1);skyU.g0.value.z=X.sky;
  if(f>0&&f<1)X.hamOut=f;
  after.push(()=>{const H=W(ham,0,0);if(sp>.01){const g=W(armR.gr);X.spin=[g[0],g[1],hypot(H[0]-g[0],H[1]-g[1])*1.42,sp];fxU.spA.value=atan2(H[1]-g[1],H[0]-g[0]);for(let i=0;i<4;i++){const a=r()*6.28,l=78+44*r();arcs.fork(tick*3+i,[g[0]+cos(a)*70,g[1]+sin(a)*70],[g[0]+cos(a+.5)*l,g[1]+sin(a+.5)*l],.75,{br:2,ro:.5,gold:i==0,k:sp})}light(0,g,BL,2.4*sp*flick(t),80)}
   if(f>0&&f<1){light(0,H,BL,2.6,120);for(let i=0;i<4;i++){const a=r()*6.28,l=(26+40*r())*X.hs;arcs.fork(tick*3+i,[H[0]+cos(a)*16,H[1]+sin(a)*16],[H[0]+cos(a)*l,H[1]+sin(a)*l],.9,{br:2,ro:.5,gold:i==0})}}
   const g=u-1.63;if(g>0&&g<1.0){const k=(1-smooth(.35,1.0,g));for(let i=0;i<9;i++){const a=i/9*6.28+.3,L=mix(60,215,min(1,g*7))*(.7+.4*h1(i));front.fork(i*13+floor(g*9),[H0[0]+cos(a)*8,H0[1]+sin(a)*8],[H0[0]+cos(a)*L,H0[1]+sin(a)*L],1.25*k+.15,{br:4,ro:.34,gold:i%4==1,k})}X.ring=[H0[0],H0[1],20+g*420,max(0,1.5-g*2.3)]}
   const c=u-2.56;if(c>0&&c<.9){const g2=W(armR.gr);X.fl=[g2[0],g2[1],60,1.1*exp(-c*9)];X.ring=[g2[0],g2[1],8+c*210,max(0,1.1-c*2.2)];light(1,g2,BL,10*exp(-c*6),80)}})}
 /* ---- tap 2: hammer on axe, an orb grows and is thrown out ---- */
 u=t-FILM.clash;if(u>0&&u<4.3){P=act(u,[[0,'idle'],[.55,'apart'],[.72,'apart'],[.86,'clash','in'],[1.05,'clashhold','out'],[2.2,'clash','io'],[2.5,'clashhold'],[3.35,'idle']]);const s=u-.86,on=s>0?1:0,q=u-2.12,go=q>0?1:0;X.ch=max(X.ch,smooth(.3,.9,u)*(1-smooth(2.6,3.6,u)));X.chG=on*(1-smooth(2.2,3.2,u))*.8;X.eye=smooth(.5,.95,u)*(1-smooth(2.5,3.2,u));X.disc=mix(3.28,4,smooth(.5,1,u)*(1-smooth(3,3.7,u)));X.lift=smooth(.6,1.6,u)*(1-smooth(2.4,4.1,u));X.pull=5*smooth(.9,2.1,u)*(1-smooth(2.1,3.4,u));
  X.flash=.3*on*exp(-s*9)+.26*(q>.16?exp(-(q-.16)*6):0);X.expo=1-.30*smooth(1.1,2,u)*(1-go);X.shake=on*4*exp(-s*6)+on*1.2*smooth(.9,2.1,u)*(1-smooth(2.2,2.6,u))+go*7*exp(-max(0,q-.1)*4.5);X.fo=go&&q>.12?[0,.04]:[C0[0]/225,C0[1]/225];X.rad=go*.15*exp(-q*4);X.ca=on*2*exp(-s*6)+go*6*exp(-q*3);X.sky+=on*flick(t)*.7*(1-smooth(2.5,3.3,u));skyU.g0.value.set(-60,120,X.sky);skyU.g1.value.set(70,120,X.sky*.8);X.dE=go*exp(-q*1.8);X.dG=go*exp(-q*1.5)*.8;X.zk=go*8*exp(-q*5)*cos(q*20);X.hit=go*exp(-q*2);
  after.push(()=>{const H=W(ham,30,6),A=W(axe,-60,175),C=[(H[0]+A[0])/2,(H[1]+A[1])/2+2];if(on&&!go){const gr=mix(5,34,EASE.out(clamp(s/1.15)))*(1+.05*sin(t*40));X.orb=[C[0],C[1],gr,1];X.fl=[C[0],C[1],46+30*exp(-s*8),.6*exp(-s*6)];for(let i=0;i<7;i++){const a=r()*6.28,l=gr+16+46*r();arcs.fork(tick*3+i,[C[0]+cos(a)*gr*.8,C[1]+sin(a)*gr*.8],[C[0]+cos(a)*l,C[1]+sin(a)*l],.85,{br:2,ro:.5,gold:i%3==0})}
     for(const[m,g]of[[armR,0],[armL,1]]){const a=W(m.gr),b=W(m.el),c=W(m.sh);arcs.fork(tick+g*50,C,a,1,{br:3,ro:.5,gold:g});arcs.fork(tick+g*60,a,b,.8,{br:3,ro:.5,gold:g});arcs.fork(tick+g*70+3,b,c,.7,{br:2,ro:.5,gold:g})}light(0,C,BL,6*flick(t)*smooth(0,.6,s),90);light(1,[C[0]+10,C[1]+10],GO,4*flick(t+3),60)}
    if(go&&q<.42){const e=EASE.in(clamp(q/.24));X.orb=[mix(C0[0],0,e),mix(C0[1],10,e),mix(34,330,e),mix(1.1,.62,e)*(1-smooth(.2,.42,q))];light(0,[0,40],BL,3*(1-smooth(.1,.34,q)),160)}
    if(go){const k=1-smooth(.5,1.35,q);if(q>.14&&k>0){const e=min(1,(q-.14)*6);for(let i=0;i<12;i++){const a=i/12*6.28+.2*h1(i),L=mix(40,216,e)*(.55+.5*h1(i+3));front.fork(i*17+floor(q*10),[cos(a)*10,10+sin(a)*10],[cos(a)*L,10+sin(a)*L],1.3*k+.12,{br:5,ro:.32,gold:i%3==0,k})}}X.ring=[0,10,10+q*470,max(0,1.3-q*1.5)];X.ringG=.35;light(2,[0,20],GO,2.4*exp(-q*3),150)}})}
 /* ---- tap 3: the axe cuts a golden wave ---- */
 u=t-FILM.slash;if(u>0&&u<3){P=act(u,[[0,'idle'],[.52,'sl0'],[.70,'sl0'],[.90,'sl1','in'],[1.15,'sl1','out'],[1.35,'sl1'],[2.15,'idle']]);const q=u-.84,go=q>0?1:0;X.fwd=u>.72&&u<1.85;X.chG=max(X.chG,smooth(.2,.7,u)*(1-smooth(1.3,2.3,u)));X.eye=.8*smooth(.3,.7,u)*(1-smooth(1.3,2,u));X.shake=go*5*exp(-abs(q-.34)*7);X.fo=[0,.1];X.rad=.07*bell(q,.05,.34,.8);X.ca=3.5*bell(q,.1,.36,.8);X.flashG=.40*bell(q,.24,.38,.8);X.dG=max(X.dG,bell(q,.2,.42,1.6));X.sky+=.4*bell(u,.5,.9,1.6);skyU.g1.value.z=1.2*bell(u,.6,1,1.8);
  after.push(()=>{const A=W(axe,-40,180);if(u<1.1){for(let i=0;i<5;i++){const a=r()*6.28,l=22+44*r();arcs.fork(tick*3+i,A,[A[0]+cos(a)*l,A[1]+sin(a)*l],.9,{br:2,ro:.5,gold:i!=2,k:smooth(.2,.6,u)*(1-smooth(.9,1.1,u))})}light(1,A,GO,4*smooth(.2,.6,u)*flick(t)*(1-smooth(1,1.5,u)),80)}
   if(go&&q<.75){const e=EASE.in(clamp(q/.52))*.85+.15*clamp(q/.52);X.cres=[mix(40,0,e),mix(60,8,e),mix(70,300,e),-2.35+.35*q];X.cresA=1.5*smooth(0,.05,q)*(1-smooth(.46,.72,q));light(2,[mix(60,0,e),40],GO,2.6*(1-smooth(.4,.75,q)),140)}
   const g=q-.38;if(g>0&&g<.9){const k=1-smooth(.2,.9,g);for(let i=0;i<7;i++){const x=-150+i*50,y=110-abs(i-3)*16-i*18;front.fork(i*19+floor(g*9),[x,y],[x+50,y-26+30*h1(i)],1.0*k+.1,{br:4,ro:.45,gold:i%4!=1,k})}}})}
 /* ---- asleep and awake: a wave of energy from his eyes ---- */
 let sl=0,wr=0;if(t<FILM.wake+1.5){sl=1;const q=t-FILM.wake;wr=q>0?max(0,EASE.io(clamp(q/1.35))*330):0;if(q>0){X.ch=max(X.ch,1-smooth(1,1.9,q));X.eye=max(X.eye,1-smooth(1.1,1.7,q));X.shake+=1.6*bell(q,.2,.6,1.3);X.ca+=1.5*bell(q,.2,.6,1.2)}else X.eye=.42+.10*sin(t*2.4)}
 if(t>FILM.sleep){sl=1;const q=t-FILM.sleep;wr=(1-EASE.io(clamp(q/1.15)))*330;X.eye=max(X.eye,smooth(.5,1.1,q)*.5);X.ch=max(X.ch,bell(q,0,.6,1.2));if(wr<1)wr=0;X.ca+=1.2*bell(q,.2,.6,1)}
 const still=sl&&wr===0;
 /* apply */
 const br=still?0:sin(t*1.75),b2=still?0:sin(t*1.75-.5);capeU.uWind.value=P.wind;capeU.uT2.value=still?FILM.sleep*0+1.2:t;
 const sh=X.shake,cx=sh*vn(t*31),cy=sh*vn(t*29+50);cam.position.set(cx,cy,1100);cam.rotation.z=sh*.0016*vn(t*23+9);
 const yaw=P.yaw+(still?0:.03*sin(t*.62));hero.position.set(P.x+(still?0:1.2*sin(t*.5)),P.y+br*.7,0);hero.scale.setScalar(P.s);hero.rotation.y=yaw;chest.rotation.z=P.lean*RAD*-1+(still?0:.006*sin(t*.8));torso.scale.set(1+.008*br,1+.005*br,1);
 {const f=X.fwd?40:0;[[armL.u,11],[armL.f,12],[armL.hnd,14],[axe,13]].forEach(([m,o])=>m.renderOrder=o+(f?13:0))}headG.rotation.set(P.hp+.012*b2,P.hy+(still?0:.02*vn(t*.7)),P.ht+P.lean*RAD*.45);face.uBlink.value=X.blink;face.uLook.value.set(P.lx*.62,P.ly*.6);face.uJaw.value=max(0,P.jaw+(P.jaw>.5?.35*vn(t*17):0));face.uBrow.value=P.brow;face.uEye.value=X.eye*(1-X.blink);
 const limb=(a,u,f,w,g,ob,br)=>{a.sh.rotation.z=(u-249.4+br)*RAD;a.el.rotation.z=(f-272-(u-249.4+br))*RAD;a.wr.rotation.z=w*RAD;a.hnd.position.z=0;ob.rotation.z=0;return(g-90-(f-272+w))*RAD};
 const gz=limb(armR,P.uR,P.fR,P.wR,P.fR+P.wR-61+P.hR,hamG,br*.9);axeG.rotation.z=limb(armL,P.uL,P.fL,P.wL,P.fL+P.wL-61+P.xL,axeG,b2*.9)+(still?0:.012*sin(t*1.3));
 U.uCh.value=X.ch;U.uChG.value=X.chG;U.uSky.value=clamp(X.sky*.8+X.flash,0,1.5);U.uDim.value=X.expo;DISC.forEach((m,i)=>{const on=i<4?clamp(X.disc-i):.0,k=clamp(X.ch+X.chG*.7);m.material.emissive.set(X.chG>X.ch?'#ff8a1c':'#1c62ff');m.material.emissiveIntensity=still?0:on*(.07+.03*sin(t*2+i))+k*1.7*(.7+.3*flick(t));m.material.envMapIntensity=1.7*X.expo});mantU[0].uLift.value=smooth(225,140,P.uR);mantU[1].uLift.value=smooth(228,140,P.uL);mantL.renderOrder=X.fwd?24.5:20.7;DISC[5].renderOrder=X.fwd?24.7:20.9;
 hero.updateMatrixWorld(true);
 /* hammer: in the fist, or flying */
 {const g=new T.Vector3();armR.gr.getWorldPosition(g);let px=g.x,py=g.y,pz=g.z+6,sc=P.s,rz=(P.fR+P.wR-61+P.hR-90)*RAD+chest.rotation.z,ry=P.hY,rx=.10;X.hs=1;
  const way=f=>{const k=f<.34?EASE.in(f/.34):1-EASE.io((f-.34)/.66),o=f<.34?0:(f-.34)/.66;return f<.34?[mix(-72,-6,k),mix(98,18,k),640*k]:[mix(g.x,-6+135*sin(o*PI),1-o),mix(g.y,18+60*sin(o*PI),1-o),640*(1-o)**2.2]};
  if(X.hamOut){const f=X.hamOut,q=way(f);px=q[0]*(1-q[2]/1100);py=q[1]*(1-q[2]/1100);pz=q[2];rz=f*-44;ry=.6+f*3;rx=f*2;X.hs=1100/(1100-pz);
   const n=8;for(let i=0;i<n;i++){const g2=clamp(f-(n-1-i)*.022,0.001,1),w=way(g2),k=1100/(1100-w[2]);fxU.tr.value[i].set(w[0],w[1],9+17*(k-1)*1.2+5,i/(n-1))}fxU.trOn.value=.9}
  hamG.position.set(px,py,pz);hamG.scale.setScalar(sc);hamG.rotation.set(0,0,0);hamG.rotateZ(rz);ham.rotation.set(rx,ry,0);if(X.hamOut)ham.position.y=10;else ham.position.y=62}
 hamG.updateMatrixWorld(true);H0=[-6,18];if(t>=FILM.clash&&t<FILM.clash+4.3){C0=C0??[0,160]}
 for(const f of after)f();if(t>FILM.clash&&t<FILM.clash+2.12)C0=[X.orb[0],X.orb[1]];
 const hc=clamp(X.ch+X.chG*.6);for(const m of[mSideH,mFaceH]){m.emissive.set(X.chG>X.ch?'#ff8a1c':'#1c62ff');m.emissiveIntensity=(.012+1.9*hc*(.7+.3*flick(t)))*(still?.4:1)}strap.rotation.z=-(hamG.rotation.z)*.55+.10*sin(t*2.1);for(const m of[mSideH,mFaceH,mPlain])m.envMapIntensity=2.7*X.expo;keyL.intensity=3.2*X.expo;
 if(idleArc>.02&&!still){const A=[W(torso,-18,-55),W(torso,20,10),W(armR.el),W(armR.gr),W(armL.el),W(armL.gr)],i=floor(r()*3)*2;arcs.fork(tick*7,A[i],A[i+1],.75,{br:3,ro:.55,k:idleArc});arcs.fork(tick*9,A[(i+2)%6],A[(i+3)%6],.65,{br:3,ro:.55,gold:1,k:idleArc});const H=W(ham,0,0);for(let k=0;k<3;k++){const a=r()*6.28,l=20+34*r();arcs.fork(tick*11+k,H,[H[0]+cos(a)*l,H[1]+sin(a)*l],.6,{br:2,ro:.5,gold:k==1,k:idleArc})}light(0,H,BL,2.6*idleArc*flick(t),80)}
 for(let i=0;i<3;i++){LT[i].position.copy(U.uP.value[i]);LT[i].color.copy(U.uC.value[i]);LT[i].intensity=130}
 const e1=W(head,344.1-337-head.userData.c[0],150-56.8-head.userData.c[1],12),e2=W(head,361.5-337-head.userData.c[0],150-57.9-head.userData.c[1],10);EY=[(e1[0]+e2[0])/2,(e1[1]+e2[1])/2];const wk=X.eye*(still?.35:1);fxU.wisp.value[0].set(e1[0],e1[1],wk*.9);fxU.wisp.value[1].set(e2[0],e2[1],wk*.8);
 U.uAod.value=sl;U.uWave.value.set(EY[0],EY[1],wr);skyU.pull.value=X.pull;skyU.uStorm.value=clamp(X.pull*.7+X.lift*.9+X.sky*.15);skyU.pan.value.set(still?0:14*sin(t*.23)+P.x*.8,still?0:3*sin(t*.31));
 fxU.orb.value.set(...X.orb);fxU.cres.value.set(...X.cres);fxU.cresA.value=X.cresA;fxU.ring.value.set(...X.ring);fxU.ringG.value=X.ringG;fxU.spin.value.set(...X.spin);fxU.flare.value.set(...X.fl);
 back.end();arcs.end();front.end();
 /* stones and embers */
 rocks.forEach((m,i)=>{const d=m.userData;m.position.set(d.x+4*sin(t*.4+d.p),d.y+7*sin(t*.55+d.p*2)+X.lift*(18+14*h1(i)),-30);{const k=smooth(.05+.3*h1(i),.55+.4*h1(i),X.lift);m.scale.setScalar(max(.001,d.s*k));m.position.y+=-150*(1-k)**2}m.rotation.set(t*d.w*.6+d.p,t*d.w+d.p*2+X.lift*2,d.p);m.visible=!still&&hypot(m.position.x-EY[0],m.position.y-EY[1])<(sl?wr:999)});
 const burst=[[TM,0,DY+20,1],[FILM.throw+1.63,-6,18,0],[FILM.throw+2.56,HC[0],HC[1],0],[FILM.clash+.86,CC[0],CC[1],1],[FILM.clash+2.28,0,10,1],[FILM.slash+1.2,0,20,2]];
 for(let i=0;i<NP;i++){const a=h1(i),b=h1(i+.5),c=h1(i+.25),d=h1(i+.75);let x,y,s,k,g,ro;if(i<90){const life=3+4*a,q=fr(t/life+b);x=(c*2-1)*190+16*sin(t*.8+a*20)+20*q;y=-150+q*(290+80*X.lift)+8*sin(t*1.3+b*9);s=.9+1.9*d*d;k=sin(q*PI)*(.5+.6*h1(floor(t*9)+i))*.9;g=d>.45?1:0;ro=1.3+.5*sin(t+a*9)}
  else{const B=burst[(i-90)%6],q=t-B[0]-.05*a;if(q<0||q>1.5){x=y=999;s=k=0;g=0;ro=0}else{const an=b*6.28,v=(70+250*c*c),m=(1-exp(-q*2.6))/2.6;x=B[1]+cos(an)*v*m*1.5;y=B[2]+sin(an)*v*m*1.5-70*q*q;s=1.6+2.4*d;k=2.2*exp(-q*2.6);g=B[3]===2?1:(d>.5?1:0);ro=-atan2(sin(an)*v*exp(-q*2.6)-140*q,cos(an)*v*exp(-q*2.6))}}
  pa[i*3]=x;pa[i*3+1]=y;pa[i*3+2]=20;pb[i*4]=s;pb[i*4+1]=k;pb[i*4+2]=g;pb[i*4+3]=ro}pg.attributes.position.needsUpdate=pg.attributes.k.needsUpdate=true;dust.visible=!still;
 /* the time */
 const A_='10:08',B_='10:09',XA=lay(A_),XB=lay(B_),q=t-TM;drawAod(q<0?A_:B_);for(let i=0;i<5;i++){const c=A_[i],same=c===B_[i],bounce=X.zk*(1-.12*i);if(same)setSlot(i,c,mix(XA[i],XB[i],smooth(.1,.5,q)),{k:1,h:q>0?.30*exp(-q*3):0,e:X.dE,g:X.dG,z:bounce,rx:bounce*.012});else{setSlot(i,c,XA[i],{k:1-smooth(.0,.42,q),h:smooth(-.05,.15,q)*.55,e:X.dE,g:X.dG,z:max(0,q)*60,ry:0});setSlot(5,B_[i],XB[i],{k:smooth(.22,1.0,q),h:q>0?.95*exp(-max(0,q-.6)*1.6):0,e:X.dE,g:X.dG,z:bounce})}}slots[6].m.visible=slots[7].m.visible=false;
 clock.visible=!still;hud.m.visible=!still;ringM.visible=!still;skyQ.visible=!still;if(!still){R.setRenderTarget(skyT);R.render(skyS,cam)}mist.visible=!still;aodO.m.visible=!!sl;aodO.u.uInv.value=1;drawHud({hr:'72',day:'WED',date:'30',steps:'6240',bat:'82'});ringU.sec.value=sec;ringU.hit.value=X.hit;
 Object.assign(Z,{rad:X.rad,ca:X.ca,flash:X.flash,flashG:X.flashG,fo:X.fo,still})}
let HC=[-130,70],CC=[0,150],H0=[0,0],C0=[0,160],EY=[14,160];

/* ================= film finish: motion blur, glow, lens ================= */
let N=900;const q2=new T.Scene(),oc=new T.OrthographicCamera(-1,1,1,-1,0,1),qm=new T.Mesh(new T.PlaneGeometry(2,2));qm.frustumCulled=false;q2.add(qm);const rtt=(n,o={})=>new T.WebGLRenderTarget(n,n,{type:T.HalfFloatType,depthBuffer:false,...o});
const mat=(f,u,o={})=>new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:u,vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 v;'+f,...o}),run=(m,t)=>{qm.material=m;R.setRenderTarget(t);R.render(q2,oc)};
let SC_,AC,B=[];const mAdd=mat('uniform sampler2D a;uniform float k;void main(){gl_FragColor=vec4(min(texture2D(a,v).rgb,vec3(60.))*k,1.);}',{a:{value:null},k:{value:1}},{blending:T.CustomBlending,blendSrc:T.OneFactor,blendDst:T.OneFactor,transparent:true}),
 mDown=mat('uniform sampler2D a;uniform vec2 d;uniform float th;void main(){vec3 c=vec3(0.);for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)c+=texture2D(a,v+d*vec2(i,j)).rgb*(i==0?2.:1.)*(j==0?2.:1.)/16.;float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(th,th*2.2+.001,l),1.);}',{a:{value:null},d:{value:new T.Vector2()},th:{value:.8}}),
 mBlur=mat('uniform sampler2D a;uniform vec2 d;void main(){vec3 c=vec3(0.);float s=0.;for(int i=-7;i<=7;i++){float w=exp(-float(i*i)/18.);c+=texture2D(a,v+d*float(i)).rgb*w;s+=w;}gl_FragColor=vec4(c/s,1.);}',{a:{value:null},d:{value:new T.Vector2()}}),
 mOut=mat(`uniform sampler2D a,b0,b1,b2,b3;uniform float rad,ca,flash,flashG,px;uniform vec2 fo;vec3 tex(vec2 p){return texture2D(a,p).rgb;}
 void main(){vec2 p=v-.5;float r=length(p)*2.;vec3 c;vec2 o=p*ca*.0035*r;if(rad>.002){c=vec3(0.);float j=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);for(int i=0;i<12;i++){float k=1.-rad*(float(i)+j)/12.*.9;vec2 q=.5+p*k;c+=vec3(tex(q+o).r,tex(q).g,tex(q-o).b);}c/=12.;}else c=ca>.05?vec3(tex(v+o).r,tex(v).g,tex(v-o).b):tex(v);
  vec3 g=texture2D(b0,v).rgb*.26+texture2D(b1,v).rgb*.20+texture2D(b2,v).rgb*.15+texture2D(b3,v).rgb*.10;c+=g;float fd=length(p*2.-fo);c+=flash*(vec3(.30,.66,1.45)*exp(-fd*fd*5.)*1.5+vec3(.04,.13,.38)*exp(-fd*fd*.9))+flashG*(vec3(1.35,.62,.10)*exp(-fd*fd*5.)+vec3(.30,.11,.01)*exp(-fd*fd*.9));
  c=max(c,0.);c*=1.08;{float m=max(c.r,max(c.g,c.b));vec3 h=c/max(m,1e-4);float over=smoothstep(1.,9.,m);c=min(m,6.)*mix(h,vec3(1.),over*.55);}vec3 x=c*(2.51*c*.62+.03)/(c*(2.43*c*.62+.59)+.14);x=mix(x,c/(1.+c*.35),.18);x=clamp(x,0.,1.);x+=(fract(sin(dot(gl_FragCoord.xy+flash*7.,vec2(12.9898,78.233)))*43758.5453)-.5)*.012*smoothstep(.0,.15,x.g);x=max(x,0.);float l=dot(x,vec3(.3,.6,.1));x=mix(vec3(l),x,1.07);x*=smoothstep(1.003,.93,r);x=mix(x*12.92,1.055*pow(max(x,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,x));gl_FragColor=vec4(x,1.);}`,{a:{value:null},b0:{value:null},b1:{value:null},b2:{value:null},b3:{value:null},rad:{value:0},ca:{value:0},flash:{value:0},flashG:{value:0},fo:{value:new T.Vector2()},px:{value:1/900}});
function size(n,ss=4){N=n;R.setPixelRatio(1);R.setSize(n,n,false);SC_?.dispose();AC?.dispose();B.flat().forEach(b=>b.dispose());SC_=rtt(n,{depthBuffer:true,samples:ss});AC=rtt(n);B=[2,4,8,16].map(d=>[rtt(n/d|0),rtt(n/d|0)]);dust.material.uniforms.px.value=n/450}
function shot(t,sub=1,span=1/30*.55,type='image/jpeg'){R.setRenderTarget(AC);R.setClearColor(0,1);R.clear();for(let i=0;i<sub;i++){setTime(t+(sub>1?(i/(sub-1)-.5)*span:0));R.setRenderTarget(SC_);R.setClearColor(0,1);R.clear();R.render(F,cam);mAdd.uniforms.a.value=SC_.texture;mAdd.uniforms.k.value=1/sub;run(mAdd,AC)}
 let src=AC,w=N;B.forEach(([x,y],i)=>{mDown.uniforms.a.value=src.texture;mDown.uniforms.d.value.set(1/w,1/w);mDown.uniforms.th.value=i?0:.85;run(mDown,x);w=x.width;for(const d of[[1/w,0],[0,1/w]]){mBlur.uniforms.a.value=(d[0]?x:y).texture;mBlur.uniforms.d.value.set(...d);run(mBlur,d[0]?y:x)}src=x});
 const u=mOut.uniforms;u.a.value=AC.texture;B.forEach((b,i)=>u['b'+i].value=b[0].texture);for(const k of['rad','ca','flash','flashG'])u[k].value=Z[k];u.fo.value.set(...Z.fo);run(mOut,null);return R.domElement.toDataURL(type,.95)}
size(900);window.film={shot,size,FILM,TM,setTime,parts:{cape,energy,mist,dust,ringM,skyQ,clock,hero,hamG,armL:armL.root,armR:armR.root,torso,head,hud:hud.m},R};

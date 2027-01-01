import * as T from 'three';
const {PI,sin,cos,abs,min,max,exp,floor,hypot}=Math,clamp=(x,a=0,b=1)=>min(b,max(a,x)),mix=(a,b,t)=>a+(b-a)*t,smooth=(a,b,x)=>{x=clamp((x-a)/(b-a));return x*x*(3-2*x)};
const glyphs=await fetch('../../engine/digits.json').then(r=>r.json());await document.fonts.load('900 40px Rubik');
const R=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});R.toneMapping=T.NeutralToneMapping;document.getElementById('stage').append(R.domElement);
const tex=(u,c)=>new T.TextureLoader().loadAsync('art/'+u+'.webp').then(t=>{if(c)t.colorSpace=T.SRGBColorSpace;t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=8;return t});
const PART=['body','head','arm','hammer','hand','axe'],TX={};await Promise.all(PART.map(async n=>{TX[n]=[await tex(n,1),await tex(n+'_n')]}));
const F=new T.Scene(),cam=new T.PerspectiveCamera(2*Math.atan(225/1100)*180/PI,1,300,2000);cam.position.z=1100;

/* ---------- light: a cool studio plus up to three lightning lights that really shade the armour ---------- */
const U={uP:{value:[0,1,2].map(()=>new T.Vector3())},uC:{value:[0,1,2].map(()=>new T.Color(0))},uLit:{value:1},uAod:{value:0},uFade:{value:new T.Vector2(-58,-94)}};
const GL=`uniform vec3 uP[3];uniform vec3 uC[3];uniform float uLit,uAod;uniform vec2 uFade;varying vec3 wp;
vec3 shade(vec3 al,vec3 n,float metal){
 vec3 V=vec3(0.,0.,1.);float k=max(dot(n,normalize(vec3(-.55,.62,.62))),0.),k2=max(dot(n,normalize(vec3(.8,.25,.3))),0.);
 vec3 c=al*(vec3(.20,.235,.31)+vec3(1.06,1.02,.98)*k*.92+vec3(.20,.42,.80)*k2*.55);
 float rim=pow(clamp(1.-n.z,0.,1.),2.2);c+=rim*vec3(.10,.26,.55)*(.35+.65*max(n.y*.5+.5,0.));
 c+=metal*pow(max(dot(n,normalize(vec3(-.5,.62,1.1))),0.),26.)*vec3(.5,.55,.62)*al*2.;
 for(int i=0;i<3;i++){vec3 L=uP[i]-wp;float d=length(L);L/=d;float a=1./(1.+d*d/6400.);float q=max(dot(n,L),0.);
  c+=uC[i]*a*(al*1.5*q+al*.16+metal*pow(max(dot(n,normalize(L+V)),0.),18.)*.7*(al+.15)+rim*.12);}
 return c*uLit;}
float fade(){return smoothstep(uFade.y,uFade.x,wp.y);}`;
const VS=`varying vec2 vu;varying vec3 wp;varying mat2 rt;void main(){vu=uv;vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;mat2 m=mat2(modelMatrix);rt=m/sqrt(abs(determinant(m)));gl_Position=projectionMatrix*viewMatrix*w;}`;
let order=10;
function layer(n,w,h,metal){const m=new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:{...U,map:{value:TX[n][0]},nm:{value:TX[n][1]},uM:{value:metal},uDk:{value:0},uOn:{value:0},uTint:{value:new T.Color('#4d8dff')}},vertexShader:VS,
 fragmentShader:`uniform sampler2D map,nm;uniform float uM,uOn,uDk;uniform vec3 uTint;varying vec2 vu;varying mat2 rt;${GL}
 void main(){vec4 t=texture2D(map,vu);if(uM>1.5){vec2 q=(vu-vec2(.508,.006))*vec2(235.,475.);t.a*=q.y<9.?smoothstep(9.,7.5,length(vec2(q.x*1.05,min(q.y-9.,0.)))):1.;}if(t.a<.004)discard;vec3 n=texture2D(nm,vu).xyz*2.-1.;n.xy=rt*n.xy;n=normalize(n);
  float lum=dot(t.rgb,vec3(.3,.6,.1)),grey=1.-smoothstep(.02,.16,abs(t.r-t.b));
  vec3 al=t.rgb*mix(vec3(1.),vec3(.90,.97,1.10),grey);al=mix(al,al*al*1.9,.34);
  float pur=clamp((t.b-t.g)*7.,0.,1.);
  if(uDk>.5){vec2 q=vec2(vu.x*310.+150.,440.-vu.y*440.);float k=0.;vec4 D[4];D[0]=vec4(329.,263.,12.6,1.);D[1]=vec4(385.,262.,12.,.50);D[2]=vec4(332.3,200.5,13.6,1.);D[3]=vec4(386.5,200.,13.5,.48);
   for(int i=0;i<4;i++){vec2 e=(q-D[i].xy)/vec2(D[i].z*D[i].w,D[i].z);k=max(k,smoothstep(1.06,.94,length(e)));}al=mix(al,al*vec3(.16,.20,.30),k);}
  vec3 c=shade(al,n,min(uM,1.)*grey*smoothstep(.10,.35,lum));
  c+=uOn*uTint*(pur*2.4+grey*pow(lum,2.)*.5+pow(1.-n.z,2.)*1.4);
  float e=pow(clamp(1.-n.z,0.,1.),1.35)*(.35+.65*smoothstep(-.5,.5,n.y-n.x*.5));
  vec3 a=vec3(.30,.47,.72)*smoothstep(.10,.60,e)*.75+uOn*uTint*(pur+smoothstep(.30,.75,lum)*.20);
  gl_FragColor=vec4(mix(c,a,uAod),t.a*fade());}`});
 const o=new T.Mesh(new T.PlaneGeometry(w,h),m);o.renderOrder=order++;return o}

/* ---------- the figure, in photo pixels around his breastbone ---------- */
const at=(x,y)=>[x-345,140-y],hero=new T.Group(),armG=new T.Group(),handG=new T.Group(),hamG=new T.Group(),axeG=new T.Group();F.add(hero);
const SH=at(268,146),WR=at(243,330),GRIP=at(233,345);
/* cape: a cloth surface, worked out again for every picture */
const NU=150,NV=90,cg=new T.PlaneGeometry(1,1,NU,NV),cape=new T.Mesh(cg,new T.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,uniforms:{...U},vertexShader:VS.replace('void main(){','varying vec3 vn;void main(){vn=normal;'),
 fragmentShader:`varying vec2 vu;varying mat2 rt;varying vec3 vn;${GL}
 void main(){vec3 n=normalize(vn);float w=sin(vu.x*900.)*sin(vu.y*760.);vec3 al=vec3(.40,.004,.012)*(1.+.05*w);
  float deep=smoothstep(-.1,1.,n.z);vec3 c=shade(al,n,0.)*mix(.12,1.,pow(deep,1.5))*1.15;
  float e=smoothstep(.0,.03,vu.x)*smoothstep(1.,.97,vu.x);
  vec3 a=vec3(.40,.008,.02)*smoothstep(.30,.9,1.-n.z)*smoothstep(-60.,70.,wp.y)*.5;
  gl_FragColor=vec4(mix(c,a,uAod),e*fade());}`}));cape.renderOrder=2;cape.frustumCulled=false;hero.add(cape);
function cloth(ph,wind){const p=cg.attributes.position,nn=cg.attributes.normal,X=[],Y=[],Zz=[];
 for(let j=0;j<=NV;j++){const v=j/NV;for(let i=0;i<=NU;i++){const u=i/NU*2-1,a=u<0?1.0:1.28;
   const w=mix(68,172+24*wind,v**.78)*a,fo=u*15+sin(v*2.6-ph)*.9*v+u*u*2.2+.5*sin(u*6.3);
   X.push(-28+u*w+v*(14+34*wind)+ (7+11*wind)*sin(v*4.2-ph+u*1.3)*v**1.2+3.2*v*sin(fo+1.1));
   Y.push(34-15*abs(u)**3.2-v*(330-34*abs(u)*wind)+9*v*sin(ph+u*2.4)*wind);
   Zz.push((2.4+21*v**.75)*(cos(fo)+.28*cos(fo*2.3+1.7+v))*(.72+.28*sin(u*4.1+1.))+14*v*sin(v*4-ph+u*2)-26*u*u)}}
 const W=NU+1;for(let j=0;j<=NV;j++)for(let i=0;i<=NU;i++){const k=j*W+i,a=j*W+max(0,i-1),b=j*W+min(NU,i+1),c=max(0,j-1)*W+i,d=min(NV,j+1)*W+i;
  const ux=X[b]-X[a],uy=Y[b]-Y[a],uz=Zz[b]-Zz[a],vx=X[c]-X[d],vy=Y[c]-Y[d],vz=Zz[c]-Zz[d];let x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx,l=hypot(x,y,z)*(z<0?-1:1)||1;
  p.setXYZ(k,X[k],Y[k],0);nn.setXYZ(k,x/l,y/l,z/l)}p.needsUpdate=nn.needsUpdate=true}
const C0=at(305,220),place=(o,g,px,py)=>{o.position.set(C0[0]-px,C0[1]-py,0);g.add(o);return o};
const bodyM=layer('body',310,440,.9);bodyM.material.uniforms.uDk.value=1;const body=place(bodyM,hero,0,0),head=new T.Group(),NK=at(330,95);head.position.set(...NK,0);hero.add(head);place(layer('head',310,440,0),head,...NK);
hero.add(armG);armG.position.set(...SH,0);const arm=place(layer('arm',310,440,.9),armG,...SH);
handG.position.set(WR[0]-SH[0],WR[1]-SH[1],0);armG.add(handG);
handG.add(hamG,axeG);hamG.position.set(GRIP[0]-WR[0],GRIP[1]-WR[1],0);axeG.position.copy(hamG.position);
const ham=place(layer('hammer',310,440,1),hamG,...GRIP),axe=layer('axe',256*.92,516*.92,2);axe.position.set(-2,-.10*516,0);axeG.add(axe);
const hand=place(layer('hand',310,440,0),handG,...WR);

/* ---------- storm cloud ---------- */
const sky=new T.Mesh(new T.PlaneGeometry(470,470),new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{uLit:U.uLit,t:{value:0},g:{value:[0,1].map(()=>new T.Vector3())}},vertexShader:'varying vec2 p;void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec2 p;uniform float t,uLit;uniform vec3 g[2];
 float h(vec2 q){q=fract(q*vec2(123.34,456.21));q+=dot(q,q+45.32);return fract(q.x*q.y);}
 float ns(vec2 q){vec2 i=floor(q),f=fract(q);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
 float fb(vec2 q){float s=0.,a=.5;for(int i=0;i<6;i++){s+=a*ns(q);q=mat2(1.6,1.2,-1.2,1.6)*q;a*=.5;}return s;}
 void main(){vec2 q=p/95.+vec2(t*.03,0.);vec2 w=vec2(fb(q+3.1),fb(q*1.1-7.7));float d=fb(q+1.7*w),e=fb(q+1.7*w+vec2(.05,-.09));
  float relief=clamp((d-e)*5.+.5,0.,1.);float r=length((p-vec2(0.,42.))*vec2(1.,1.06));float v=smoothstep(206.,40.,r);v*=v;
  float body=smoothstep(.28,.78,d);
  vec3 c=mix(vec3(.008,.014,.034),vec3(.155,.235,.42),body*relief*1.25+body*.12)*1.35;
  for(int i=0;i<2;i++){float l=length(p-g[i].xy);c+=g[i].z*vec3(.16,.34,.85)*exp(-l*l/5200.)*(.25+1.6*body*relief);}
  gl_FragColor=vec4(c*v*uLit,1.);}`}));sky.renderOrder=0;F.add(sky);

/* ---------- lightning: drawn fresh from a seed, so it can flicker ---------- */
function rng(s){return()=>{s=s*1664525+1013904223>>>0;return s/4294967296}}
function jag(r,a,b,rough){let p=[a,b];for(let n=0;n<7;n++){const q=[p[0]];for(let i=1;i<p.length;i++){const[x,y]=p[i-1],[X,Y]=p[i],l=hypot(X-x,Y-y),o=(r()-.5)*l*rough;q.push([(x+X)/2-(Y-y)/l*o,(y+Y)/2+(X-x)/l*o],[X,Y])}p=q}return p}
class Bolt{constructor(ord){const c=document.createElement('canvas');c.width=c.height=900;this.x=c.getContext('2d');this.t=new T.CanvasTexture(c);this.t.colorSpace=T.SRGBColorSpace;
  this.m=new T.Mesh(new T.PlaneGeometry(450,450),new T.MeshBasicMaterial({map:this.t,transparent:true,blending:T.AdditiveBlending,depthTest:false,depthWrite:false}));this.m.renderOrder=ord;F.add(this.m);this.key=''}
 draw(key,fn){if(key===this.key)return;this.key=key;const x=this.x;x.setTransform(1,0,0,1,0,0);x.globalCompositeOperation='source-over';x.fillStyle='#000';x.fillRect(0,0,900,900);x.setTransform(2,0,0,-2,450,450);x.globalCompositeOperation='lighter';x.lineCap=x.lineJoin='round';fn(this);x.filter='none';this.t.needsUpdate=true}
 line(p,w,k=1,taper=1){const x=this.x,n=p.length;for(const[b,lw,c]of this.gold?[[9,7,`rgba(255,120,8,${.50*k})`],[3.2,3.2,`rgba(255,172,40,${.85*k})`],[.5,1.1,`rgba(255,246,214,${k})`]]:[[9,7,`rgba(28,84,255,${.55*k})`],[3.2,3.2,`rgba(70,150,255,${.8*k})`],[.5,1.05,`rgba(226,241,255,${k})`]]){x.filter=`blur(${b}px)`;x.strokeStyle=c;
   const S=4;for(let s=0;s<S;s++){x.lineWidth=w*lw*mix(1,1-taper*.75,s/S);x.beginPath();for(let i=floor(n*s/S);i<=min(n-1,floor(n*(s+1)/S));i++)i===floor(n*s/S)?x.moveTo(...p[i]):x.lineTo(...p[i]);x.stroke()}}}
 fork(seed,a,b,w,o={}){this.gold=!!o.gold;const r=rng(seed),p=jag(r,a,b,o.rough??.36),L=hypot(b[0]-a[0],b[1]-a[1]);this.line(p,w,1,o.taper??.5);
  for(let i=0;i<(o.br??5);i++){const k=floor((.1+.75*r())*p.length),d=Math.atan2(b[1]-a[1],b[0]-a[0])+(r()<.5?-1:1)*(.35+.6*r()),l=L*(.16+.26*r()),e=[p[k][0]+cos(d)*l,p[k][1]+sin(d)*l],q=jag(r,p[k],e,.4);this.line(q,w*.42,.75);
   if(r()<.6){const m=q[floor(q.length*.5)],d2=d+(r()-.5)*1.4;this.line(jag(r,m,[m[0]+cos(d2)*l*.5,m[1]+sin(d2)*l*.5],.4),w*.25,.6)}}this.gold=false}
 blob([X,Y],rad,k){const x=this.x,g=x.createRadialGradient(X,Y,0,X,Y,rad);x.filter='none';g.addColorStop(0,`rgba(235,246,255,${k})`);g.addColorStop(.16,`rgba(120,185,255,${.75*k})`);g.addColorStop(.45,`rgba(35,90,255,${.26*k})`);g.addColorStop(1,'rgba(0,0,0,0)');x.fillStyle=g;x.fillRect(X-rad,Y-rad,2*rad,2*rad)}}
const far=new Bolt(1),near=new Bolt(60),glow=new Bolt(61),dig=new Bolt(90);

/* ---------- steel numbers ---------- */
const pm=new T.PMREMGenerator(R),env=(()=>{const s=new T.Scene();s.background=new T.Color('#10141d');for(const[x,y,z,w,h,c,k]of[[0,6,3,8,2.4,'#f4f8ff',6],[-6,1,2,2,6,'#dfeaff',3],[6,0,1,1.6,6,'#4f9dff',4],[0,-5,3,7,2,'#2b62d8',1.6],[0,1.2,7,9,.7,'#fff',2.4]]){const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k),side:T.DoubleSide}));m.position.set(x,y,z);m.lookAt(0,0,0);s.add(m)}return pm.fromScene(s,.03).texture})();F.environment=env;
const DH=78,DTOP=-75,DY=DTOP-DH/2,clock=new T.Group();F.add(clock);const key=new T.DirectionalLight('#fff',1.5);key.position.set(-130,330,420);F.add(key,new T.HemisphereLight('#fff','#28407a',.8));
const mNum=new T.MeshPhysicalMaterial({color:'#e9eff8',emissive:'#dfeaff',emissiveIntensity:.17,metalness:.25,roughness:.32,clearcoat:.5,envMapIntensity:.7}),mSide=new T.MeshPhysicalMaterial({color:'#2d5fae',metalness:.55,roughness:.3,envMapIntensity:1.1});
for(const m of[mNum])m.onBeforeCompile=q=>{q.vertexShader=q.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 lp;').replace('#include <begin_vertex>','#include <begin_vertex>\nlp=position;');
 q.fragmentShader=q.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 lp;').replace('#include <map_fragment>',`float gy=lp.y/78.+.5,br=fract(sin(floor(lp.y*9.)*91.7)*437.);
 diffuseColor.rgb*=mix(vec3(.50,.62,.84),vec3(1.06),smoothstep(-.05,.42,gy))*mix(.74,1.,smoothstep(.50,.56,gy)+smoothstep(.50,.30,gy))*(.965+.05*br);`).replace('#include <emissivemap_fragment>','totalEmissiveRadiance*=diffuseColor.rgb*diffuseColor.rgb;')};
const gc={},glyph=ch=>gc[ch]??=(()=>{const g=glyphs[ch],v=p=>new T.Vector2(p[0]*DH,p[1]*DH),sh=g.o.map((c,i)=>{const s=new T.Shape(c.map(v));if(!i)s.holes=g.h.map(h=>new T.Path(h.map(v)));return s});
 const e=new T.ExtrudeGeometry(sh,{depth:30,bevelEnabled:true,bevelThickness:5,bevelSize:3,bevelOffset:-3,bevelSegments:4,curveSegments:8});e.translate(-g.w*DH/2,-DH/2,-17);return e})();
const adv=ch=>glyphs[ch].w*DH*.965,lay=s=>{const w=[...s].map(adv);let x=-w.reduce((a,b)=>a+b,0)/2;return w.map(a=>(x+=a)-a/2)};
function setTime(s){clock.clear();const X=lay(s);[...s].forEach((c,i)=>{const m=new T.Mesh(glyph(c),[mNum,mSide]);m.position.set(X[i],DY,0);m.renderOrder=80;clock.add(m)})}
const ac=document.createElement('canvas');ac.width=ac.height=1024;const ax=ac.getContext('2d'),at_=new T.CanvasTexture(ac);at_.colorSpace=T.SRGBColorSpace;ax.scale(1024/450,1024/450);ax.translate(225,225);
const aod=new T.Mesh(new T.PlaneGeometry(450,450),new T.MeshBasicMaterial({map:at_,transparent:true,depthTest:false}));aod.renderOrder=99;F.add(aod);
function drawAod(str){ax.clearRect(-225,-225,450,450);ax.strokeStyle='#cfdcf0';ax.lineWidth=1.7;ax.lineJoin='round';const X=lay(str);[...str].forEach((ch,i)=>{const g=glyphs[ch];for(const c of[...g.o,...g.h]){ax.beginPath();c.forEach(([a,b],j)=>{const x=X[i]+(a-g.w/2)*DH,y=-(DY-DH/2+b*DH);j?ax.lineTo(x,y):ax.moveTo(x,y)});ax.closePath();ax.stroke()}});at_.needsUpdate=true}

/* ---------- what happens when: everything is a plain function of time ---------- */
const REST={s:.68,x:14,y:109,raise:0,arm:0,wind:.35,ph:0,hx:0,hy:0,hr:0,hs:1,free:0,eye:0,disc:0,axeOn:0,hamOn:0,sky:0,arcs:0,strike:0,flash:0,ring:0,num:0,farL:0,farR:0,nod:0,throwing:0};
const P={...REST};let cur=null,tc=0,t=0;
const DISC=[[329,263],[385,262],[332,200],[386,200]],EYES=[[343,56],[361.4,57.4]];
const bell=(x,a,b,c)=>smooth(a,b,x)*(1-smooth(b,c,x)),flick=(s,f=17)=>.72+.28*sin(floor(s*f)*12.9898*43.7);
const ACT={
 throw(s){P.disc=4.6;const g=smooth(.0,.16,s)*(1-smooth(.16,.30,s));P.arm=-.30*g+.42*bell(s,.16,.30,.62)-.10*bell(s,1.24,1.36,1.6);P.nod=.02*bell(s,.1,.3,.6);
  if(s>.24&&s<1.30){const k=(s-.24)/1.06,a=k*2*PI;P.throwing=1;const out=sin(k*PI);P.hx=mix(0,70,out)+70*sin(a)*.9;P.hy=out*100+34*sin(a*2)*.6;P.hs=1+1.35*out**1.5;P.hr=-k*6*PI;P.hamOn=.2+.35*out;P.arcs=.5}
  P.eye=bell(s,.1,.5,1.5)*.5;P.ring=s>1.30?clamp((s-1.30)/.34):0;P.glowH=bell(s,1.24,1.32,1.62);P.sky=.6*bell(s,1.24,1.34,1.7)+.25*bell(s,.2,.5,1)},
 axe(s){const on=s>.16&&s<1.88;P.disc=4.6;P.flash=max(bell(s,.02,.15,.44),.75*bell(s,1.74,1.88,2.1));P.sky=1.2*bell(s,0,.16,2);if(on){rise(s-.16)}P.wind=mix(.35,.8,bell(s,.1,.5,2.05))},
 storm(s){P.eye=smooth(.05,.35,s)*(1-smooth(1.45,1.85,s));P.disc=4.6;P.sky=1.15*bell(s,.1,.9,1.85);P.arcs=bell(s,.25,.7,1.6);P.hamOn=.9*bell(s,.3,.85,1.7);P.ring=s>.86?clamp((s-.86)/.5):0;P.farL=s>.84&&s<1.15?flick(s):0;P.farR=s>1.02&&s<1.36?flick(s+3):0;P.wind=mix(.35,.62,bell(s,.1,.8,1.85));P.glowH=.8*bell(s,.7,.9,1.5);P.nod=-.03*bell(s,.1,.5,1.6)}};
function rise(s){Object.assign(P,{s:.52,x:44,y:26+4*exp(-s*7)*sin(s*26),raise:1,eye:1,disc:4.6,axeOn:1,hamOn:0,sky:1.2});P.strike=s<.55?flick(s,15):0;P.arcs=1}
const wp=(o,x,y)=>{const v=new T.Vector3(x,y,0);o.localToWorld(v);return[v.x,v.y]};
const src=(x,y)=>wp(hero,...at(x,y));
function pose(){
 const k=P.raise;hero.position.set(P.x,P.y,0);hero.scale.setScalar(P.s);cloth(P.ph,P.wind);head.rotation.z=P.nod+(k?.06:0);
 armG.scale.x=k?-1:1;armG.rotation.z=k?-2.72:P.arm;handG.rotation.z=k?.10:0;hamG.visible=!k;axeG.visible=!!k;axeG.rotation.z=k?PI+.0:0;
 if(k){const w=armG.rotation.z;axeG.rotation.z=w-.10+ -.02}
 hamG.position.set(GRIP[0]-WR[0]+P.hx/P.s,GRIP[1]-WR[1]+P.hy/P.s,0);hamG.rotation.z=P.hr;hamG.scale.setScalar(P.hs);ham.renderOrder=P.throwing?50:15;
 hero.updateMatrixWorld(true);
 const HH=wp(hamG,...[at(300,392)].map(a=>[a[0]-GRIP[0],a[1]-GRIP[1]])[0]),AX=wp(axeG,-6,.27*516),sd=floor(t*15)+1;
 ham.material.uniforms.uOn.value=P.hamOn;axe.material.uniforms.uOn.value=P.axeOn*(.22+.12*flick(t,15));
 sky.material.uniforms.t.value=P.skyT??0;const g=sky.material.uniforms.g.value,f=P.sky*(.75+.25*flick(t));g[0].set(k?AX[0]-20:-70,k?120:110,f);g[1].set(95,70,f*.7);
 far.m.visible=P.farL+P.farR>0;if(far.m.visible)far.draw(`f${P.farL>0}${P.farR>0}`,b=>{if(P.farL>0)b.fork(11,[-92,208],[-150,82],1.15,{br:5});if(P.farR>0)b.fork(29,[86,210],[156,78],1.15,{br:5,gold:1})});far.m.material.opacity=max(P.farL,P.farR);
 const a=P.arcs>.02,s=P.strike>0;near.m.visible=a||s;near.m.material.opacity=s?1:min(1,P.arcs*1.2);
 if(near.m.visible)near.draw(`n${sd}${s}${k}${P.throwing}`,b=>{const r=rng(sd*77+5);
  if(k){if(s){b.fork(sd%3*31+7,[AX[0]-26,232],[AX[0]-4,AX[1]+10],2.5,{br:6,rough:.30,taper:.1});b.fork(sd%3*17+90,[AX[0]+64,222],[AX[0]+6,AX[1]+4],1.9,{br:5,rough:.32,taper:.2,gold:1})}
    for(let i=0;i<6;i++){const q=r()*6.28,l=28+38*r();b.fork(sd*9+i,AX,[AX[0]+cos(q)*l,AX[1]+sin(q)*l],.66,{br:1,rough:.5,gold:i%2})}
    const S=src(268,146);b.fork(sd*5+1,[AX[0]+4,AX[1]-40],[S[0]+20,S[1]-8],.55,{br:2,rough:.45});b.fork(sd*6+2,[AX[0]+2,AX[1]-60],[S[0]-6,S[1]+4],.5,{br:2,rough:.5,gold:1})}
  else if(P.throwing)for(let i=0;i<4;i++){const q=r()*6.28,l=(20+26*r())*P.hs**.7;b.fork(sd*9+i,HH,[HH[0]+cos(q)*l,HH[1]+sin(q)*l],.7,{br:1,rough:.5,gold:i%2})}
  else{for(let i=0;i<(P.hamOnly?5:3);i++){const q=r()*6.28,l=20+20*r();b.fork(sd*9+i,HH,[HH[0]+cos(q)*l,HH[1]+sin(q)*l],.6,{br:1,rough:.5,gold:i%2})}
    const c=[[243,330],[250,200],[300,130],[330,200],[420,260],[360,270]],i=floor(r()*5),A=src(...c[i]),B=src(...c[i+1]);b.fork(sd*3,A,B,.7,{br:2,rough:.5});const j=(i+2)%5;b.fork(sd*4,src(...c[j]),src(...c[j+1]),.6,{br:1,rough:.5,gold:1})}});
 glow.m.material.opacity=1;const rg=P.ring,ctr=P.ringAt??(cur==='throw'?HH:src(345,200));
 glow.draw(['g',P.eye,P.disc,P.glowH,P.ring,P.axeOn,k,HH,sd,P.discOnly].join(),b=>{const x=b.x;
  if(P.eye>.01)for(const e of EYES){const q=src(...e);q[1]+=k?0:0;b.blob(q,19*P.s/.68,.95*P.eye);x.filter='blur(.6px)';x.fillStyle=`rgba(235,247,255,${P.eye})`;x.beginPath();x.ellipse(q[0],q[1],3.9*P.s/.68,1.9*P.s/.68,-.12,0,7);x.fill();x.filter='none'}
  DISC.forEach((d,i)=>{const v=P.discOnly!=null?(P.discOnly===i?1:0):clamp(P.disc-i);if(v>.01){const q=src(...d),w=i%2?.52:1,r=12.4*P.s;x.filter='blur(1px)';x.fillStyle=`rgba(64,150,255,${.50*v})`;x.beginPath();x.ellipse(q[0],q[1],r*w,r,0,0,7);x.fill();x.strokeStyle=`rgba(190,226,255,${.85*v})`;x.lineWidth=1.3;x.beginPath();x.ellipse(q[0],q[1],r*w,r,0,0,7);x.stroke();x.filter='none';b.blob(q,24*P.s/.68,.34*v)}});
  if(P.glowH>.01)b.blob(HH,70,P.glowH);if(k)b.blob(AX,78,.55);
  if(rg>0&&rg<1){const r=18+rg*190;x.filter='blur(2.5px)';x.strokeStyle=`rgba(90,165,255,${.9*(1-rg)})`;x.lineWidth=9*(1-rg)+1;x.beginPath();x.arc(ctr[0],ctr[1],r,0,7);x.stroke();x.filter='blur(.6px)';x.strokeStyle=`rgba(230,243,255,${(1-rg)})`;x.lineWidth=2;x.stroke();x.filter='blur(1.2px)';x.strokeStyle=`rgba(255,176,56,${.9*(1-rg)})`;x.lineWidth=3*(1-rg)+1;x.beginPath();x.arc(ctr[0],ctr[1],r*.82,0,7);x.stroke();x.filter='none'}
  if(P.flash>.01){const c=k?AX:[0,90],gr=x.createRadialGradient(...c,0,...c,k?150:190);gr.addColorStop(0,`rgba(225,240,255,${P.flash})`);gr.addColorStop(.35,`rgba(110,170,255,${.75*P.flash})`);gr.addColorStop(.7,`rgba(40,90,210,${.25*P.flash})`);gr.addColorStop(1,'rgba(0,0,0,0)');x.fillStyle=gr;x.fillRect(-225,-225,450,450)}});
 dig.m.visible=P.num>0;if(P.num>0)dig.draw('d'+P.num,b=>{const X=[-150,-88,-30,30,92,152];for(let i=0;i<5;i++)b.fork(300+i*7,[X[i],DY+(i%2?30:-26)],[X[i+1],DY+(i%2?-24:30)],.75,{br:3,rough:.5,gold:i%2})});
 const L=U.uP.value,C=U.uC.value,fl=.8+.2*flick(t);if(k){L[0].set(AX[0]-10,AX[1]+20,90);C[0].set('#8fc2ff').multiplyScalar((s?4.6:2.6)*fl)}else{L[0].set(HH[0],HH[1],95);C[0].set('#7db6ff').multiplyScalar(2.6*max(P.hamOn*.6,P.glowH||0)*fl)}
 L[1].set(-130,120,60);C[1].set('#6ea8ff').multiplyScalar(2.6*(P.farL+P.flash));L[2].set(140,110,60);C[2].set('#ffab40').multiplyScalar(2.6*P.farR+1.6*P.flash+(k?1.5*(s?1:.6)*fl:0));if(k)L[2].set(AX[0]+60,AX[1]-10,80);
}
function frame(){if(cur){Object.assign(P,REST,{glowH:0,discOnly:null,skyT:0});const d=CL[cur].dur-.06,s=min(tc,d);P.ph=2*PI*smooth(0,d,s)*(cur==='axe'?2:1);ACT[cur](s)}pose()}
const CL={tap1:{act:'throw',dur:1.8},tap2:{act:'axe',dur:2.2},tap3:{act:'storm',dur:2}};for(const n in CL){CL[CL[n].act]=CL[n]}
let late=false;function advance(dt){t+=dt;if(cur)tc+=dt;late=true}
const reset=()=>{cur=null;tc=0;t=0;Object.assign(P,REST,{glowH:0,discOnly:null,skyT:0,ringAt:null});U.uLit.value=1;U.uAod.value=0;U.uFade.value.set(-58,-94);aod.visible=false;pose()};

/* ---------- recording for the watch: see engine/record.js ---------- */
const RT=new T.WebGLRenderTarget(1024,1024,{type:T.HalfFloatType,samples:4,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter}),qs=new T.Scene(),qc=new T.OrthographicCamera(-1,1,1,-1,0,1);qs.add(new T.Mesh(new T.PlaneGeometry(2,2),new T.MeshBasicMaterial({map:RT.texture})));
const fx=[far.m,near.m,glow.m],layers={bg:[sky],figure:[hero],fx,clock:[clock],aod:[aod],dig:[dig.m]},all=Object.values(layers).flat(),mask=(o,v)=>o.traverse(c=>c.layers.mask=v);
const face=window.face={advance,draw(){},reset,settle(){},rec:{size(n){R.setPixelRatio(1);R.setSize(n,n,false)},amb(){},
  show(n){if(late){late=false;frame()}all.forEach(o=>mask(o,0));n.forEach(k=>layers[k].forEach(o=>mask(o,1)))},only(a,not=[]){all.forEach(o=>mask(o,0));a.forEach(o=>mask(o,1));not.forEach(o=>mask(o,0))},
  shot(clear='#000',type='image/jpeg'){R.setClearColor(clear,1);const tm=R.toneMapping;R.toneMapping=T.NoToneMapping;R.setRenderTarget(RT);R.clear();R.render(F,cam);R.setRenderTarget(null);R.toneMapping=tm;R.render(qs,qc);return R.domElement.toDataURL(type,.97)}},
 main:['bg','figure','fx'],advances:()=>Object.fromEntries([...'0123456789:'].map(c=>[c,adv(c)])),
 glyph(c,o){if(o){drawAod(c);aod.visible=true}else{aod.visible=false;setTime(c)}},
 aodShot(){reset();U.uAod.value=1;Object.assign(P,{eye:.8,hamOn:.55,disc:0});pose();face.rec.show(['figure','fx']);return face.rec.shot('#000','image/png')}};
face.clips=Object.fromEntries(['tap1','tap2','tap3'].map(n=>[n,{dur:CL[n].dur,run(){cur=CL[n].act;tc=0}}]));
const still=(set,objs,not)=>()=>{reset();Object.assign(P,set);t=set.t??0;pose();face.rec.only(typeof objs==='function'?objs():objs,not)};
const up=(s,set={})=>{return()=>{reset();t=s;Object.assign(P,{wind:1,ph:1.2});rise(s);Object.assign(P,set);pose()}};
face.sprites={bg:still({sky:.25},[sky]),cape:still({},[cape]),body:still({},[hero],[cape,ham,axe,hand]),hammer:still({},[ham]),hand:still({},[hand]),
 raise(){up(.2)();face.rec.only([hero])},fx_strike(){up(.2)();face.rec.only([near.m,glow.m])},fx_axe1(){up(1.1)();face.rec.only([near.m,glow.m])},fx_axe2(){up(1.5)();face.rec.only([near.m,glow.m])},
 fx_farl:still({farL:1},[far.m]),fx_farr:still({farR:1},[far.m]),fx_eyes:still({eye:1,arcs:1,glowH:.55,t:2.3},[near.m,glow.m]),fx_num:still({num:1},[dig.m]),
 ...Object.fromEntries(DISC.map((d,i)=>['fx_d'+(i+1),still({discOnly:i},[glow.m])])),
 fx_spark(){reset();glow.draw('spark',b=>{b.blob([0,211],15,1)});face.rec.only([glow.m])}};
setTime('10:08');drawAod('10:08');reset();

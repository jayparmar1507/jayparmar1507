import * as T from 'three';
const $=i=>document.getElementById(i), stage=$('stage');
const {PI,sin,cos,abs,min,max,exp,random:rnd}=Math, clamp=(x,a,b)=>min(b,max(a,x)), mix=(a,b,t)=>a+(b-a)*t;
const ease=t=>t<.5?4*t*t*t:1-(-2*t+2)**3/2, back=t=>1+2.4*(t-1)**3+1.4*(t-1)**2;
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches, cap=/cap/.test(location.hash);
const [model,glyphs]=await Promise.all(['art/model.json','../../engine/digits.json'].map(u=>fetch(u).then(r=>r.json())));
await Promise.all(['900 40px Rubik','700 40px Saira','500 40px Saira'].map(f=>document.fonts.load(f)));

const R=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:cap});
R.toneMapping=T.NeutralToneMapping;R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;stage.append(R.domElement);
const pm=new T.PMREMGenerator(R);
function studio(base,boxes){const s=new T.Scene();s.background=new T.Color(base);
  for(const[x,y,z,w,h,c,k]of boxes){const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k),side:T.DoubleSide}));m.position.set(x,y,z);m.lookAt(0,0,0);s.add(m)}
  return pm.fromScene(s,.03).texture}
const names=['dHeadF','dHeadB','dBody','dArmL','dArmR','dFootL','dFootR','iHeadF','iHeadB','iBody','iArmL','iArmR'],tx_={};
await Promise.all(names.map(n=>new T.TextureLoader().loadAsync('art/'+n+'.webp').then(t=>{t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;tx_[n]=t})));
const geo=d=>{const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(d.p,3));g.setAttribute('normal',new T.Float32BufferAttribute(d.n,3));g.setAttribute('uv',new T.Float32BufferAttribute(d.u,2));g.setIndex(d.i);return g};
const flip=g=>{const f=g.clone(),p=f.attributes.position,n=f.attributes.normal,i=f.index.array;for(let k=0;k<p.count;k++){p.setZ(k,-p.getZ(k)*.8);n.setZ(k,-n.getZ(k))}for(let k=0;k<i.length;k+=3){const a=i[k];i[k]=i[k+1];i[k+1]=a}return f};

/* ---------- the arena: 450 units across, like the real screen ---------- */
const F=new T.Scene(),cam=new T.PerspectiveCamera(2*Math.atan(225/1100)*180/PI,1,300,2200);
F.environment=studio('#15151a',[[0,6,3,7,3,'#fff',5],[-6,1,2,2,6,'#ffd6cc',3],[6,0,1,2,6,'#cfe4ff',3.2],[0,-5,3,6,2,'#ff5a48',.6]]);
const key=new T.DirectionalLight('#fff',1.6);key.position.set(-60,360,440);key.castShadow=true;key.shadow.mapSize.set(1024,1024);
Object.assign(key.shadow.camera,{left:-230,right:230,top:230,bottom:-230,near:50,far:1100});key.shadow.bias=-.0012;key.shadow.normalBias=1.2;key.shadow.radius=5;
const rimL=new T.DirectionalLight('#ff6a55',3),rimR=new T.DirectionalLight('#7fc0ff',3.4),fill=new T.HemisphereLight('#fff','#4a3340',.8);
rimL.position.set(-320,130,-200);rimR.position.set(320,150,-190);
const blue=new T.PointLight('#7fdcff',0,520,.6),hot=new T.PointLight('#ffc46a',0,420,.6);
F.add(key,rimL,rimR,fill,blue,hot);
const lights=[[key,1.6],[rimL,3],[rimR,3.4],[fill,.8]];

const vinyl=(map,o={})=>new T.MeshPhysicalMaterial({map,roughness:.44,clearcoat:.45,clearcoatRoughness:.28,envMapIntensity:.55,...o});
const mesh=(g,m,c=true)=>{const o=new T.Mesh(g,m);o.castShadow=c;o.receiveShadow=true;return o};
const cut={transparent:true,alphaTest:.04};
const solid=(n,o={})=>{const g=new T.Group(),a=geo(model[n]),m=vinyl(tx_[n],{...cut,...o});g.add(mesh(flip(a),m),mesh(a,m));return g};

/* eyes are drawn in the shader so they can change shape and glow */
const EYE={uL:{value:[-75,0,0,75,0,0]},uR:{value:[-75,0,0,75,0,0]},uGlow:{value:.45},uBig:{value:1}};
const dFace=vinyl(tx_.dHeadF);
dFace.onBeforeCompile=s=>{Object.assign(s.uniforms,EYE);
 s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
 uniform float uL[6];uniform float uR[6];uniform float uGlow;uniform float uBig;
 float eyeD(vec2 p,float ang,float e[6],float s){float c=cos(ang),n=sin(ang);vec2 q=vec2(c*p.x+n*p.y,-n*p.x+c*p.y);vec2 r=vec2(71.,46.)*uBig;
   float l=length(q/r);float f=(1.-l)*l/max(length(q/(r*r)),1e-4);float x=p.x*s;
   float a=min(p.y-(e[0]+e[1]*x+e[2]*x*x),(e[3]+e[4]*x+e[2]*x*x-e[5]*exp(-(x+4.)*(x+4.)/420.))-p.y);
   float k=9.;float h=clamp(.5+.5*(a-f)/k,0.,1.);return mix(a,f,h)-k*h*(1.-h);}`)
 .replace('#include <map_fragment>',`#include <map_fragment>
 vec2 fp=vec2(70.+vMapUv.x*464.,582.-vMapUv.y*520.);vec2 pl=fp-vec2(196.,415.),pr=fp-vec2(404.,412.);
 float d=max(eyeD(pl,.84,uL,1.),eyeD(pr,-.84,uR,-1.));vec2 pp=fp.x<300.?pl:pr;float aa=max(fwidth(fp.x),.6)*.9;
 float white=smoothstep(-aa,aa,d);diffuseColor.rgb*=1.-.8*smoothstep(-11.,-1.,d)*(1.-white);
 vec3 wc=mix(vec3(.44,.52,.60),vec3(.93,.96,.98),mix(smoothstep(0.,15.,d),1.,smoothstep(-20.,45.,pp.y)*.75));
 diffuseColor.rgb=mix(diffuseColor.rgb,wc*.62,white);`)
 .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n totalEmissiveRadiance+=white*wc*uGlow;')};
const IRON={uEye:{value:1},uOpen:{value:1},uCore:{value:1}};
const iFace=vinyl(tx_.iHeadF,{roughness:.36,clearcoat:.6});
iFace.onBeforeCompile=s=>{Object.assign(s.uniforms,IRON);
 s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
 uniform float uEye;uniform float uOpen;
 float ln(vec2 p,vec2 a,vec2 b){vec2 e=normalize(b-a);return dot(p-a,vec2(-e.y,e.x));}
 float quad(vec2 p,vec2 a,vec2 b,vec2 c,vec2 d){return min(min(ln(p,a,b),ln(p,b,c)),min(ln(p,c,d),ln(p,d,a)));}`)
 .replace('#include <map_fragment>',`#include <map_fragment>
 vec2 ip=vec2(vMapUv.x*915.,(1.-vMapUv.y)*${model.iHeadF.hh}.);
 float ql=quad(ip,vec2(128.,506.),vec2(398.,620.),vec2(380.,684.),vec2(160.,664.)),qr=quad(ip,vec2(489.,626.),vec2(763.,506.),vec2(740.,662.),vec2(508.,684.));
 float q=max(ql,qr);float cutY=ip.y-mix(690.,500.,uOpen);float ia=max(fwidth(ip.x),1.);
 float slot=smoothstep(-ia,ia,q);float litE=slot*smoothstep(-ia,ia,cutY);
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.02,.025,.03),slot);`)
 .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
 totalEmissiveRadiance+=litE*mix(vec3(.45,.82,1.),vec3(1.),smoothstep(0.,26.,q))*uEye+vec3(.25,.6,1.)*.5*uEye*smoothstep(-26.,0.,q)*(1.-slot)*.45;`)};
const [bx0,bx1,by0,by1]=model.iBody.box,iBodyM=vinyl(tx_.iBody,{...cut,roughness:.36,clearcoat:.6});
iBodyM.onBeforeCompile=s=>{Object.assign(s.uniforms,IRON);
 s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform float uCore;')
 .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
 {vec2 cp=vec2(mix(${bx0.toFixed(1)},${bx1.toFixed(1)},vMapUv.x),mix(${by1.toFixed(1)},${by0.toFixed(1)},vMapUv.y))-vec2(446.,920.);float r=length(cp);
 float rin=smoothstep(59.,55.,r);float seg=smoothstep(.15,.4,abs(sin(atan(cp.y,cp.x)*5.)));float band=smoothstep(28.,32.,r)*smoothstep(50.,46.,r)*seg;
 diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.03,.07,.1),rin);
 totalEmissiveRadiance+=(rin*vec3(.10,.42,.62)+band*vec3(.55,.9,1.)+smoothstep(24.,16.,r)*vec3(1.))*uCore+vec3(.2,.6,1.)*uCore*.35*exp(-max(0.,r-57.)/16.)*(1.-rin);}`)};

class Spring{constructor(k,d,x=0){Object.assign(this,{k,d,x,v:0,to:x})}step(h){this.v+=((this.to-this.x)*this.k-this.v*this.d)*h;this.x+=this.v*h}set(x){this.x=this.to=x;this.v=0}}
const grp=(p,x=0,y=0,z=0)=>{const g=new T.Group();g.position.set(x,y,z);p.add(g);return g};
function fighter(scale,face,neckY,home){
 const f={root:grp(F),s:scale,face,home};f.rig=grp(f.root);f.body=grp(f.rig);f.head=grp(f.body,0,neckY,0);f.neckY=neckY;
 f.x=new Spring(170,24,home);f.y=0;f.vy=0;f.fly=null;f.air=0;
 const S={yaw:[150,16,face*.36],lean:[130,13],hy:[150,4.4,face*.12],hp:[170,4.2],hr:[140,4],neck:[320,6],sq:[420,12],aL:[300,24],aR:[300,24],wL:[260,16],wR:[260,16],reach:[420,30],lift:[90,13],jet:[120,20]};
 f.sp=[f.x];for(const k in S){f[k]=new Spring(...S[k]);f.sp.push(f[k])}
 f.spin=0;f.spinT=9;f.spinD=1;f.hs=9;f.hsD=1;f.hsN=1;return f}

/* Deadpool, standing with two katanas */
let steelF;const steel=new T.MeshPhysicalMaterial({color:'#eef2f7',metalness:.75,roughness:.18,envMapIntensity:1.5,emissive:'#dbe8f6',emissiveIntensity:.42});
const D=fighter(.272,1,300,-90);{
 D.head.add(mesh(geo(model.dHeadF),dFace),mesh(geo(model.dHeadB),vinyl(tx_.dHeadB)));
 const b=solid('dBody',{roughness:.5});b.position.set(0,300,0);D.body.add(b);
 const black=new T.MeshPhysicalMaterial({color:'#1d1c1f',roughness:.5,clearcoat:.4,envMapIntensity:.7}),wrap=new T.MeshStandardMaterial({color:'#a01218',roughness:.6});
 for(const[x,n]of[[-54,'dFootL'],[54,'dFootR']]){const l=mesh(new T.CapsuleGeometry(33,46,8,20),black);l.position.set(x,72,4);D.body.add(l);const g=grp(D.body,x,52,26);const s=solid(n,{roughness:.55});s.scale.set(1.02,.72,1.15);g.add(s)}
 const blade=(()=>{const h=new T.Shape();h.moveTo(0,-10);h.quadraticCurveTo(180,-6,350,36);h.lineTo(322,44);h.quadraticCurveTo(170,16,0,13);h.closePath();const g=new T.ExtrudeGeometry(h,{depth:4,bevelEnabled:true,bevelThickness:4,bevelSize:3,bevelSegments:2,curveSegments:16});g.translate(26,0,-1.5);return g})();
 const front=m=>{const c=m.clone();c.polygonOffset=true;c.polygonOffsetFactor=0;c.polygonOffsetUnits=-3.2e5;return c};steelF=front(steel);
 const katana=f=>{const st=f?steelF:steel,g=new T.Group(),h=mesh(new T.CapsuleGeometry(8,66,6,14),f?front(wrap):wrap);h.rotation.z=PI/2;h.position.x=-14;const d=mesh(new T.CylinderGeometry(19,19,6,28),f?front(black):black);d.rotation.z=PI/2;d.position.x=25;g.add(h,d,mesh(blade,st));return g};
 const arm=(n,x,hx,hy,z,rest)=>{const g=grp(D.body,x,290,z);g.add(solid(n,{roughness:.5}));const hand=grp(g,hx,hy,6),f=mesh(new T.SphereGeometry(27,28,20),black);f.scale.set(1,.95,1.05);hand.add(f);const k=katana(n==='dArmR');hand.add(k);k.rotation.z=rest;return{g,k,rest}};
 D.L=arm('dArmL',-92,-54,-138,34,3.0);D.R=arm('dArmR',92,66,-138,74,.05)}
/* Iron Man */
const I=fighter(.164,-1,453,79);{
 I.head.add(mesh(geo(model.iHeadF),iFace),mesh(geo(model.iHeadB),vinyl(tx_.iHeadB,{roughness:.36,clearcoat:.6})));
 const b=new T.Group(),g=geo(model.iBody);b.add(mesh(flip(g),vinyl(tx_.iBody,cut)),mesh(g,iBodyM));b.position.y=453;I.body.add(b);
 I.L={g:grp(I.body,-226,455,18)};I.L.in=grp(I.L.g);I.L.in.add(solid('iArmL',{roughness:.36,clearcoat:.6}));
 I.R={g:grp(I.body,230,455,-6)};I.R.g.add(solid('iArmR',{roughness:.36,clearcoat:.6}))}

/* numerals they fight on */
const DH=78,DTOP=-75,DY=DTOP-DH/2,clock=grp(F);
const mNum=new T.MeshPhysicalMaterial({color:'#f6f2ec',emissive:'#f6f2ec',emissiveIntensity:.24,roughness:.3,clearcoat:.7,clearcoatRoughness:.18,envMapIntensity:.55}),mSide=new T.MeshPhysicalMaterial({color:'#8d99ab',roughness:.3,metalness:.6,envMapIntensity:.9});
const gCache={};
const glyph=ch=>gCache[ch]??=(()=>{const g=glyphs[ch],sh=g.o.map((c,i)=>{const s=new T.Shape(c.map(p=>new T.Vector2(p[0]*DH,p[1]*DH)));if(!i)s.holes=g.h.map(h=>new T.Path(h.map(p=>new T.Vector2(p[0]*DH,p[1]*DH))));return s});
  const e=new T.ExtrudeGeometry(sh,{depth:30,bevelEnabled:true,bevelThickness:4,bevelSize:2.2,bevelOffset:-2.2,bevelSegments:4,curveSegments:8});e.translate(-g.w*DH/2,-DH/2,-17);return e})();
let slots=[];const adv=ch=>glyphs[ch].w*DH*.965;
function lay(str){const w=[...str].map(adv),W=w.reduce((a,b)=>a+b,0);let x=-W/2;return w.map(a=>(x+=a)-a/2)}
function setTime(str,burst){const xs=lay(str);
 if(str.length!==slots.length){slots.forEach(s=>clock.remove(s.g));slots=[...str].map((c,i)=>{const g=grp(clock);return{g,ch:'',x:xs[i],t:9}})}
 slots.forEach((s,i)=>{const ch=str[i];s.tx=xs[i];if(s.ch===ch)return;if(s.cur)s.g.remove(s.cur);s.cur=mesh(glyph(ch),[mNum,mSide]);s.g.add(s.cur);s.ch=ch;if(burst){s.t=-.32;chunks(s.x,DY);}else s.t=9})}

/* split versus background */
const bg=new T.Mesh(new T.PlaneGeometry(640,640),new T.ShaderMaterial({uniforms:{k:{value:1},t:{value:0},z:{value:0},am:{value:1}},
 vertexShader:'varying vec2 p;void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec2 p;uniform float k,t,z,am;
 void main(){vec2 o=p-vec2(0.,30.);float e=o.x-o.y*.22;mat2 m=mat2(.866,.5,-.5,.866);vec2 g=m*p/12.;vec2 cell=(floor(g)+.5)*12.*m;float ce=cell.x-(cell.y-30.)*.22;
 float cr=length(cell-vec2(0.,30.));float sz=.60*smoothstep(255.,70.,cr)*(1.+.10*am*sin(t*1.6-cr*.035)+z*.35);
 float d=length(fract(g)-.5);float aa=fwidth(d);float dot_=smoothstep(sz+aa,sz-aa,d)*step(.03,sz);
 vec3 L=mix(vec3(.05,.0,.002),vec3(.42,.006,.012),smoothstep(240.,30.,cr)),Q=mix(vec3(.0,.008,.05),vec3(.004,.11,.42),smoothstep(240.,30.,cr));
 vec3 col=dot_*(ce<0.?L:Q);float gap=smoothstep(3.,6.,abs(e)+0.*t);col*=gap;
 col+=vec3(.9,.95,1.)*smoothstep(2.1,.9,abs(e))*smoothstep(190.,40.,abs(o.y))*(.30+z);
 gl_FragColor=vec4(col*k,1.);}`}));bg.position.z=-130;F.add(bg);

/* curved health bars and the seconds along the bottom */
const RAD=PI/180,arc=(a,b,r0,r1,c,z)=>{const m=new T.Mesh(new T.RingGeometry(r0,r1,72,1,min(a,b)*RAD,abs(b-a)*RAD),new T.MeshBasicMaterial({color:c}));m.position.z=z;F.add(m);return m};
const BAT=.82,STEP=.62;
const bars=[arc(101,173,204,217,'#34100f',0),arc(79,7,204,217,'#0c1d36',0),arc(101,101+72*BAT,206,215,'#ff2f28',1),arc(79,79-72*STEP,206,215,'#39a8ff',1)].map(m=>({m,c:m.material.color.clone(),hit:0}));
const N=60,ring=new T.InstancedMesh(new T.BoxGeometry(2.4,8,2),new T.MeshBasicMaterial(),N),M=new T.Matrix4(),Q=new T.Quaternion(),Z=new T.Vector3(0,0,1),C=new T.Color(),V=new T.Vector3(),W1=new T.Vector3(1,1,1);
for(let i=0;i<N;i++){const a=(203+i/(N-1)*134)*RAD;M.compose(V.set(cos(a)*212,sin(a)*212,0),Q.setFromAxisAngle(Z,a-PI/2),W1);ring.setMatrixAt(i,M);ring.setColorAt(i,C.set(0))}F.add(ring);

const canvas=(z,s=450)=>{const c=document.createElement('canvas');c.width=c.height=1024;const x=c.getContext('2d');x.scale(1024/s,1024/s);x.translate(s/2,s/2);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;const m=new T.Mesh(new T.PlaneGeometry(s,s),new T.MeshBasicMaterial({map:t,transparent:true,depthWrite:false}));m.position.z=z;return{x,t,m}};
const hud=canvas(-40),aod=canvas(42);aod.m.scale.setScalar(1058/1100);aod.m.renderOrder=9;F.add(hud.m,aod.m);
const icon={bolt:'M2-11L-7 2H-1L-3 11L7-3H1Z',heart:'M0 9C-14-1-9-10-4-9C-1-9 0-6 0-5C0-6 1-9 4-9C9-10 14-1 0 9Z',step:'M-5-10C-1-10 0-6-1-2L-7-1C-9-6-8-10-5-10ZM-7 2L-2 1C-1 5-6 6-7 2ZM5-6C9-6 9-2 8 3L2 2C1-2 2-6 5-6ZM2 5L7 6C6 10 1 9 2 5Z'};
let offset=0,shown='',lit=1,litTo=1;const now=()=>new Date(Date.now()+offset*6e4),clockStr=d=>`${d.getHours()%12||12}:${String(d.getMinutes()).padStart(2,'0')}`;
function drawHud(){const{x,t}=hud,d=now();x.clearRect(-225,-225,450,450);x.textAlign='center';
 const ic=(n,X,Y,c,s=.85)=>{x.save();x.translate(X,Y);x.scale(s,s);x.fillStyle=c;x.fill(new Path2D(icon[n]));x.restore()},tx=(s,X,Y,f='700 20px Saira')=>{x.font=f;x.fillStyle='#fff';x.fillText(s,X,Y)};
 ic('bolt',-191,14,'#ff5a50');tx('82%',-191,42);ic('step',191,14,'#6fc2ff');tx('6,240',190,42,'700 19px Saira');
 tx(d.toLocaleDateString('en',{weekday:'short'})+' '+d.getDate()+' '+d.toLocaleDateString('en',{month:'short'}),0,-184,'700 19px Saira');
 ic('heart',-25,184,'#ff5a50',.9);tx('72',4,190,'700 21px Saira');t.needsUpdate=true}
function drawAod(str){const{x,t}=aod;x.clearRect(-225,-225,450,450);x.strokeStyle='#d8d2cc';x.lineWidth=1.7;x.lineJoin='round';const xs=lay(str);
 [...str].forEach((ch,i)=>{const g=glyphs[ch];for(const c of[...g.o,...g.h]){x.beginPath();c.forEach(([a,b],j)=>{const X=xs[i]+(a-g.w/2)*DH,Y=-(DY-DH/2+b*DH);j?x.lineTo(X,Y):x.moveTo(X,Y)});x.closePath();x.stroke()}});t.needsUpdate=true}

/* ---------- effects ---------- */
const add={transparent:true,depthWrite:false,blending:T.AdditiveBlending};
const fx=(w,h,frag,u={},z=60)=>{const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.ShaderMaterial({...add,uniforms:{k:{value:0},t:{value:0},c:{value:new T.Color('#5cc8ff')},...u},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 u;uniform float k,t;uniform vec3 c;'+frag}));m.position.z=z;m.renderOrder=6;F.add(m);m.u=m.material.uniforms;return m};
const GLOW='void main(){float r=length(u-.5)*2.;float a=pow(max(0.,1.-r),2.4);float core=smoothstep(.34,.12,r);gl_FragColor=vec4((c*a*1.6+vec3(1.)*core)*k,1.);}';
const beam=fx(1,1,`void main(){float y=(u.y-.5)*2.;float w=.55+.10*sin(u.x*38.-t*60.)+.06*sin(u.x*90.+t*95.);float a=exp(-pow(abs(y)/(w*.62),2.)*2.2);float core=smoothstep(w*.42,w*.18,abs(y));float cap_=smoothstep(0.,.03,u.x);
 gl_FragColor=vec4((c*a*1.5+vec3(1.)*core)*k*cap_,1.);}`),charge=fx(1,1,GLOW,{},66),burst=fx(1,1,GLOW,{},70),shock=fx(1,1,'void main(){float r=length(u-.5)*2.;float a=smoothstep(.84,.97,r)*smoothstep(1.,.97,r);gl_FragColor=vec4(c*a*k*1.1,1.);}',{},58);
const JET='void main(){float y=1.-u.y;float x=abs(u.x-.5)*2.;float w=mix(.62,.08,y)*(1.+.15*sin(t*70.+y*20.));float a=smoothstep(w,w*.2,x)*(1.-y);gl_FragColor=vec4((c*1.5*a+vec3(1.)*smoothstep(w*.5,0.,x)*pow(1.-y,2.))*k,1.);}';
const jets=[-1,1].map(()=>fx(26,60,JET,{},14));
const slash=new T.Mesh(new T.RingGeometry(.55,1,64,1,0,2.3),new T.ShaderMaterial({...add,side:T.DoubleSide,uniforms:{k:{value:0},p:{value:0},c:{value:new T.Color('#ffe9e2')}},vertexShader:'varying vec2 q;void main(){q=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec2 q;uniform float k,p;uniform vec3 c;void main(){float r=length(q),a=atan(q.y,q.x)/2.3;float w=.34*sin(3.1416*clamp(a/max(p,.01),0.,1.))*(1.-k*.0);float edge=smoothstep(1.-w-.01,1.,r)*smoothstep(1.,.99,r);float trail=smoothstep(p-1.15,p-.1,a)*step(a,p);gl_FragColor=vec4(c*edge*trail*k*1.7,1.);}'}));slash.position.z=64;slash.renderOrder=7;F.add(slash);
const cuts=[];let slashT=9,slashA=0,slashDir=1;
function doSlash(x,y,r,rot,dir=1){slash.position.set(x,y,64);slash.scale.set(r*dir,r,1);slash.rotation.z=rot;slashT=0}
// sparks and rubble
const PN=220,parts=[],sp=new T.InstancedMesh(new T.BoxGeometry(1,1,1),new T.MeshBasicMaterial({...add}),PN);sp.frustumCulled=false;sp.renderOrder=8;F.add(sp);for(let i=0;i<PN;i++){sp.setMatrixAt(i,M.makeScale(0,0,0));sp.setColorAt(i,C.set(0))}
const RN=60,rocks=[],rk=new T.InstancedMesh(new T.BoxGeometry(1,1,1),new T.MeshPhysicalMaterial({color:'#f1ece5',roughness:.35,clearcoat:.5,emissive:'#f1ece5',emissiveIntensity:.12}),RN);rk.frustumCulled=false;rk.castShadow=true;F.add(rk);for(let i=0;i<RN;i++)rk.setMatrixAt(i,M.makeScale(0,0,0));
let seed=7;const rr=()=>(seed=(seed*16807)%2147483647)/2147483647;
function sparks(x,y,n,col,dir=0,spread=PI,v=330){for(let i=0;i<n;i++){const a=dir+(rr()-.5)*2*spread,s=v*(.35+rr());parts.push({x,y,z:62+rr()*20,vx:cos(a)*s,vy:sin(a)*s+60,l:.25+rr()*.45,m:.7,c:col,w:.7+rr()*.8})}while(parts.length>PN)parts.shift()}
function chunks(x,y){for(let i=0;i<20;i++){const a=rr()*2*PI,s=90+rr()*230;rocks.push({x:x+(rr()-.5)*60,y:y+(rr()-.5)*66,z:10+rr()*20,vx:cos(a)*s,vy:120+rr()*260,vz:60+rr()*220,r:rr()*6,w:(rr()-.5)*16,s:5+rr()*12,l:1.1})}while(rocks.length>RN)rocks.shift();sparks(x,y,26,'#ffd9a0')}
const words={};for(const[w,c]of[['CLANG!','#ffd21f'],['ZAP!','#7fdcff'],['BOOM!','#ffd21f'],['BONK!','#ffffff'],['SMASH!','#ffd21f']]){const k=canvas(90,150);k.x.textAlign='center';k.x.font='900 34px Rubik';k.x.lineJoin='round';k.x.lineWidth=11;k.x.strokeStyle='#0a0a0e';k.x.strokeText(w,0,12);k.x.fillStyle=c;k.x.fillText(w,0,12);k.t.needsUpdate=true;k.m.visible=false;k.m.renderOrder=10;k.m.material.depthTest=false;F.add(k.m);words[w]=k.m;k.m.age=9}
function say(w,x,y,r=.12){const m=words[w];m.position.set(x,y,90);m.rotation.z=r;m.age=0;m.visible=true}
let shake=0,stop=0,flash=0,burstT=9,shockT=9,shockS=1,zoom=new Spring(120,16,1),zx=new Spring(120,18,0);
function hit(x,y,p=1,col='#ffd79a',who=null){burst.position.set(x,y,70);burst.u.c.value.set(col);burstT=0;burst.p=p;shock.position.set(x,y,58);shock.u.c.value.set(col);shockT=0;shockS=p;shake=max(shake,5*p);stop=.075*p;hot.position.set(x,y,120);hot.color.set(col);sparks(x,y,Math.round(34*p),col);if(who!=null)bars[who+2].hit=1}

/* ---------- acting ---------- */
const LID={open:[-75,0,0,75,0,0],smirk:[-75,0,0,30,0,13],shut:[1,0,.004,10,0,0],wink:[-9,0,.0085,3,0,0],flat:[-20,0,0,24,0,0],angry:[-22,.62,0,75,0,0],wide:[-90,0,0,90,0,0],glad:[-75,0,0,16,0,9]};
const MOOD={smirk:['open','smirk'],wink:['open','wink'],flat:['flat','flat'],angry:['angry','angry'],wide:['wide','wide'],glad:['glad','glad'],shut:['shut','shut'],open:['open','open']};
const lids=[LID.open.slice(),LID.smirk.slice()];
let amb=1,mood='angry',t=0,busy=0,nextAuto=2.6,moveN=0,blink=9,nextBlink=2,wakeT=9,queue=[],iOpen=1,iOpenTo=.78,fire=0,fireTo=0,fireMode=0,chg=0,chgTo=0,big=1;
const at=(d,f)=>queue.push([t+d,f]);
function guard(){D.x.to=D.home;I.x.to=I.home;D.aL.to=-1.95;D.wL.to=.72;D.aR.to=1.12;D.wR.to=.16;I.aL.to=-.62;I.aR.to=.32;I.reach.to=0;for(const f of[D,I]){f.sq.to=0;f.lean.to=0;f.hp.to=0;f.hr.to=0;f.lift.to=0;f.jet.to=0;f.yaw.to=f.face*.36;f.hy.to=f.face*.12}mood='angry';iOpenTo=1;chgTo=0;fireTo=0;zx.to=0}
const hop=(f,v,p=.6)=>{f.vy=v;f.air=p;f.sq.v+=1.1};
const spin=(f,d,s=1)=>{f.spinT=0;f.spinD=d;f.spin=s},headSpin=(f,d,n=1)=>{f.hs=0;f.hsD=d;f.hsN=n};
const jolt=(f,p)=>{f.neck.v-=220*p;f.hr.v+=f.face*-4*p;f.hp.v-=3.4*p;f.sq.v-=1.6*p};
const MOVES=[
 function clash(){busy=2.7;D.sq.to=-.08;D.aR.to=2.2;D.wR.to=-.55;D.lean.to=.10;
  at(.26,()=>{D.sq.to=0;D.x.to=-46;D.lean.to=-.18;hop(D,190,.4);I.aL.to=-1.75;I.lean.to=-.06;I.x.to=84});
  at(.40,()=>{D.aR.to=.05;D.wR.to=-.5;doSlash(-6,6,82,-1.0)});
  at(.50,()=>{hit(20,24,1,'#ffd79a',1);say('CLANG!',10,122,.14);D.x.to=-104;I.x.to=112;jolt(I,.7);jolt(D,.5);D.lean.to=.06});
  at(1.0,()=>{D.aR.to=1.5;D.aL.to=-2.6;spin(D,.46);hop(D,230,.5);D.x.to=-44});
  at(1.28,()=>{doSlash(-4,0,90,.9,1);D.aL.to=-3.5;D.aR.to=.1});
  at(1.40,()=>{hit(26,2,1.25,'#ffd79a',1);D.x.to=-100;I.x.to=124;I.lean.to=-.16;jolt(I,1.1);iOpenTo=.35});
  at(1.9,()=>{guard();mood='smirk'})},
 function blast(){busy=3;I.x.to=128;D.x.to=-112;I.aL.to=-1.22;I.lean.to=.07;iOpenTo=.5;fireMode=0;chgTo=1;mood='wide';
  at(.55,()=>{D.aR.to=1.35;D.wR.to=.45;D.aL.to=-2.9;D.wL.to=-.55;D.sq.to=-.05;mood='angry'});
  at(.78,()=>{fireTo=1;I.reach.v+=900;say('ZAP!',12,112,-.1);shake=4;D.lean.to=.14;D.x.to=-128;bars[2].hit=1});
  for(let i=0;i<9;i++)at(.84+i*.09,()=>{sparks(beamEnd.x,beamEnd.y,7,'#9fe4ff',PI*.62,.9,300);shake=max(shake,2.2)});
  at(1.66,()=>{fireTo=0;chgTo=0;jolt(D,.8);D.lean.to=0});
  at(1.95,()=>{guard();mood='flat'});at(2.5,()=>mood='smirk')},
 function chest(){busy=4.6;I.lift.to=16;I.jet.to=1;I.aL.to=-1.0;I.aR.to=.95;I.hp.to=-.14;iOpenTo=1;fireMode=1;chgTo=1.7;mood='wide';I.yaw.to=-.62;I.x.to=104;
  at(.5,()=>{D.hp.to=.1;D.aR.to=.4;D.aL.to=-.7});
  at(.95,()=>{fireTo=1.7;shake=8;say('BOOM!',-6,122,.12);flash=.5;D.x.k=60;D.x.d=6;D.x.to=-420;spin(D,.9,-2);hop(D,330,0);bars[2].hit=1.5});
  for(let i=0;i<9;i++)at(1.0+i*.08,()=>{shake=max(shake,4);sparks(-150+rr()*200,20+rr()*30,4,'#9fe4ff',PI,.8,360)});
  at(1.75,()=>{fireTo=0;chgTo=0;I.lift.to=0;I.jet.to=0;zoom.to=1});
  at(2.0,()=>{I.aL.to=-.3;I.aR.to=.3;I.yaw.to=-.12;I.hp.to=0;iOpenTo=.45;I.hr.to=.12});
  at(2.75,()=>{D.x.k=170;D.x.d=24;D.x.set(D.home);D.y=330;D.vy=-60;D.air=1.3;D.aL.to=-2.6;D.aR.to=2.3;mood='shut';I.hy.to=-.5;I.hr.to=0;iOpenTo=1});
  at(3.35,()=>{guard();mood='wink'})},
 function rocket(){busy=3.4;I.lift.to=74;I.jet.to=1.2;I.x.to=132;I.lean.to=-.18;I.aL.to=-.2;mood='wide';D.hp.to=-.14;
  at(.62,()=>{I.x.k=420;I.x.d=30;I.lift.k=300;I.lift.d=26;I.x.to=16;I.lift.to=22;I.lean.to=.5;I.aL.to=-1.35;I.reach.v+=1500;D.hy.to=.3});
  at(.80,()=>{hit(-44,22,1.6,'#fff0cf',0);say('BONK!',-4,126,-.12);headSpin(D,.95,2);D.x.to=-138;D.lean.to=.3;jolt(D,1);mood='flat';I.jet.to=0});
  at(1.15,()=>{I.x.k=170;I.x.d=24;I.lift.k=90;I.lift.d=13;I.x.to=I.home;I.lift.to=0;I.lean.to=0;I.aL.to=-.62;D.lean.to=0});
  at(1.75,()=>{mood='angry';D.aR.to=2.2;D.wR.to=-.55;hop(D,300,.6);D.x.to=-36});
  at(2.02,()=>{D.aR.to=.1;D.wR.to=-.4;doSlash(4,40,84,-.9)});
  at(2.12,()=>{hit(44,52,1.1,'#ffd79a',1);headSpin(I,.8,1);jolt(I,1);I.x.to=122;D.x.to=-96;iOpenTo=.2});
  at(2.6,()=>{guard();mood='glad'})}];
function minute(user){if(user)offset++;const s=clockStr(now());shown=s;drawHud();drawAod(s);if(lit<.5){setTime(s,false);return}
 queue=[];guard();busy=2.7;nextAuto=t+4.6;I.lift.to=96;I.jet.to=1.2;I.aL.to=-2.4;I.x.to=96;mood='wide';D.hy.to=.35;D.hp.to=-.16;
 at(.55,()=>{I.lift.k=420;I.lift.d=30;I.lift.to=0;I.jet.to=0;I.aL.to=.25;I.lean.to=.3;I.sq.v+=1.5});
 at(.70,()=>{const ch=slots.map((x,i)=>x.ch!==s[i]?i:-1).filter(i=>i>=0),x=slots.length===s.length&&ch.length?slots[ch.at(-1)].x:100;setTime(s,true);hit(x,DTOP+4,1.5,'#ffd79a');say('SMASH!',-8,122,.1);I.sq.v-=3;jolt(I,1);hop(D,300,.8);clockV=-150});
 at(1.2,()=>{I.lift.k=90;I.lift.d=13;I.lean.to=0});at(1.6,()=>{guard();mood='smirk'})}
let clockV=0,clockY=0;
function attack(i){if(lit<.5)return wake();queue=[];D.x.k=I.x.k=170;D.x.d=I.x.d=24;I.lift.k=90;I.lift.d=13;if(abs(D.x.x)>170){D.x.set(D.home)}guard();MOVES[i]();moveN=i+1;nextAuto=t+busy+1.5}
const next=()=>attack(moveN%4);
function wake(){setAod(false);queue=[];lit=0;litTo=1;wakeT=0;busy=2.3;nextAuto=t+3;D.sp.concat(I.sp).forEach(s=>{s.v=0});guard();D.x.k=I.x.k=170;D.x.d=I.x.d=24;I.lift.k=90;I.lift.d=13;
 D.x.set(D.home);D.y=330;D.vy=-40;D.air=1.2;mood='shut';I.x.set(300);I.lift.set(120);I.jet.set(1.2);I.jet.to=1.2;I.lean.set(.5);I.lift.to=60;I.x.to=I.home;iOpen=0;iOpenTo=0;
 at(.6,()=>mood='angry');at(.75,()=>{I.lift.to=0;I.lean.to=0});at(1.05,()=>{I.jet.to=0;I.sq.v-=2.4;I.neck.v-=160;shake=4;clockV=-90;iOpenTo=1;chgTo=.7});at(1.35,()=>chgTo=0)}
function setAod(on){litTo=on?0:1;$('b-aod').setAttribute('aria-pressed',on);if(on){queue=[];guard();D.y=0;D.air=0;D.x.k=170;D.x.d=24;if(abs(D.x.x)>170)D.x.set(D.home);mood='open';iOpenTo=1;D.hy.to=I.hy.to=0;D.yaw.to=.2;I.yaw.to=-.2}else nextAuto=t+1.5}

const beamEnd=new T.Vector3(),beamA=new T.Vector3(),tmp=new T.Vector3();
function step(h){t+=h;{const due=queue.filter(([a])=>a<=t);queue=queue.filter(([a])=>a>t);due.forEach(([,f])=>f())}busy=max(0,busy-h);
 lit+=clamp(litTo-lit,-h*2.6,h*2.6);wakeT+=h;
 if(!calm&&litTo&&!busy&&t>nextAuto&&auto)next();
 for(const f of[D,I]){f.sp.forEach(s=>s.step(h));f.sq.x=clamp(f.sq.x,-.22,.2);f.spinT+=h;f.hs+=h;
  if(f.vy||f.y>0){f.vy-=1500*h;f.y+=f.vy*h;if(f.y<=0){f.y=0;f.vy=0;const p=f.air;f.air=0;if(p){f.sq.v-=2.4*p;f.neck.v-=200*p;f.hp.v+=2.6*p;clockV-=80*p;shake=max(shake,2.5*p)}}}}
 clockV+=(-clockY*420-clockV*14)*h;clockY+=clockV*h;
 slots.forEach(s=>{if(s.t<1){const a=s.t;s.t+=h*2.1;if(a<.9&&s.t>=.9)shake=max(shake,2)}s.x+=(s.tx-s.x)*min(1,h*12)});
 if(t>nextBlink){blink=0;nextBlink=t+2.4+((t*7.3)%2.2)}blink+=h;
 const b=litTo&&blink<.15?1:0,q=1-exp(-h*20);
 [0,1].forEach(e=>{const to=b?LID.shut:LID[MOOD[mood][e]];for(let j=0;j<6;j++)lids[e][j]+=(to[j]-lids[e][j])*(b?1-exp(-h*60):q)});
 big+=((mood==='wide'?1.13:1)-big)*q;iOpen+=(iOpenTo-iOpen)*q*.7;fire+=(fireTo-fire)*(1-exp(-h*34));chg+=(chgTo-chg)*(1-exp(-h*(chgTo?4:16)));
 for(const p of parts){p.l-=h;p.vy-=620*h;p.vx*=1-1.6*h;p.x+=p.vx*h;p.y+=p.vy*h}
 for(const p of rocks){p.l-=h;p.vy-=900*h;p.x+=p.vx*h;p.y+=p.vy*h;p.z+=p.vz*h;p.r+=p.w*h}
 while(parts.length&&parts[0].l<=0&&parts.every(p=>p.l<=0))parts.length=0;while(rocks.length&&rocks.every(p=>p.l<=0))rocks.length=0;
}
function real(h){shake*=exp(-h*9);flash*=exp(-h*9);burstT+=h;shockT+=h;slashT+=h;zoom.step(h);zx.step(h);bars.forEach(b=>b.hit*=exp(-h*5));for(const k in words)words[k].age+=h}
let auto=true,tx=0,ty=0;
function pose(){
 const live=calm||!litTo?0:amb;
 for(const f of[D,I]){const ph=f===D?0:1.7,b=sin(t*4.6+ph)*live,w=clamp(f.spinT/f.spinD,0,1),hs=clamp(f.hs/f.hsD,0,1),sq=f.sq.x+b*.012;
  f.root.position.set(f.x.x+b*1.2,DTOP+f.y+f.lift.x+clockY*.14+(f.jet.x>.2?sin(t*9)*2:0),0);
  f.rig.scale.set(f.s*(1-sq*.6),f.s*(1+sq),f.s*(1-sq*.6));f.body.rotation.set(0,f.yaw.x+tx*.2+(w<1?ease(w)*2*PI*f.spin:0),f.lean.x,'ZYX');
  f.head.rotation.set(f.hp.x+ty*.2+b*.015,f.hy.x+tx*.15+(hs<1?ease(hs)*2*PI*f.hsN:0),f.hr.x+sin(t*2.3+ph)*.025*live,'YXZ');f.head.position.y=f.neckY+f.neck.x*.4}
 const s1=sin(t*4.6)*.05*live;
 D.L.g.rotation.z=D.aL.x+s1;D.R.g.rotation.z=D.aR.x-s1;D.L.k.rotation.z=D.L.rest+D.wL.x+s1;D.R.k.rotation.z=D.R.rest+D.wR.x;
 I.L.g.rotation.z=I.aL.x+s1*.8;I.R.g.rotation.z=I.aR.x+s1*.6;I.L.in.position.set(-.36*I.reach.x,-.93*I.reach.x,0);
 slots.forEach((s,i)=>{const p=clamp(s.t,0,1),W=clamp((wakeT-i*.05)/.5,0,1);s.g.position.set(s.x,DY+clockY*.14-(1-back(W))*120,0);const e=p<1?p*p:1;s.cur.position.set(0,0,(1-e)*330);s.cur.rotation.set((1-e)*-1.2,0,(1-e)*.5);s.cur.visible=s.t>0;});
 EYE.uL.value=lids[0];EYE.uR.value=lids[1];EYE.uBig.value=big;EYE.uGlow.value=mix(.36,.45,lit);
 IRON.uEye.value=mix(.42,.95+chg*.4,lit);IRON.uOpen.value=iOpen;IRON.uCore.value=mix(.34,.85+.12*amb*sin(t*3)+(fireMode?chg*.9:chg*.2),lit);
 F.updateMatrixWorld();
 // beam from palm or chest
 if(fireMode)beamA.set(0,453-130,115).applyMatrix4(I.body.matrixWorld);else beamA.set(-128,-318,10).applyMatrix4(I.L.in.matrixWorld);
 if(fireMode)beamEnd.set(-330,beamA.y+6,0);else beamEnd.set(D.root.position.x+42,D.root.position.y+72,0);
 const dx=beamEnd.x-beamA.x,dy=beamEnd.y-beamA.y,L=Math.hypot(dx,dy);beam.position.set((beamA.x+beamEnd.x)/2,(beamA.y+beamEnd.y)/2,62);beam.rotation.z=Math.atan2(dy,dx);beam.scale.set(L,(fireMode?74:40)*min(1.2,fire),1);beam.u.k.value=min(1,fire)*lit;beam.u.t.value=t;beam.visible=fire>.01;
 const cs=(fireMode?46:44)*(.5+chg*.8)*(1+.08*sin(t*50));charge.position.set(beamA.x,beamA.y,68);charge.scale.set(cs+fire*46,cs+fire*46,1);charge.u.k.value=min(1.2,chg)*lit;charge.visible=chg>.02;
 blue.position.set(beamA.x-(fire>.1?40:0),beamA.y,110);blue.intensity=(chg*.9+fire*2.6)*lit;
 if(burstT>=0){const a=clamp(burstT/.28,0,1),p=burst.p||1;burst.scale.setScalar((60+120*a)*p);burst.u.k.value=(1-a)**1.5*1.3*lit;burst.visible=a<1;hot.intensity=(1-a)*3.4*p*lit}
 {const a=clamp(shockT/.42,0,1);shock.scale.setScalar((30+260*(1-(1-a)**2))*shockS);shock.u.k.value=(1-a)*.9*lit;shock.visible=a<1}
 {const a=clamp(slashT/.24,0,1);slash.material.uniforms.p.value=min(1.02,a*2.2);slash.material.uniforms.k.value=(1-a**2)*lit;slash.visible=a<1}
 jets.forEach((j,i)=>{j.position.copy(tmp.set(i?150:-150,6,20).applyMatrix4(I.body.matrixWorld));j.position.y-=22*I.jet.x;j.rotation.z=I.lean.x;j.scale.set(.9,max(.01,I.jet.x*.9),1);j.u.k.value=clamp(I.jet.x,0,1.2)*lit;j.u.t.value=t;j.visible=I.jet.x>.03});
 for(let i=0;i<PN;i++){const p=parts[i];if(!p||p.l<=0){M.makeScale(0,0,0)}else{const v=Math.hypot(p.vx,p.vy);M.compose(V.set(p.x,p.y,p.z),Q.setFromAxisAngle(Z,Math.atan2(p.vy,p.vx)),new T.Vector3(3+v*.06,p.w,1));sp.setColorAt(i,C.set(p.c).multiplyScalar(clamp(p.l*4,0,1)*1.5*lit))}sp.setMatrixAt(i,M)}sp.instanceMatrix.needsUpdate=sp.instanceColor.needsUpdate=true;
 for(let i=0;i<RN;i++){const p=rocks[i];if(!p||p.l<=0)M.makeScale(0,0,0);else{const s=p.s*clamp(p.l*3,0,1);M.compose(V.set(p.x,p.y,p.z),Q.setFromEuler(new T.Euler(p.r,p.r*.7,p.r*1.3)),new T.Vector3(s,s*.8,s*.6))}rk.setMatrixAt(i,M)}rk.instanceMatrix.needsUpdate=true;
 for(const k in words){const m=words[k],a=m.age;m.visible=a<.75;if(m.visible){const s=a<.1?mix(1.7,1,a/.1):1+a*.06;m.scale.setScalar(s*.92);m.material.opacity=(a<.55?1:1-(a-.55)/.2)*lit}}
 for(const[l,v]of lights)l.intensity=v*lit;F.environmentIntensity=lit;mNum.emissiveIntensity=.24*lit;steel.emissiveIntensity=steelF.emissiveIntensity=.42*lit;rk.material.emissiveIntensity=.12*lit;
 const u=bg.material.uniforms;u.k.value=lit;u.t.value=calm?0:t;u.am.value=amb;u.z.value=flash+clamp(1-burstT/.3,0,1)*.5+fire*.35;
 hud.m.material.opacity=lit*clamp((wakeT-.5)*3,0,1);aod.m.material.opacity=1-lit;aod.m.visible=lit<.99;
 bars.forEach((b,i)=>{b.m.material.color.copy(b.c).lerp(C.set('#fff'),clamp(b.hit,0,1)*.9).multiplyScalar(lit*(i>1?clamp((wakeT-.3)*3,0,1):1))});
 const d=now(),sec=(d.getSeconds()+d.getMilliseconds()/1000)*clamp(wakeT/1.1,0,1);for(let i=0;i<N;i++){C.set('#23262f').lerp(new T.Color('#fff'),clamp(sec-i+1,0,1)).multiplyScalar(lit);ring.setColorAt(i,C)}ring.instanceColor.needsUpdate=true;
 const q=shake*(calm?0:1);cam.position.set(-tx*150+sin(t*97)*q,ty*120+cos(t*83)*q,1100*zoom.x);cam.lookAt(sin(t*71)*q*.8,(1-zoom.x)*-60+cos(t*89)*q*.8,0)}

/* ---------- the watch around it ---------- */
const W=new T.Scene(),eye=new T.PerspectiveCamera(22,1,400,4000),watch=grp(W);
W.environment=studio('#17171d',[[0,8,2,12,5,'#fff',5],[-8,2,1,5,9,'#ffb3a8',3.4],[8,0,1,4,9,'#a9ccff',3],[0,-8,2,10,4,'#8090c0',1.2]]);
const RT=new T.WebGLRenderTarget(1024,1024,{type:T.HalfFloatType,samples:4,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter});RT.texture.anisotropy=8;
const metal=new T.MeshPhysicalMaterial({color:'#8f9299',metalness:1,roughness:.36,side:T.DoubleSide}),rubber=new T.MeshStandardMaterial({color:'#1d1d21',roughness:.62,envMapIntensity:.9});
{const prof=[[205,-150],[250,-132],[271,-100],[278,-66],[277,-34],[270,-14],[262,-6],[255,-4],[252,-8]].map(p=>new T.Vector2(...p));
 const c=new T.Mesh(new T.LatheGeometry([new T.Vector2(0,-150),...new T.SplineCurve(prof).getPoints(60)],160),metal);c.rotation.x=PI/2;c.geometry.computeVertexNormals();
 const b=new T.Mesh(new T.CircleGeometry(254,160),new T.MeshPhysicalMaterial({color:'#030303',roughness:.12,envMapIntensity:.5}));b.position.z=-5;
 const s=new T.Mesh(new T.CircleGeometry(225,160),new T.MeshBasicMaterial({map:RT.texture}));s.position.z=-4;
 const g=new T.Mesh(new T.CircleGeometry(253,160),new T.MeshPhysicalMaterial({color:'#000',roughness:.04,transparent:true,opacity:.14,blending:T.AdditiveBlending,depthWrite:false}));g.position.z=-2;watch.add(c,b,s,g);
 const h=new T.Shape();h.moveTo(150,150);h.lineTo(236,96);h.bezierCurveTo(222,170,206,214,190,246);h.quadraticCurveTo(184,258,172,258);h.lineTo(160,258);h.closePath();const horn=new T.ExtrudeGeometry(h,{depth:46,bevelEnabled:true,bevelSize:10,bevelThickness:12,bevelSegments:8,curveSegments:24});
 for(const s of[1,-1]){const g=new T.Group();for(const m of[1,-1]){const l=new T.Mesh(horn,metal);l.position.z=-112;l.scale.x=m;g.add(l)}
  const b=new T.BoxGeometry(312,400,34,40,60,6),p=b.attributes.position;for(let i=0;i<p.count;i++){const y=p.getY(i)+200,u=p.getX(i)/156,k=y/400;p.setXYZ(i,u*(158-22*min(1,k*1.6)),y+165,p.getZ(i)*(1-.45*abs(u)**10)-80-max(0,k-.12)**1.8*300)}b.computeVertexNormals();g.add(new T.Mesh(b,rubber));g.rotation.z=s>0?0:PI;watch.add(g)}
 for(const y of[66,-66]){const b=new T.Mesh(new T.CapsuleGeometry(13,46,8,24),metal);b.scale.set(.75,1,1.25);b.position.set(271,y,-72);b.rotation.z=y>0?.225:-.225;watch.add(b)}}
const wk=new T.DirectionalLight('#fff',1.6);wk.position.set(-300,600,800);W.add(wk);

/* ---------- running it ---------- */
let gx=0,gy=0,drag=null,moved=0,idle=1;
stage.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,gx,gy};moved=0;stage.setPointerCapture(e.pointerId)});
stage.addEventListener('pointermove',e=>{if(!drag)return;const r=stage.getBoundingClientRect(),dx=(e.clientX-drag.x)/r.width,dy=(e.clientY-drag.y)/r.height;moved=max(moved,abs(dx)+abs(dy));gx=clamp(drag.gx+dx*2.4,-1,1);gy=clamp(drag.gy+dy*2.4,-1,1)});
for(const n of['pointerup','pointercancel'])stage.addEventListener(n,()=>{if(drag&&n==='pointerup'&&moved<.02)next();drag=null;gx=gy=0});
[0,1,2,3].forEach(i=>$('m-'+i).onclick=()=>attack(i));$('b-wake').onclick=wake;$('b-min').onclick=()=>minute(true);
$('b-aod').onclick=()=>{if(litTo)setAod(true);else{setAod(false);guard()}};
function size(){const w=stage.clientWidth,h=stage.clientHeight;R.setPixelRatio(min(devicePixelRatio||1,2));R.setSize(w,h,false);eye.aspect=w/h;eye.position.z=max(660,610/eye.aspect)/2/Math.tan(11*RAD);eye.updateProjectionMatrix()}
const stageSize=new ResizeObserver(size);stageSize.observe(stage);size();
function draw(){const sx=calm?0:.16*sin(t*.55),sy=calm?0:.08*sin(t*.43+1);idle+=((drag?0:1)-idle)*.06;if(!fixed){tx+=(gx+sx*idle-tx)*.12;ty+=(gy+sy*idle-ty)*.12}
 watch.rotation.set(ty*.5,tx*.55,0);pose();const tm=R.toneMapping;R.toneMapping=T.NoToneMapping;R.setRenderTarget(RT);R.render(F,cam);R.setRenderTarget(null);R.toneMapping=tm;R.render(W,eye)}
let fixed=false;
// hits freeze time for a moment, everything else runs in small steps
function advance(dt){const n=max(1,Math.round(dt*240)),h=dt/n;for(let i=0;i<n;i++){real(h);if(stop>0){stop-=h;step(h*.05)}else step(h)}}
shown=clockStr(now());setTime(shown,false);drawHud();drawAod(shown);guard();D.sp.concat(I.sp).forEach(s=>s.x=s.to);
let last=0;function loop(ms){const dt=min(.05,(ms-last)/1000||.016);last=ms;advance(dt);if(clockStr(now())!==shown)minute(false);draw();requestAnimationFrame(loop)}
window.face={advance,draw,wake,attack,minute,setAod,R,set auto(v){auto=v},set offset(v){offset=v;shown=clockStr(now());setTime(shown,false);drawHud();drawAod(shown)},tilt(a,b){fixed=true;tx=a;ty=b}};
stage.classList.add('on');if(!cap){wake();requestAnimationFrame(loop)}

/* ---------- recording for the watch: see engine/record.js ---------- */
{const qs=new T.Scene(),qc=new T.OrthographicCamera(-1,1,1,-1,0,1),qm=new T.Mesh(new T.PlaneGeometry(2,2),new T.MeshBasicMaterial({map:RT.texture}));qs.add(qm);
 const layers={bg:[bg],figure:[D.root,I.root],clock:[clock],hud:[hud.m,...bars.map(b=>b.m)],aod:[aod.m],ring:[ring],beams:[beam,charge,slash,...jets],hits:[burst,shock,sp],words:Object.values(words),rubble:[rk]},all=Object.values(layers).flat();
 face.rec={size(n){R.setPixelRatio(1);R.setSize(n,n,false)},
  show(names){all.forEach(o=>o.layers.mask=0);names.forEach(n=>layers[n].forEach(o=>o.traverse(c=>c.layers.mask=1)));all.forEach(o=>{if(!names.some(n=>layers[n].includes(o)))o.traverse(c=>c.layers.mask=0)})},
  only(objs,not=[]){all.forEach(o=>o.traverse(c=>c.layers.mask=0));objs.forEach(o=>o.traverse(c=>c.layers.mask=1));not.forEach(o=>o.traverse(c=>c.layers.mask=0))},
  shot(clear='#000',type='image/jpeg'){tx=ty=0;pose();cam.position.x+=0;R.setClearColor(clear,1);const tm=R.toneMapping;R.toneMapping=T.NoToneMapping;R.setRenderTarget(RT);R.clear();R.render(F,cam);R.setRenderTarget(null);R.toneMapping=tm;R.render(qs,qc);return R.domElement.toDataURL(type,.97)},
  amb(v){amb=v}}}

const SP=D.sp.concat(I.sp),D0=SP.map(s=>s.d),K0=SP.map(s=>s.k);
face.settle=()=>{queue=[];guard();D.x.k=I.x.k=170;SP.forEach(s=>s.d=2*Math.sqrt(s.k));if(abs(D.x.x)>170)D.x.set(D.home)};
face.reset=()=>{queue=[];auto=false;setAod(false);lit=1;amb=0;guard();SP.forEach((s,i)=>{s.k=K0[i];s.d=D0[i];s.v=0;s.x=s.to});for(const f of[D,I]){f.y=f.vy=f.air=0;f.spinT=f.hs=9}parts.length=rocks.length=0;for(const k in words)words[k].age=9;burstT=shockT=slashT=9;shake=stop=flash=fire=chg=0;clockV=clockY=0;nextBlink=1e9;blink=9;t=0;wakeT=9;seed=7;for(let i=0;i<480;i++)step(1/240)};
face.clips={
 wake:{dur:6.2,run(){wake();nextBlink=1e9;at(2.5,()=>{MOVES[0]()})}},
 tap1:{dur:3.2,run(){MOVES[1]()}},tap2:{dur:4.7,run(){MOVES[2]()}},tap3:{dur:3.6,run(){MOVES[3]()}},tap4:{dur:3,run(){MOVES[0]()}},
 idle:{dur:2.6,run(){at(.3,()=>{blink=0});at(.4,()=>{D.hy.to=.5;D.hr&&(D.hr.to=.08)});at(.9,()=>{I.hy.to=-.42});at(1.6,()=>guard())}},
 minute:{dur:2.9,hide:['hits','rubble'],run(){at(.02,()=>{mood='wide';hop(D,250,.5);I.lift.to=62;I.jet.to=1.2;I.aL.to=-2.4;I.sq.v-=2;I.x.to=88;say('SMASH!',-8,122,.1);jolt(I,.6)});
  at(.85,()=>{I.lift.k=420;I.lift.d=30;I.lift.to=0;I.jet.to=0;I.aL.to=.25;I.lean.to=.25;I.sq.v+=1.5});
  at(1.05,()=>{I.sq.v-=2;hop(D,120,.4)});at(1.4,()=>{I.lift.k=90;I.lift.d=13;I.lean.to=0});at(1.8,()=>{guard();mood='smirk'})}},
 burst:{dur:1.7,only:['hits'],solid:['rubble'],run(){at(.01,()=>{chunks(112,DY);chunks(112,DY-10);hit(112,DY+6,1.15,'#ffe2b0');stop=0;shake=0})}}};
face.main=['bg','figure','beams','hits','rubble','words'];
face.advances=()=>Object.fromEntries([...'0123456789:'].map(c=>[c,adv(c)]));
face.glyph=(c,outline)=>{if(outline){drawAod(c);lit=litTo=0}else{lit=litTo=1;clockY=clockV=0;setTime(c,false);slots[0].x=slots[0].tx=0}};
face.aodShot=()=>{setAod(true);lit=0;for(let i=0;i<480;i++)step(1/240);drawAod('');face.rec.show(['figure']);return face.rec.shot('#000','image/png')};

/* still cut-outs the watch moves by itself */
const frozen=(clip,time,objs,x)=>()=>{face.clips[clip].run();face.advance(time);shake=0;if(x)x();face.rec.only(typeof objs==='function'?objs():objs)};
const wordsOn=()=>Object.values(words).filter(w=>w.visible);
face.sprites={bg:()=>face.rec.only([bg]),d_guard:()=>face.rec.only([D.root]),i_guard:()=>face.rec.only([I.root]),
 d_slash:frozen('tap4',.46,[D.root]),i_clang:frozen('tap4',.62,[I.root]),fx_clang:frozen('tap4',.56,()=>[burst,shock,sp]),w_clang:frozen('tap4',.7,wordsOn),
 i_blast:frozen('tap1',1.2,[I.root]),d_zap:frozen('tap1',1.2,[D.root]),fx_zap:frozen('tap1',1.2,()=>[beam,charge,sp]),w_zap:frozen('tap1',.95,wordsOn),
 i_punch:frozen('tap3',.80,()=>[I.root,...jets]),d_bonk:frozen('tap3',.87,[D.root]),fx_bonk:frozen('tap3',.88,()=>[burst,shock,sp]),w_bonk:frozen('tap3',.95,wordsOn),
 i_lift:frozen('minute',.6,()=>[I.root,...jets]),d_wide:frozen('minute',.6,[D.root]),w_smash:frozen('minute',.25,wordsOn),fx_smash:frozen('burst',.22,()=>[burst,shock,sp,rk])};

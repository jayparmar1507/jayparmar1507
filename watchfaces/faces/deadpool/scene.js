import * as T from 'three';
const $=i=>document.getElementById(i), stage=$('stage');
const {PI,sin,cos,abs,min,max,exp}=Math, clamp=(x,a,b)=>min(b,max(a,x)), mix=(a,b,t)=>a+(b-a)*t;
const ease=t=>t<.5?4*t*t*t:1-(-2*t+2)**3/2, back=t=>1+2.4*(t-1)**3+1.4*(t-1)**2;
const calm=matchMedia('(prefers-reduced-motion:reduce)').matches;

const [model,glyphs]=await Promise.all(['art/model.json','../../engine/digits.json'].map(u=>fetch(u).then(r=>r.json())));
await Promise.all(['900 40px Rubik','700 40px Saira','500 40px Saira'].map(f=>document.fonts.load(f)));

/* ---------- renderer and soft-box reflections ---------- */
const R=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:/cap/.test(location.hash)});
R.toneMapping=T.NeutralToneMapping; R.shadowMap.enabled=true; R.shadowMap.type=T.PCFSoftShadowMap;
stage.append(R.domElement);
const pm=new T.PMREMGenerator(R);
function studio(base,boxes){const s=new T.Scene();s.background=new T.Color(base);
  for(const[x,y,z,w,h,c,k]of boxes){const m=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(k),side:T.DoubleSide}));m.position.set(x,y,z);m.lookAt(0,0,0);s.add(m)}
  return pm.fromScene(s,.03).texture}
const tex=(u)=>new T.TextureLoader().loadAsync('art/'+u).then(t=>{t.colorSpace=T.SRGBColorSpace;t.anisotropy=8;return t});
const [tHF,tHB,tB,tF]=await Promise.all(['head_front.webp','head_back.webp','body.webp','feet.webp'].map(tex));
const geo=d=>{const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(d.p,3));g.setAttribute('normal',new T.Float32BufferAttribute(d.n,3));g.setAttribute('uv',new T.Float32BufferAttribute(d.u,2));g.setIndex(d.i);return g};

/* ---------- the face: 450 units across, like the real screen ---------- */
const F=new T.Scene(), cam=new T.PerspectiveCamera(2*Math.atan(225/1100)*180/PI,1,300,2000);
F.environment=studio('#1a1414',[[0,6,3,7,3,'#fff',5],[-6,1,2,2,6,'#fff',3.2],[6,0,1,1.6,6,'#ffd9c9',3],[0,-5,3,6,2,'#ff5a48',.7]]);
const key=new T.DirectionalLight('#fff',1.5);key.position.set(-130,330,420);key.castShadow=true;key.shadow.mapSize.set(1024,1024);
Object.assign(key.shadow.camera,{left:-230,right:230,top:230,bottom:-230,near:50,far:1100});key.shadow.bias=-.0012;key.shadow.normalBias=1.2;key.shadow.radius=5;
const rimL=new T.DirectionalLight('#ff8a70',2.6);rimL.position.set(-300,120,-190);
const rimR=new T.DirectionalLight('#dfe9ff',2.8);rimR.position.set(320,160,-170);
const fill=new T.HemisphereLight('#fff','#7a2a22',.75);
F.add(key,rimL,rimR,fill);
const lights=[[key,1.5],[rimL,2.6],[rimR,2.8],[fill,.75]];

const EYE={uL:{value:[-75,0,0,75,0,0]},uR:{value:[-75,0,0,75,0,0]},uLook:{value:new T.Vector2()},uGlow:{value:.45},uBig:{value:new T.Vector2(1,1)}};
const vinyl=(map,o={})=>new T.MeshPhysicalMaterial({map,roughness:.44,clearcoat:.45,clearcoatRoughness:.28,envMapIntensity:.55,...o});
const mHead=vinyl(tHF);
mHead.onBeforeCompile=s=>{Object.assign(s.uniforms,EYE);
 s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>
 uniform float uL[6];uniform float uR[6];uniform vec2 uLook;uniform float uGlow;uniform vec2 uBig;
 float eyeD(vec2 p,float ang,float big,float e[6],float s){
   float c=cos(ang),n=sin(ang);vec2 q=vec2(c*p.x+n*p.y,-n*p.x+c*p.y);vec2 r=vec2(71.,46.)*big;
   float l=length(q/r);float f=(1.-l)*l/max(length(q/(r*r)),1e-4);
   float x=p.x*s;
   float top=p.y-(e[0]+e[1]*x+e[2]*x*x), bot=(e[3]+e[4]*x+e[2]*x*x-e[5]*exp(-(x+4.)*(x+4.)/420.))-p.y;
   float a=min(top,bot);float k=9.;float h=clamp(.5+.5*(a-f)/k,0.,1.);return mix(a,f,h)-k*h*(1.-h);}`)
 .replace('#include <map_fragment>',`#include <map_fragment>
 vec2 fp=vec2(70.+vMapUv.x*464.,582.-vMapUv.y*520.);
 vec2 pl=fp-vec2(196.,415.)-uLook, pr=fp-vec2(404.,412.)-uLook;
 float dl=eyeD(pl,.84,uBig.x,uL,1.),dr=eyeD(pr,-.84,uBig.y,uR,-1.);
 float d=max(dl,dr);vec2 pp=fp.x<300.?pl:pr;float aa=max(fwidth(fp.x),.6)*.9;
 float white=smoothstep(-aa,aa,d);
 float rim=smoothstep(-11.,-1.,d)*(1.-white);
 diffuseColor.rgb*=1.-.8*rim;
 float lip=smoothstep(-13.,-9.,d)*(1.-smoothstep(-9.,-5.,d));
 diffuseColor.rgb+=lip*.10*smoothstep(-30.,50.,pp.y);
 float inner=smoothstep(0.,15.,d);
 vec3 wc=mix(vec3(.44,.52,.60),vec3(.93,.96,.98),mix(inner,1.,smoothstep(-20.,45.,pp.y)*.75));
 diffuseColor.rgb=mix(diffuseColor.rgb,wc*.62,white);`)
 .replace('#include <emissivemap_fragment>',`#include <emissivemap_fragment>
 totalEmissiveRadiance+=white*wc*uGlow;`)};
const mesh=(g,m,c=true)=>{const o=new T.Mesh(g,m);o.castShadow=c;o.receiveShadow=true;return o};
const cut={transparent:true,alphaTest:.03};
const S=.376, hero=new T.Group(), rig=new T.Group(), head=new T.Group(), torso=new T.Group();
hero.add(rig);rig.scale.setScalar(S);rig.add(torso,head);
torso.add(mesh(geo(model.body),vinyl(tB,{...cut,roughness:.5})));torso.children[0].position.z=-18;
head.add(mesh(geo(model.headF),mHead),mesh(geo(model.headB),vinyl(tHB)));
head.position.set(0,225,14);
const foot=(d,x,y)=>{const g=new T.Group(),m=mesh(geo(d),vinyl(tF,{...cut,roughness:.55}));m.position.set(-x,-y,0);m.renderOrder=2;g.position.set(x,y,62);g.add(m);torso.add(g);return g};
const fL=foot(model.footL,-112,88),fR=foot(model.footR,132,90);
F.add(hero);

/* numerals he sits on */
const DH=78,DTOP=-75,DY=DTOP-DH/2, clock=new T.Group();F.add(clock);
const mNum=new T.MeshPhysicalMaterial({color:'#f6f2ec',emissive:'#fff',emissiveIntensity:0,roughness:.3,clearcoat:.7,clearcoatRoughness:.18,envMapIntensity:.55});
const mSide=new T.MeshPhysicalMaterial({color:'#b90f16',roughness:.35,clearcoat:.6,envMapIntensity:.7});
const gCache={};
function glyph(ch){return gCache[ch]??=(()=>{const g=glyphs[ch],sh=g.o.map((c,i)=>{const s=new T.Shape(c.map(p=>new T.Vector2(p[0]*DH,p[1]*DH)));if(!i)s.holes=g.h.map(h=>new T.Path(h.map(p=>new T.Vector2(p[0]*DH,p[1]*DH))));return s});
  const e=new T.ExtrudeGeometry(sh,{depth:30,bevelEnabled:true,bevelThickness:4,bevelSize:2.2,bevelOffset:-2.2,bevelSegments:4,curveSegments:8});e.translate(-g.w*DH/2,-DH/2,-17);return e})()}
let slots=[];
const adv=ch=>glyphs[ch].w*DH*.965;
function lay(str){const w=[...str].map(adv),W=w.reduce((a,b)=>a+b,0);let x=-W/2;return w.map(a=>(x+=a)-a/2)}
function setTime(str,anim){
  const xs=lay(str);
  if(str.length!==slots.length){slots.forEach(s=>clock.remove(s.g));slots=[...str].map(()=>{const g=new T.Group();clock.add(g);return{g,ch:'',x:0,t:1}});slots.forEach((s,i)=>s.x=s.g.position.x=xs[i])}
  let k=0;
  slots.forEach((s,i)=>{const ch=str[i];s.tx=xs[i];if(s.ch===ch)return;
    if(s.old)s.g.remove(s.old);s.old=s.cur;s.cur=mesh(glyph(ch),[mNum,mSide]);s.g.add(s.cur);s.ch=ch;s.t=anim&&s.old?-.07*(k++):1;if(s.t===1&&s.old){s.g.remove(s.old);s.old=null}});
}

/* background dots */
const bg=new T.Mesh(new T.PlaneGeometry(620,620),new T.ShaderMaterial({uniforms:{a:{value:new T.Color()},b:{value:new T.Color()},c:{value:new T.Color()},k:{value:1},t:{value:0},am:{value:1}},
 vertexShader:'varying vec2 p;void main(){p=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec2 p;uniform vec3 a,b,c;uniform float k,t,am;
 void main(){float r=length(p-vec2(0.,38.));mat2 m=mat2(.866,.5,-.5,.866);vec2 g=m*p/13.;vec2 f=fract(g)-.5;vec2 cell=(floor(g)+.5)*13.*m;
 float cr=length(cell-vec2(0.,38.));float sz=.62*smoothstep(262.,95.,cr)*(1.+.10*am*sin(t*1.6-cr*.035));
 float d=length(f);float aa=fwidth(d);float dot_=smoothstep(sz+aa,sz-aa,d)*step(.03,sz);
 vec3 col=mix(a,mix(b,c,smoothstep(230.,60.,cr)),dot_);gl_FragColor=vec4(col*k,1.);}`}));
bg.position.z=-120;F.add(bg);

/* seconds ring */
const N=60,ring=new T.InstancedMesh(new T.BoxGeometry(3.4,11,3),new T.MeshBasicMaterial(),N),M=new T.Matrix4(),Q=new T.Quaternion(),Z=new T.Vector3(0,0,1),C=new T.Color();
for(let i=0;i<N;i++){const a=PI/2-i/N*2*PI,q=i%5?1:1.35;M.compose(new T.Vector3(cos(a)*213,sin(a)*213,0),Q.setFromAxisAngle(Z,a-PI/2),new T.Vector3(i%5?1:1.25,q,1));ring.setMatrixAt(i,M);ring.setColorAt(i,C.set(0))}
F.add(ring);

/* small print: date, battery, steps, pulse */
const canvas=()=>{const c=document.createElement('canvas');c.width=c.height=1024;const x=c.getContext('2d');x.scale(1024/450,1024/450);x.translate(225,225);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;
 const m=new T.Mesh(new T.PlaneGeometry(450,450),new T.MeshBasicMaterial({map:t,transparent:true,depthWrite:false}));return{c,x,t,m}};
const hud=canvas(),aod=canvas();hud.m.position.z=-2;aod.m.position.z=42;aod.m.scale.setScalar(1058/1100);aod.m.renderOrder=9;F.add(hud.m,aod.m);
const icon={bolt:'M2-11L-7 2H-1L-3 11L7-3H1Z',heart:'M0 9C-14-1-9-10-4-9C-1-9 0-6 0-5C0-6 1-9 4-9C9-10 14-1 0 9Z',step:'M-5-10C-1-10 0-6-1-2L-7-1C-9-6-8-10-5-10ZM-7 2L-2 1C-1 5-6 6-7 2ZM5-6C9-6 9-2 8 3L2 2C1-2 2-6 5-6ZM2 5L7 6C6 10 1 9 2 5Z'};
const SK=[
 {a:'#000',b:'#3a0306',c:'#a30d14',ink:'#fff',sub:'#ff5a50',on:'#ff2a24',off:'#3a2222',num:'#f6f2ec',side:'#b90f16',env:.55},
 {a:'#ffc20a',b:'#ffa800',c:'#f58d00',ink:'#1a0a04',sub:'#b0060d',on:'#1a0a04',off:'#e29a00',num:'#fffaf2',side:'#1c1416',env:.7},
 {a:'#efede9',b:'#dedad4',c:'#c9c3bb',ink:'#1b1213',sub:'#c20d15',on:'#c20d15',off:'#cbc6bf',num:'#c9141b',side:'#1d1517',env:.75}];
let skin=0,offset=0,shown='',lit=1,litTo=1;
const now=()=>new Date(Date.now()+offset*6e4);
const clockStr=d=>`${d.getHours()%12||12}:${String(d.getMinutes()).padStart(2,'0')}`;
function drawHud(){const{x,t}=hud,k=SK[skin],d=now();x.clearRect(-225,-225,450,450);x.textAlign='center';
 const put=(X,Y,ic,val,lab)=>{x.save();x.translate(X,Y);x.fillStyle=k.sub;x.save();x.translate(0,-26);x.scale(.95,.95);x.fill(new Path2D(icon[ic]));x.restore();x.fillStyle=k.ink;x.font='700 25px Saira';x.fillText(val,0,8);x.font='500 15px Saira';x.fillText(lab,0,25);x.restore()};
 put(-146,-60,'bolt','82%','battery');put(146,-60,'heart','72','bpm');
 put(158,18,'step','6,240','steps');
 x.fillStyle=k.ink;x.font='700 25px Saira';x.fillText(d.getDate()+' '+d.toLocaleDateString('en',{month:'short'}),-156,24);
 x.fillStyle=k.sub;x.font='700 17px Saira';x.fillText(d.toLocaleDateString('en',{weekday:'long'}).replace(/(Wed)nesday|(Thu)rsday|(Sat)urday/,'$1$2$3'),-156,2);
 t.needsUpdate=true}
function drawAod(str){const{x,t}=aod;x.clearRect(-225,-225,450,450);x.strokeStyle='#d8d2cc';x.lineWidth=1.7;x.lineJoin='round';const xs=lay(str);
 [...str].forEach((ch,i)=>{const g=glyphs[ch];for(const c of[...g.o,...g.h]){x.beginPath();c.forEach(([a,b],j)=>{const X=xs[i]+(a-g.w/2)*DH,Y=-(DY-DH/2+b*DH);j?x.lineTo(X,Y):x.moveTo(X,Y)});x.closePath();x.stroke()}});t.needsUpdate=true}
function setSkin(i){skin=i;const k=SK[i],u=bg.material.uniforms;u.a.value.set(k.a);u.b.value.set(k.b);u.c.value.set(k.c);mNum.color.set(k.num);mNum.emissive.set(k.num);mSide.color.set(k.side);drawHud();[0,1,2].forEach(j=>$('s-'+j).setAttribute('aria-pressed',j===i))}

/* ---------- acting ---------- */
class Spring{constructor(k,d,x=0){Object.assign(this,{k,d,x,v:0,to:x})}step(h){this.v+=((this.to-this.x)*this.k-this.v*this.d)*h;this.x+=this.v*h}}
const yaw=new Spring(150,3.6),pitch=new Spring(170,3.4),roll=new Spring(140,3.2),neck=new Spring(320,5),squash=new Spring(420,11),press=new Spring(380,13),lean=new Spring(90,7),kL=new Spring(120,5),kR=new Spring(120,5);
const springs=[yaw,pitch,roll,neck,squash,press,lean,kL,kR];
//            top slope curve bottom slope bump
const LID={open:[-75,0,0,75,0,0],smirk:[-75,0,0,30,0,13],shut:[1,0,.004,10,0,0],wink:[-9,0,.0085,3,0,0],flat:[-20,0,0,24,0,0],angry:[-22,.62,0,75,0,0],wide:[-90,0,0,90,0,0],glad:[-75,0,0,16,0,9]};
const MOOD={smirk:['open','smirk'],wink:['open','wink'],bored:['flat','flat'],angry:['angry','angry'],wide:['wide','wide'],glad:['glad','glad'],shut:['shut','shut'],open:['open','open']};
let amb=1,script=true,mood='smirk',big=1,hy=0,vy=0,air=false,spinT=9,nextBlink=2,blink=9,t=0,wakeT=9,tapN=0,busy=0,lookX=0,lookY=0;
// time, yaw, pitch, roll, mood, look
const IDLE=[[0,0,0,0,'smirk',0,0],[1.7,.42,.02,.05,'open',7,0],[3.4,-.40,.03,-.06,'smirk',-7,0],[5.1,-.08,.20,0,'bored',0,9],[6.7,0,-.05,.17,'wink',0,0],[8.3,.12,-.18,-.04,'open',3,-9],[9.7,0,0,-.13,'glad',0,0],[11.4,0,0,0,'smirk',0,0]],LOOP=13;
let idleI=-1;
function land(p){squash.v-=2.6*p;press.v-=95*p;neck.v-=230*p;pitch.v+=3.6*p;roll.v+=(tapN%2?1:-1)*1.8*p;kL.v-=9*p;kR.v-=7*p}
function hop(v,p=1){vy=v;air=p;squash.v+=1.2;kL.v+=8;kR.v+=8}
function wake(){setAod(false);queue=[];lit=.0;litTo=1;wakeT=0;hy=330;vy=0;air=1.25;mood='shut';busy=1.5;springs.forEach(s=>{s.x=s.to=0;s.v=0});slots.forEach((s,i)=>s.t=1);nextBlink=t+3;later(.62,()=>mood='wide');later(1.35,()=>mood='smirk')}
function tap(){if(lit<.5)return wake();const n=tapN++%3;busy=2;
 if(n===0){spinT=0;mood='wide';hop(120,.4);later(1.05,()=>{mood='bored';roll.v+=5;pitch.v+=2});later(1.9,()=>mood='smirk')}
 if(n===1){mood='wink';roll.to=.24;yaw.to=.12;pitch.to=-.04;lean.to=.05;later(1.5,()=>{lean.to=0;roll.to=0;yaw.to=0;mood='smirk'})}
 if(n===2){mood='angry';pitch.to=.12;hop(205);later(.36,()=>hop(170,.8));later(1.6,()=>{pitch.to=0;mood='smirk'})}}
function minute(user){if(user)offset++;const s=clockStr(now());drawHud();drawAod(s);shown=s;setTime(s,true);if(lit>.5){busy=1.7;mood='wide';pitch.to=.22;yaw.to=.1;later(.10,()=>hop(215));later(.95,()=>{pitch.to=0;yaw.to=0;mood='glad'});later(1.7,()=>mood='smirk')}}
function setAod(on){litTo=on?0:1;$('b-aod').setAttribute('aria-pressed',on);if(on){queue=[];lookX=lookY=0;mood='open';springs.forEach(s=>s.to=0)}}
let queue=[];const later=(d,f)=>queue.push([t+d,f]);
const lids=[LID.open.slice(),LID.smirk.slice()];

function step(h){t+=h;
 queue=queue.filter(([a,f])=>a>t||(f(),false));
 busy=max(0,busy-h);
 lit+=clamp(litTo-lit,-h*2.6,h*2.6);
 if(script&&!calm&&!busy&&litTo){const p=t%LOOP;let i=IDLE.findLastIndex(k=>p>=k[0]);if(i!==idleI){idleI=i;const k=IDLE[i];yaw.to=k[1];pitch.to=k[2];roll.to=k[3];mood=k[4];lookX=k[5];lookY=k[6];if(i%2){kL.v+=6;later(.25,()=>kR.v+=6)}else lean.v+=.25}}
 if(busy)idleI=-1,lookX*=.95,lookY*=.95;
 if(!calm&&litTo){kL.to=.10*amb*sin(t*2.1);kR.to=.10*amb*sin(t*2.1+1.9);}
 if(air){vy-=1500*h;hy+=vy*h;if(hy<=0){hy=0;vy=0;land(air);air=0}}
 springs.forEach(s=>s.step(h));
 squash.x=clamp(squash.x,-.2,.2);
 spinT+=h;wakeT+=h;
 if(t>nextBlink){blink=0;nextBlink=t+2.2+((t*7.3)%2.4)}blink+=h;
 slots.forEach((s,i)=>{if(s.t<1)s.t+=h*1.9;s.x+=(s.tx-s.x)*min(1,h*12)});
 const m=MOOD[mood],q=1-exp(-h*20),b=litTo&&blink<.16&&mood!=='wink'?1:0;
 [0,1].forEach(e=>{const to=b?LID.shut:LID[m[e]];for(let j=0;j<6;j++)lids[e][j]+=(to[j]-lids[e][j])*(b?1-exp(-h*60):q)});
 big+=((mood==='wide'?1.13:1)-big)*q;
}
let tx=0,ty=0,lift=-1,figK=1;
function pose(){
 const w=clamp(spinT/.95,0,1),spin=ease(w)*2*PI*(spinT<.95?1:0), br=litTo?sin(t*2.4)*.006*amb:0;
 head.rotation.set(pitch.x+ty*.25,yaw.x+spin+tx*.3,roll.x,'YXZ');head.position.y=225+neck.x*.35-(w<1?-10*sin(w*PI):0);
 const q=squash.x+br;rig.scale.set(S*(1-q*.6),S*(1+q),S*(1-q*.6));rig.rotation.z=lean.x;rig.rotation.y=yaw.x*.12+tx*.15;
 hero.position.set(0,DTOP+hy+press.x*.12+lift,2);hero.scale.setScalar((1+clamp(hy/330,0,1)*.12)*figK);
 fL.rotation.set(-kL.x*.9,0,kL.x*.25);fR.rotation.set(-kR.x*.9,0,-kR.x*.25);
 slots.forEach((s,i)=>{const p=clamp(s.t,0,1),W=clamp((wakeT-i*.05)/.5,0,1);s.g.position.set(s.x,DY+press.x*.12-(1-back(W))*120,0);
  s.cur.rotation.x=p<1?-(1-back(p))*PI*.62:0;s.cur.position.y=(1-ease(p))*-70;s.cur.scale.setScalar(p<=0?.001:1);
  if(s.old){s.old.rotation.x=ease(p)*PI*.7;s.old.position.y=-ease(p)*95;s.old.scale.setScalar(max(.001,1-p*p));if(s.t>=1){s.g.remove(s.old);s.old=null}}});
 EYE.uL.value=lids[0];EYE.uR.value=lids[1];EYE.uLook.value.set(clamp(lookX+tx*10,-11,11),clamp(lookY+ty*8,-10,10));EYE.uBig.value.set(big,big);EYE.uGlow.value=mix(.34,.45,lit);
 mNum.emissiveIntensity=.24*lit;for(const[l,v]of lights)l.intensity=v*lit;F.environmentIntensity=lit;
 bg.material.uniforms.k.value=lit;bg.material.uniforms.t.value=calm?0:t;bg.material.uniforms.am.value=amb;hud.m.material.opacity=lit*clamp((wakeT-.5)*3,0,1);aod.m.material.opacity=1-lit;aod.m.visible=lit<.99;
 const d=now(),sec=(d.getSeconds()+d.getMilliseconds()/1000)*clamp(wakeT/1.1,0,1),k=SK[skin],on=new T.Color(k.on),off=new T.Color(k.off);
 for(let i=0;i<N;i++){C.copy(off).lerp(on,clamp(sec-i+1,0,1)).multiplyScalar(lit);ring.setColorAt(i,C)}ring.instanceColor.needsUpdate=true;
 cam.position.set(-tx*150,ty*120,1100);cam.lookAt(0,0,0);
}

/* ---------- the watch around it ---------- */
const W=new T.Scene(),eye=new T.PerspectiveCamera(22,1,400,4000),watch=new T.Group();W.add(watch);
W.environment=studio('#3a1512',[[0,8,2,12,5,'#fff',5],[-8,2,1,5,9,'#fff',3.4],[8,0,1,4,9,'#fff',2.6],[0,-8,2,10,4,'#ff6a55',1.6]]);
const RT=new T.WebGLRenderTarget(1024,1024,{type:T.HalfFloatType,samples:4,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter});RT.texture.anisotropy=8;
const metal=new T.MeshPhysicalMaterial({color:'#8f9299',metalness:1,roughness:.36}),rubber=new T.MeshStandardMaterial({color:'#1d1d21',roughness:.62,envMapIntensity:.9});
const prof=[[0,-150],[205,-150],[250,-132],[271,-100],[278,-66],[277,-34],[270,-14],[262,-6],[255,-4],[252,-8]].map(p=>new T.Vector2(...p));
const curve=new T.SplineCurve(prof.slice(1)).getPoints(60);
const casing=new T.Mesh(new T.LatheGeometry([prof[0],...curve],160),metal);casing.rotation.x=PI/2;casing.geometry.computeVertexNormals();
const bezel=new T.Mesh(new T.CircleGeometry(254,160),new T.MeshPhysicalMaterial({color:'#030303',roughness:.12,envMapIntensity:.5}));bezel.position.z=-5;
const screen=new T.Mesh(new T.CircleGeometry(225,160),new T.MeshBasicMaterial({map:RT.texture}));screen.position.z=-4;
const glass=new T.Mesh(new T.CircleGeometry(253,160),new T.MeshPhysicalMaterial({color:'#000',roughness:.04,transparent:true,opacity:.0,envMapIntensity:1,blending:T.AdditiveBlending,depthWrite:false}));glass.position.z=-2;
glass.material.opacity=.16;
watch.add(casing,bezel,screen,glass);
// four short horns hold a band that starts under the case and bends away round the wrist
const horn=(()=>{const h=new T.Shape();h.moveTo(150,150);h.lineTo(236,96);h.bezierCurveTo(222,170,206,214,190,246);h.quadraticCurveTo(184,258,172,258);h.lineTo(160,258);h.closePath();
 return new T.ExtrudeGeometry(h,{depth:46,bevelEnabled:true,bevelSize:10,bevelThickness:12,bevelSegments:8,curveSegments:24})})();
for(const s of[1,-1]){const g=new T.Group();
 for(const m of[1,-1]){const l=new T.Mesh(horn,metal);l.position.z=-112;l.scale.x=m;l.material.side=T.DoubleSide;g.add(l)}
 const b=new T.BoxGeometry(312,400,34,40,60,6),p=b.attributes.position;
 for(let i=0;i<p.count;i++){const y=p.getY(i)+200,u=p.getX(i)/156,k=y/400,e=abs(u)**10;p.setXYZ(i,u*(158-22*min(1,k*1.6)),y+165,p.getZ(i)*(1-.45*e)-80-max(0,k-.12)**1.8*300)}
 b.computeVertexNormals();const st=new T.Mesh(b,rubber);g.add(st);g.rotation.z=s>0?0:PI;watch.add(g)}
for(const y of[66,-66]){const b=new T.Mesh(new T.CapsuleGeometry(13,46,8,24),metal);b.scale.set(.75,1,1.25);b.position.set(281,y,-72);b.rotation.z=y>0?.225:-.225;b.position.x=271;watch.add(b)}
const wk=new T.DirectionalLight('#fff',1.6);wk.position.set(-300,600,800);W.add(wk);

/* ---------- running it ---------- */
let gx=0,gy=0,drag=null,moved=0,idleTilt=1;
stage.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,gx,gy};moved=0;stage.setPointerCapture(e.pointerId)});
stage.addEventListener('pointermove',e=>{if(!drag)return;const r=stage.getBoundingClientRect(),dx=(e.clientX-drag.x)/r.width,dy=(e.clientY-drag.y)/r.height;moved=max(moved,abs(dx)+abs(dy));gx=clamp(drag.gx+dx*2.4,-1,1);gy=clamp(drag.gy+dy*2.4,-1,1)});
for(const n of['pointerup','pointercancel'])stage.addEventListener(n,e=>{if(drag&&n==='pointerup'&&moved<.02)tap();drag=null;gx=gy=0});
$('b-wake').onclick=wake;$('b-tap').onclick=tap;$('b-min').onclick=()=>minute(true);$('b-aod').onclick=()=>litTo?setAod(true):(setAod(false),mood='smirk');
[0,1,2].forEach(i=>$('s-'+i).onclick=()=>setSkin(i));
function size(){const w=stage.clientWidth,h=stage.clientHeight,d=min(devicePixelRatio||1,2);R.setPixelRatio(d);R.setSize(w,h,false);eye.aspect=w/h;const need=max(660,610/eye.aspect);eye.position.z=need/2/Math.tan(11*PI/180);eye.updateProjectionMatrix()}
const watchSize=new ResizeObserver(size);watchSize.observe(stage);size();
function draw(){
 const sx=calm?0:.20*sin(t*.55),sy=calm?0:.10*sin(t*.43+1);idleTilt+=((drag?0:1)-idleTilt)*.06;
 const X=gx+sx*idleTilt,Y=gy+sy*idleTilt;tx+=(X-tx)*.12;ty+=(Y-ty)*.12;
 watch.rotation.set(ty*.5,tx*.55,0);pose();
 const tm=R.toneMapping;R.toneMapping=T.NoToneMapping;R.setRenderTarget(RT);R.render(F,cam);R.setRenderTarget(null);R.toneMapping=tm;R.render(W,eye)}
function advance(dt){let n=max(1,Math.round(dt*240));for(let i=0;i<n;i++)step(dt/n)}
shown=clockStr(now());setTime(shown,false);slots.forEach(s=>s.x=s.tx);drawAod(shown);setSkin(0);
let last=0;
function loop(ms){const dt=min(.05,(ms-last)/1000||.016);last=ms;advance(dt);if(clockStr(now())!==shown)minute(false);draw();requestAnimationFrame(loop)}
window.face={advance,draw,wake,tap,minute,setAod,setSkin,R,set offset(v){offset=v;shown=clockStr(now());setTime(shown,false);drawHud();drawAod(shown)},tilt(a,b){gx=a;gy=b;idleTilt=0},jump(){tx=gx;ty=gy}};
stage.classList.add('on');
if(!/cap/.test(location.hash)){wake();requestAnimationFrame(loop)}

face.setSkin(0);

/* ---------- recording for the watch: see engine/record.js ---------- */
{const qs=new T.Scene(),qc=new T.OrthographicCamera(-1,1,1,-1,0,1),qm=new T.Mesh(new T.PlaneGeometry(2,2),new T.MeshBasicMaterial({map:RT.texture}));qs.add(qm);
 const layers={bg:[bg],figure:[hero],clock:[clock],hud:[hud.m],aod:[aod.m],ring:[ring]},all=Object.values(layers).flat();
 face.rec={size(n){R.setPixelRatio(1);R.setSize(n,n,false)},
  show(names){all.forEach(o=>o.layers.mask=0);names.forEach(n=>layers[n].forEach(o=>o.traverse(c=>c.layers.mask=1)));all.forEach(o=>{if(!names.some(n=>layers[n].includes(o)))o.traverse(c=>c.layers.mask=0)})},
  only(objs,not=[]){all.forEach(o=>o.traverse(c=>c.layers.mask=0));objs.forEach(o=>o.traverse(c=>c.layers.mask=1));not.forEach(o=>o.traverse(c=>c.layers.mask=0))},
  shot(clear='#000',type='image/jpeg'){tx=ty=0;pose();cam.position.x+=0;R.setClearColor(clear,1);const tm=R.toneMapping;R.toneMapping=T.NoToneMapping;R.setRenderTarget(RT);R.clear();R.render(F,cam);R.setRenderTarget(null);R.toneMapping=tm;R.render(qs,qc);return R.domElement.toDataURL(type,.97)},
  amb(v){amb=v}}}

const rest=()=>{yaw.to=pitch.to=roll.to=lean.to=0;lookX=lookY=0;mood='smirk'};
face.settle=()=>{rest();springs.forEach(s=>s.d=2*Math.sqrt(s.k))};
const D0=springs.map(s=>s.d);
face.reset=()=>{queue=[];script=false;lift=14;figK=.95;setAod(false);lit=1;hy=vy=0;air=0;amb=0;spinT=9;rest();springs.forEach((s,i)=>{s.x=s.to=s.v=0;s.d=D0[i]});nextBlink=1e9;t=0;wakeT=9;blink=9;for(let i=0;i<480;i++)step(1/240)};
const look=(y,p,r,m,x=0,z=0)=>()=>{yaw.to=y;pitch.to=p;roll.to=r;mood=m;lookX=x;lookY=z},bl=()=>{blink=0};
face.clips={
 wake:{dur:8.8,run(){wake();nextBlink=1e9;at_(2.3,look(.42,.02,.05,'open',7));at_(3.0,bl);at_(3.6,look(-.4,.03,-.06,'smirk',-7));at_(4.9,look(-.08,.2,0,'bored',0,9));at_(6.1,look(.05,-.05,.18,'wink'));at_(7.2,look(0,0,0,'glad'))}},
 tap1:{dur:3,run(){tapN=0;tap()}},tap2:{dur:2.7,run(){tapN=1;tap()}},tap3:{dur:2.9,run(){tapN=2;tap()}},
 idle:{dur:2.6,run(){at_(.3,bl);at_(.5,look(.16,.02,.06,'smirk',5));at_(1.5,look(0,0,0,'smirk'))}},
 minute:{dur:2.4,run(){busy=9;mood='wide';yaw.to=.12;pitch.to=.2;at_(.02,()=>hop(215));at_(.95,()=>{pitch.to=0;yaw.to=0;mood='glad'})}}};
function at_(d,f){queue.push([t+d,f])}
face.main=['bg','figure'];
face.advances=()=>Object.fromEntries([...'0123456789:'].map(c=>[c,adv(c)]));
face.glyph=(c,outline)=>{if(outline){drawAod(c);lit=litTo=0}else{lit=litTo=1;setTime(c,false);slots[0].x=slots[0].tx=0}};
face.aodShot=()=>{setAod(true);lit=0;for(let i=0;i<480;i++)step(1/240);drawAod('');face.rec.show(['figure']);return face.rec.shot('#000','image/png')};

/* still cut-outs the watch moves by itself */
const headPose=(y,p,r,m,x=0,z=0)=>()=>{look(y,p,r,m,x,z)();springs.forEach(s=>{s.x=s.to;s.v=0});for(let i=0;i<240;i++)step(1/240);face.rec.only([head])};
face.sprites={bg:()=>face.rec.only([bg]),body:()=>face.rec.only([hero],[head]),front:headPose(0,0,0,'smirk'),right:headPose(.42,.02,.04,'open',7),left:headPose(-.42,.03,-.05,'smirk',-7),down:headPose(-.06,.2,0,'bored',0,9),wink:headPose(.05,-.05,.16,'wink'),wide:headPose(.08,.06,0,'wide'),angry:headPose(0,.12,0,'angry')};

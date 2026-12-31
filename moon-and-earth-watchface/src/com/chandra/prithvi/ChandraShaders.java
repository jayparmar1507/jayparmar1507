package com.chandra.prithvi;

/** What the graphics chip does for the Moon. Lengths are in units of a screen 450 wide, y up, the middle nought; on the Moon, one is its radius. */
final class ChandraShaders {
    private ChandraShaders() { }

    private static final String TOP = "#version 300 es\nprecision highp float; precision highp int; precision highp sampler2D;\nuniform float uPx; uniform vec2 uHalf; vec2 dial(vec2 f){ return (f-uHalf)*uPx; }\n";

    static final String FULL_V = "#version 300 es\nvoid main(){ gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.); }";

    /** The Moon alone, in true light; drawn anew only when the light or the view has changed. The last number says how much of the sky it covers.
     *  Shadows need no search: for every point it is known how high the hills stand in front of a sun in the west and in the east. */
    static final String MOON_F = TOP + "out vec4 o; uniform sampler2D uSlope,uHorizon,uBright; uniform vec3 uSun,uOld,uAim; uniform float uFade,uEarth,uGain,uFrom,uDay;\n"
        + "float lit(vec3 N,vec3 n,vec3 s,float w,float e0,float soft){ float e=dot(N,s),open=clamp(.5+(e-e0)/soft,0.,1.),m=max(dot(n,s),0.)*open*open*(3.-2.*open)*smoothstep(-.115,-.075,e); return m*(1.24/(m+w)+.38); }\n"
        + "vec3 ground(vec2 q,float lod){ float r2=min(dot(q,q),.999),z=sqrt(1.-r2); vec2 at=q*.4883+.5,m=(textureLod(uSlope,at,lod).rg-.5)*1.5,h=textureLod(uHorizon,at,lod).rg; h=h*h*.62-.10; float a=textureLod(uBright,at,lod).r; a=a*a*1.10; vec3 N=vec3(q,z),n=normalize(N+vec3(m,-dot(m,q)/max(z,.25))*1.25);\n"
        + "  vec2 E=vec2(z,-q.x)/sqrt(z*z+q.x*q.x+1e-6); float mu=max(n.z,.06),soft=.011+.004*lod; float ref=lit(N,n,uSun,mu,mix(h.r,h.g,smoothstep(-.12,.12,dot(uSun.xz,E))),soft); if(uFade>.002) ref+=uFade*lit(N,n,uOld,mu,mix(h.r,h.g,smoothstep(-.12,.12,dot(uOld.xz,E))),soft);\n"
        + "  return a*(ref*uDay*1.02*mix(vec3(.93,.975,1.05),vec3(1.035,1.,.955),smoothstep(.35,.95,a))+uEarth*vec3(.60,.80,1.25)*(.35+.65*z)); }\n"
        + "void main(){ vec2 f=gl_FragCoord.xy,p=dial(f); if(dot(p,p)>46300.){ o=vec4(0.,0.,0.,1.); return; } float R=uAim.z,px=uPx/R; vec2 q=p/R+uAim.xy; float l=length(q); vec3 c=vec3(0.); float k=clamp((1.-l)/px+.5,0.,1.);\n"
        // uDay: a crescent too close to the Sun cannot be seen from the Earth; four looks for every point of the screen, so that fine shadows neither break up nor turn grey
        + "  if(k>0.){ float lod=max(log2(px*2048.*.4883)-.75,0.); for(int i=0;i<4;i++){ vec2 d=i==0?vec2(.125,.375):i==1?vec2(-.375,.125):i==2?vec2(.375,-.125):vec2(-.125,-.375); vec2 u=q+d*px; float lu=length(u); c+=ground(lu>.9995?u*.9995/lu:u,lod); } c*=.25*k; }\n"
        // kept as a square root in a plain picture of 8 bits: fine steps in the dark, and every graphics chip can draw into one
        + "  float far=max(l-1.,0.); vec2 s=normalize(uSun.xy+1e-5); c+=vec3(.0126,.0165,.024)*exp(-far*9.)*(1.-k)*(.35+.65*max(0.,dot(q/max(l,.01),s)))*uFrom; c=sqrt(min(c*uGain,4.)*.25); float z=fract(52.9829189*fract(dot(f+3.7,vec2(.06711056,.00583715)))); o=vec4(c+(z-.5)/255.,k); }";

    /** Stars, markers, the light of the seconds, the hands and the date, over the Moon. */
    static final String DIAL_F = TOP + "out vec4 o; uniform sampler2D uMoon,uEnv,uBright,uDates; uniform mat3 uLamp; uniform vec4 uHand,uSecond; uniform vec2 uSky,uTile; uniform float uTime,uAod,uInk,uGrain,uStars; const float TAU=6.2831853;\n"
        + "float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); } float cov(float d){ return clamp(.5-d/uPx,0.,1.); } float rim(float d,float w){ float hi=min(d+.5*uPx,0.),lo=d-.5*uPx; return clamp((hi-max(lo,-w))/max(hi-lo,.01),0.,1.); } vec2 turn(vec2 p,vec2 a){ return vec2(p.x*a.x-p.y*a.y,p.x*a.y+p.y*a.x); }\n"
        + "vec3 tone(vec3 c){ c=c/(1.+c*.05); return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.); } void over(inout vec3 c,vec3 a,float k){ c=mix(c,tone(a),k); } vec3 lift(vec3 s,vec3 t,float k){ return sqrt(s*s+t*t*k*k); }\n"
        + "vec3 env(vec3 r,float lod){ r=uLamp*r; vec2 q=r.xy/sqrt(max(2.+2.*r.z,.08)); return textureLod(uEnv,q*.5+.5,lod).rgb; }\n"
        // rim: how much of what a point of the screen shows of a shape belongs to an edge w wide, so that thin edges stay even lines
        // a cut and polished hand: two long facets that meet on a ridge, and a fine bevel; w is half its width at height y
        + "float leaf(float y,float a,float b,float w0,float w1,float tip){ float t=clamp((y-a)/(b-a),0.,1.); return mix(mix(w0,w1,smoothstep(0.,.62,t)),tip,pow(smoothstep(.55,1.,t),1.25)); }\n"
        + "struct Hand{ float d; vec3 n,b; float x,e,r; }; Hand hand(vec2 q,float a,float b,float w0,float w1,float tip,float steep){ float w=leaf(q.y,a,b,w0,w1,tip),end=max(a-q.y,q.y-b),d=max(abs(q.x)-w,end),g=(leaf(q.y+.35,a,b,w0,w1,tip)-leaf(q.y-.35,a,b,w0,w1,tip))/.7,s=q.x<0.?-1.:1.; vec3 n=vec3(s*steep,-g*steep*.8,1.),v=abs(q.x)-w>end?vec3(s*.95,-g*.9,1.):vec3(0.,q.y-b>a-q.y?.9:-.9,1.); return Hand(d,normalize(n),normalize(v),q.x/max(w,.01),rim(d,.62),clamp(.5+abs(q.x)/uPx,.5,1.)); }\n"
        + "vec3 steel(vec3 n,vec2 a,vec3 tint,float rough){ n=vec3(n.x*a.x+n.y*a.y,-n.x*a.y+n.y*a.x,n.z); vec3 r=reflect(vec3(0.,0.,-1.),n); return env(r,max(rough-2.,0.))*(tint+(1.-tint)*pow(1.-clamp(n.z,0.,1.),5.)); }\n"
        + "vec3 blade(Hand h,vec2 a,vec3 tint,float rough){ vec3 s=mix(steel(vec3(-h.n.x,h.n.yz),a,tint,rough),steel(h.n,a,tint,rough),h.r); return mix(s,steel(h.b,a,tint,rough+.8)*.75+tint*.10,h.e*.8); }\n"
        + "void main(){ vec2 f=gl_FragCoord.xy,p=dial(f); float l=length(p); if(l>215.){ o=vec4(0.,0.,0.,1.); return; } vec4 m=texelFetch(uMoon,ivec2(f),0); vec3 c=m.rgb*m.rgb*4.; float on=1.-uAod;\n"
        + "  if(m.a<1.&&uStars>0.){ vec3 s=vec3(0.); vec2 w=p+uSky,g=w/5.; float t=max(uPx*.52,.34); for(int k=0;k<2;k++){ vec2 i=floor(g),u=fract(g)-.5; float h=hash(i+float(k)*17.); if(h>.935){ vec2 v=vec2(hash(i+3.1),hash(i+7.7))-.5; float d=length(u-v*.7)*5.*(k==0?1.:.7); s+=vec3(.75,.88,1.1)*exp(-d*d/(t*t))*(h-.93)*9.*min(1.,.36/t)*(.75+.25*sin(uTime*2.+h*900.)); } g=mat2(.8,.6,-.6,.8)*w/7.+31.; } c+=s*(1.-m.a)*uStars; }\n"
        + "  c*=1.-smoothstep(170.,206.,l); float turnOf=atan(p.x,p.y)/TAU; vec2 q[2]; float len[2],wide[2]; len[0]=112.; len[1]=165.; wide[0]=6.4; wide[1]=4.6;\n"
        // what the hands and their middle keep the light from
        + "  float dark=1.; for(int i=0;i<2;i++){ vec2 a=i==0?uHand.xy:uHand.zw; q[i]=turn(p,a); vec2 v=turn(p-vec2(2.6,-4.6)*(1.+float(i)*.45),a); if(abs(v.x)<13.&&on>0.){ float d=max(abs(v.x)-leaf(v.y,-24.,len[i],2.4,wide[i],.35),max(-24.-v.y,v.y-len[i])); dark*=1.-.62*on*(1.-smoothstep(-2.5,4.5,d)); } } c*=dark; float hub=1.-.5*on*(1.-smoothstep(6.,11.5,length(p-vec2(1.6,-2.6)))); c*=hub;\n"
        // the light of the seconds draws a tail along the rim
        + "  vec2 sv=turn(p,uSecond.xy)-vec2(0.,196.5); float sd=length(sv); if(on>0.&&l>185.){ float back=fract(uSecond.z-turnOf+1.),rr=abs(l-196.5); c+=vec3(.78,1.04,1.63)*exp(-back*26.)*exp(-rr*rr/1.1)*step(back,.5)*on; if(sd<9.) c*=1.-.8*exp(-max(sd-4.3,0.)*.6)*on; }\n"
        + "  vec2 dt=(p-vec2(0.,-120.))/vec2(22.,13.); c*=1.-mix(.80,.62,uAod)*(1.-uInk)*exp(-dot(dt,dt)*1.1); c=tone(c);\n"
        // sixty fine lines and twelve cut markers
        + "  if(l>170.){ float k60=floor(turnOf*60.+.5),k12=floor(turnOf*12.+.5),a=k60/60.*TAU; vec2 v=turn(p,vec2(cos(a),sin(a))); if(mod(k60,5.)!=0.) over(c,vec3(.198,.242,.308),cov(max(abs(v.x)-.42,max(199.-v.y,v.y-204.)))*.9*on);\n"
        + "    a=k12/12.*TAU; vec2 b=vec2(cos(a),sin(a)); v=turn(p,b); bool twelve=abs(k12)<.5||abs(k12)>11.5; if(twelve) v.x=abs(v.x)-4.6; float w=twelve?2.:2.1; Hand h=hand(v,twelve?181.:mod(k12,3.)==0.?183.:189.,204.,w,w,w,.75); if(h.d<1.) over(c,mix(lift(blade(h,b,vec3(.88,.91,.96),1.5)*1.1,vec3(.88,.91,.96),.34),vec3(.16,.19,.24),uAod),cov(h.d)); }\n"
        + "  if(on>0.&&sd<6.){ vec2 u=sv/4.3; vec3 n=vec3(u,sqrt(max(0.,1.-dot(u,u)))); float a=textureLod(uBright,u*.481+.5,6.5).r; over(c,vec3(1.045,1.12,1.23)*a*a*(max(0.,dot(n,vec3(-.342,.733,.587)))*1.7+.05),cov(sd-4.3)*on); }\n"
        // hands of blued steel
        + "  for(int i=0;i<2;i++){ if(abs(q[i].x)>8.) continue; vec2 a=i==0?uHand.xy:uHand.zw; Hand h=hand(q[i],-24.,len[i],2.4,wide[i],.35,.62); if(h.d>1.) continue; float lume=cov(max(abs(q[i].x)-(i==0?1.05:.8),max(30.-q[i].y,q[i].y-(i==0?92.:142.)))); vec3 s=lift(blade(h,a,vec3(.075,.165,.47),1.2)*1.25+vec3(.004,.010,.030),vec3(.11,.29,.80),.36*(1.+.38*clamp(q[i].x/uPx,-1.,1.))); s=mix(s,blade(h,a,vec3(.55,.68,.92),1.),rim(h.d,.78)*.85); s=mix(s,vec3(.59,.76,1.),lume)*hub;\n"
        + "    over(c,mix(s,vec3(.17,.21,.28)*rim(h.d,1.)+vec3(.20,.26,.34)*lume,uAod),cov(h.d)); }\n"
        + "  if(l<9.){ vec3 s=vec3(0.); for(int i=0;i<4;i++){ vec2 u=p+uPx*(i==0?vec2(.125,.375):i==1?vec2(-.375,.125):i==2?vec2(.375,-.125):vec2(-.125,-.375)); float r=min(length(u),7.4); vec3 a=steel(normalize(vec3(normalize(u+1e-4)*(smoothstep(5.4,7.4,r)*1.1+.05),1.)),vec2(1.,0.),vec3(.86,.90,.97),1.8); s+=.25*min(a,vec3(1.6))*(1.-.55*smoothstep(.8,.0,abs(r-5.1))); } over(c,mix(s,vec3(.17,.21,.28)*rim(l-7.4,1.),uAod),cov(l-7.4)); }\n"
        // the day of the month, dark on bright ground and light on dark
        + "  vec2 t=(p-vec2(0.,-120.))/vec2(64.,-40.)/SIZE+.5; if(t.x>0.&&t.y>0.&&t.x<1.&&t.y<1.){ float d=(textureLod(uDates,(uTile+clamp(t,.02,.98))/vec2(8.,4.),0.).r*255.-128.)/16.*SIZE; c=mix(c,tone(mix(vec3(.86,.92,1.)*mix(.92,.36,uAod),vec3(.010,.013,.022),uInk)),clamp(.5+(d+.12)/uPx,0.,1.)); }\n".replace("SIZE", "(15./34.)")
        + "  c*=1.-smoothstep(207.,215.,l); c=pow(c,vec3(1./2.2)); float z=fract(52.9829189*fract(dot(f+uGrain,vec2(.06711056,.00583715)))); o=vec4(c+(z-.5)/255.*step(.002,max(c.r,c.b)),1.); }";
}

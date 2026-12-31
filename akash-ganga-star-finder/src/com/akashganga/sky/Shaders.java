package com.akashganga.sky;

/** The pictures the watch's graphics chip draws. Positions are in units where the screen is 450 wide, middle at 0,0, y up. */
final class Shaders {
    private Shaders() {}

    static final String HEAD = "#version 300 es\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\n";

    /** Light to screen colours, the way film rolls off: bright parts go gently to white. */
    static final String FILM =
        "vec3 film(vec3 x){ x=max(x,0.)*1.12; float m=max(x.r,max(x.g,x.b)); float t=pow(1.-exp(-1.55*max(m-.0025,0.)),1.10); vec3 c=x/max(m,1e-5); float w=clamp((t-.75)*4.,0.,1.); c=mix(c,vec3(1.),w*w*.5); vec3 o=clamp(c*t,0.,1.);\n"
        + "  return mix(1.055*pow(max(o,vec3(1e-6)),vec3(1./2.4))-.055, 12.92*o, lessThan(o,vec3(.0031308))); }\n";

    static final String NOISE =
        "uint h3(ivec3 p){ uint n=uint(p.x)*1597334677u^uint(p.y)*3812015801u^uint(p.z)*2798796415u; n=(n^(n>>15))*2246822519u; return n^(n>>13); }\n"
        + "vec3 g3(ivec3 p){ uint n=h3(p); return vec3(float(n&1023u),float((n>>10)&1023u),float((n>>20)&1023u))/511.5-1.; }\n"
        + "float n3(vec3 p){ vec3 f=floor(p); ivec3 i=ivec3(f); f=p-f; vec3 u=f*f*f*(f*(f*6.-15.)+10.); ivec2 e=ivec2(0,1);\n"
        + "  return 1.25*mix(mix(mix(dot(g3(i),f),dot(g3(i+e.yxx),f-vec3(1,0,0)),u.x),mix(dot(g3(i+e.xyx),f-vec3(0,1,0)),dot(g3(i+e.yyx),f-vec3(1,1,0)),u.x),u.y),\n"
        + "    mix(mix(dot(g3(i+e.xxy),f-vec3(0,0,1)),dot(g3(i+e.yxy),f-vec3(1,0,1)),u.x),mix(dot(g3(i+e.xyy),f-vec3(0,1,1)),dot(g3(i+e.yyy),f-vec3(1)),u.x),u.y),u.z); }\n"
        + "float fbm(vec3 p,int o,float g){ float a=1.,s=0.,n=0.; for(int i=0;i<o;i++){ s+=a*n3(p); n+=a; a*=g; p=p*2.03+vec3(13.1,7.7,3.3); } return s/n*1.6; }\n"
        + "float ridge(vec3 p,int o,float g){ float a=1.,s=0.,n=0.,w=1.; for(int i=0;i<o;i++){ float r=max(1.-abs(n3(p))*1.55,0.); r=r*r*r; s+=a*r*w; n+=a; w=min(1.,r*1.6)*.7+.3; a*=g; p=p*2.07+vec3(9.1,3.3,5.7); } return s/n; }\n"
        + "vec2 cell(vec3 p,float t){ ivec3 f=ivec3(floor(p)); vec2 d=vec2(9.); for(int i=0;i<27;i++){ ivec3 q=f+ivec3(i%3,(i/3)%3,i/9)-1; vec3 c=vec3(q)+.5+.38*sin(3.1416*g3(q)+t)-p; float l=dot(c,c); if(l<d.x){ d.y=d.x; d.x=l; } else if(l<d.y) d.y=l; } return sqrt(d); }\n";

    /** One big triangle over the whole screen. */
    static final String FULL_V = HEAD + "uniform vec2 uHalf; out vec2 p; void main(){ vec2 q=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.); p=q*uHalf; gl_Position=vec4(q,0.,1.); }\n";

    /** The Milky Way itself, from a real star map, in whatever direction the view has. */
    static final String SKY_F = HEAD + FILM
        + "in vec2 p; out vec4 o; uniform float uK,uGain,uFade,uLand,uTime; uniform mat3 uGalaxy,uWorld; uniform sampler2D uMap;\n"
        + "void main(){ vec2 X=p/uK; float r2=dot(X,X); vec3 d=vec3(X*4./(4.+r2),(4.-r2)/(4.+r2)); vec3 g=d*uGalaxy; vec2 uv=vec2(.5-atan(g.y,g.x)*.15915494,.5-asin(clamp(g.z,-1.,1.))*.31830989);\n"
        + "  vec3 c=textureLod(uMap,uv,uFade).rgb; c=pow(c,vec3(2.4))*2.2*uGain; float l=dot(c,vec3(.25,.6,.15)); c=max(vec3(l)+(c-l)*1.34,0.)*(.50+.50*smoothstep(0.,.27,l))*(1.-.18*smoothstep(.42,1.3,l));\n"
        + "  float a=degrees(asin(clamp(dot(d,uWorld[2]),-1.,1.))); float air=mix(1.,.25+.75*smoothstep(-1.,16.,a),uLand); c=c*air+vec3(.0022,.0046,.0118)*min(uGain,1.)*(1.+uLand*2.6*exp(-abs(a)/9.));\n"
        + "  float n=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))); o=vec4(film(c)+(n-.5)/255.,1.); }\n";

    /** Mountains and lake along the horizon. */
    static final String LAND_F = HEAD
        + "in vec2 p; out vec4 o; uniform float uK,uShow; uniform mat3 uWorld; uniform sampler2D uMap;\n"
        + "void main(){ vec2 X=p/uK; float r2=dot(X,X); vec3 d=vec3(X*4./(4.+r2),(4.-r2)/(4.+r2)); vec3 w=d*uWorld; float a=degrees(asin(clamp(w.z,-1.,1.))); if(a>14.5) discard;\n"
        + "  vec4 t=textureLod(uMap,vec2(atan(w.x,w.y)*.15915494,(15.-a)/30.),0.); float k=t.a*uShow; vec3 c=t.rgb*mix(1.,.30,(1.-smoothstep(-34.,-6.,a))); o=vec4(c*k*.92,k); }\n";

    /** Stars: a tight core, a soft glow, and fine rays on the brightest. */
    static final String STAR_V = HEAD
        + "layout(location=0) in vec3 aAt; layout(location=1) in float aMag; layout(location=2) in vec3 aHue; uniform mat3 uSky; uniform vec2 uHalf; uniform float uK,uS,uGain,uTime,uLimit; out vec3 vHue; flat out vec4 vF; flat out float vR;\n"
        + "void main(){ vec3 d=uSky*aAt; float m=aMag; float id=float(gl_VertexID); float tw=m<5.?1.+.16*sin(uTime*(2.1+mod(id,7.)*.43)+id*2.4)*(1.-smoothstep(2.,5.,m)):1.; float F=uGain*pow(10.,-.36*(m-3.95))*tw; float s=max(.62*uS,.52*uS+.105*uS*max(5.0-m,0.)); float h=m<3.6?pow(max(F-1.2,0.),.62)*.034:0.; float ray=(1.-smoothstep(-.6,1.7,m));\n"
        + "  float R=m<3.6?min(46.*uS,s*3.+15.*uS*pow(h,.35)+7.*uS+26.*uS*ray):s*3.2+1.; vHue=aHue; vF=vec4(min(F,3.4),s,h,ray); vR=R; gl_PointSize=2.*R; if(d.z<.2||m>uLimit) gl_Position=vec4(9.,9.,0.,1.); else gl_Position=vec4(d.xy*2./(1.+d.z)*uK/uHalf,0.,1.); }\n";
    static final String STAR_F = HEAD + FILM
        + "in vec3 vHue; flat in vec4 vF; flat in float vR; out vec4 o; uniform float uS,uDim; uniform vec2 uHalf;\n"
        + "void main(){ vec2 q=gl_PointCoord-.5; float R=2.*vR; q*=R; float d2=dot(q,q),r=sqrt(d2),s=vF.y; float a=vF.x*exp(-d2/(2.*s*s)); float e=max(1.-2.*r/R,0.);\n"
        + "  if(vF.z>.004) a+=vF.z*(exp(-r/(s*4.2))+.16*exp(-r/(s*14.)))*e; if(vF.w>0.){ vec2 u=abs(q)/uS; a+=vF.w*.62*e*e*(exp(-u.x*2.1-u.y*.17)+exp(-u.y*2.1-u.x*.17)); }\n"
        + "  a*=uDim; float w=a>1.?min(a*.30,1.):0.; vec3 c=film(a*mix(vHue,vec3(1.),w)); o=vec4(c,max(c.r,max(c.g,c.b))); }\n";

    /** Constellation figures as fine gold threads. */
    static final String LINE_V = HEAD
        + "layout(location=0) in vec3 aP; layout(location=1) in vec3 aQ; layout(location=2) in vec4 aC; uniform mat3 uSky; uniform vec2 uHalf; uniform float uK,uFigure,uLow,uHigh,uGrow; out float vSide; flat out float vA; out float vT;\n"
        + "void main(){ vec3 a=uSky*aP,b=uSky*aQ; vec2 p=a.xy*2./(1.+a.z)*uK,q=b.xy*2./(1.+b.z)*uK; vec2 d=q-p; float l=length(d); d=l>1e-3?d/l:vec2(1.,0.); float e=aC.w; bool e0=mod(e,2.)>.5,e1=e>1.5; float g=min(5.,l*.25); if(e0) p+=d*g; if(e1) q-=d*g;\n"
        + "  vA=abs(aC.z-uFigure)<.5?uHigh:uLow; vSide=aC.y*2.4; vT=aC.x; vec2 x=mix(p,q,aC.x)+vec2(-d.y,d.x)*vSide; if(min(a.z,b.z)<.25||vA<.004) gl_Position=vec4(9.,9.,0.,1.); else gl_Position=vec4(x/uHalf,0.,1.); }\n";
    static final String LINE_F = HEAD + "in float vSide,vT; flat in float vA; out vec4 o; void main(){ float a=vA*(exp(-vSide*vSide/.42)+.16*exp(-abs(vSide)*1.3)); o=vec4(vec3(1.,.79,.50)*a,a); }\n";

    /** Quad round a point, used for the objects that come forward, glows and the aiming ring. */
    static final String SPOT_V = HEAD + "uniform vec2 uHalf,uAt; uniform float uReach; out vec2 p; void main(){ int i=gl_VertexID; vec2 q=vec2(i==1||i==2||i==4?1.:-1.,i==2||i==4||i==5?1.:-1.); p=q*uReach; gl_Position=vec4((uAt+p)/uHalf,0.,1.); }\n";

    /** A star seen from close by: rolling cells, bright network, thin corona and small flames. */
    static final String SUN_F = HEAD + FILM + NOISE
        + "in vec2 p; out vec4 o; uniform float uR,uTime,uShow,uCool,uFine; uniform vec3 uHue[4];\n"
        + "vec3 pal(float v){ v=clamp(v,0.,1.); return v<.3?mix(uHue[0],uHue[1],v/.3):v<.6?mix(uHue[1],uHue[2],(v-.3)/.3):mix(uHue[2],uHue[3],(v-.6)/.4); }\n"
        + "void main(){ vec2 q=p/uR; float r=length(q),t=uTime; vec2 e=q/max(r,1e-3); float r1=r/(1.+uCool*.014*fbm(vec3(e*1.6,3.1+t*.05),2,.5)); float cov=clamp((1.-r1)*uR+.5,0.,1.); vec3 a=vec3(0.);\n"
        + "  if(cov>0.){ vec3 n=vec3(q,sqrt(max(1.-r1*r1,0.))); float c=cos(.6+t*.05),s=sin(.6+t*.05); vec3 y=vec3(n.x,n.y*.976+n.z*.218,-n.y*.218+n.z*.976); vec3 u=vec3(y.x*c+y.z*s,y.y,-y.x*s+y.z*c); vec3 w=vec3(fbm(u*2.6+vec3(1.3,0.,t*.05),3,.52),fbm(u*2.6+vec3(0.,5.2,t*.05),3,.52),fbm(u*2.6+vec3(t*.05,0.,9.4),3,.52)); float v;\n"
        + "    vec3 k=u+w*.15; vec2 d2=cell(k*7.+w*.9,t*.55); float l2=smoothstep(0.,.42,d2.y-d2.x); float f=fbm(k*9.+t*.1,uFine>.5?4:2,.62),rg=ridge(k*5.+w+t*.06,uFine>.5?4:2,.56);\n"
        + "    if(uCool>.5){ vec2 d1=cell(k*2.15,t*.25); float l1=smoothstep(0.,.42,d1.y-d1.x); v=.15+.34*l1*(.55+.45*l2)+.14*l2*l1+.17*f+.22*(rg-.35)+.26*max(fbm(u*1.5+7.,2,.5),-.4); v*=1.10-.33*d1.x; }\n"
        + "    else { vec2 d3=cell(k*13.+w*1.8,t*.8); float l3=smoothstep(0.,.5,d3.y-d3.x); v=.44+.44*(rg-.25)+.15*l3+.17*f+.20*fbm(u*1.7,2,.5); }\n"
        + "    float mu=n.z; v=v*(.60+.40*pow(max(mu,0.),.55))+exp(-(1.-r1)/.022)*.26+exp(-(1.-r1)/.09)*.12; a=pal(v)*.74; }\n"
        + "  float h=max(r1-1.,0.); vec3 warm=pal(mix(.95,.72,uCool)),deep=pal(mix(.55,.42,uCool)); float edge=1.-smoothstep(1.55,2.55,r);\n"
        + "  if(r1>.97){ float w=fbm(vec3(e*2.2+3.,h*1.2-t*.05),2,.5),sr=ridge(vec3(e*4.2+w*.5,h*.55-t*.09),3,.55); float g=.42*exp(-h/.050)+.17*exp(-h/.16)*(.25+1.5*sr)+.050*exp(-h/.55)*(.35+1.3*sr); float fl=ridge(vec3(e*7.,t*.16-h*2.2),3,.6)*exp(-h/.045)*smoothstep(.10,.55,fbm(vec3(e*1.9+11.,t*.03),2,.5)+.18); a+=(warm*(g*.52*exp(-h/.22))+deep*g*.80+warm*fl*.85)*(1.-cov)*edge; }\n"
        + "  vec3 c=film(a)*uShow; o=vec4(c,max(cov*uShow,max(c.r,max(c.g,c.b)))); }\n";

    /** Planets and the Moon: a real map on a slightly flattened globe, true sunlight, and Saturn's rings with their shadows. */
    static final String BALL_F = HEAD + FILM + NOISE
        + "in vec2 p; out vec4 o; uniform float uFine,uR,uFlat,uSpin,uShow,uWide,uMoon,uRing,uGain,uNight,uRich; uniform mat3 uAxes; uniform vec3 uSun,uAir; uniform vec4 uMates[4]; uniform vec3 uMateHue[4]; uniform sampler2D uMap,uRings;\n"
        + "vec4 ring(vec2 q,float soft){ float r=(length(q)-1.1)/1.2495; if(r<0.||r>1.) return vec4(0.); vec4 c=textureLod(uRings,vec2(r,.5),max(log2(819./uR)-.6+soft,0.)); return vec4(pow(c.rgb,vec3(2.2)),c.a); }\n"
        + "float hit(vec3 a,vec3 d,float e){ vec3 k=vec3(1.,1.,e); a*=k; d*=k; float A=dot(d,d),b=dot(a,d),q=b*b-A*(dot(a,a)-1.); return q>0.?(-b-sqrt(q))/A:1e6; }\n"
        + "vec4 shoot(vec2 q){ vec3 O=uAxes*vec3(q,0.),D=uAxes*vec3(0.,0.,-1.),L=uAxes*uSun; float e=1./(1.-uFlat); vec3 k=vec3(1.,1.,e); vec3 a=O*k,d=D*k; float A=dot(d,d),b=dot(a,d),m2=dot(a,a)-b*b/A; float cov=clamp((1.-sqrt(max(m2,0.)))*uR+.5,0.,1.); vec3 c=vec3(0.); float al=0.,t=1e6;\n"
        + "  if(cov>0.){ t=(-b-sqrt(max(b*b-A*(dot(a,a)-1.),0.)))/A; vec3 P=O+t*D,U=normalize(P*k),N=normalize(P*k*k); float mu=max(dot(N,-D),0.),mu0=dot(N,L); vec2 uv=vec2(.5+(atan(U.y,U.x)+uSpin)*.15915494,.5-asin(clamp(U.z,-1.,1.))*.31830989); float lod=max(log2(uWide/(6.2832*uR))-.40-.35*log2(max(mu,.08)),0.); vec3 T=textureLod(uMap,uv,lod).rgb;\n"
        + "    T=pow(T,vec3(2.3)); T=max(mix(vec3(dot(T,vec3(.3,.6,.1))),T,1.+uRich),0.); float sh=1.;\n"
        + "    if(uMoon>.5){ vec2 s=vec2(1.6/(uWide*.5),0.); float hx=textureLod(uMap,uv+s,lod).g-textureLod(uMap,uv-s,lod).g,hy=textureLod(uMap,uv+s.yx*2.,lod).g-textureLod(uMap,uv-s.yx*2.,lod).g; vec3 E=normalize(vec3(-U.y,U.x,1e-4)),V=cross(U,E); float m3=dot(normalize(N-(E*hx-V*hy)*1.5),L); float g=max(m3,0.)*smoothstep(-.02,.10,mu0); g=g/(g+mu*.55+.08)*1.30; float lu=dot(T,vec3(.3,.6,.1)); T=mix(vec3(lu),T,1.25); T=T*1.35*g+T*uNight*vec3(.55,.75,1.15); }\n"
        + "    else { if(uRing>.5&&mu0>0.&&abs(L.z)>1e-3){ float w=-P.z/L.z; if(w>0.) sh=1.-.93*ring((P+w*L).xy,2.4).a; } for(int i=0;i<4;i++) if(uMates[i].w>0.){ vec3 B=uAxes*uMates[i].xyz-P; float w=dot(B,L); if(w>0.) sh*=.04+.96*smoothstep(.72,1.2,sqrt(max(dot(B,B)-w*w,0.))/uMates[i].w); }\n"
        + "      T=T*(pow(max(mu0+.02,0.)/1.02,.92)*pow(mu,.42)*sh*1.12+uNight); T+=uAir*pow(max(1.-mu,0.),3.)*max(mu0+.15,0.); }\n"
        + "    c=T*uGain; al=cov; }\n"
        + "  if(uRing>.5&&abs(D.z)>1e-3){ float w=-O.z/D.z; if(w<t||cov<1.){ vec2 h=(O+w*D).xy; vec4 g=ring(h,.4); if(g.a>0.&&(w<t||cov<1.)){ float op=1.-pow(1.-min(g.a,.995),min(.6/max(abs(D.z),.08)+.4,3.)); vec3 H=vec3(h,0.); float x=dot(H,L),s=1.; if(x<0.){ vec3 z=H-x*L; s=.012+.988*smoothstep(.985,1.015,length(z*k)); } g.rgb*=s*(1.02+.06*n3(vec3(h*60.,1.)))*uGain*1.1; if(w<t){ c=c*al*(1.-op)+g.rgb*op; al=al+(1.-al)*op; c/=max(al,1e-4); } else { c=(c*al+g.rgb*op*(1.-al)); al=al+(1.-al)*op; c/=max(al,1e-4); } } } }\n"
        + "  for(int i=0;i<4;i++) if(uMates[i].w>0.){ vec2 z=(q-uMates[i].xy)/uMates[i].w; float l=length(z),m=clamp((1.-l)*uR*uMates[i].w+.5,0.,1.); if(m>0.&&(uMates[i].z>0.||cov<1.)){ if(uMates[i].z<0.) m*=1.-cov; vec3 N=vec3(z,sqrt(max(1.-l*l,0.))); vec3 g=uMateHue[i]*pow(max(dot(N,uSun),0.),.75)*1.25; c=mix(c*al,g,m)/max(al+(1.-al)*m,1e-4); al=al+(1.-al)*m; } }\n"
        + "  return vec4(film(c)*al,al); }\n"
        + "void main(){ vec2 q=p/uR; float s=.36/uR; vec2 a=vec2(s,s*.5),b=vec2(-s*.5,s); if(uRing>.5&&uFine>.5){ o=vec4(0.); for(int i=0;i<9;i++) o+=shoot(q+vec2(float(i%3)-1.+.33*float(i/3-1),float(i/3)-1.)*.36/uR); o*=uShow/9.; } else o=(shoot(q+a)+shoot(q-a)+shoot(q+b)+shoot(q-b))*.25*uShow; }\n";

    /** The black hole at the heart of the galaxy: light bent step by step round it, with the real Milky Way behind. */
    static final String HOLE_F = HEAD + FILM + NOISE
        + "in vec2 p; out vec4 o; uniform float uR,uTime,uShow,uK,uGain,uReach,uFine; uniform vec2 uAt; uniform mat3 uGalaxy; uniform sampler2D uMap;\n"
        + "void main(){ vec2 q=p/uR*2.6; float b=length(q),far=length(p)/uReach; float ti=.17,ro=-.42; vec2 z=vec2(q.x*cos(ro)-q.y*sin(ro),q.x*sin(ro)+q.y*cos(ro)); vec3 x=vec3(z,14.),v=vec3(0.,0.,-1.); vec3 up=vec3(0.,cos(ti),sin(ti)); float h2=dot(cross(x,v),cross(x,v)); vec3 c=vec3(0.); float al=0.,gone=0.; int N=far>1.?0:uFine>.5?150:90; float qs=uFine>.5?.085:.14;\n"
        + "  for(int i=0;i<N;i++){ float r2=dot(x,x),r=sqrt(r2); if(r<1.02){ gone=1.; break; } if(r>14.5&&dot(x,v)>0.) break; float dt=clamp((r-.55)*qs,.03,1.5); vec3 a=-1.5*h2*x/(r2*r2*r); vec3 x1=x+v*dt+.5*a*dt*dt; float q2=dot(x1,x1); vec3 v1=v+.5*(a-1.5*h2*x1/(q2*q2*sqrt(q2)))*dt; float s0=dot(x,up),s1=dot(x1,up);\n"
        + "    if(s0*s1<0.){ vec3 H=mix(x,x1,s0/(s0-s1)); float d=length(H); if(d>2.4&&d<11.){ vec3 e1=normalize(cross(up,vec3(0.,0.,1.))),e2=cross(up,e1); float an=atan(dot(H,e2),dot(H,e1)),w=an-uTime*2.6/pow(d,1.5)*2.; vec3 dir=normalize(cross(up,H)); float be=.62/sqrt(max(d-1.,.4)); float dop=pow(1./(1.+be*dot(dir,normalize(v1))),3.); float tx=.72+.62*fbm(vec3(cos(w)*1.7,sin(w)*1.7,d*1.5),4,.6)+.34*n3(vec3(d*3.4,2.,0.)); float k=smoothstep(2.4,3.0,d)*(1.-smoothstep(4.6,11.,d))*max(tx,.05); vec3 g=mix(vec3(1.75,1.30,.72),vec3(.98,.37,.075),smoothstep(2.6,7.2,d))*pow(dop,1.25)*.86; float m=clamp(k*1.05,0.,.97); c+=(1.-al)*m*g; al+=(1.-al)*m; } }\n"
        + "    v=v1; x=x1; }\n"
        + "  vec3 e=normalize(v); float cr=cos(-ro),sr=sin(-ro); e=vec3(e.x*cr-e.y*sr,e.x*sr+e.y*cr,e.z); vec2 X=(uAt+p)/uK; float r2=dot(X,X); vec3 d0=vec3(X*4./(4.+r2),(4.-r2)/(4.+r2)); float k=1.-smoothstep(.30,1.,far); vec3 d=normalize(d0+vec3(e.x,e.y,-e.z-1.)*k); vec3 g=d*uGalaxy; float lo=clamp(log2(length(fwidth(d))*340.)+.9,.3,6.); vec3 s=pow(textureLod(uMap,vec2(.5-atan(g.y,g.x)*.15915494,.5-asin(clamp(g.z,-1.,1.))*.31830989),lo).rgb,vec3(2.4))*2.2*uGain; float l=dot(s,vec3(.25,.6,.15)); s=max(vec3(l)+(s-l)*1.34,0.)*(.50+.50*smoothstep(0.,.27,l)); s*=1.-gone; float ph=exp(-(b-2.62)*(b-2.62)/.0036); c+=(1.-al)*(s+vec3(1.5,1.05,.55)*ph*.55*(1.-gone));\n"
        + "  float cv=(1.-smoothstep(.70,1.,far))*uShow; o=vec4(film(c)*cv,cv); }\n";

    /** Soft light round an object while it is still far away. */
    static final String GLOW_F = HEAD + "in vec2 p; out vec4 o; uniform vec3 uTint; uniform float uSize; void main(){ float d=length(p)/uSize; float a=exp(-d*d*9.)*1.1+exp(-d*3.2)*.42; a*=max(1.-d/3.,0.); vec3 c=min(uTint*a+max(a-.7,0.)*.8,1.); o=vec4(c,max(c.r,max(c.g,c.b))); }\n";

    /** Aiming ring: four gold arcs, and a fine line that fills as the watch settles on something. */
    static final String AIM_F = HEAD + "in vec2 p; out vec4 o; uniform float uSize,uFill,uShow; void main(){ float r=length(p),a=degrees(atan(p.x,p.y)); float g=abs(mod(a+45.,90.)-45.); float k=exp(-(r-uSize)*(r-uSize)/.7225)*smoothstep(9.,14.,g)*.80; float f=mod(a+360.,360.)/360.<uFill?1.:0.; k+=exp(-(r-uSize+5.)*(r-uSize+5.)/.9025)*f; k+=.10*exp(-abs(r-uSize)/4.)*uFill; k*=uShow; o=vec4(vec3(1.,.80,.50)*k,k); }\n";

    /** Darkens the picture where words stand. */
    static final String SHADE_F = HEAD + "in vec2 p; out vec4 o; uniform float uShow; void main(){ o=vec4(0.,0.,0.,uShow*.80*exp(-pow(abs((p.y+122.)/54.),3.)-pow(abs(p.x)/175.,4.))); }\n";

    /** The picture fading to pure black towards the bezel, and the guide arrow. */
    static final String DRESS_F = HEAD
        + "in vec2 p; out vec4 o; uniform float uArrow,uArrowShow,uTime,uGuard,uVeil;\n"
        + "void main(){ float r=length(p); if(r<118.){ o=vec4(0.); return; } float k=smoothstep(136.,207.,r); k*=k*uVeil; vec3 c=vec3(0.); float a=k;\n"
        + "  if(uArrowShow>.003){ float h=cos(uArrow),s=sin(uArrow); vec2 g=vec2(p.x*h-p.y*s,p.x*s+p.y*h); for(int i=0;i<3;i++){ float y=g.y-(150.+9.*float(i)); float e=abs(g.x)*.62+y; float w2=clamp(1.5-abs(e)+.5,0.,1.)*step(abs(g.x),15.-3.*float(i)); float pu=.35+.65*pow(.5+.5*sin(uTime*5.-float(i)*1.1),2.); float z=w2*pu*uArrowShow; c=mix(c,vec3(1.,.82,.52),z); a=max(a,z); } }\n"
        + "  float black=1.-smoothstep(213.,uGuard,r); c*=black; a=max(a,1.-black); o=vec4(c,a); }\n";

    /** One picture of the dial: placed, turned clockwise and sized. Inside a growing circle of light when the watch comes back. */
    static final String PIC_V = HEAD + "uniform vec2 uHalf,uAt,uBox,uTurn; uniform vec4 uCut; out vec2 u,p; void main(){ int i=gl_VertexID; vec2 q=vec2(i==1||i==2||i==4?1.:-1.,i==2||i==4||i==5?1.:-1.),b=q*uBox; p=uAt+vec2(b.x*uTurn.x+b.y*uTurn.y,b.y*uTurn.x-b.x*uTurn.y); u=mix(uCut.xy,uCut.zw,vec2(q.x*.5+.5,.5-q.y*.5)); gl_Position=vec4(p/uHalf,0.,1.); }\n";
    static final String IRIS = "uniform float uIris; vec4 iris(vec4 c,vec2 p){ if(uIris>900.) return c; float d=length(p)-uIris; c*=1.-smoothstep(-12.,3.,d); c.rgb*=1.+1.5*exp(-d*d/420.); return c; }\n";
    static final String PIC_F = HEAD + IRIS + "in vec2 u,p; out vec4 o; uniform sampler2D uMap; uniform float uAlpha; void main(){ o=iris(texture(uMap,u)*uAlpha,p); }\n";

    /** Hour marks, orbits, zodiac and minute track, with a light that travels round them. */
    static final String FRAME_F = HEAD + IRIS
        + "in vec2 u,p; out vec4 o; uniform sampler2D uMap,uLit,uWedge; uniform float uAlpha; uniform vec2 uLight; void main(){ vec2 q=u-.5; q=vec2(q.x*uLight.x+q.y*uLight.y,q.y*uLight.x-q.x*uLight.y)+.5; vec4 a=texture(uMap,u),b=texture(uLit,u)*texture(uWedge,q).a; o=iris((b+a*(1.-b.a))*uAlpha,p); }\n";

    /** The light every planet leaves on its orbit, and a quick spark running along each. */
    static final String ORBIT_F = HEAD
        + "in vec2 p; out vec4 o; uniform float uRad[6],uOn[6],uSpark[6],uShow[6]; float tail(float s,float a){ return (exp(-s*s/.3844)*(exp(-a/.50)*.95+exp(-a/.12)*.25)+exp(-s*s/6.76)*exp(-a/.30)*.20)*(1.-smoothstep(4.2,6.0,a)); }\n"
        + "void main(){ float r=length(p),f=atan(p.x,p.y),e=0.; for(int i=0;i<6;i++){ float s=r-uRad[i]; if(abs(s)<8.) e+=(tail(s,mod(f-uOn[i],6.2831853))+.47*tail(s,mod(f-uSpark[i],6.2831853)))*uShow[i]; } e=min(e,1.); o=vec4(vec3(1.,.82,.56)*e,e); }\n";

    /** The ring of light that runs out from the Sun when the watch wakes or comes back. */
    static final String WAKE_F = HEAD
        + "in vec2 p; out vec4 o; uniform float uR,uAge,uShow; float h(float n){ return fract(sin(n*12.9898)*43758.5453); }\n"
        + "void main(){ float r=length(p),a=atan(p.y,p.x),w=3.+7.*uAge,d=r-uR; float e=exp(-d*d/(w*w))*.70+(d<0.?exp(d/(22.+34.*uAge))*.22:0.); e*=.74+.26*sin(a*37.+uR*.05)*sin(a*13.-uR*.03); float x=a*28.6479,n=floor(x),f=x-n-.5,b=h(n); float ray=exp(-f*f*r*r*.0035)*step(.42,b)*exp(-abs(d+18.*b)/(10.+26.*b))*.55*step(d,2.); vec3 c=vec3(.62,.76,1.)*(e+ray)+vec3(1.,.84,.56)*exp(-r/(14.+46.*uAge))*.9*(1.-uAge)*(1.-uAge); c*=(1.-smoothstep(150.,211.,r))*uShow; o=vec4(c,max(c.r,max(c.g,c.b))); }\n";

    static final String TEXT_V = HEAD + "layout(location=0) in vec4 aA; layout(location=1) in vec4 aC; layout(location=2) in float aZ; uniform vec2 uHalf; out vec2 u; out vec4 c; flat out float z; void main(){ u=aA.zw; c=aC; z=aZ; gl_Position=vec4(aA.xy/uHalf,0.,1.); }\n";
    static final String TEXT_F = HEAD + "in vec2 u; in vec4 c; flat in float z; out vec4 o; uniform sampler2D uMap; void main(){ float d=(texture(uMap,u).r*255.-128.)/127.*24.*z; float a=clamp(d+.56,0.,1.),s=smoothstep(-min(24.*z,5.),0.,d)*.55; float k=max(a,s); o=vec4(c.rgb*a,k)*c.a; }\n";
}

package com.para.silver;

/** What the graphics chip does. Lengths are in units of a screen 450 wide, y up, the middle nought. */
final class Shaders {
    private Shaders() { }

    /** Heights are kept as the square of the height less this, which is the rest height squared: so the smallest numbers are where the silver lies calm and the eye sees most. */
    static final String BASE = "67.24";
    private static final String TOP = "#version 300 es\nprecision highp float; precision highp int; precision highp sampler2D;\n", EYE = "uniform float uPx; uniform vec2 uHalf; vec2 dial(vec2 f){ return (f-uHalf)*uPx; }\n";

    static final String FULL_V = "#version 300 es\nvoid main(){ gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.); }";
    /** Only the parts of the screen where something lies. */
    static final String TILE_V = "#version 300 es\nlayout(location=0) in vec2 aAt; uniform vec2 uMove; uniform float uSpan; void main(){ gl_Position=vec4(aAt/uSpan+uMove,0.,1.); }";

    // ---- the skin of the liquid, on a square of 320 units ----

    static final String SPLAT_V = "#version 300 es\nprecision highp float; layout(location=0) in vec4 aAt; uniform float uSize; out vec2 vV; void main(){ vV=aAt.zw; gl_Position=vec4(aAt.xy/160.,0.,1.); gl_PointSize=uSize; }";
    static final String SPLAT_F = TOP + "in vec2 vV; out vec4 o; void main(){ vec2 d=gl_PointCoord*2.-1.; float q=1.-dot(d,d); if(q<=0.) discard; q=q*q*q; o=vec4(q,vV.x*q*.01,-0.,0.); o.z=vV.y*q*.01; }";
    /** The crowd of particles, made smooth and level: first along, then across. Smoothed apart: how crowded it is, and how the drops move. */
    static final String LEVEL_F = TOP + "uniform sampler2D uA; uniform vec2 uWay; out vec4 o; void main(){ ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(uA,0)-1; vec4 s=vec4(0.); float n=0.; bool first=uWay.x>.5; for(int i=-3;i<4;i++){ vec4 a=texelFetch(uA,clamp(c+ivec2(uWay)*i,ivec2(0),m),0); float d=float(i*i),k=exp(-d/5.),w=exp(-d/8.); s+=first?vec4(min(a.r,3.)*k,a.gb*w,a.r*w):vec4(a.r*k,a.gba*w); n+=k; } s.r/=n;\n"
        + "if(first){ o=s; return; } if(s.r>.9) s.r=.9+.5*(1.-exp(-(s.r-.9)/.5)); o=vec4(s.r,s.gb/max(s.a,1e-3)*100.*step(1e-3,s.a),1.); }";
    /** From there to how far each point is inside the edge. */
    static final String EDGE_F = TOP + "uniform sampler2D uA; uniform float uDx; out vec4 o; void main(){ ivec2 c=ivec2(gl_FragCoord.xy); vec3 a=textureOffset(uA,(gl_FragCoord.xy)/vec2(textureSize(uA,0)),ivec2(-1,-1)).rgb,b=textureOffset(uA,(gl_FragCoord.xy)/vec2(textureSize(uA,0)),ivec2(1,-1)).rgb,d=textureOffset(uA,(gl_FragCoord.xy)/vec2(textureSize(uA,0)),ivec2(-1,1)).rgb,e=textureOffset(uA,(gl_FragCoord.xy)/vec2(textureSize(uA,0)),ivec2(1,1)).rgb,f=texelFetch(uA,c,0).rgb; vec2 s=vec2(b.r+e.r-a.r-d.r,d.r+e.r-a.r-b.r)/(4.*uDx); o=vec4(clamp((f.r*.4+(a.r+b.r+d.r+e.r)*.15-.52)/sqrt(dot(s,s)+.00083),-12.,12.),f.gb,1.); }";
    /** The skin is taut: corners are pulled round, small drops keep their size. */
    static final String TAUT_F = TOP + "uniform sampler2D uA; uniform vec2 uWay; out vec4 o; void main(){ ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(uA,0)-1; vec4 e=texelFetch(uA,c,0); float s=e.r,w=1.; for(int i=1;i<6;i++){ float k=exp(-float(i*i)/12.5); s+=k*(texelFetch(uA,min(c+ivec2(uWay)*i,m),0).r+texelFetch(uA,max(c-ivec2(uWay)*i,ivec2(0)),0).r); w+=2.*k; } o=vec4(uWay.x>.5?s/w:s/w-.45,e.gb,1.); }";
    /** The height moves along with the liquid. */
    static final String DRIFT_F = TOP + "uniform sampler2D uA,uE; uniform float uDx,uDt; out vec4 o; void main(){ vec2 n=vec2(textureSize(uA,0)); vec4 e=texelFetch(uE,ivec2(gl_FragCoord.xy),0); vec2 u=texture(uA,(gl_FragCoord.xy-e.gb*uDt/uDx)/n).rg; o=vec4(e.r<=-1.?vec2(-" + BASE + ",0.):u,0.,1.); }";
    static final String FIRST_F = TOP + "uniform sampler2D uE; out vec4 o; void main(){ float e=texelFetch(uE,ivec2(gl_FragCoord.xy),0).r,h=1.-exp(-max(e,0.)/3.2); o=vec4(" + BASE + "*(h-1.),0.,0.,1.); }";
    /** Height squared as a wave that rests in the shape of a puddle. */
    static final String WAVE_F = TOP + "uniform sampler2D uA,uE; uniform float uDx,uDt,uThick; out vec4 o; void main(){ ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(uA,0)-1; float e=texelFetch(uE,c,0).r; if(e<=0.){ o=vec4(-" + BASE + ",0.,0.,1.); return; } vec2 z=texelFetch(uA,c,0).rg;\n"
        + "vec2 n=texelFetch(uA,min(c+ivec2(1,0),m),0).rg+texelFetch(uA,max(c-ivec2(1,0),ivec2(0)),0).rg+texelFetch(uA,min(c+ivec2(0,1),m),0).rg+texelFetch(uA,max(c-ivec2(0,1),ivec2(0)),0).rg,k=texelFetch(uA,min(c+1,m),0).rg+texelFetch(uA,max(c-1,ivec2(0)),0).rg+texelFetch(uA,clamp(c+ivec2(1,-1),ivec2(0),m),0).rg+texelFetch(uA,clamp(c+ivec2(-1,1),ivec2(0),m),0).rg,l=(4.*n+k-20.*z)/(6.*uDx*uDx);\n"
        + "float a=13924.*(l.x-z.x/16.81),w=(z.y+a*uDt+uThick*uDt*l.y)*exp(-6.5*uDt),q=z.x+w*uDt+" + BASE + ",top=17.63*e; if(q>top){ q=top; w*=.6; } else if(q<.25*top&&e<3.){ q=.25*top; w=max(w,0.); } o=vec4(q-" + BASE + ",w,0.,1.); }";
    /** Where there is much liquid nearby, small, and then made soft in two goes. */
    static final String NEARBY_F = TOP + "uniform sampler2D uA; uniform vec2 uWay; uniform float uFirst; out vec4 o; void main(){ vec2 n=vec2(textureSize(uA,0)),g=gl_FragCoord.xy; if(uFirst>.5){ float s=0.; for(int i=0;i<16;i++) s+=step(0.,texelFetch(uA,ivec2(g-.5)*4+ivec2(i%4,i/4),0).r); o=vec4(s/16.,0.,0.,1.); return; } float s=0.,w=0.; for(int i=-6;i<7;i++){ float k=exp(-float(i*i)/9.03); s+=k*texelFetch(uA,clamp(ivec2(g)+ivec2(uWay)*i,ivec2(0),ivec2(n)-1),0).r; w+=k; } o=vec4(s/w,0.,0.,1.); }";
    static final String SKIN_F = TOP + "uniform sampler2D uA,uE,uK; out vec4 o; void main(){ ivec2 c=ivec2(gl_FragCoord.xy); float e=texelFetch(uE,c,0).r; o=vec4(e>0.?texelFetch(uA,c,0).r:16.4*max(e,-6.)-" + BASE + ",e,texture(uK,gl_FragCoord.xy/vec2(textureSize(uE,0))).r,1.); }";

    // ---- the silver ----

    /** The height of the silver at every point of the screen, and how far inside its edge that is. */
    static final String FIELD_F = TOP + EYE + "out vec4 o; uniform vec4 uB[64]; uniform int uN; uniform vec4 uHand[2],uForm[2],uPool,uPool2,uTrail[12]; uniform float uMark[12],uDay; uniform vec2 uMid; uniform sampler2D uDate,uSkin; const float T=1.15;\n"
        + "float S,R; void add(float e,float r){ float w=exp(clamp(e/T,-60.,40.)); S+=w; R+=w*r; } void blob(vec2 d,float r){ if(r>.05) add((r*r-dot(d,d))/(2.*r),r); }\n"
        // a tear drawn out from the pool: thin neck, full body, fine tip
        + "void hand(vec2 p,vec4 h,vec4 f){ if(h.z<4.) return; vec2 q=vec2(p.x*h.x-p.y*h.y,p.x*h.y+p.y*h.x); q.x-=h.w*q.y*q.y/h.z; float y=clamp(q.y,0.,h.z),t=y/h.z,b=sin(3.14159265*pow(max(t,1e-4),log(.5)/log(f.w))),r=mix(f.x,f.z,smoothstep(0.,1.,t))+(f.y-mix(f.x,f.z,.5))*pow(max(b,1e-4),1.55); vec2 d=vec2(q.x,q.y-y); add((r*r-dot(d,d))/(2.*r),r); }\n"
        // a curve without corners between the points of the skin (cubic B-spline in four looks)
        + "vec3 look(vec2 a){ return texture(uSkin,a).rgb; } vec3 smooth4(vec2 c){ vec2 n=vec2(textureSize(uSkin,0)),x=c*n-.5,i=floor(x),f=x-i,g=1.-f,w0=g*g*g/6.,w1=(4.-6.*f*f+3.*f*f*f)/6.,w3=f*f*f/6.,w2=1.-w0-w1-w3,s0=w0+w1,s1=w2+w3,a=(i-.5+w1/s0)/n,b=(i+1.5+w3/s1)/n; return (look(a)*s0.x+look(vec2(b.x,a.y))*s1.x)*s0.y+(look(vec2(a.x,b.y))*s0.x+look(b)*s1.x)*s1.y; }\n"
        + "void main(){ vec2 p=dial(gl_FragCoord.xy); float l=length(p); S=1e-30; R=0.;\n"
        + "  if(l<208.){ float a=atan(p.x,p.y); if(uPool.x>.3){ vec2 pm=p-uMid; float am=atan(pm.x,pm.y+1e-6),lm=min(length(pm)/max(uPool.x,1.),1.),w=uPool.x+(uPool.y*cos(2.*am-uPool.z)+uPool2.x*cos(3.*am-uPool2.y)*lm+uPool2.z*cos(4.*am-uPool2.w)*lm*lm)*lm*lm; blob(pm,max(w,.1)); }\n"
        + "    for(int i=0;i<2;i++) hand(p,uHand[i],uForm[i]); for(int i=0;i<uN;i++) blob(p-uB[i].xy,uB[i].z);\n"
        + "    if(l>140.&&l<190.){ float k=floor(a/6.2831853*12.+.5),g=k*.52359878; int m=int(mod(k+12.,12.)); if(m!=6){ float z=uMark[m]; if(z>.02){ vec2 q=vec2(p.x*cos(g)-p.y*sin(g),p.x*sin(g)+p.y*cos(g)); bool big=m%3==0; float r0=big?147.:156.,r1=177.,mid=(r0+r1)*.5,hf=(r1-r0)*.5*z,rr=(big?3.7:3.0)*mix(1.25,1.,z)*sqrt(z); if(m==0) q.x=abs(q.x)-5.6; blob(vec2(q.x,q.y-clamp(q.y,mid-hf,mid+hf)),rr); } } }\n"
        + "    if(l>180.) for(int i=0;i<11;i++){ vec4 c=uTrail[i]; if(c.z>.05){ vec2 d=p-c.xy,n=c.xy/193.,t=vec2(n.y,-n.x); blob(vec2(dot(d,t)/c.w,dot(d,n)),c.z); } } }\n"
        + "  float E=T*log(S),q=R/max(S,1e-30),u=2.*q*E; const float M=90.25; float v=u>0.?M*(1.-exp(-u/M)):max(u,-200.);\n"
        + "  if(uDay>.01){ vec2 c=(p-vec2(0.,-164.))/vec2(40.,24.)+.5; if(c.x>0.&&c.y>0.&&c.x<1.&&c.y<1.){ vec2 s=texture(uDate,vec2(c.x,1.-c.y)).rg; float k=s.r-(1.-uDay)*3.; if(k>E){ E=k; v=s.g*.55*uDay-(1.-uDay)*6.; } } }\n"
        + "  if(l<159.){ vec3 k=smooth4(p/320.+.5); k.x+=" + BASE + "; float e=k.y; v*=1.+(96./(q*q+9.))*smoothstep(0.,.62,k.z)*step(0.,v); if(e>-6.){ float w=k.x; const float Z=1.6; v=max(v,w)+Z*log(1.+exp(-abs(v-w)/Z))*step(-8.,min(v,w)); E=max(E,e)+.45*log(1.+exp(-abs(E-e)/.45)); } }\n"
        + "  o=vec4(v-" + BASE + ",E,0.,1.); }";

    private static final String ROOM = "uniform sampler2D uEnv; uniform mat3 uLamp; vec3 env(vec3 r,float lod){ float k=smoothstep(-.42,-.02,r.z); r=uLamp*r; vec2 q=r.xy/sqrt(max(2.+2.*r.z,.08)); return textureLod(uEnv,q*.5+.5,lod).rgb*k+vec3(.006,.008,.013)*(1.-k); }\n";

    /** What the silver mirrors: the room, and itself. */
    static final String SHADE_F = TOP + EYE + ROOM + "out vec4 o; uniform sampler2D uF; uniform vec2 uSize; uniform float uTime,uSwell,uSharp; uniform vec4 uRip[8];\n"
        + "float U(vec2 f){ return texture(uF,f/uSize).r+" + BASE + "; } vec2 grad(vec2 f){ return vec2(U(f+vec2(1.,0.))-U(f-vec2(1.,0.)),U(f+vec2(0.,1.))-U(f-vec2(0.,1.)))/(2.*uPx); }\n"
        + "vec2 swell(vec2 p){ vec2 s=vec2(0.),q=p; for(int i=0;i<4;i++){ float n=float(i),a=n*2.4+.6,k=.080*pow(1.42,n),w=(.55+.28*n)*(i%2==0?1.7:-1.7); vec2 d=vec2(cos(a),sin(a)); q+=7.*vec2(sin(q.y*.031+uTime*.31+n),cos(q.x*.027-uTime*.27)); s+=d*cos(dot(q,d)*k+uTime*w+n*1.9)/(1.+.32*n); } return s*uSwell; }\n"
        + "vec2 waves(vec2 p){ vec2 s=swell(p); for(int i=0;i<8;i++){ float a=uRip[i].z,t=uRip[i].w; if(a<=0.||t<0.) continue; vec2 d=p-uRip[i].xy; float l=length(d)+.001,x=l-62.*t; s+=d/l*a*sin(x*.62)*exp(-x*x/170.)*exp(-t*1.5)/(1.+l*.012); } return s; }\n"
        + "void main(){ vec2 f=gl_FragCoord.xy; vec2 t=texelFetch(uF,ivec2(f),0).rg; t.x+=" + BASE + "; float c=clamp(t.g/uPx+.5,0.,1.);\n"
        + "  vec2 p=dial(f); float h=sqrt(max(t.x,.0001)); vec3 n=normalize(vec3(-grad(f)*.5,h)); n=normalize(n+vec3(waves(p)*smoothstep(.6,4.,h),0.)*n.z); vec3 r=reflect(vec3(0.,0.,-1.),n),k=vec3(.83,.86,.90),col,la=uLamp*r; vec2 lq=la.xy/sqrt(max(2.+2.*la.z,.08)),ld=fwidth(lq); if(c<=0.){ o=vec4(0.); return; } bool hit=false; float s=1.1; vec2 g=f;\n"
        + "  if(r.z<.97) for(int i=0;i<9;i++){ float z=h+r.z*s; if(z<0.||z>11.||s>13.) break; g=f+r.xy*s/uPx; float q=U(g); if(q>0.&&sqrt(q)>z+.35){ hit=true; break; } s=s*1.30+.14; }\n"
        + "  col=env(r,clamp(log2(max(max(ld.x,ld.y)*256.,.7))+uSharp,0.,4.5));\n"
        + "  if(hit){ vec3 m=normalize(vec3(-grad(g)*.5,sqrt(max(U(g),.0001)))),r2=reflect(r,m); col=mix(env(r2,1.3)*smoothstep(-.35,.10,r2.z)*k*.86,col,smoothstep(4.,11.,s)); }\n"
        + "  col*=smoothstep(.02,.34,n.z); float F=pow(1.-clamp(n.z,0.,1.),5.); col*=k+(1.-k)*F; o=vec4(min(col,60.)*c,c); }";

    // ---- the shine of the silver on the glass: its picture, made half as large again and again, and mixed ----

    static final String HALF_F = TOP + "out vec4 o; uniform sampler2D uA; uniform vec2 uSize; void main(){ vec2 q=gl_FragCoord.xy/uSize,d=.75/vec2(textureSize(uA,0)); o=.25*(textureLod(uA,q+d,0.)+textureLod(uA,q-d,0.)+textureLod(uA,q+vec2(d.x,-d.y),0.)+textureLod(uA,q+vec2(-d.x,d.y),0.)); }";
    static final String GLOW_F = TOP + "out vec4 o; uniform sampler2D uA,uB,uC; uniform vec2 uSize,uWide; uniform vec3 uPart; vec3 soft(sampler2D s,float e){ vec2 q=gl_FragCoord.xy/uSize,d=e/uSize; return .25*(textureLod(s,q+d,0.).rgb+textureLod(s,q-d,0.).rgb+textureLod(s,q+vec2(d.x,-d.y),0.).rgb+textureLod(s,q+vec2(-d.x,d.y),0.).rgb); }\n"
        + "void main(){ o=vec4(soft(uA,uWide.x)*uPart.x+soft(uB,uWide.x)*uPart.y+soft(uC,uWide.y)*uPart.z,1.); }";

    // ---- the black glass under it: lacquer engraved with rings like water that has been stopped (drawn beforehand, see test/src/Carve.java) ----

    /** Silver and glass together, as the eye sees them. */
    static final String FINAL_F = TOP + EYE + ROOM + "out vec4 o; uniform sampler2D uM,uCarve,uMould,uNear,uFar; uniform vec2 uSize; uniform float uLight,uFrom,uGrain;\n"
        + "vec3 tone(vec3 c){ c=c/(1.+c*.06)*.92; return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.); }\n"
        + "void main(){ vec2 f=gl_FragCoord.xy,p=dial(f); float l=length(p); if(l>214.){ o=vec4(0.,0.,0.,1.); return; } vec4 m=texelFetch(uM,ivec2(f),0); m.rgb*=uLight; vec3 d=vec3(0.); vec2 e=p/max(l,.001); const vec3 V=vec3(0.,0.,-1.);\n"
        + "  if(m.a<.999){ vec3 near=textureLod(uNear,f/uSize,0.).rgb,wide=textureLod(uFar,f/uSize,0.).rgb; vec4 k=textureLod(uCarve,f/uSize,0.); vec3 r=reflect(V,normalize(vec3(k.xy-.5,1.))); d=(env(r,4.4)*.0135+env(r,2.2)*.0085)*vec3(.86,.97,1.16)*k.z*uLight+(near*.060+wide*.050)*k.w*uLight;\n"
        + "    if(l>176.){\n"      // the channel for the drop of the seconds, two polished edges, and sixty fine lines filled with steel
        + "      for(int i=0;i<2;i++){ float w=i==0?1.:-1.,z=(l-(i==0?186.6:199.4))*w,b=clamp((.62-abs(z))/uPx+.5,0.,1.); if(b>0.){ vec3 y=vec3(0.); for(int j=0;j<4;j++){ float zj=(float(j)-1.5)*.41; y+=env(reflect(V,normalize(vec3(e*w*zj*1.3,1.))),3.2); } y*=vec3(.30,.34,.40)*(i==0?.0325:.0075); d=mix(d,(y+near*(i==0?.9:.7))*uLight,b); } }\n"
        + "      float k60=floor(atan(p.x,p.y)/6.2831853*60.+.5),g=k60*.10471976; bool five=mod(k60,5.)==0.; vec2 q=vec2(p.x*cos(g)-p.y*sin(g),p.x*sin(g)+p.y*cos(g)); float b=clamp(((five?.46:.36)-abs(q.x))/uPx+.5,0.,1.)*clamp((q.y-(five?179.6:181.4))/uPx+.5,0.,1.)*clamp((184.4-q.y)/uPx+.5,0.,1.); vec3 tn=normalize(vec3(sin(g)*.35,cos(g)*.35,1.)); d=mix(d,(env(reflect(V,tn),3.)*.07+vec3(.030,.040,.055)+near*.30)*uLight,b*.9); } }\n"
        + "  if(uFrom>.004) d+=texelFetch(uMould,ivec2(f),0).rgb*uFrom; float g=1.-smoothstep(203.,214.,l); vec3 c=pow(mix(tone(d*g),tone(m.rgb/max(m.a,.004)*g),m.a*smoothstep(0.,.45,uLight)),vec3(1./2.2));\n"
        + "  float z=fract(52.9829189*fract(dot(f+uGrain,vec2(.06711056,.00583715)))); o=vec4(c+(z-.5)/255.*step(.002,max(c.r,c.b)),1.); }";
}

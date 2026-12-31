package com.akashganga.sky;

/** What the watch is made of: the galaxy in its well, polished steel hands and fine gold lines. The steel mirrors the same lamps (dial/room.png), and the lamps travel as the wrist turns. One dial unit is half the screen. */
final class Jewels {
    private Jewels() { }

    private static final String HEAD = Shaders.HEAD
        + "const float U=225.; const vec3 STEEL=vec3(.74,.84,.97);\n"
        + "vec3 tone(vec3 x){ x=max(x,0.)*1.02; return pow(clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.),vec3(1./2.2)); }\n"
        + "float cov(float e,float w){ return clamp(e/w+.5,0.,1.); }\n";

    /** The lamps, and the comet's light on whatever it passes. */
    private static final String LIGHT = "uniform sampler2D uRoom; uniform mat3 uLamp; uniform vec3 uComet; uniform float uPx,uDim;\n"
        + "vec3 room(vec3 r,float k){ r=uLamp*r; vec2 q=clamp(r.xy/sqrt(max(2.+2.*r.z,.02))*.5+.5,.01,.99); vec3 t=textureLod(uRoom,vec2((q.x+k)/3.,q.y),0.).rgb; return t*t*7.; }\n"
        + "vec3 bounce(vec3 n){ return vec3(2.*n.z*n.xy,2.*n.z*n.z-1.); }\n"
        + "vec3 comet(vec2 p,vec3 n,float k){ vec3 l=vec3(uComet.xy-p,.085); float d=dot(l,l); l/=sqrt(d); return vec3(.80,.92,1.15)*(pow(max(dot(bounce(n),l),0.),k)*9.+max(dot(n,l),0.)*.35)*exp(-d*26.)*uComet.z; }\n"
        + "vec3 metal(vec2 p,vec3 n,vec3 f,float k){ f+=(1.-f)*pow(1.-max(n.z,0.),5.); return f*(room(bounce(n),k)+comet(p,n,14.)); }\n";

    /** The galaxy in its well under the glass, with gold leaf in it that lights only when a lamp finds it. */
    static final String WELL_F = HEAD + LIGHT
        + "in vec2 p; out vec4 o; uniform sampler2D uMap; uniform vec2 uTurn,uSlip; uniform float uCut,uShow,uZoom,uRise;\n"
        + "float h1(vec2 q){ vec3 a=fract(vec3(q.xyx)*.1031); a+=dot(a,a.yzx+33.33); return fract((a.x+a.y)*a.z); } vec3 h3(vec2 q){ vec3 a=fract(vec3(q.xyx)*vec3(.1031,.1030,.0973)); a+=dot(a,a.yxz+33.33); return fract((a.xxy+a.yzz)*a.zyx); }\n"
        + "vec3 leaf(vec2 q,float n){ vec2 u=q*n,i=floor(u); vec3 h=h3(i+31.); vec2 d=(u-i-.2-.6*h.xy)/n; if(dot(d,d)>.000035) return vec3(0.); vec3 m=normalize(vec3((h3(i+77.).xy-.5)*.75,1.)); float e=dot(room(bounce(m),0.),vec3(.33)); return mix(vec3(.65,.82,1.2),vec3(1.2,.85,.5),step(.62,h.z))*exp(-dot(d,d)/.0000070)*max(e-1.1,0.)*.34; }\n"
        + "void main(){ float r=length(p); float k=cov(uCut-r,1.); if(k<=0.) discard; vec2 q=(p-uSlip)/uZoom,t=vec2(q.x*uTurn.x-q.y*uTurn.y,q.x*uTurn.y+q.y*uTurn.x); vec3 c=texture(uMap,vec2(t.x/440.+.5,.5-t.y/440.)).rgb; vec2 g=t/U; if(r<175.&&uShow>.99) c+=(leaf(g+uSlip*.0009,46.)+leaf(g+3.3+uSlip*.0021,29.))*(1.-smoothstep(.35,.77,r/U))*(1.-c); float b=smoothstep(0.,.35,uRise-.62*r/U); k*=uShow; o=vec4(c*b*k,k); }\n";

    /** A hand: two polished sides that meet in a ridge, a line of light let into it, and its shadow. */
    static final String HAND_V = Shaders.HEAD + "uniform vec2 uHalf,uAt,uTurn; uniform vec4 uShape; uniform float uGrow; out vec2 q; void main(){ int i=gl_VertexID; vec2 c=vec2(i==1||i==2||i==4?1.:-1.,i==2||i==4||i==5?1.:0.); q=vec2(c.x*(uShape.y+.055),mix(-uShape.z-.055,uShape.x+.055,c.y)); vec2 b=q*uGrow*225.; gl_Position=vec4((uAt+vec2(b.x*uTurn.x+b.y*uTurn.y,b.y*uTurn.x-b.x*uTurn.y))/uHalf,0.,1.); }\n";
    static final String HAND_F = HEAD + LIGHT
        + "in vec2 q; out vec4 o; uniform vec4 uShape; uniform vec2 uTurn,uFall; uniform float uShow,uGrow; vec2 dial(vec2 v){ return vec2(v.x*uTurn.x+v.y*uTurn.y,v.y*uTurn.x-v.x*uTurn.y); }\n"
        + "float inside(vec2 v){ float L=uShape.x,W=uShape.y,T=uShape.z,b=L*.66; if(v.y>L) return -length(vec2(v.x,v.y-L)); float w=v.y>b?W*(L-v.y)/(L-b):mix(.0090,W,clamp(v.y/b,0.,1.)); return min((w-abs(v.x))*.985,v.y+T); }\n"
        + "vec4 cut(vec2 v){ float e=inside(v),L=uShape.x,b=L*.66,f=.0080; if(e<0.) return vec4(0.); float s=v.x<0.?-1.:1.; vec2 P=dial(v); if(v.y<b-f*.5&&v.y>L*.10&&e>f){ float k=min(e-f,b-f*.5-v.y); return vec4(vec3(.004,.007,.014)*(.4+.6*k),.40+.45*exp(-k/.0045)); }\n"
        + "  if(e<f||v.y<b+f*.35){ float t=e<f?mix(1.05,-.75,smoothstep(.30,.70,e/f)):.15; vec2 n=v.y>b-f*.5&&v.y<b+f*.35&&e>f?dial(vec2(0.,-.7)):dial(vec2(s,.15))*t; return vec4(tone(metal(P,normalize(vec3(n,1.)),STEEL,1.)*1.35+STEEL*(.10+.10*max(dot(n,vec2(-.6,.8)),0.)))*mix(1.,.30,uDim),1.); }\n"
        + "  vec2 n=dial(vec2(s*.55,.22)); vec3 c=metal(P,normalize(vec3(n,1.)),vec3(.46,.70,1.10),1.)*1.15+vec3(.17,.34,.70)*(1.+.55*dot(n,vec2(-.9,1.2))); return vec4(tone(c)*mix(1.,.42,uDim),1.); }\n"
        + "void main(){ float w=uPx/U/uGrow; vec4 c=vec4(0.); if(inside(q)>-w) for(int i=0;i<8;i++) c+=cut(q+vec2(float(i%4)*.25-.375+.06*float(i/4),float(i/4)*.5-.25+(float(i%4)-1.5)*.11)*w); c*=.125; float k=.66*smoothstep(-.030,.012,inside(q-vec2(uFall.x*uTurn.x-uFall.y*uTurn.y,uFall.x*uTurn.y+uFall.y*uTurn.x)))*(1.-uDim); o=vec4(c.rgb,max(c.a,k*(1.-c.a)))*uShow; }\n";

    /** Hour marks, zodiac figures and minute track, with a light that travels round them. What flies out when the dial opens is black before it reaches the bezel. */
    static final String FRAME_F = Shaders.HEAD
        + "in vec2 u,p; out vec4 o; uniform sampler2D uMap,uLit,uWedge; uniform float uAlpha,uLod; uniform vec2 uLight; void main(){ vec2 q=u-.5; if(dot(q,q)<.1296){ o=vec4(0.); return; } q=vec2(q.x*uLight.x+q.y*uLight.y,q.y*uLight.x-q.x*uLight.y)+.5; vec4 a=textureLod(uMap,u,uLod),b=textureLod(uLit,u,uLod)*texture(uWedge,q).a; o=(b+a*(1.-b.a))*uAlpha*(1.-smoothstep(209.,216.,length(p))); }\n";

    /** The light orbits of 2.1: a hair-thin line for each planet, the glow it leaves behind it and a quick spark running along each. */
    static final String ORBIT_F = HEAD
        + "in vec2 p; out vec4 o; uniform float uRad[6],uOn[6],uSpark[6],uShow[6],uPx,uLine,uTrail,uGleam,uMonth[12]; uniform vec2 uMid,uLean; float tail(float s,float a){ return (exp(-s*s/.3844)*(exp(-a/.50)*.95+exp(-a/.12)*.25)+exp(-s*s/6.76)*exp(-a/.30)*.20)*(1.-smoothstep(4.2,6.0,a)); }\n"
        + "void main(){ float l=0.,e=0.,w=max(.37,.42*uPx); for(int i=0;i<6;i++){ vec2 q=p-uMid-uLean*(2.+.35*float(i)); float s=length(q)-uRad[i]; if(abs(s)>8.) continue; float f=atan(q.x,q.y),g=mod(f-uGleam+3.1415927,6.2831853)-3.1415927; l+=exp(-s*s/(2.*w*w))*(.200+.105*exp(-g*g/.30))*uShow[i]*uLine; if(i==2&&abs(s)<2.) for(int k=0;k<12;k++){ float g=abs(mod(f-uMonth[k]+3.1415927,6.2831853)-3.1415927)*uRad[2]; l=max(l,(1.-smoothstep(-.4*uPx,.4*uPx,length(vec2(g,s))-(k==0?1.6:1.15)))*(k==0?.85:.55)*uShow[2]*uLine); } if(uTrail>0.) e+=(tail(s,mod(f-uOn[i],6.2831853))+.47*tail(s,mod(f-uSpark[i],6.2831853)))*uShow[i]*uTrail; } e=min(e,1.); l=min(l,1.)*(1.-e); o=vec4(vec3(1.,.82,.56)*e+vec3(.95,.83,.64)*l,e+l); }\n";

    /** A soft shadow under something round. */
    static final String SHADOW_F = Shaders.HEAD + "in vec2 p; out vec4 o; uniform float uSize,uShow; void main(){ o=vec4(0.,0.,0.,uShow*(1.-smoothstep(uSize*.55,uSize*1.6,length(p)))); }\n";

    /** A wave of light that crosses the glass from the top button. */
    static final String WAVE_F = Shaders.HEAD + "in vec2 p; out vec4 o; uniform float uAge; void main(){ float x=length(p-vec2(236.,90.))/225.-2.6*uAge; float e=exp(-x*x/.0004)*.34+(x<0.?exp(x/.16)*.085:0.); o=vec4(vec3(.56,.78,1.)*e*(1.-uAge)*(1.-smoothstep(205.,214.,length(p))),0.); }\n";
}

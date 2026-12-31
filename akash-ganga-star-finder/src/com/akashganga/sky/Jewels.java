package com.akashganga.sky;

/** What the watch is made of: gold, polished steel and cut stones. Every surface mirrors the same lamps (dial/room.png), and the lamps travel as the wrist turns. One dial unit is half the screen. */
final class Jewels {
    private Jewels() { }

    private static final String HEAD = Shaders.HEAD
        + "const float U=225.; const vec3 STEEL=vec3(.74,.84,.97),GOLD=vec3(1.,.74,.42);\n"
        + "vec3 tone(vec3 x){ x=max(x,0.)*1.02; return pow(clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.),vec3(1./2.2)); }\n"
        + "float cov(float e,float w){ return clamp(e/w+.5,0.,1.); }\n";

    /** The lamps, and the comet's light on whatever it passes. */
    private static final String LIGHT = "uniform sampler2D uRoom; uniform mat3 uLamp; uniform vec3 uComet; uniform float uPx,uDim;\n"
        + "vec3 room(vec3 r,float k){ r=uLamp*r; vec2 q=clamp(r.xy/sqrt(max(2.+2.*r.z,.02))*.5+.5,.01,.99); vec3 t=textureLod(uRoom,vec2((q.x+k)/3.,q.y),0.).rgb; return t*t*7.; }\n"
        + "vec3 bounce(vec3 n){ return vec3(2.*n.z*n.xy,2.*n.z*n.z-1.); }\n"
        + "vec3 comet(vec2 p,vec3 n,float k){ vec3 l=vec3(uComet.xy-p,.085); float d=dot(l,l); l/=sqrt(d); return vec3(.80,.92,1.15)*(pow(max(dot(bounce(n),l),0.),k)*9.+max(dot(n,l),0.)*.35)*exp(-d*26.)*uComet.z; }\n"
        + "vec3 metal(vec2 p,vec3 n,vec3 f,float k){ f+=(1.-f)*pow(1.-max(n.z,0.),5.); return f*(room(bounce(n),k)+comet(p,n,14.)); }\n";

    /** A flat ring of any width round a point. Everything in 450-wide units. */
    static final String BAND_V = Shaders.HEAD + "uniform vec2 uHalf,uAt; uniform float uRad,uBand; out vec2 p; void main(){ int i=gl_VertexID; float a=float(i/2)/160.*6.2831853,r=(i&1)==0?max(uRad-uBand,0.):(uRad+uBand)*1.0002; p=vec2(sin(a),cos(a))*r; gl_Position=vec4((uAt+p)/uHalf,0.,1.); }\n";
    static final int BAND = 322;

    /** The galaxy in its well under the glass, with gold leaf in it that lights only when a lamp finds it. */
    static final String WELL_F = HEAD + LIGHT
        + "in vec2 p; out vec4 o; uniform sampler2D uMap; uniform vec2 uTurn,uSlip; uniform float uCut,uShow,uZoom,uRise;\n"
        + "float h1(vec2 q){ vec3 a=fract(vec3(q.xyx)*.1031); a+=dot(a,a.yzx+33.33); return fract((a.x+a.y)*a.z); } vec3 h3(vec2 q){ vec3 a=fract(vec3(q.xyx)*vec3(.1031,.1030,.0973)); a+=dot(a,a.yxz+33.33); return fract((a.xxy+a.yzz)*a.zyx); }\n"
        + "vec3 leaf(vec2 q,float n){ vec2 u=q*n,i=floor(u); vec3 h=h3(i+31.); vec2 d=(u-i-.2-.6*h.xy)/n; if(dot(d,d)>.000035) return vec3(0.); vec3 m=normalize(vec3((h3(i+77.).xy-.5)*.75,1.)); float e=dot(room(bounce(m),0.),vec3(.33)); return mix(vec3(.65,.82,1.2),vec3(1.2,.85,.5),step(.62,h.z))*exp(-dot(d,d)/.0000070)*max(e-1.1,0.)*.34; }\n"
        + "void main(){ float r=length(p); float k=cov(uCut-r,1.); if(k<=0.) discard; vec2 q=(p-uSlip)/uZoom,t=vec2(q.x*uTurn.x-q.y*uTurn.y,q.x*uTurn.y+q.y*uTurn.x); vec3 c=texture(uMap,vec2(t.x/440.+.5,.5-t.y/440.)).rgb; vec2 g=t/U; if(r<175.&&uShow>.99) c+=(leaf(g+uSlip*.0009,46.)+leaf(g+3.3+uSlip*.0021,29.))*(1.-smoothstep(.35,.77,r/U))*(1.-c); float b=smoothstep(0.,.35,uRise-.62*r/U); k*=uShow; o=vec4(c*b*k,k); }\n";

    /** An orbit: a gold wire with its shadow, the light a planet leaves behind on it, and a spark that runs along it. */
    static final String WIRE_F = HEAD + LIGHT
        + "in vec2 p; out vec4 o; uniform vec2 uAt; uniform float uRad,uThick,uShow,uOn,uSpark; float tail(float a){ return exp(-a/.50)*.95+exp(-a/.12)*.25; }\n"
        + "void main(){ float r=length(p),e=r-uRad; vec2 d=p/r; float k=cov(uThick-abs(e),uPx)*min(1.,2.*uThick/uPx+.30); vec3 c=vec3(0.); if(k>0.) for(int i=0;i<3;i++){ float x=(float(i)-1.)*.62; vec3 n=normalize(vec3(d*x,sqrt(1.-.9*x*x))); c+=tone(metal((uAt+p)/U,n,GOLD,1.)*.95+GOLD*(.13+.5*exp(-uRad*.016))); } c/=3.;\n"
        + "  float a=atan(p.x,p.y),l=(tail(mod(a-uOn,6.2831853))+.55*tail(mod(a-uSpark,6.2831853)))*(1.-uDim); float g=l<.004?0.:l*(exp(-e*e/.55)*.55+exp(-e*e/7.)*.13); float s=.42*exp(-(e-1.9)*(e-1.9)/3.2)*(1.-k); vec3 q=c*mix(1.,.30,uDim)*k+vec3(1.,.82,.56)*g; o=vec4(min(q,1.),max(k,max(s,min(g,1.)*.6)))*uShow; }\n";

    /** The gold ring and the comet's trail in its groove. */
    static final String RING_F = HEAD + LIGHT
        + "in vec2 p; out vec4 o; uniform float uSec,uTail,uShow,uGrow; const float R=188.6;\n"
        + "vec3 face(float x,vec2 d,float l){ float s=abs(x),t=s>.42?1.05*sign(x):-x*1.35; vec3 c=metal(d*R/U,normalize(vec3(d*t,1.)),GOLD,0.); c+=GOLD*.075; c+=(vec3(.52,.78,1.25)*exp(-l/.42)*(1.-smoothstep(.30,.52,s))*1.5+vec3(1.2,1.25,1.3)*exp(-l/.05)*(1.-smoothstep(.1,.5,s))*2.)*uTail; return c; }\n"
        + "void main(){ float r=length(p)/uGrow,h=2.95,e=r-R; vec2 d=p/length(p); float l=mod(uSec-atan(p.x,p.y),6.2831853); float w=uPx/uGrow,k=cov(h-abs(e),w); vec3 c=vec3(0.); if(k>0.){ for(int i=0;i<4;i++) c+=tone(face(clamp((e+w*(float(i)*.25-.375))/h,-1.,1.),d,l)); c*=.25; }\n"
        + "  float hot=max(dot(room(bounce(normalize(vec3(d*1.05,1.))),1.)+room(bounce(normalize(vec3(-d*1.05,1.))),1.),vec3(.33))-.9,0.); float out_=max(abs(e)-h,0.); vec3 g=GOLD*hot*.085*exp(-out_/3.2)+vec3(.40,.62,1.)*exp(-l/.30)*uTail*.24*exp(-out_/3.4); float s=.55*exp(-pow(max(-e-h,0.)/3.4,2.))*step(e,0.); c=c*mix(1.,.26,uDim)*k+g*(1.-k)*(1.-uDim); o=vec4(c,max(k,s*(1.-k)))*uShow; }\n";

    /** Sixty gold pins and the pearl that shows where the Moon is among the signs. */
    static final String PINS_F = HEAD + LIGHT
        + "in vec2 p; out vec4 o; uniform float uShow,uGrow,uPearl; const float R=194.2; void main(){ vec2 q=p/uGrow; float i=floor(atan(q.x,q.y)/6.2831853*60.+.5),a=i*.10471976,z=mod(i,5.)==0.?1.42:.86,w=uPx/uGrow; vec2 d=q-vec2(sin(a),cos(a))*R; float l=length(d)/z,k=cov(z*(1.-l),w); vec3 c=k>0.?tone(metal(q/U,normalize(vec3(d/z*.8,1.)),GOLD,1.)*1.15+GOLD*.13)*mix(1.,.30,uDim):vec3(0.);\n"
        + "  vec2 m=q-vec2(sin(uPearl),cos(uPearl))*R; float y=length(m)/3.0; if(uPearl>-900.&&y<1.6){ vec3 n=normalize(vec3(m/3.0,sqrt(max(1.-y*y,.02)))); float j=cov(3.0*(1.-y),w); c=mix(c*k,tone(vec3(.90,.91,.93)*max(dot(n,vec3(-.476,.572,.667)),0.)*1.5+.04+.12*pow(max(n.z,0.),12.))*mix(1.,.36,uDim),j); k=max(k,j); o=vec4(c,k)*uShow; return; } o=vec4(c*k,k)*uShow; }\n";

    /** The twelve signs in fine gold; the one the Moon stands in is brighter. */
    static final String SIGNS_F = HEAD + LIGHT
        + "in vec2 p; out vec4 o; uniform sampler2D uMap; uniform float uTall,uShow,uGrow,uSign; const float R=205.4; void main(){ vec2 q=p/uGrow; float r=length(q),v=(r-R)/uTall+.5; if(v<0.||v>1.) discard; float u=fract(atan(q.x,q.y)/6.2831853); float t=textureLod(uMap,vec2(u,1.-v),max(log2(uPx/uGrow*48./uTall)-.35,0.)).r; float on=abs(floor(u*12.)-uSign)<.5?1.:0.;\n"
        + "  vec3 c=tone(GOLD*mix(.17,1.35,on)+GOLD*room(bounce(normalize(vec3(q/U*.45,1.))),2.)*.14); t*=(1.-smoothstep(212.,215.5,r*uGrow))*uShow; o=vec4(c*t*mix(1.,.34,uDim),t); }\n";

    /** Twelve cut stones, two of them at the top; each can leave by itself. The date has the place of the one at six. */
    static final String STONE_V = Shaders.HEAD + "uniform vec2 uHalf,uAt; uniform float uGo[12],uSeen[12]; out vec2 q; flat out vec4 vBox; flat out vec2 vTurn; flat out float vSeen; void main(){ int n=gl_InstanceID,i=gl_VertexID; int h=n<2?0:(n<7?n-1:n); float a=float(h)*.52359878; bool top=h==0,edge=h==3||h==9; vBox=vec4(top?.0165:.0175,top?.085:(edge?.082:.072),n==1?-1.:1.,1.); float z=uGo[n]; vBox.w=z; vTurn=vec2(cos(a),sin(a)); vSeen=uSeen[n]; vec2 c=vec2(i==1||i==2||i==4?1.:-1.,i==2||i==4||i==5?1.:-1.); q=c*(vBox.xy+.030); vec2 b=(q+vec2(top?vBox.z*.0235:0.,.732))*z*225.; gl_Position=vec4((uAt+vec2(b.x*vTurn.x+b.y*vTurn.y,b.y*vTurn.x-b.x*vTurn.y))/uHalf,0.,1.); }\n";
    static final String STONE_F = HEAD + LIGHT
        + "in vec2 q; flat in vec4 vBox; flat in vec2 vTurn; flat in float vSeen; out vec4 o; vec2 dial(vec2 v){ return vec2(v.x*vTurn.x+v.y*vTurn.y,v.y*vTurn.x-v.x*vTurn.y); }\n"
        + "vec4 cut(vec2 v){ vec2 h=vBox.xy,d=h-abs(v),g=d.x<d.y?vec2(sign(v.x),0.):vec2(0.,sign(v.y)); float e=min(d.x,d.y),b=.0050; if(e<0.) return vec4(0.); vec2 P=dial(v+vec2(0.,.732)); if(e<b){ float s=mix(1.25,.25,smoothstep(.35,.75,e/b)); return vec4(tone(metal(P,normalize(vec3(dial(g)*s,1.)),STEEL,0.)),1.); }\n"
        + "  float w=h.x-b,i=(e-b)/w,st=i<.30?0.:(i<.62?1.:2.),t=i<.30?.92:(i<.62?.52:.10); vec2 G=st==2.?vec2(sign(v.x),0.):g,n=dial(G); float f=(v.y+h.y+abs(v.x)*(st==1.?-1.1:1.1))/(h.y*.50),c=floor(f); vec2 z=dial(vec2(sign(v.x)*vBox.z*(mod(c+st,2.)<1.?.50:-.22),(mod(c,2.)<1.?.42:-.30)*(.6+.8*fract(f)))); vec3 M=normalize(vec3(-n*t*1.1+z,1.)),N=normalize(vec3(n*t,1.));\n"
        + "  vec3 l=room(bounce(M),1.)+room(bounce(normalize(vec3(z.yx*.8-n*.5,1.))),2.)*.6+comet(P,M,7.)*2.2,a=st==2.?vec3(.115,.300,.86):(st==1.?vec3(.075,.215,.70):vec3(.05,.150,.52)); l=l*a*1.75+vec3(.020,.055,.150); l+=(.055+.945*pow(1.-N.z,5.))*room(bounce(N),0.)*1.3; l*=mix(.35,1.,smoothstep(0.,.0022,e-b)); return vec4(tone(l),1.); }\n"
        + "void main(){ float w=uPx/U/vBox.w; vec4 c=vec4(0.); vec2 z=vBox.xy-abs(q); if(min(z.x,z.y)>-w) for(int i=0;i<8;i++) c+=cut(q+vec2(float(i%4)*.25-.375+.06*float(i/4),float(i/4)*.5-.25+(float(i%4)-1.5)*.11)*w); c*=.125; vec2 s=vBox.xy-abs(q-vec2(.007*vTurn.x+.012*vTurn.y,-.012*vTurn.x+.007*vTurn.y)); float k=.62*smoothstep(-.014,.008,min(s.x,s.y)); c.rgb*=mix(1.,.42,uDim); c.a=max(c.a,k*(1.-uDim)); o=c*vSeen; }\n";

    /** A hand: two polished sides that meet in a ridge, a line of light let into it, and its shadow. */
    static final String HAND_V = Shaders.HEAD + "uniform vec2 uHalf,uAt,uTurn; uniform vec4 uShape; uniform float uGrow; out vec2 q; void main(){ int i=gl_VertexID; vec2 c=vec2(i==1||i==2||i==4?1.:-1.,i==2||i==4||i==5?1.:0.); q=vec2(c.x*(uShape.y+.055),mix(-uShape.z-.055,uShape.x+.055,c.y)); vec2 b=q*uGrow*225.; gl_Position=vec4((uAt+vec2(b.x*uTurn.x+b.y*uTurn.y,b.y*uTurn.x-b.x*uTurn.y))/uHalf,0.,1.); }\n";
    static final String HAND_F = HEAD + LIGHT
        + "in vec2 q; out vec4 o; uniform vec4 uShape; uniform vec2 uTurn,uFall; uniform float uShow,uGrow; vec2 dial(vec2 v){ return vec2(v.x*uTurn.x+v.y*uTurn.y,v.y*uTurn.x-v.x*uTurn.y); }\n"
        + "float inside(vec2 v){ float L=uShape.x,W=uShape.y,T=uShape.z,b=L*.24; if(v.y>L) return -length(vec2(v.x,v.y-L)); float w=v.y>b?W*(L-v.y)/(L-b):W*mix(.34,1.,smoothstep(-T,b,v.y)); return min((w-abs(v.x))*.985,v.y+T); }\n"
        + "vec4 cut(vec2 v){ float e=inside(v),L=uShape.x; if(e<0.) return vec4(0.); float t=e<.0036?1.25:.62; vec2 n=dial(vec2(sign(v.x),0.)); vec3 c=metal(dial(v),normalize(vec3(n*t,1.)),STEEL,1.)*1.25+STEEL*(.055+.09*max(dot(n*t,vec2(-.6,.8)),0.)); float w=uShape.y*.23*(1.-.75*clamp((v.y-L*.34)/(L*.5),0.,1.)),s=min(min(w,(v.y-L*.30)*.35)-abs(v.x),(L*.86-v.y)*.35); c*=mix(1.,.075,uDim); if(s>-.0045) c=s>0.?vec3(.50,.74,1.12)*mix(1.05,.26,uDim):mix(c,vec3(.01,.015,.03),.62); return vec4(tone(c),1.); }\n"
        + "void main(){ float w=uPx/U/uGrow; vec4 c=vec4(0.); if(inside(q)>-w) for(int i=0;i<8;i++) c+=cut(q+vec2(float(i%4)*.25-.375+.06*float(i/4),float(i/4)*.5-.25+(float(i%4)-1.5)*.11)*w); c*=.125; float k=.62*smoothstep(-.024,.013,inside(q-vec2(uFall.x*uTurn.x-uFall.y*uTurn.y,uFall.x*uTurn.y+uFall.y*uTurn.x)))*(1.-uDim); vec3 hot=vec3(0.); if(uDim<1.){ float e=inside(q); for(int i=-1;i<2;i+=2) hot+=max(metal(vec2(0.),normalize(vec3(dial(vec2(float(i),0.))*.62,1.)),STEEL,1.)*1.25-.95,0.); hot*=.075*exp(-max(-e,0.)/.013)*(1.-smoothstep(.25,.85,q.y/uShape.x))*(1.-c.a); } o=vec4(c.rgb+hot,max(c.a,k*(1.-c.a)))*uShow; }\n";

    /** Where the hands turn: a steel collar round a small burning Sun. */
    static final String HUB_F = HEAD + LIGHT + Shaders.NOISE
        + "in vec2 p; out vec4 o; uniform float uShow,uGrow,uTime; void main(){ vec2 q=p/U/uGrow; float l=length(q),w=uPx/U/uGrow; float x=(l-.0385)/.0165,k=cov(.0165-abs(l-.0385),w),j=cov(.024-l,w); vec3 c=vec3(0.); if(j>0.){ vec3 n=vec3(q/.024,sqrt(max(1.-l*l/.000576,0.))); float g=.5+.5*fbm(vec3(n.xy*2.4,uTime*.14),2,.5); c=tone((mix(vec3(1.3,.45,.08),vec3(3.6,2.2,.85),smoothstep(.3,.7,g))*(.5+.7*n.z)*mix(1.,.07,uDim))); }\n"
        + "  if(k>0.){ vec3 m=vec3(0.); for(int i=0;i<3;i++){ float y=clamp(x+(float(i)-1.)*w/.0495,-1.,1.); m+=tone(metal(q,normalize(vec3(q/max(l,.001)*y*1.05,sqrt(max(1.-y*y*.8,.1)))),STEEL,0.)*mix(1.,.30,uDim)); } c=mix(c,m/3.,k); } float a=max(k,j),s=.5*(1.-smoothstep(.050,.078,length(q-vec2(.010,-.016))))*(1.-uDim); o=vec4(c*a,max(a,s*(1.-a)))*uShow; }\n";

    /** The Moon's setting: a dark window in the dial with a milled gold rim. */
    static final String RIM_F = HEAD + LIGHT
        + "in vec2 p; out vec4 o; uniform vec2 uAt; uniform float uShow,uGrow; void main(){ vec2 q=p/U/uGrow; float l=length(q),w=uPx/U/uGrow,h=.0098,e=l-.1405,k=cov(h-abs(e),w),j=cov(.139-l,w); vec3 c=vec3(0.); if(k>0.){ for(int i=0;i<4;i++){ float x=clamp((e+w*(float(i)*.25-.375))/h,-1.,1.),s=abs(x); vec2 d=q/l; vec3 n=s<.34?normalize(vec3(d*.12,1.)):normalize(vec3(sign(x)*d*.95,1.)); vec3 m=metal((uAt+p)/U,n,GOLD,0.); if(s<.34) m=m*.55+GOLD*.16*(.5+.5*cos(atan(q.y,q.x)*72.)); c+=tone(m); } c*=.25*mix(1.,.30,uDim); }\n"
        + "  vec3 b=vec3(.012,.018,.040)*(1.-uDim); float s=.78*(1.-smoothstep(.132,.215,length(q-vec2(.019,-.032))))*(1.-uDim); o=vec4(mix(b*j,c,k),max(max(k,j*.95),s*(1.-k)))*uShow; }\n";

    /** The head of the comet. */
    static final String SPARK_F = Shaders.HEAD + "in vec2 p; out vec4 o; uniform float uShow; void main(){ float d=length(p)/225.; vec3 c=vec3(1.,1.,1.)*exp(-d*d/.000060)+vec3(.45,.70,1.)*exp(-d/.014)*.62+vec3(.30,.50,1.)*exp(-d/.050)*.13*(1.-smoothstep(.10,.16,d)); o=vec4(min(c,1.)*uShow,0.); }\n";

    /** Plain black, where the enamel of the dial is. */
    static final String INK_F = Shaders.HEAD + "in vec2 p; out vec4 o; uniform float uShow; void main(){ o=vec4(0.,0.,0.,uShow); }\n";

    /** A soft shadow under something round. */
    static final String SHADOW_F = Shaders.HEAD + "in vec2 p; out vec4 o; uniform float uSize,uShow; void main(){ o=vec4(0.,0.,0.,uShow*(1.-smoothstep(uSize*.55,uSize*1.6,length(p)))); }\n";

    /** A wave of light that crosses the glass from the top button. */
    static final String WAVE_F = Shaders.HEAD + "in vec2 p; out vec4 o; uniform float uAge; void main(){ float x=length(p-vec2(236.,90.))/225.-2.6*uAge; float e=exp(-x*x/.0004)*.34+(x<0.?exp(x/.16)*.085:0.); o=vec4(vec3(.56,.78,1.)*e*(1.-uAge)*(1.-smoothstep(205.,214.,length(p))),0.); }\n";
}

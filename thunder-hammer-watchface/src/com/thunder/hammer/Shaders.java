package com.thunder.hammer;

/** The programs for the graphics chip. Places on the dial: the middle is nought, the rim is one, y goes down. All colours come out multiplied by their coverage, so one way of mixing serves for everything; what only shines has no coverage. */
final class Shaders {
    private Shaders() { }

    private static final String HEAD = "#version 300 es\nprecision highp float; precision highp int; precision mediump sampler2D;\n";

    /** What a hand or a mark loses towards the rim, so that the dial sinks into the black edge of the watch. */
    private static final String RIM = "float rim(vec2 p){ float r=length(p); return (1.-smoothstep(.955,.998,r))*(1.-.6*smoothstep(.68,.97,r)); }\n";

    /** Where hands and marks are already gone, or are back. uTurn: 0 all there, 1 turning to sand, 2 coming back out of sand, 3 gone. x: how much is there; y: the burning edge; z: how hot it still is. */
    private static final String FRONT = "uniform sampler2D uQuiet; uniform int uTurn; uniform float uWay;\n"
        + "vec3 front(vec2 p){ if(uTurn==0) return vec3(1.,0.,0.); if(uTurn==3) return vec3(0.); float f=texture(uQuiet,p*.5+.5).a*1.1;\n"
        + " if(uTurn==1){ float e=(f-uWay-.012)/.022; return vec3(clamp((f-uWay)/.012,0.,1.),exp(-e*e),0.); }\n"
        + " float m=clamp((uWay-f)/.012,0.,1.); return vec3(m,0.,exp(-max(uWay-f,0.)/.24)*m); }\n";

    /** The whole glass. */
    static final String GLASS_V = HEAD + "out vec2 vAt; uniform vec2 uShift; void main(){ vec2 q=vec2(float(gl_VertexID&1),float(gl_VertexID>>1)); vAt=q*2.-1.; gl_Position=vec4(q.x*2.-1.+uShift.x,1.-q.y*2.-uShift.y,0.,1.); }";

    /** The dark night, from pictures of one scene in different light. Their fourth number says how near each point is: 0 for the sky, .39 for the hammer, 1 for the sand in front. */
    static final String NIGHT_F = HEAD + RIM + "in vec2 vAt; out vec4 oC; uniform sampler2D uBase,uLeft,uRight,uRune,uQuiet,uNoise; uniform vec2 uTilt; uniform float uTime,uL,uR,uP,uUp;\n"
        + "vec3 light(vec2 q){ vec3 b=texture(uBase,q).rgb,c=b; if(uL>.003) c+=(texture(uLeft,q).rgb-b)*uL; if(uR>.003) c+=(texture(uRight,q).rgb-b)*uR; c+=(texture(uRune,q).rgb-b)*uP; return c; }\n"
        + "vec2 open(vec2 q,vec2 at){ return texture(uBase,q).a<.012?q:at; }\n"
        + "void main(){ vec2 q=vAt*.5+.5; float n=texture(uBase,q).a; vec2 at=q-uTilt*(n-.39); if(texture(uBase,at).a>n+.05){ at=q-uTilt*(n-.39)*.45; if(texture(uBase,at).a>n+.05) at=q; }\n"
        // the clouds drift: two runs of the same slow movement, each fading out while the other carries on
        + " float near=texture(uBase,at).a; vec3 c; if(near<.012){ vec2 go=vec2(.060,-.006)*(.55+.9*texture(uNoise,q*.8).g); float a=fract(uTime/19.),b=fract(a+.5),w=abs(2.*a-1.); c=light(open(at-go*(a-.5),at))*(1.-w)+light(open(at-go*(b-.5),at))*w; } else c=light(at);\n"
        // thin sand blown over the dunes
        + " float d=clamp(near*2.6,0.,1.),m=texture(uNoise,vec2(q.x*1.1-uTime*.050,q.y*4.3+q.x*.35)).g*texture(uNoise,vec2(q.x*.63-uTime*.033+.3,q.y*2.9)).r; m=smoothstep(.16,.62,m)*smoothstep(0.,.10,near); c+=m*vec3(.075,.078,.088)*(.55+.55*(uL+uR))*(1.-.5*d)*rim(vAt);\n"
        + " vec3 k=texture(uQuiet,q).rgb; c=c*uUp+k*(1.-uUp)*1.2; c+=(texture(uNoise,q*1.76+fract(uTime*vec2(7.3,3.7))).b-.5)*.010; oC=vec4(c*(1.-smoothstep(.955,.998,length(vAt))),1.); }";

    /** One picture of the film. In the file its dark parts are lifted, so that the packing leaves them clean; here they sink again. */
    static final String FILM_F = HEAD + "in vec2 vAt; out vec4 oC; uniform sampler2D uFilm,uNoise; uniform float uOn,uShade,uTime; void main(){ vec2 q=vAt*.5+.5; vec3 c=texture(uFilm,q).rgb; c=pow(c,vec3(1.5)); c+=(texture(uNoise,q*1.76+fract(uTime*vec2(7.3,3.7))).b-.5)*.014; vec2 s=vec2(vAt.x/.27,(vAt.y-.79)/.13); c*=1.-uShade*exp(-pow(dot(s,s),1.3)); oC=vec4(c*(1.-smoothstep(.955,.998,length(vAt))),1.)*uOn; }";

    /** The marks for the hours and minutes. */
    static final String MARKS_F = HEAD + FRONT + "in vec2 vAt; out vec4 oC; uniform sampler2D uMarks; uniform float uFlash; void main(){ vec4 k=texture(uMarks,vAt*.5+.5); vec3 f=front(vAt); float l=max(k.r,max(k.g,k.b)); oC=vec4(k.rgb*f.x*(1.+uFlash)+l*f.y*1.5*vec3(.72,.86,1.)+l*f.z*.95*vec3(.75,.90,1.),k.a*f.x); }";

    /** A hand. uLong: where it begins and ends; uWide: half its width there; uCore: the line of light in it. The quad is a little larger than the hand, for its shadow and glow. */
    static final String HAND_V = HEAD + "uniform vec2 uLong,uWide,uOff,uShift; uniform float uAngle; out vec2 vAt,vOn; void main(){ float m=.06,w=max(uWide.x,uWide.y)+m; vec2 q=vec2(float(gl_VertexID&1),float(gl_VertexID>>1)); float u=mix(uLong.x-m,uLong.y+m,q.y),v=mix(-w,w,q.x),s=sin(uAngle),c=cos(uAngle); vOn=vec2(v,u); vAt=vec2(u*s+v*c,-u*c+v*s)+uOff; gl_Position=vec4(vAt.x+uShift.x,-vAt.y-uShift.y,0.,1.); }";

    /** uKind: 0 steel with a line of light, 1 the thin hand for the seconds, 2 the button in the middle, 3 a shadow, 4 an outline for the quiet picture, 5 the ring in the middle of it. */
    static final String HAND_F = HEAD + RIM + FRONT + "in vec2 vAt,vOn; out vec4 oC; uniform vec2 uLong,uWide; uniform vec3 uCore; uniform float uAngle,uPoint,uFlash; uniform int uKind; const vec3 BLUE=vec3(.36,.60,1.);\n"
        + "float fill(float d){ return 1.-smoothstep(-.85,.85,d/uPoint); }\n"
        + "void main(){ float u=vOn.y,v=vOn.x,q=clamp((u-uLong.x)/(uLong.y-uLong.x),0.,1.),w=mix(uWide.x,uWide.y,q),d=max(abs(v)-w,max(uLong.x-u,u-uLong.y)),r=length(vAt); if(uKind==2||uKind==5) d=r-.032;\n"
        + " if(uKind==3){ vec3 f=front(vAt); float a=(1.-smoothstep(-.012,.016,d))*.50*f.x; oC=vec4(0.,0.,0.,a); return; }\n"
        + " if(uKind==4){ oC=vec4(vec3(.66,.74,.84)*(1.-smoothstep(-.6,.6,(abs(d+.0045)-.0042)/uPoint)),fill(d-.012)); return; } if(uKind==5){ oC=vec4(vec3(.66,.74,.84)*(1.-smoothstep(-.6,.6,(abs(r-.032)-.0042)/uPoint)),fill(d)); return; }\n"
        + " float a=fill(d); vec3 c,add=vec3(0.); if(uKind==0){ float lit=.5-.5*cos(uAngle-2.4)*clamp(v/uPoint/.8,-1.,1.); c=(.34+.58*lit+.05*sin(v/w*9.))*vec3(.90,.95,1.); float e=max(abs(v)-uCore.z,max(uCore.x-u,u-uCore.y)); c=mix(c,vec3(.62,.82,1.),fill(e)); add=exp(-max(e,0.)/.012)*.16*BLUE; }\n"
        + " else if(uKind==1) c=vec3(.55,.78,1.); else { c=(.30+.45*clamp(.5-(vAt.x+vAt.y)*9.,0.,1.))*vec3(.9,.95,1.); c=mix(c,vec3(.06,.08,.11),fill(r-.011)); }\n"
        + " vec3 f=front(vAt); float near=exp(-max(d,0.)/.016); c*=1.+uFlash; oC=vec4((c*a*f.x+add*f.x+a*f.y*1.5*vec3(.72,.86,1.)+near*f.y*.55*BLUE+a*f.z*.95*vec3(.75,.90,1.)+near*f.z*.60*BLUE)*rim(vAt),a*f.x); }";

    /** The glowing sand that hands and marks turn into. aOf: which hand (3: a mark), how far along, how far across; aBy and aOwn: chance. uSign: 1 flying off, -1 coming home. */
    static final String SAND_V = HEAD + "layout(location=0) in vec3 aOf; layout(location=1) in vec2 aBy; layout(location=2) in vec4 aOwn; uniform sampler2D uQuiet; uniform vec3 uAngles; uniform vec4 uLong[3]; uniform float uWay,uRate,uSign,uSize; out float vLight;\n"
        + "void main(){ vec2 p; if(aOf.x<2.5){ int k=int(aOf.x+.5); vec4 h=uLong[k]; float a=k==0?uAngles.x:k==1?uAngles.y:uAngles.z,u=mix(h.x,h.y,aOf.y),v=aOf.z*mix(h.z,h.w,aOf.y); p=vec2(u*sin(a)+v*cos(a),-u*cos(a)+v*sin(a)); } else { float a=aOf.y*6.2831853; p=vec2(sin(a),-cos(a))*aOf.z; }\n"
        + " float f=textureLod(uQuiet,p*.5+.5,0.).a*1.1,a=(uSign>0.?uWay-f:f-uWay)*uRate,l=.35+.75*aOwn.x; if(a<=0.||a>=l){ gl_Position=vec4(9.,9.,9.,1.); gl_PointSize=1.; vLight=0.; return; }\n"
        + " vec2 d=p/(length(p)+1e-5); float e=pow(a,1.5); p+=(.34*d+.20*uSign*vec2(-d.y,d.x)+vec2(.42,-.16))*e*(.5+aOwn.y)+aBy*.055*e+.02*a*vec2(sin(a*9.+aOwn.z*6.),cos(a*8.+aOwn.w*6.)); float r=length(p);\n"
        + " vLight=pow(1.-a/l,1.3)*clamp(a/.03,0.,1.)*(.35+.65*aOwn.w)*(1.-smoothstep(.80,.985,r)); gl_Position=vec4(p.x,-p.y,0.,1.); gl_PointSize=uSize*(.75+.6*aOwn.z); }";
    static final String SAND_F = HEAD + "in float vLight; out vec4 oC; uniform vec3 uColour; void main(){ vec2 q=gl_PointCoord*2.-1.; float r=dot(q,q); oC=vec4((uColour*exp(-r*7.)*1.15+vec3(.30,.48,.9)*exp(-r*2.4)*(1.-smoothstep(.6,1.,r))*.20)*vLight,0.); }";

    /** Letters and numbers, cut out of one sheet. uTo: place and size on the dial; uFrom: the same on the sheet. */
    static final String WORDS_V = HEAD + "uniform vec4 uTo[16],uFrom[16]; out vec2 vCut; void main(){ vec2 q=vec2(float(gl_VertexID&1),float(gl_VertexID>>1)); vec4 t=uTo[gl_InstanceID],f=uFrom[gl_InstanceID]; vCut=f.xy+f.zw*q; vec2 p=t.xy+t.zw*q; gl_Position=vec4(p.x,-p.y,0.,1.); }";
    static final String WORDS_F = HEAD + "in vec2 vCut; out vec4 oC; uniform sampler2D uSheet; uniform vec3 uColour; uniform float uOn; void main(){ float a=texture(uSheet,vCut).r*uOn; oC=vec4(uColour*a,a); }";
}

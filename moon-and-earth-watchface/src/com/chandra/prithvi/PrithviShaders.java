package com.chandra.prithvi;

/** The whole picture is worked out in one go for each point of the screen. Lengths: the screen is 450 wide, its middle is 0, up is positive. */
final class PrithviShaders {
    private PrithviShaders() { }

    static final String FULL_V = "#version 300 es\nvoid main(){ gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.); }";

    static final String FACE_F = "#version 300 es\nprecision highp float; precision highp int; precision highp sampler2D; out vec4 o; const float PI=3.14159265;\n"
        + "uniform sampler2D uLand,uMaps,uGround,uRoom,uDate; uniform vec2 uHalf; uniform float uPx,uGrain,uDim;\n"
        + "uniform vec4 uEarth,uGroundAt,uStarsAt,uTurn,uReach,uSecond,uDay; uniform vec3 uSun,uNoon,uWeight,uSweep; uniform vec2 uClouds; uniform mat3 uGlobe,uLamp;\n"
        // uEarth: middle, radius, light. uGroundAt, uStarsAt: moved by, scale, light. uTurn: sine and cosine of the hour and the minute hand. uReach: where the hands begin and end, how far the light has come.
        // uSecond: sine, cosine, strength, turn. uDay: which number, size, strength. uSun: where the Sun is for the eye, uNoon: for the Earth. uSweep: light that runs over the ground.
        + "float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }\n"
        + "vec3 tone(vec3 c){ c=c/(1.+c*.05); return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.); }\n"
        + "float cov(float d){ return clamp(.5-d/(uPx*1.15),0.,1.); }\n"
        + "vec2 turn(vec2 p,vec2 a){ return vec2(p.x*a.y-p.y*a.x,p.x*a.x+p.y*a.y); }\n"
        // ---- steel: a cut and polished bar, two long facets that meet on a ridge, and a fine bevel round them ----
        + "vec3 room(vec3 n,vec2 a,vec3 tint,float soft){ n=vec3(n.x*a.y+n.y*a.x,-n.x*a.x+n.y*a.y,n.z); vec3 r=uLamp*reflect(vec3(0.,0.,-1.),n); vec2 q=r.xy/sqrt(max(2.+2.*r.z,.08)); float f=pow(1.-clamp(n.z,0.,1.),5.); vec3 l=textureLod(uRoom,vec2(q.x*.5+.5,.5-q.y*.5),soft).rgb; return l*l*12.*(tint+(1.-tint)*f); }\n"
        + "float leaf(float y,float a,float b,float w,float tip){ return mix(w,tip,pow(smoothstep(.55,1.,clamp((y-a)/(b-a),0.,1.)),1.25)); }\n"
        + "vec4 bar(vec2 q,float a,float b,float w0,float tip,float steep,vec2 at){ float w=leaf(q.y,a,b,w0,tip),side=abs(q.x)-w,end=max(a-q.y,q.y-b),d=max(side,end); if(d>1.) return vec4(0.,0.,0.,d); const vec3 T=vec3(.90,.94,1.); float g=(leaf(q.y+.35,a,b,w0,tip)-leaf(q.y-.35,a,b,w0,tip))/.7,s=q.x<0.?-1.:1.;\n"
        + "  vec3 n=normalize(vec3(s*steep,-g*steep*.8,1.)),e=normalize(d>end-.001&&side>end?vec3(s*.95,-g*.9,1.):vec3(0.,q.y-b>a-q.y?.9:-.9,1.)); float rim=clamp((d+.62)/max(uPx,.10)+.5,0.,1.)*min(1.,.6/uPx),half_=clamp(.5+abs(q.x)/uPx,.5,1.);\n"
        + "  vec3 c=mix(room(vec3(-n.x,n.yz),at,T,0.),room(n,at,T,0.),half_); return vec4(mix(c,room(e,at,T,.6)*.75+T*.10,rim*.8),d); }\n"
        // ---- the Earth ----
        + "vec3 earth(vec2 q,float ql,float px){ vec2 u=q*min(1.,.9996/max(ql,1e-4)); float z=sqrt(max(0.,1.-dot(u,u))); vec3 N=vec3(u,z),M=uGlobe*N; float la=asin(clamp(M.y,-1.,1.)),cl=max(sqrt(max(0.,1.-M.y*M.y)),.02); vec2 uv=vec2(atan(M.x,M.z)/(2.*PI)+.5,.5-la/PI);\n"
        + "  float lod=max(0.,log2(px*2048./(2.*PI)/max(z,.25))-.4),m0=dot(N,uSun); vec3 day=pow(textureLod(uLand,uv,lod).rgb,vec3(2.2)); vec3 m=textureLod(uMaps,uv,lod).rgb; float sea=m.b,deep=clamp((day.b-day.r*1.3)/(day.b+.003)*1.5,0.,1.);\n"
        // the shadow of the clouds and their lit and dark sides: the same picture a little way towards the Sun
        + "  vec2 cu=uv+uClouds,way=vec2(dot(uNoon,vec3(M.z,0.,-M.x))/(cl*cl)/(2.*PI),-(uNoon.y-M.y*dot(M,uNoon))/cl/PI)*.0105/max(m0,.25); way=clamp(way,-.02,.02); float c0=textureLod(uMaps,cu,lod).r,sh=smoothstep(.10,1.,textureLod(uMaps,cu+way,lod+.6).r),up=c0-textureLod(uMaps,cu+way*.45,lod).r,c=smoothstep(.06,.92,c0);\n"
        + "  float lt=smoothstep(-.04,.10,m0)*max(m0,0.); vec3 sun=mix(vec3(1.25,.74,.46),vec3(1.10,1.04,.98),smoothstep(-.02,.20,m0))*1.12; float h=max(dot(N,normalize(uSun+vec3(0.,0.,1.))),0.);\n"
        + "  vec3 g=mix(day*1.35,vec3(.006,.020,.052)+day*.35,max(sea,deep*.35))*lt*(1.-.55*sh*(1.-c)); g+=max(sea*.8,deep*.6)*(vec3(1.,.90,.76)*pow(h,70.)*.16+vec3(.9,.87,.80)*pow(h,16.)*.07)*smoothstep(0.,.2,m0)*(1.-c);\n"
        + "  vec3 w=vec3(.98,1.,1.03)*(lt+.02*smoothstep(-.15,.1,m0))*(1.+clamp(up*2.6,-.4,.5)),s=mix(g,w,c*.94)*sun; float dark=smoothstep(.05,-.16,m0);\n"
        + "  if(dark>0.){ float wide=textureLod(uMaps,uv,lod+2.3).g; s+=vec3(1.35,.86,.44)*(m.g*m.g*1.15+wide*wide*1.6)*dark*2.3*(1.-.75*c); }\n"
        + "  float air=pow(1.-z,2.6); s=mix(s,vec3(.20,.42,.95)*(lt*1.05+.10*smoothstep(-.22,.12,m0)),clamp(air*.86+.055,0.,1.)*smoothstep(-.24,.05,m0)); float red=(m0-.005)/.05; return s+vec3(.9,.36,.12)*exp(-red*red)*air*.10; }\n"
        + "void main(){ vec2 p=(gl_FragCoord.xy-uHalf)*uPx; float l=length(p); o=vec4(0.,0.,0.,1.); if(l>214.) return; vec3 c=vec3(0.); float side=1.-smoothstep(168.,207.,l);\n"
        // the ground: sunlight from the left, from behind and from the right were worked out beforehand
        + "  float ga=0.; vec3 gc=vec3(0.); vec2 gp=(p-uGroundAt.xy)/uGroundAt.z; if(gp.y<-57.&&uGroundAt.w>0.&&side>0.){ vec4 g=textureLod(uGround,vec2((gp.x+280.)/560.,(-56.-gp.y)/200.),max(0.,log2(2.*uPx/uGroundAt.z)-.6)); ga=g.a; gc=pow(vec3(dot(g.rgb,uWeight)),vec3(2.2))*vec3(1.,.987,.965)*uGroundAt.w*smoothstep(0.,uSweep.z,uSweep.y-p.x*uSweep.x); }\n"
        + "  if(side>0.&&ga<.999){ vec2 q=(p-uEarth.xy)/uEarth.z; float ql=length(q),px=uPx/uEarth.z;\n"
        + "    if(ql>1.&&uStarsAt.w>0.){ vec2 g=(p-uStarsAt.xy)/uStarsAt.z,f=g/4.4; float n=uPx/uStarsAt.z; for(int k=0;k<2;k++){ vec2 i=floor(f),u=fract(f)-.5; float h=hash(i+float(k)*17.); if(h>.955){ vec2 s=vec2(hash(i+3.1),hash(i+7.7))-.5; float e=length(u-s*.7)*4.4,w=max(n*.64,.30); c+=vec3(.78,.89,1.1)*exp(-e*e/(w*w))*pow((h-.955)/.045,3.)*.55*min(1.,.4/w); } f=mat2(.8,.6,-.6,.8)*g/6.1+31.; } c*=uStarsAt.w*smoothstep(1.,1.03,ql); }\n"
        + "    if(uEarth.w>0.){ vec3 e=vec3(0.); if(ql<1.+px) e=earth(q,ql,px); float k=clamp((1.-ql)/px+.5,0.,1.),out_=max(ql-1.,0.),lit=smoothstep(-.30,.35,dot(q/max(ql,1e-4),uSun.xy)); c=mix(c,e*uEarth.w,k); c+=(vec3(.16,.40,1.)*exp(-out_*62.)*.62*smoothstep(1.-px,1.+px,ql)+vec3(.10,.22,.50)*exp(-out_*11.)*.045*step(1.,ql))*lit*uEarth.w; }\n"
        // the seconds: a spacecraft on its way round, a bright point and the light behind it
        + "    if(uSecond.z>0.){ float a=atan(p.x-uEarth.x,p.y-uEarth.y)/(2.*PI),da=fract(uSecond.w-a+2.),r=length(p-uEarth.xy),rr=r-uEarth.z-3.6; if(abs(rr)<14.){ c+=vec3(.55,.78,1.2)*exp(-da*9.)*exp(-rr*rr/.55)*.85*uSecond.z*step(da,.7); float e=length(turn(p-uEarth.xy,uSecond.xy)-vec2(0.,uEarth.z+3.6)); c+=vec3(1.,1.08,1.2)*(exp(-e*e/1.7)*1.8+.22*exp(-e*.55))*uSecond.z; } }\n"
        + "  }\n"
        + "  float lit=smoothstep(0.,1.,(uReach.w-l)/46.); vec2 h0=turn(p,uTurn.xy),h1=turn(p,uTurn.zw); float edge0=uReach.x;\n"
        // a soft shade behind the hands keeps them clear on bright ground
        + "  float shade=1.; vec2 v=vec2(2.2,-4.),s0=h0-turn(v,uTurn.xy),s1=h1-turn(v,uTurn.zw); shade*=1.-.55*lit*(1.-smoothstep(-2.,4.,max(abs(s0.x)-3.6,max(edge0-s0.y,s0.y-uReach.y)))); shade*=1.-.55*lit*(1.-smoothstep(-2.,4.,max(abs(s1.x)-2.6,max(edge0-s1.y,s1.y-uReach.z))));\n"
        // edges are blended after the tone curve: otherwise bright steel looks cut with scissors
        + "  vec3 t=mix(tone(c*side*shade),tone(gc*side*shade*shade),ga);\n"
        + "  bool rim=l>174.&&l>uReach.y+1.5; vec2 q=h0,at=uTurn.xy; vec4 form=vec4(edge0,uReach.y,4.3,1.4); if(l>174.){ float a=atan(p.x,p.y)/(2.*PI),k60=floor(a*60.+.5),k12=floor(a*12.+.5); if(l>198.&&lit>0.&&mod(k60,5.)!=0.){ float b=k60/60.*2.*PI; vec2 m=turn(p,vec2(sin(b),cos(b))); t=mix(t,tone(vec3(.42,.50,.60)*.60),lit*cov(max(abs(m.x)-.40,max(200.-m.y,m.y-204.5)))); }\n"
        + "    rim=rim||h0.y<0.||abs(h0.x)>6.; if(rim){ float b=k12/12.*2.*PI; at=vec2(sin(b),cos(b)); q=turn(p,at); if(abs(k12)<.5) q.x=abs(q.x)-4.6; form=vec4(mod(k12,3.)==0.?180.:188.,204.5,1.9,1.9); } }\n"
        // two bars at most lie over each other: a marker or the hour hand, and the minute hand above it
        + "  if(uDay.w>0.){ vec2 q=(p-vec2(0.,152.))/uDay.z; if(abs(q.x)<13.&&abs(q.y)<6.8){ float d=(textureLod(uDate,(uDay.xy+vec2(q.x/28.+.5,.5-q.y/14.))/vec2(8.,4.),0.).r*255.-128.)/32.*uDay.z; t=mix(t,mix(tone(vec3(.17,.195,.225)*uDim),tone(vec3(.76,.82,.88)),lit),cov(-d)*uDay.w); } }\n"
        + "  for(int i=0;i<2;i++){ if(i==1){ q=h1; at=uTurn.zw; form=vec4(edge0,uReach.z,3.1,.9); rim=false; t*=1.-.55*lit*(1.-smoothstep(.3,2.6,max(abs(q.x)-leaf(q.y,form.x,form.y,3.1,.9),max(form.x-q.y,q.y-form.y)))); }\n"
        + "    if(abs(q.x)<form.z+1.&&q.y>form.x-1.&&q.y<form.y+1.){ vec4 h=bar(q,form.x,form.y,form.z,form.w,rim?.45:.46,at); if(h.w<1.){ vec3 s,thin; if(rim){ s=sqrt(h.rgb*h.rgb*1.21+vec3(.0936,.1021,.1156)); thin=vec3(.16,.185,.215); }\n"
        + "      else { float long_=(form.y-edge0)/(i==0?58.:108.),slot=max(abs(q.x)-(i==0?1.5:1.05),max(edge0+5.*min(1.,long_*1.4)-q.y,q.y-form.y+(i==0?14.:20.)*long_)); s=mix(h.rgb*1.12,vec3(.62,.84,1.06),cov(slot))*(1.-.55*smoothstep(.8,0.,abs(slot))); thin=vec3(.16,.19,.23)*(smoothstep(-1.2,-.6,h.w)+.9*cov(slot)); }\n"
        + "      t=mix(t,mix(tone(thin*uDim),tone(s),lit),cov(h.w)); } } }\n"
        + "  t*=1.-smoothstep(206.,213.,l); float grain=fract(52.9829189*fract(dot(gl_FragCoord.xy+uGrain,vec2(.06711056,.00583715))))-.5; o=vec4(pow(t,vec3(1./2.2))+grain/255.*step(.0001,t.g),1.); }";
}

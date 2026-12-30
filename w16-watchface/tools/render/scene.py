import sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import random
FPS=30; LOOP=60           # 2 s seamless loop
V=Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.fps=FPS; s.frame_start=0; s.frame_end=LOOP-1
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    return s

# ---------------------------------------------------------------- studio
def studio(path,W=2048,H=1024,k=1.0):
    """hand-built softbox environment: gradient card at the zenith, strip lights at the horizon for the polished chamfers"""
    v,u=np.mgrid[0:H,0:W]; az=(u+.5)/W*TAU-math.pi; el=(v+.5)/H*math.pi-math.pi/2   # image row 0 = bottom
    dz=np.sin(el); dx=-np.cos(el)*np.cos(az+math.pi)*-1; dx=np.cos(el)*np.cos(az); dy=np.cos(el)*np.sin(az)*-1
    # Blender equirect: u = atan2(dir.y,-dir.x)/2pi+.5  -> dir.x=-cos(az), dir.y=sin(az)
    dx=-np.cos(el)*np.cos(az); dy=np.cos(el)*np.sin(az)
    q=1/(1+np.maximum(dz,-.98)); px=dx*q; py=dy*q
    img=np.full((H,W),.035,np.float32)
    ss=lambda a,b,x: np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
    r=np.hypot(px,py); th=np.arctan2(py,px)
    # zenith card: diagonal falloff so flat steel shades across the dial
    g=(px*-.55+py*.83)
    img+= (0.10+.62*ss(-.13,.15,g))*(1-ss(.17,.32,r))
    # main softbox upper-left and a cooler fill lower-right
    def box_(cx,cy,w,h,rot,soft,I):
        c,s=math.cos(rot),math.sin(rot); X=(px-cx)*c+(py-cy)*s; Y=-(px-cx)*s+(py-cy)*c
        return I*(1-ss(w/2,w/2+soft,abs(X)))*(1-ss(h/2,h/2+soft,abs(Y)))
    img+=box_(-.30,.42,.40,.26,-.62,.03,7.5)
    img+=box_(.46,.30,.10,.42,-.25,.02,4.0)
    img+=box_(.30,-.52,.42,.07,.5,.02,3.0)
    img+=box_(-.55,-.28,.05,.40,.35,.02,3.2)
    # horizon strips
    for a,w,I in ((2.15,.55,8.5),(.55,.22,4.2),(3.85,.20,3.6),(5.35,.30,4.6)):
        d=np.abs((th-a+math.pi)%TAU-math.pi)
        img+=I*(1-ss(w*.4,w+.28,d))*ss(.62,.80,r)*(1-ss(1.12,1.3,r))
    rgb=np.stack([img*1.0,img*1.01,img*1.045,np.ones_like(img)],-1).astype(np.float32)
    im=bpy.data.images.new('studio',W,H,alpha=False,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'
    im.pixels.foreach_set((rgb*np.array([k,k,k,1],np.float32)).ravel()); im.update()
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree
    e=N(nt,'ShaderNodeTexEnvironment'); e.image=im; bg=nt.nodes.get('Background') or N(nt,'ShaderNodeBackground')
    L(nt,e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=1.0
    out=nt.nodes.get('World Output') or N(nt,'ShaderNodeOutputWorld'); L(nt,bg.outputs[0],out.inputs[0])

def keylight():
    engine_lights()
    l=bpy.data.lights.new('key','AREA'); l.shape='RECTANGLE'; l.size=9; l.size_y=6; l.energy=16000; l.color=(1,.985,.96)
    o=bpy.data.objects.new('key',l); o.location=(-17,22,33); o.rotation_euler=(V((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler(); link(o)
    l.specular_factor=.6
    return o

def camera(z=62,half=10.0,loc=None,target=None,fov=None,fstop=None):
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); link(o); bpy.context.scene.camera=o
    c.clip_end=500; c.sensor_width=36
    if loc is None:
        o.location=(0,0,z); c.angle=2*math.atan(half/z)
    else:
        o.location=loc; o.rotation_euler=(V(target)-V(loc)).to_track_quat('-Z','Y').to_euler(); c.angle=math.radians(fov)
        if fstop: c.dof.use_dof=True; c.dof.aperture_fstop=fstop; c.dof.focus_distance=(V(target)-V(loc)).length
    return o

# ---------------------------------------------------------------- materials
M={}
def materials():
    st=(.83,.84,.86)
    M['steel']=metal('steel',st,.27,'linx',bump=.045,fscale=1.7)
    M['steely']=metal('steely',st,.26,'liny',bump=.045,fscale=1.7)
    M['steelc']=metal('steelc',st,.24,'circ',aniso=.6,bump=.05)
    M['sun']=metal('sun',st,.26,'sun',aniso=.75,bump=.06)
    M['geneva']=geneva('geneva',(.80,.81,.84),.2)
    M['pol']=metal('pol',(.90,.905,.92),.045)
    M['satin']=metal('satin',(.62,.63,.66),.30)
    M['dark']=metal('dark',(.20,.205,.22),.28,'linx',bump=.08)
    M['darkc']=metal('darkc',(.17,.175,.19),.26,'circ',aniso=.5,bump=.1)
    M['black']=metal('black',(.035,.036,.042),.33,'linx',bump=.12)
    M['blackc']=metal('blackc',(.03,.031,.037),.30,'circ',aniso=.4,bump=.12)
    M['blackpol']=metal('blackpol',(.12,.122,.135),.12)
    M['perl']=perlage('perl',(.055,.057,.066),.28)
    M['blue']=metal('blue',(.010,.085,.72),.24,'liny',bump=.03,coat=.3,fscale=1.8)
    M['bluepol']=metal('bluepol',(.03,.20,.98),.07)
    M['bluec']=metal('bluec',(.012,.085,.66),.22,'circ',aniso=.5,bump=.08)
    M['ruby']=glass('ruby',(.95,.015,.10),1.76,.02,.6)
    M['rubyb']=dielectric('rubyb',(.62,.0,.045),.12,.8,emis=(.9,.0,.06),es=.22,coat=1)
    M['sapph']=glass('sapph',(.985,.992,1.0),1.42,0,.93)
    M['sapphf']=glass('sapphf',(.93,.965,1.0),1.42,.16,.85)
    M['white']=dielectric('white',(.86,.88,.92),.5,emis=(.8,.86,1),es=.35)
    M['grey']=dielectric('grey',(.38,.40,.44),.5)
    M['lume']=dielectric('lume',(.62,.76,.90),.45,emis=(.35,.68,1),es=.42)
    M['slot']=dielectric('slot',(.003,.003,.004),.7,.15)
    M['flame']=flame('flame'); M['alu']=metal('alu',(.93,.93,.95),.30,'circ',aniso=.3,bump=.05); M['alus']=metal('alus',(.92,.92,.95),.22)
    p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','')
    M['font']=bpy.data.fonts.load(p+'f600.ttf') if os.path.exists(p+'f600.ttf') else None
    M['fontb']=bpy.data.fonts.load(p+'f700.ttf') if os.path.exists(p+'f700.ttf') else None
def T(top='steel',edge='pol',side='satin'): return (M[top],M[edge],M[side])

# ---------------------------------------------------------------- small parts
_proto={}
def screw(r,loc,ang=None,h=.16,mat='pol',parent=None,rot=(0,0,0)):
    key=(round(r,3),mat)
    if key not in _proto:
        p=disc(r,n=40).difference(box(-r*2,-r*.13,r*2,r*.13))
        a=extrude('scr',p,0,h,(M['steelc'] if mat=='pol' else M['bluec'],M['pol'] if mat=='pol' else M['bluepol'],M['satin']),ch=r*.16)
        b=extrude('scrs',disc(r*.97,n=40),-.02,h*.35,(M['slot'],M['slot'],M['slot']),ch=.005)
        a.hide_render=b.hide_render=True; _proto[key]=(a,b)
    ang=random.uniform(0,math.pi) if ang is None else ang
    for q in _proto[key]:
        o=inst(q,loc,(rot[0],rot[1],rot[2]+ang),parent); o.hide_render=False
def jewel(r,loc,parent=None):
    """ruby in polished chaton"""
    key=('jw',round(r,3))
    if key not in _proto:
        a=lathe('chaton',[(r*1.0,-.05),(r*1.0,.055),(r*1.08,.085),(r*1.42,.085),(r*1.55,.02),(r*1.55,-.05)],[M['pol']],seg=40)
        b=lathe('rub',[(0.0,.012),(r*.20,.012),(r*.22,.05),(r*.34,.075),(r*.62,.085),(r*.85,.06),(r*1.0,.02),(r*1.0,-.08)],[M['rubyb']],seg=40,ang=50)
        c=lathe('pivot',[(0,.075),(r*.10,.07),(r*.16,.04),(r*.16,-.05)],[M['pol']],seg=20)
        for q in(a,b,c): q.hide_render=True
        _proto[key]=(a,b,c)
    for q in _proto[key]:
        o=inst(q,loc,parent=parent); o.hide_render=False
def tricirc(p1,r1,p2,r2,side):
    d=math.dist(p1,p2); a=(r1*r1-r2*r2+d*d)/(2*d); h=math.sqrt(max(0,r1*r1-a*a))
    ux,uy=(p2[0]-p1[0])/d,(p2[1]-p1[1])/d
    return (p1[0]+a*ux-side*h*uy,p1[1]+a*uy+side*h*ux)

SPIN=[]   # (obj, axis, total angle over loop, phase)
def spin(o,ang,axis=2,phase=0): SPIN.append((o,axis,ang,phase)); return o

def mesh_phase(p1,N1,ph1,p2,N2):
    """rotation for gear 2 so teeth interleave with gear 1"""
    a=math.atan2(p2[1]-p1[1],p2[0]-p1[0])
    t1=((a-ph1)/(TAU/N1))%1          # tooth position of gear1 along contact line
    # gear2 contact direction a+pi must see offset .5 - t1
    return (a+math.pi)-((.5-t1)%1)*(TAU/N2)*1.0

mod=.07
def arbor(p,z0,z1,r=.12): lathe('arb',[(0,z1),(r*.8,z1),(r,z1-.04),(r,z0)],[M['pol']],loc=(p[0],p[1],0),seg=24)

# ---------------------------------------------------------------- base
def build_base():
    # deep perlage main plate
    extrude('plate',disc(10.6,n=160),-6.4,-6.0,(M['perl'],M['blackpol'],M['black']),ch=.05)
    # mid skeleton chassis in black, with openings
    ch=annulus(7.6,10.4,160)
    for s in(-1,1):
        ch=ch.union(stroke([(s*3.95,-9),(s*3.95,9)],.55)).union(stroke([(s*9,3.4),(s*2.6,3.4)],.5)).union(stroke([(s*9,-.75),(s*3,-.75)],.45))
        ch=ch.union(stroke([(s*3.95,3.4),(s*8,7.5)],.42)).union(stroke([(s*3.95,-6.2),(s*8,-7)],.5))
    ch=fillet(ch,inn=.35)
    extrude('chassis',ch,-4.7,-4.2,(M['black'],M['blackpol'],M['black']),ch=.07)
    for s in(-1,1):
        for y in(6.6,3.4,-.75,-6.3): screw(.2,(s*3.95,y,-4.2))
    # inner wall
    lathe('wall',[(9.02,-6.2),(9.02,-.2)],[M['black']],seg=160)
    # sapphire-lit circuit ring: fine blue luminous line deep in the case
    lathe('glowring',[(8.92,-3.4),(8.98,-3.36),(8.98,-3.44),(8.92,-3.4)],[dielectric('deepblue',(0,.05,.4),.4,emis=(.02,.22,1),es=1.5)],seg=160)

def build_bezel():
    # sloped rehaut
    lathe('rehaut',[(8.98,-.35),(8.98,.10),(9.06,.18),(9.22,.18),(9.26,.10),(9.40,.10),(9.44,.20),(10.35,.62),(10.6,.62)],[M['blackc']],seg=240,ang=20)
    tilt=math.atan2(.42,.91)*1.0
    batM=(M['lume'],M['pol'],M['pol'])
    for i in range(60):
        a=math.pi/2-TAU*i/60; e=empty('t',(0,0,0)); e.rotation_euler=(0,0,a)
        if i%5==0:
            w=.30 if i%15 else .30
            fr=box(-.36,-w/2-.02,.36,w/2+.02) 
            o=extrude('bat',fr.difference(box(-.27,-w/2+.07,.27,w/2-.07)),0,.13,(M['steelc'],M['pol'],M['pol']),ch=.03,parent=e); o.location=(9.57,0,.255); o.rotation_euler=(0,-tilt,0)
            o=extrude('batl',box(-.28,-w/2+.06,.28,w/2-.06),0,.075,(M['lume'],)*3,ch=.01,parent=e); o.location=(9.57,0,.255); o.rotation_euler=(0,-tilt,0)
        else:
            o=extrude('tick',box(-.17,-.028,.17,.028),0,.03,(M['white'],)*3,ch=.004,parent=e); o.location=(9.72,0,.335); o.rotation_euler=(0,-tilt,0)
            if i%5 in(): pass

# ---------------------------------------------------------------- gear train
def build_train():
    G={}
    rC,r60=30*mod,30*mod
    TT=12  # teeth per loop
    def wheel(name,p,Nn,sp,z,th,dirn,mats,phase,hub=.3,rim=.17,sw=.15,curve=0,taper=.8,**k):
        o=extrude(name,gear2d(Nn,mod,sp,rim,hub,sw,.1,curve,taper,**k),0,th,mats,ch=.028,loc=(p[0],p[1],z))
        spin(o,dirn*TT*TAU/Nn,2,phase); G[name]=(p,Nn,phase,dirn,z,o); return o
    C=(0,0)
    wheel('C',C,60,5,-1.05,.16,-1,T('steelc'),0,hub=.55,sw=.2)
    for s,tag in((-1,'L'),(1,'R')):
        a=math.radians(170) if s<0 else math.radians(10)
        g1=(3.36*math.cos(a),3.36*math.sin(a)); ph1=mesh_phase(C,60,0,g1,36)
        wheel('G1'+tag,g1,36,3,-1.05,.16,1,T('steelc'),ph1,hub=.32,sw=.17,curve=.5)
        B=(s*5.7,-3.1); rB=36*mod
        P=tricirc(g1,1.26+.42,B,rB+.42,-s); php=mesh_phase(g1,36,ph1,P,12)
        wheel('P'+tag,P,12,1,-1.10,.30,-1,T('steelc','pol','pol'),php,windows=False)
        arbor(P,-3,-.62,.13)
        phb=mesh_phase(P,12,php,B,72)
        # barrel wheel: turbine ribs
        r=36*mod
        g=gear2d(72,mod,6,.17,.45,.16,.12,windows=False)
        win=annulus(1.16,2.16,96); bl=[]
        for k in range(24):
            t=np.linspace(0,1,12); rr=1.0+t*1.3; an=TAU*k/24+.62*t**1.4
            bl.append(LineString(np.c_[rr*np.cos(an),rr*np.sin(an)]).buffer(.055,cap_style=2))
        win=win.difference(unary_union(bl)).buffer(-.012).buffer(.012); g=g.difference(win)
        o=extrude('B'+tag,g,0,.20,T('steelc'),ch=.025,loc=(*B,-1.05)); spin(o,1*TT*TAU/72,2,phb)
        # barrel drum, spring and cap
        e=empty('bd'+tag,(*B,0)); spin(e,TT*TAU/72,2,0)
        extrude('drum',annulus(2.0,2.22,96),-2.3,-1.12,T('dark','pol','satin'),ch=.04,loc=(*B,0))
        extrude('drumf',disc(2.1,n=96),-2.4,-2.25,(M['blackc'],)*3,ch=.02,loc=(*B,0))
        for k in range(6):
            t=np.linspace(0,1,60); rr=.55+1.42*t; an=k*TAU/6+t*TAU*1.15
            ribbon('ms',np.c_[rr*np.cos(an),rr*np.sin(an)],.7,.045,M['bluepol'],parent=e,loc=(0,0,-1.75))
        cap=annulus(.42,.98,64)
        for k in range(12):
            a_=TAU*k/12; cap=cap.difference(disc(.055,(.80*math.cos(a_),.80*math.sin(a_)),n=16))
        extrude('cap',cap,-.85,-.70,T('sun'),ch=.04,parent=e)
        extrude('cap2',annulus(.12,.50,48),-.74,-.60,T('steelc','bluepol','bluepol'),ch=.05,parent=e)
        for k in range(3): 
            a_=TAU*k/3+.3; 
        for k in range(6): screw(.085,(.62*math.cos(TAU*k/6),.62*math.sin(TAU*k/6),-.70),h=.05,mat='blue',parent=e)
        jewel(.17,(*B,-.55)); 
        # upper train toward tourbillon
        t2=(s*3.45,3.62)
        t1=tricirc(C,2.1+.84,t2,1.26+.84,s); pt1=mesh_phase(C,60,0,t1,24)
        wheel('T1'+tag,t1,24,4,-1.05,.14,1,T('darkc','pol','satin'),pt1,hub=.2,sw=.13,rim=.12)
        pt2=mesh_phase(t1,24,pt1,t2,36)
        wheel('T2'+tag,t2,36,6,-1.05,.14,-1,T('steelc'),pt2,hub=.3,sw=.11,rim=.14)
        for p in(g1,t1,t2): arbor(p,-3.2,-.5)
        # deep dark wheels for depth
        o=extrude('D'+tag,gear2d(48,.09,8,.2,.5,.2,.1),0,.2,(M['dark'],M['blackpol'],M['black']),ch=.03,loc=(s*5.4,3.2,-3.2)); spin(o,s*12*TAU/48,2,0)
        o=extrude('E'+tag,gear2d(36,.09,6,.2,.4,.2,.1),0,.2,(M['dark'],M['blackpol'],M['black']),ch=.03,loc=(s*(5.4-3.6),2.2,-3.2)); spin(o,-s*12*TAU/36,2,.09)
        G['g1'+tag]=g1;G['t1'+tag]=t1;G['t2'+tag]=t2;G['p'+tag]=P;G['b'+tag]=B
    # drive wheel under tourbillon
    p=(0,2.1+.63); ph=mesh_phase(C,60,0,p,18)
    wheel('TI',p,18,3,-1.05,.14,1,T('steelc'),ph,hub=.18,rim=.1,sw=.1)
    return G

# ---------------------------------------------------------------- bridges
def build_bridges(G):
    # upper skeleton bridge
    parts=[disc(1.12)]
    ruby=[]
    for s in(-1,1):
        g1=G['g1'+'LR'[s>0]]; t1=G['t1'+'LR'[s>0]]; t2=G['t2'+'LR'[s>0]]
        parts+=[stroke([(0,.0),(s*1.75,2.05)],.62),stroke([(s*1.75,2.05),t2],.50),stroke([(s*1.75,2.05),(s*1.55,3.1)],.62),
                stroke([(s*1.75,2.05),(s*3.05,.62)],.40),stroke([g1,(s*4.02,-1.34)],.50),stroke([(s*2.0,1.75),g1],.46),
                stroke([(s*.7,-.5),(s*3.2,-1.42)],.34),stroke([(s*2.55,1.1),(s*1.75,-.88)],.24),stroke([g1,(s*2.2,-1.1)],.24),
                stroke([t2,(s*5.55,5.35)],.62),disc(.44,t2),disc(.42,g1),disc(.40,(s*4.02,-1.40)),disc(.46,(s*1.75,2.05))]
        ruby+=[(t2,.19),(g1,.19),((s*1.75,2.05),.15)]
    parts.append(stroke([(-4.02,-1.42),(4.02,-1.42)],.52))
    br=fillet(unary_union(parts),inn=.16)
    # lightening pockets along the arms
    for s in(-1,1):
        t2=G['t2'+'LR'[s>0]]
        d=np.array([s*5.55,5.35])-np.array(t2); 
        br=br.difference(stroke([tuple(np.array(t2)+d*.30),tuple(np.array(t2)+d*.72)],.22))
        br=br.difference(stroke([(s*.80,.93),(s*1.36,1.59)],.20))
    extrude('bridge',br.difference(disc(.32)),-.62,-.30,T('steel'),ch=.075)
    lathe('hubring',[(1.0,-.32),(1.0,-.20),(.92,-.14),(.62,-.14),(.55,-.22),(.32,-.22),(.32,-.4)],[M['pol']],seg=64)
    for p,r in ruby: jewel(r,(*p,-.30))
    for s in(-1,1):
        screw(.24,(s*4.02,-1.40,-.31)); 
        for q in((s*.80,-.02),): screw(.11,(q[0],q[1],-.15),h=.06,mat='blue')
    # second-level dark bridge below gears
    lo=[]
    for s in(-1,1):
        t='LR'[s>0]; lo+=[stroke([G['t1'+t],G['t2'+t]],.34),stroke([G['t1'+t],(s*.9,1.1)],.3),stroke([G['g1'+t],G['p'+t],G['b'+t]],.36),disc(.3,G['t1'+t]),disc(.34,G['p'+t]),stroke([G['b'+t],(s*8.8,-1.5)],.5),stroke([G['b'+t],(s*7.4,-5.6)],.5)]
    extrude('lowbridge',fillet(unary_union(lo),inn=.12),-2.9,-2.6,(M['dark'],M['blackpol'],M['black']),ch=.05)

    # four suspension mounts
    for s in(-1,1):
        for top in(1,0):
            c=np.array((s*5.75,5.55)) if top else np.array((s*5.62,-6.45))
            n=c/np.hypot(*c)
            tgt=(s*9.4*abs(n[0]),9.4*n[1])
            lug=disc(.95,c).union(Polygon([tuple(c+np.array([-n[1],n[0]])*.95),tuple(c-np.array([-n[1],n[0]])*.95),tuple(np.array(tgt)-np.array([-n[1],n[0]])*1.35),tuple(np.array(tgt)+np.array([-n[1],n[0]])*1.35)]))
            lug=lug.intersection(disc(9.02,n=160))
            extrude('lug',lug,-.62,.10,(M['black'],M['blackpol'],M['black']),ch=.10)
            lathe('lugcup',[(.70,.09),(.70,.14),(.64,.17),(.60,.17),(.56,.08)],[M['pol']],loc=(*c,0),seg=48)
            screw(.55,(*c,.08),h=.16,ang=[.7,2.2,-.35,1.1][(s>0)*2+top])
    # lower arms + engine cradle
    for s in(-1,1):
        arm=fillet(unary_union([stroke([(s*2.6,-8.02),(s*5.62,-6.45)],.62),stroke([(s*3.0,-6.4),(s*5.62,-6.45)],.40),disc(.5,(s*2.6,-8.02))]),inn=.2)
        extrude('arm',arm,-.95,-.55,T('steel'),ch=.07)

# ---------------------------------------------------------------- tourbillon
def build_tourbillon(pos=(0,5.88)):
    X,Y=pos; R=empty('tb',(X,Y,0))
    # sapphire cradle: clear ring clamped by two posts
    lathe('sring',[(2.62,-.05),(2.62,.42),(2.68,.50),(3.02,.50),(3.10,.42),(3.10,-.05),(2.62,-.05)],[M['sapph']],parent=R,seg=128)
    lathe('sringb',[(2.56,-.62),(2.56,-.10),(2.60,-.06),(3.05,-.06),(3.10,-.12),(3.10,-.62)],[M['pol'],M['steelc']],parent=R,seg=160,matidx=[0,0,1,0,0])
    for i in range(48):
        a=TAU*i/48
        if i%4==0: continue
        extrude('idx',box(2.66,-.02,2.90,.02),0,.02,(M['slot'],)*3,ch=.004,parent=R,loc=(0,0,-.062),rot=(0,0,a))
    for s in(-1,1):
        a=.10
        lathe('post',[(.0,.62),(.30,.62),(.36,.56),(.36,-.6)],[M['sapph']],loc=(s*3.12,-.30,0),parent=R,seg=40)
        lathe('postc',[(.0,.80),(.16,.80),(.22,.74),(.22,.63),(.30,.63)],[M['pol']],loc=(s*3.12,-.30,0),parent=R,seg=40)
        screw(.15,(s*3.12,-.30,.78),h=.05,parent=R)
        extrude('postb',disc(.52,n=40),-.75,-.55,T('steelc'),ch=.05,parent=R,loc=(s*3.12,-.30,0))
    # fixed ring gear
    m=.128
    extrude('rg',ringgear2d(36,m,2.60),-1.35,-1.05,T('steelc'),ch=.03,parent=R)
    extrude('tbfloor',annulus(.5,2.7,96),-3.4,-3.2,(M['perl'],M['blackpol'],M['black']),ch=.03,parent=R)
    # cage
    cage=empty('cage',(0,0,0),R); spin(cage,-TAU/3)
    arms=[annulus(2.10,2.30,128),disc(.52)]
    for k in range(3):
        a=TAU*k/3+math.pi/2
        t=np.linspace(0,1,24)
        for sg,w in((1,.17),(-1,.17)):
            rr=.40+t*1.78; an=a+sg*.44*np.sin(t*math.pi*.5)*t**.7
            arms.append(LineString(np.c_[rr*np.cos(an),rr*np.sin(an)]).buffer(w/2,quad_segs=6))
        for sg in(1,-1): arms.append(disc(.17,(2.2*math.cos(a+sg*.44),2.2*math.sin(a+sg*.44)),n=24))
    top=fillet(unary_union(arms),inn=.06)
    extrude('cagetop',top,.05,.19,T('sun','pol','pol'),ch=.055,parent=cage)
    bot=fillet(unary_union([annulus(2.02,2.24,128),disc(.5)]+[stroke([(0,0),(2.1*math.cos(TAU*k/3+math.pi/2),2.1*math.sin(TAU*k/3+math.pi/2))],.3) for k in range(3)]),inn=.15)
    extrude('cagebot',bot,-1.62,-1.42,T('steelc'),ch=.05,parent=cage)
    for k in range(3):
        a=TAU*k/3+math.pi/2
        for sg in(1,-1):
            p=(2.2*math.cos(a+sg*.44),2.2*math.sin(a+sg*.44))
            lathe('pil',[(.07,-1.5),(.07,.1)],[M['pol']],loc=(*p,0),parent=cage,seg=16)
            screw(.12,(*p,.185),h=.06,mat='blue',parent=cage)
    jewel(.20,(0,0,.20),cage)
    # planet escape pinions
    for k in range(3):
        a=TAU*k/3+math.pi/2+TAU/6; rr=(36-9)*m/2; p=(rr*math.cos(a),rr*math.sin(a),0)
        pl=extrude('planet',gear2d(9,m,3,windows=False,bore=.12),-1.33,-1.02,T('steelc','pol','pol'),ch=.03,parent=cage,loc=p)
        spin(pl,TAU*(36/9)/3,2,a+math.pi-0.0)
        jewel(.13,(p[0],p[1],-.95),cage)
        extrude('cock',disc(.27,p[:2],n=32).union(stroke([p[:2],(2.1*math.cos(a),2.1*math.sin(a))],.2)),-1.02,-.94,T('steelc'),ch=.02,parent=cage)
    # balance wheel + hairspring
    bal=empty('bal',(0,0,0),cage)
    rim=[annulus(1.44,1.66,128),disc(.30)]+[stroke([(0,0),(1.55*math.cos(TAU*k/3),1.55*math.sin(TAU*k/3))],.17) for k in range(3)]
    extrude('balance',fillet(unary_union(rim),inn=.06),-.62,-.44,T('steelc','pol','pol'),ch=.045,parent=bal)
    for k in range(12):
        a=TAU*k/12+TAU/24
        lathe('bw',[(0,.20),(.075,.20),(.095,.18),(.095,0),(.05,0)],[M['bluepol']],axis='X',loc=(1.64*math.cos(a),1.64*math.sin(a),-.53),rot=(0,0,a),parent=bal,seg=20)
    lathe('staff',[(0,.04),(.05,.04),(.07,0),(.07,-1.4)],[M['pol']],parent=bal,seg=20)
    hs=empty('hs',(0,0,-.27),cage)
    for k in range(3):
        t=np.linspace(0,1,170); rr=.20+1.02*t; an=k*TAU/3+t*TAU*2.05
        ribbon('hair',np.c_[rr*np.cos(an),rr*np.sin(an)],.11,.034,M['bluepol'],parent=hs)
    lathe('collet',[(0,.05),(.17,.05),(.20,.02),(.20,-.1)],[M['pol']],parent=hs,seg=30)
    return bal,hs

# ---------------------------------------------------------------- W16 engine
CR=(0.0,-3.7); RC=.52; LR=2.35; A_IN=math.radians(33); A_OUT=math.radians(57); PITCH=1.30
CYL=[]
def build_engine():
    X0,Z0=CR; eng=[]
    pist=None
    # prototypes built along +Z
    pr=.455
    prof=[(0,.40),(.18,.40),(.22,.425),(.30,.425),(.40,.45),(pr-.03,.45),(pr,.42),(pr,.35),(pr-.035,.345),(pr-.035,.31),(pr,.305),(pr,.26),(pr-.035,.255),(pr-.035,.22),(pr,.215),(pr,.17),(pr-.035,.165),(pr-.035,.13),(pr,.125),(pr,-.22),(pr-.04,-.25),(pr-.12,-.25),(pr-.12,.05),(0,.05)]
    mi=[0,1,1,1,1,1,1, 2,2,2,1, 2,2,2,1, 2,2,2, 1,1,1,2,2]
    P=lathe('piston',prof,[M['alu'],M['alus'],M['slot']],seg=56,matidx=mi); P.hide_render=True
    # rod: I-beam
    rod=unary_union([stroke([(0,0),(0,LR)],.20),disc(.25,(0,0)),disc(.17,(0,LR))]); rod=fillet(rod,inn=.12)
    rod=rod.difference(disc(.05,(0,LR),16))
    Rm=extrude('rod',rod,-.06,.06,T('steel'),ch=.02); Rm.data.transform(Matrix.Rotation(math.pi/2,4,'X')); Rm.hide_render=True   # length -> +z, thickness -> y
    # cylinder sleeve
    d0,d1=1.62,3.62; ro,ri=.565,.520
    S=lathe('sleeve',[(ri,d0),(ro,d0),(ro,d1-.05),(ro-.03,d1),(ri+.02,d1),(ri,d1-.03),(ri,d0)],[M['sapph']],seg=56); S.hide_render=True
    H=lathe('head',[(.50,d1-.10),(.50,d1+.05),(.53,d1+.09),(.60,d1+.09),(.655,d1+.045),(.655,d1-.10),(.60,d1-.12),(.50,d1-.10)],[M['pol'],M['steelc']],seg=64,matidx=[0,0,1,0,0,0,0]); H.hide_render=True
    B_=lathe('foot',[(.50,d0-.02),(.50,d0+.06),(.55,d0+.09),(.60,d0+.06),(.60,d0-.02)],[M['pol'],M['steelc']],seg=48,matidx=[0,1,1,0]); B_.hide_render=True
    F=discs('flame',.47,9,M['flame']); F.hide_render=True; F.visible_shadow=False
    phase_tab=[0,3,1,2,2,1,3,0]   # crossplane throws (x 90 deg)
    rnd=random.Random(3); idx=0
    fire=[0,9,4,13,2,11,6,15,1,8,5,12,3,10,7,14]
    for bank in(-1,1):
        for row,al in((0,A_OUT),(1,A_IN)):
            for k in range(4):
                th=2*k+row; y=-2.92-PITCH*k-(PITCH/2)*row
                a=bank*al; yy=y
                base=empty('cyl',(X0,yy,Z0)); base.rotation_euler=(0,a,0)
                for q in(S,H,B_): inst(q,parent=base).hide_render=False
                p=inst(P); r=inst(Rm); f=inst(F); 
                for q in(p,r,f): q.hide_render=False
                f.visible_shadow=False
                for j in range(3):   # head studs
                    t=TAU*j/3+.5
                    lathe('stud',[(0,d1+.13),(.045,d1+.13),(.055,d1+.11),(.055,d1+.05)],[M['bluepol']],loc=(.605*math.cos(t),.605*math.sin(t),0),parent=base,seg=6)
                CYL.append(dict(p=p,r=r,f=f,a=a,y=yy,psi=phase_tab[th]*math.pi/2,fire=fire[idx],bank=bank,row=row,off=.09*bank)); idx+=1
    # linking rails joining the heads of a row
    for bank in(-1,1):
        for row,al,x_ in((0,A_OUT,.66),(1,A_IN,-.66)):
            ys=[-2.92-PITCH*k-(PITCH/2)*row for k in range(4)]
            e=empty('rail',(X0,0,Z0)); e.rotation_euler=(0,bank*al,0)
            pl=unary_union([box(-.13,ys[3]-.60,.13,ys[0]+.60)]+[disc(.24,(0,y+PITCH/2)) for y in ys[1:]]+[disc(.24,(0,ys[-1]+PITCH/2))])
            pl=fillet(pl.buffer(.0),inn=.1)
            sgn=bank if row==0 else -bank
            extrude('railp',pl,d1-.14,d1+.0,T('steely'),ch=.035,parent=e,loc=(sgn*.72,0,0))
            for y in [q+PITCH/2 for q in ys[1:]]+[ys[-1]+PITCH/2]: screw(.13,(sgn*.72,y,d1+.0),h=.06,parent=e)
    # crankshaft
    ck=empty('crank',(X0,0,Z0)); 
    lathe('mainj',[(0,-8.3),(.25,-8.3),(.25,-2.0),(0,-2.0)],[M['pol']],axis='Y',parent=ck,seg=32)
    for th in range(8):
        k=th//2;row=th%2; y=-2.92-PITCH*k-(PITCH/2)*row; ps=phase_tab[th]*math.pi/2
        web=unary_union([sector(1.02,math.pi*1.18,math.pi*1.82),disc(.40),disc(.27,(0,RC)),stroke([(0,0),(0,RC)],.5)]); web=fillet(web,inn=.12,out=.03)
        for s in(-1,1):
            w=extrude('web',web,-.055,.055,T('steelc','pol','pol'),ch=.03); w.data.transform(Matrix.Rotation(math.pi/2,4,'X')); w.parent=ck; w.location=(0,y+s*.235,0); w.rotation_euler=(0,ps,0)
        lathe('pinj',[(.0,-.2),(.17,-.2),(.17,.2),(0,.2)],[M['bluepol']],axis='Y',loc=(RC*math.sin(ps),y,RC*math.cos(ps)),parent=ck,seg=28)
    spin(ck,2*TAU,1)
    # timing gear on crank nose
    # end plates
    top=Polygon([(-3.55,-1.72),(3.55,-1.72),(3.72,-2.22),(1.15,-2.22),(.95,-2.50),(-.95,-2.50),(-1.15,-2.22),(-3.72,-2.22)])
    top=fillet(top,out=.06,inn=.06)
    extrude('hdr',top,-.62,.16,T('geneva'),ch=.085)
    extrude('hdr2',fillet(box(-.86,-2.40,.86,-1.62),out=.08),.10,.40,T('steel'),ch=.075)
    for s in(-1,1):
        screw(.19,(s*2.95,-1.97,.16),h=.08); screw(.12,(s*1.5,-1.97,.16),h=.06,mat='blue')
    bot=fillet(Polygon([(-3.45,-7.95),(3.45,-7.95),(3.2,-8.72),(-3.2,-8.72)]),out=.08)
    extrude('ftr',bot,-.62,.10,T('geneva'),ch=.085)
    for s in(-1,1): screw(.19,(s*2.75,-8.32,.10),h=.08)
    text('w16','W16',.50,M['slot'],(0,-2.02,.402),M['fontb'],.004,spacing=1.12)
    extrude('datefr',fillet(box(-1.12,-8.62,1.12,-8.06),out=.1),.02,.17,T('pol','pol','pol'),ch=.05)
    extrude('datewin',fillet(box(-1.02,-8.52,1.02,-8.16),out=.06),.02,.176,(M['slot'],)*3,ch=.004)
    # crankcase walls behind (dark, gives contrast to the crystal)
    extrude('case',box(-3.6,-8.4,3.6,-1.9),-5.6,-5.3,(M['blackc'],M['blackpol'],M['black']),ch=.05)
    for s in(-1,1):
        extrude('sidew',box(-.10,-8.3,.10,-1.9),-5.3,-2.3,(M['dark'],M['blackpol'],M['black']),ch=.04,loc=(s*3.62,0,0))
    # main bearing caps
    for y in(-2.32,-8.0):
        extrude('bcap',box(-.75,-.12,.75,.12),-3.9,-3.0,T('steel'),ch=.05,loc=(0,y,0))
        for s in(-1,1): screw(.10,(s*.52,y,-3.0),h=.06,mat='blue')
    return ck

def build_shafts():
    """twin transmission shafts with worm drives either side of the engine"""
    for s in(-1,1):
        x=s*3.98; z=-.12
        sh=empty('shaft',(x,0,z))
        lathe('sh',[(0,-7.55),(.10,-7.55),(.10,-1.7),(0,-1.7)],[M['pol']],axis='Y',parent=sh,seg=24)
        for y0,y1,r in((-2.55,-2.25,.22),(-4.42,-4.12,.24),(-6.10,-5.9,.20),(-7.0,-6.75,.22)):
            lathe('col',[(.1,y0),(r-.03,y0),(r,y0+.03),(r,y1-.03),(r-.03,y1),(.1,y1)],[M['pol'],M['steelc']],axis='Y',parent=sh,seg=6 if r==.24 else 32,matidx=[0,0,1,0,0],ang=30)
        # knurled barrel
        k=[(.215+.02*(i%2),TAU*i/36) for i in range(36)]
        kn=Polygon([(r*math.cos(a),r*math.sin(a)) for r,a in k])
        o=extrude('knurl',kn,-.30,.30,(M['dark'],M['pol'],M['satin']),ch=.02,parent=sh); o.data.transform(Matrix.Rotation(-math.pi/2,4,'X')); o.location=(0,-3.35,0)
        for q in(-.36,.36): lathe('kc',[(.1,-.03),(.25,-.03),(.25,.03),(.1,.03)],[M['bluepol']],axis='Y',parent=sh,loc=(0,-3.35+q,0),seg=36)
        # worm
        t=np.linspace(0,1,260); turns=6
        pts=np.c_[.17*np.cos(t*TAU*turns),-5.75+1.2*t,.17*np.sin(t*TAU*turns)*1.0]
        tube('worm',pts,.05,M['pol'],parent=sh,res=3)
        lathe('wcore',[(0,-5.8),(.13,-5.8),(.13,-4.5),(0,-4.5)],[M['dark']],axis='Y',parent=sh,seg=24)
        spin(sh,-s*TAU*2,1)
        # pillow blocks
        for y in(-1.98,-2.95+.1-.0,-6.42,-7.35):
            if y==-2.85: continue
            extrude('pb',fillet(box(-.34,-.15,.34,.15),out=.05),-.62,.18,(M['black'],M['blackpol'],M['black']),ch=.06,loc=(x,y,0))
            screw(.09,(x+.2,y,.17),h=.05); screw(.09,(x-.2,y,.17),h=.05)

def build_subdials():
    for s in(-1,1):
        c=(s*6.28,1.18)
        extrude('sd',disc(1.62,n=120),-.55,-.18,(M['blackc'],M['blackpol'],M['black']),ch=.05,loc=(*c,0))
        lathe('sdr',[(1.50,-.20),(1.50,-.06),(1.55,-.01),(1.66,-.01),(1.74,-.09),(1.74,-.5)],[M['pol'],M['steelc']],loc=(*c,0),seg=120,matidx=[0,0,1,0,0])
        for i in range(31):
            a=math.radians(225-270*i/30); big=i%5==0
            extrude('sdt',box(1.14 if big else 1.27,-.022 if big else -.012,1.40,.022 if big else .012),0,.012,(M['white'] if big else M['grey'],)*3,ch=.002,loc=(c[0],c[1],-.18),rot=(0,0,a))
        for a in(-.9,-2.24): pass

# ---------------------------------------------------------------- hands
def hand(name,Lh,w0,w1,tl,z,parent=None):
    """skeleton hand after the reference: tapered bar with a squared window tip"""
    stem=Polygon([(-w0/2,.4),(w0/2,.4),(w0*.40,Lh-tl),(-w0*.40,Lh-tl)])
    tip=box(-w1/2,Lh-tl,w1/2,Lh)
    body=unary_union([stem,tip,disc(.86),Polygon([(-.22,-1.5),(.22,-1.5),(.30,0),(-.30,0)])])
    body=fillet(body,inn=.12,out=.05)
    win=[Polygon([(-w0*.23,1.15),(w0*.23,1.15),(w0*.18,Lh-tl-.22),(-w0*.18,Lh-tl-.22)])]
    tipw=box(-w1/2+.17,Lh-tl+.17,w1/2-.17,Lh-.17)
    b=body.difference(unary_union([w.buffer(-.03).buffer(.03) for w in win]+[tipw,disc(.2)]))
    o=extrude(name,b,z,z+.24,(M['blue'],M['bluepol'],M['bluepol']),ch=.085,parent=parent)
    extrude(name+'l',tipw.buffer(.03),z+.05,z+.15,(M['lume'],)*3,ch=.01,parent=parent)
    return o
def handcap(z,parent=None):
    lathe('hc',[(0,z+.24),(.13,z+.24),(.19,z+.18),(.19,z+.12),(.44,z+.12),(.56,z+.03),(.60,z-.05)],[M['pol'],M['steelc'],M['bluepol'],M['bluec']],parent=parent,seg=64,matidx=[1,0,0,3,2,2])

# ---------------------------------------------------------------- animation
def flash(age,gain,col,dur=1.0):
    """combustion envelope, age in loop fraction since firing"""
    if age<0: age+=1
    d=.115*dur
    return gain*math.exp(-age/d*2.6) if age<d*2.2 else 0.0

def pose(fr,bal,hs,gain=.6,col=(.015,.20,1.0),key=True,loops=1.0,te=None,dur=1.0):
    t=(fr/LOOP)*loops; te=t if te is None else te
    for o,ax,ang,ph in SPIN:
        e=list(o.rotation_euler); e[ax]=ph+ang*(te if ax==1 else t); o.rotation_euler=e
        if key: o.keyframe_insert('rotation_euler',index=ax,frame=fr)
    b=math.radians(85)*math.sin(TAU*3*t); bal.rotation_euler=(0,0,b)
    sc=1+.07*math.sin(TAU*3*t); hs.rotation_euler=(0,0,b*.30); hs.scale=(sc,sc,1)
    if key: bal.keyframe_insert('rotation_euler',index=2,frame=fr); hs.keyframe_insert('rotation_euler',index=2,frame=fr); hs.keyframe_insert('scale',frame=fr)
    th=2*TAU*te
    for c in CYL:
        ps=c['psi']+th; al=c['a']; phi=ps-al
        d=RC*math.cos(phi)+math.sqrt(LR*LR-(RC*math.sin(phi))**2)
        u=V((math.sin(al),0,math.cos(al))); X=V((CR[0],c['y'],CR[1]))
        pin=X+u*d; thr=X+V((RC*math.sin(ps),0,RC*math.cos(ps)))
        c['p'].location=pin; c['p'].rotation_euler=(0,al,0)
        dv=pin-thr; c['r'].location=thr+V((0,c['off'],0)); c['r'].rotation_euler=(0,math.atan2(dv.x,dv.z),0)
        # firing: TDC nearest to scheduled slot (2 revs per loop = a true four-stroke cycle)
        t0=((al-c['psi'])/TAU/2)%1.0; t0=(t0+(.5 if c['fire']%2 else 0))%1.0
        g=flash((te-t0)%1.0,gain,col,dur)
        crown=d+.45; h=max(.02,3.60-crown)
        c['f'].location=X+u*crown; c['f'].rotation_euler=(0,al,0); c['f'].scale=(1,1,h if g>0.004 else .001)
        c['f'].color=(*col,g)
        if key:
            for q,ps_ in((c['p'],('location',)),(c['r'],('location','rotation_euler')),(c['f'],('location','scale','color'))):
                for a in ps_: q.keyframe_insert(a,frame=fr)

def render_settings(res=900,spp=48,mblur=True,transparent=False):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'
    c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    try: c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'
    except Exception as e: print(e)
    c.max_bounces=10; c.diffuse_bounces=2; c.glossy_bounces=4; c.transmission_bounces=9; c.transparent_max_bounces=16
    c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=6; c.sample_clamp_direct=0; c.blur_glossy=.6
    s.render.resolution_x=s.render.resolution_y=res; s.render.resolution_percentage=100
    s.render.use_persistent_data=True; s.render.use_motion_blur=mblur; s.render.motion_blur_shutter=.45
    s.render.film_transparent=transparent; s.view_settings.view_transform='AgX'
    try: s.view_settings.look='AgX - Medium High Contrast'
    except Exception as e: print(e)
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA' if transparent else 'RGB'
    return s
def build_all(bezel=True):
    random.seed(5)
    materials(); build_base()
    if bezel: build_bezel()
    G=build_train(); build_bridges(G); bal,hs=build_tourbillon(); build_engine(); build_shafts(); build_subdials()
    return bal,hs

def engine_lights():
    """soft cards aimed into the cylinder bay only (light linking)"""
    col=bpy.data.collections.new('bay')
    for o in bpy.context.scene.objects:
        if o.name.split('.')[0].split('_i')[0] in('piston','rod','web','pinj','mainj','sleeve','head','foot','bcap'): col.objects.link(o)
    if not len(col.objects): return
    for s in(-1,1):
        l=bpy.data.lights.new('bay','AREA'); l.shape='RECTANGLE'; l.size=4; l.size_y=7; l.energy=900; l.color=(.86,.93,1)
        o=bpy.data.objects.new('bay',l); o.location=(s*10,-5,7); o.rotation_euler=(V((s*.8,-5,-1.5))-o.location).to_track_quat('-Z','Y').to_euler(); link(o); o.light_linking.receiver_collection=col
    l=bpy.data.lights.new('bayt','AREA'); l.shape='RECTANGLE'; l.size=2.2; l.size_y=7; l.energy=420; l.color=(.9,.95,1)
    o=bpy.data.objects.new('bayt',l); o.location=(0,-4,12); o.rotation_euler=(V((0,-5,-3))-o.location).to_track_quat('-Z','Y').to_euler(); link(o); o.light_linking.receiver_collection=col

def crop_cam(cam,cx,cy,hx,hy,ppu,z=62):
    """window of the front view, exact pixels-per-unit"""
    r=bpy.context.scene.render; r.resolution_x=round(2*hx*ppu); r.resolution_y=round(2*hy*ppu); m=max(hx,hy)
    cam.data.sensor_fit='AUTO'; cam.data.angle=2*math.atan(m/z); cam.data.shift_x=cx/(2*m); cam.data.shift_y=cy/(2*m)

def build_case():
    """generic round titanium smartwatch, sport strap; no branding"""
    ti=metal('ti',(.085,.087,.094),.30,None); tip=metal('tip',(.24,.243,.255),.16); rub=dielectric('rub',(.012,.012,.014),.55,.35); gl=dielectric('glb',(.001,.001,.0012),.06,.4)
    lathe('caseb',[(10.95,.55),(11.15,.62),(11.45,.55),(11.95,.05),(12.15,-.6),(12.2,-3.2),(11.4,-5.0),(0,-5.0)],[tip,ti],seg=256,matidx=[0,0,1,1,1,1,1],ang=35)
    lathe('gls',[(0,.55),(10.95,.55)],[gl],seg=256)
    for s_ in(-1,1):
        lug=Polygon([(-7.0,8.5),(7.0,8.5),(6.3,12.9),(-6.3,12.9)]); lug=fillet(lug,out=.7)
        lug=affinity.scale(lug,1,s_,origin=(0,0)); extrude('lug',lug,-4.8,-2.0,(ti,tip,ti),ch=.55,res=4)
        n=60; vs=[];fs=[]
        for i in range(n):
            t=i/(n-1); y=12.4+t*14; z=-3.3-9*t**2; w=5.75-.35*t
            prof=[(-w,-.75),(-w,-.12),(-w+.22,.12),(0,.32),(w-.22,.12),(w,-.12),(w,-.75)]
            vs+=[(x,s_*y,z+q) for x,q in prof]
        for i in range(n-1):
            for k in range(6): fs.append((i*7+k,i*7+k+1,(i+1)*7+k+1,(i+1)*7+k))
        me=bpy.data.meshes.new('strap'); me.from_pydata(vs,[],fs); finish_mesh(me,[rub],bynormal=False,ang=40); link(bpy.data.objects.new('strap',me))
    for y in(4.3,-4.3):
        a=math.asin(y/12.1); b=extrude('btn',fillet(box(-.42,-1.25,.42,1.25),out=.40),-.75,.75,(ti,tip,ti),ch=.18,res=2); b.location=(12.35*math.cos(a),y,-2.0); b.rotation_euler=(0,0,a)
    bg=dielectric('bg',(.018,.019,.023),.6,.2)
    me=bpy.data.meshes.new('bg'); me.from_pydata([(-90,-90,-14),(90,-90,-14),(90,90,-14),(-90,90,-14)],[],[(0,1,2,3)]); me.materials.append(bg); link(bpy.data.objects.new('bg',me))

"""ECLIPSE: non-mechanical luxury dial. Blender scene."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scene import *
import scene as SC
os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
FOLD=60; HALF=8.70; MOON=(0,-4.72); BEAD_R=6.95
E={}
def mats():
    materials(); E.update(M)
    # enamelled guilloche: metal whose colour comes from the mesh (fume)
    m=metal('guil',(1,1,1),.20); nt=m.node_tree; b=nt.nodes['Principled BSDF']; a=N(nt,'ShaderNodeAttribute'); a.attribute_name='col'; L(nt,a.outputs['Color'],b.inputs['Base Color'])
    b.inputs['Coat Weight'].default_value=0; b.inputs['Coat Roughness'].default_value=.05; E['guil']=m
    E['onyx']=dielectric('onyx',(.0004,.0005,.0009),.04,.16); E['void']=dielectric('void',(0,0,0),.9,0); E['ink']=dielectric('ink',(.0006,.0008,.0014),.5,.05)
    E['cer']=dielectric('cer',(.004,.0045,.006),.12,.5,coat=.6)
    E['rehaut']=metal('rehaut',(.016,.018,.025),.30,'circ',aniso=.5,bump=.06)
    E['sblue']=glass('sblue',(.016,.128,.74),1.77,0,.8); E['sclear']=glass('sclear',(.95,.975,1),1.9,0,.9)
    E['foil']=metal('foil',(.50,.64,.98),.07); E['foilw']=metal('foilw',(.95,.96,.98),.08)
    E['corona']=dielectric('corona',(0,0,0),.5,0,emis=(.13,.45,1),es=52); nt=E['corona'].node_tree; b=nt.nodes['Principled BSDF']; lp=N(nt,'ShaderNodeLightPath'); mr=N(nt,'ShaderNodeMapRange'); mr.inputs['To Min'].default_value=52; mr.inputs['To Max'].default_value=2.6; L(nt,lp.outputs['Is Camera Ray'],mr.inputs['Value']); L(nt,mr.outputs[0],b.inputs['Emission Strength'])
    E['lum']=dielectric('lum',(.13,.34,.62),.35,emis=(.18,.52,1),es=.95,coat=.3); E['gap']=dielectric('gap',(.002,.003,.006),.25,.4)
    E['tick']=dielectric('tick',(.80,.84,.90),.4,emis=(.8,.88,1),es=.12); E['tickm']=dielectric('tickm',(.26,.32,.40),.4,emis=(.6,.75,1),es=.05)
    E['red']=dielectric('red',(.75,.004,.02),.15,.8,emis=(1,.01,.04),es=.35,coat=1)
def fume(r):
    fd=(1-np.clip((r-5.3)/(7.66-5.3),0,1)[...,None])**1.45
    x=np.clip((r-1.4)/6.6,0,1)[...,None]; k=np.array([[.09,.36,1.0],[.020,.165,.88],[.007,.064,.46],[.0035,.025,.185],[.0025,.0115,.073],[.0022,.0066,.032],[.002,.0045,.016]]); p=np.linspace(0,1,len(k))
    return np.stack([np.interp(x[...,0],p,k[:,i]) for i in range(3)],-1)*fd
def guilloche(n=120,r0=1.4,r1=7.9,el=1.5,h=.42,hole=True,swirl=0.0):
    """log-spiral lattice of pyramids: every facet is a real flat face, exact n-fold symmetry"""
    da=TAU/n; ds=el*da; J=int(math.log(r1/r0)/(ds/2))+2; vs=[];fs=[];cols=[]
    P=lambda s,a,z: (r0*math.exp(s)*math.cos(a+swirl*s),r0*math.exp(s)*math.sin(a+swirl*s),z)
    for j in range(J):
        s=j*ds/2; r=r0*math.exp(s)
        for i in range(n):
            a=(i+(j%2)/2)*da; cx,cy,_=P(s,a,0)
            if hole and math.hypot(cx-MOON[0],cy-MOON[1])<2.22: continue
            o=len(vs); vs+=[P(s-ds/2,a,0),P(s,a+da/2,0),P(s+ds/2,a,0),P(s,a-da/2,0),P(s,a,h*r*da/2)]
            for q in range(4): fs.append((o+q,o+(q+1)%4,o+4)); cols.append(r)
    me=bpy.data.meshes.new('guil'); me.from_pydata(vs,[],fs); c=fume(np.array(cols)); at=me.color_attributes.new('col','FLOAT_COLOR','CORNER')
    at.data.foreach_set('color',np.repeat(np.c_[c,np.ones(len(c))],3,0).astype(np.float32).ravel()); me.materials.append(E['guil']); me.update()
    print('facets',len(fs)); return link(bpy.data.objects.new('guil',me))
def cut_stone(r0,r1,a,w,mat,foil,z=.72):
    """step-cut baguette set radially; crown + pavilion facets"""
    lv=[(0,0),(.10,.13),(.17,.27),(.20,.34)]; pv=[(-.12,.10),(-.30,.30),(-.42,.46)]
    def ring(ins,zz):
        o=[]
        for (rr,sg) in((r0+ins,-1),(r1-ins,-1),(r1-ins,1),(r0+ins,1)): hw=math.tan(w/2)*rr-ins*.72; o.append((rr,sg*max(hw,.015),zz))
        return o
    R=[ring(i,zz) for zz,i in reversed(pv)]+[ring(i,zz) for zz,i in lv]; vs=[p for r in R for p in r]; fs=[(3,2,1,0)]
    for k in range(len(R)-1):
        for q in range(4): fs.append((k*4+q,k*4+(q+1)%4,k*4+4+(q+1)%4,k*4+4+q))
    t=(len(R)-1)*4; fs.append((t,t+1,t+2,t+3)); me=bpy.data.meshes.new('st'); me.from_pydata(vs,[],fs); me.materials.append(mat); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=link(bpy.data.objects.new('stone',me)); o.location=(0,0,z); o.rotation_euler=(0,0,a); return o
def bezel():
    lathe('edge',[(8.58,.80),(14,.80)],[E['void']],seg=240)
def rehaut():
    lathe('reh',[(7.70,-.05),(7.72,.14),(7.80,.20),(8.60,.80)],[E['void']],seg=240)
    sl=math.atan2(.60,.80)
    for i in range(60):
        big=i%5==0; a=math.pi/2-i*TAU/60; r=8.20 if big else 8.32; ln=.52 if big else .30; w=.085 if big else .04; z=.20+(r-7.80)*.75
        p=box(-ln/2,-w/2,ln/2,w/2); q=extrude('tk',p,0,.018,(E['red' if i==0 else 'tick' if big else 'tickm'],)*3,ch=.004); q.rotation_euler=(0,-sl,a); q.location=(r*math.cos(a),r*math.sin(a),z+.004)
def index(i):
    a=math.pi/2-i*TAU/12; r0,r1=6.12,7.50; ws=[(0,.235,.175)]
    if i==0: ws=[(-.275,.225,.17),(.275,.225,.17)]
    if i==6: return
    if i==3: r0=7.62
    if i==3: return
    for off,wo,wi in ws:
        p=Polygon([(r0,off-wi),(r1,off-wo),(r1,off+wo),(r0,off+wi)])
        for q in(extrude('ix',p,.22,.62,(E['steel'],E['pol'],E['pol']),ch=.085), extrude('ixg',p.buffer(-.082,join_style=2),.5,.628,(E['gap'],)*3,ch=.004),extrude('ixb',p.buffer(-.112,join_style=2),.55,.665,(E['lum'],E['lum'],E['lum']),ch=.014), extrude('ixf',p.buffer(-.03),.0,.24,(E['dark'],)*3,ch=.01)): q.rotation_euler=(0,0,a)
def moonunit(gauges=True):
    x,y=MOON; lo=(x,y,0)
    lathe('mcup',[(0,-.95),(1.72,-.95),(1.72,.10)],[E['slot']],loc=lo,seg=128)
    lathe('mring',[(1.66,-.4),(1.66,.30),(1.72,.36),(1.80,.36),(1.86,.27)],[E['pol']],loc=lo,seg=160)
    lathe('mtrk',[(1.86,.27),(2.36,.27)],[E['rehaut']],loc=lo,seg=160)
    lathe('mout',[(2.36,.27),(2.41,.37),(2.50,.37),(2.60,.26),(2.62,-.05)],[E['pol']],loc=lo,seg=160)
    for sg in(-1,1):
        for k in range(21):
            a=math.radians(-90+sg*(22+k*136/20)); big=k%5==0; r0,r1=(1.93,2.08) if not big else (1.93,2.14)
            q=extrude('gt',box(r0,-.012 if not big else -.02,r1,.012 if not big else .02),.27,.285,(E['tick'],)*3,ch=.003); q.rotation_euler=(0,0,a); q.location=lo
def imgmat(name,arr,k=1.0):
    h,w=arr.shape[:2]; im=bpy.data.images.new(name,w,h,alpha=False,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(np.dstack([arr[::-1,:,:3],np.ones((h,w))]).astype(np.float32).ravel()); im.update()
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=N(nt,'ShaderNodeTexImage'); t.image=im; t.extension='EXTEND'; tc=N(nt,'ShaderNodeTexCoord'); mp=N(nt,'ShaderNodeMapping'); mp.inputs['Location'].default_value=(.5,.5,0); L(nt,tc.outputs['Object'],mp.inputs[0]); L(nt,mp.outputs[0],t.inputs[0])
    b.inputs['Base Color'].default_value=(0,0,0,1); b.inputs['Specular IOR Level'].default_value=0; L(nt,t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=k; return m
def moondisplay(phase,R=1.30):
    import moon; s=lathe('sky',[(0,-.55),(.5,-.55)],[imgmat('sky',moon.sky(),1.0)],seg=96); s.location=(*MOON,0); s.scale=(3.46,3.46,1)
    n=26; prof=[(.5*math.sin(t),.5*math.cos(t)) for t in np.linspace(0,math.pi/2,n)]; m=lathe('moon',prof,[imgmat('moon',moon.shade(phase),1.7)],seg=96); m.location=(*MOON,-.55); m.scale=(2*R,2*R,.8)
def datewin():
    x=6.72; p=box(-.80,-.56,.80,.56); f=p.buffer(.0).difference(p.buffer(-.17,join_style=2)); extrude('dw',f,.05,.50,(E['steel'],E['pol'],E['pol']),ch=.075,loc=(x,0,0)); extrude('dp',p.buffer(-.10,join_style=2),.02,.12,(E['ink'],)*3,ch=.01,loc=(x,0,0))
def datetext(): extrude('dp2',box(-.68,-.44,.68,.44),.10,.33,(E['ink'],)*3,ch=.005,loc=(6.72,0,0)); text('dt','30',.80,E['tick'],(6.72,.0,.345),font=M['font'],ext=.012)
def dome():
    prof=[(0,.54)]+[(1.60*math.sin(t),.12+.42*math.cos(t)) for t in np.linspace(.08,math.pi/2,26)]+[(1.60,.05)]
    lathe('ecl',prof,[E['onyx']],seg=160,ang=60)
def corona_ring():
    return lathe('cor',[(1.5,.05),(1.70,.05),(1.70,.10),(1.5,.10)],[E['corona']],seg=160)
def hand(kind):
    """roofed lance hand along +Y: one polished flank, one satin flank, luminous spine"""
    root=empty(kind); z=0
    if kind in('hour','min'):
        Ln,W,tail=(4.75,.56,1.05) if kind=='hour' else (6.95,.42,1.30); sh=Ln*.64
        pts=[(0,-tail),(W*.42,-tail*.8),(W*.34,0),(W,sh),(0,Ln)]; H=.20
        def half(sg,mat):
            o=[(sg*x,y,0) for x,y in pts]; spine=[(0,-tail,.02),(0,-tail*.8,H*.5),(0,0,H*.45),(0,sh,H),(0,Ln,.02)]
            vs=o+spine; fs=[]
            for k in range(4): fs.append((k,k+1,5+k+1,5+k))
            me=bpy.data.meshes.new('h'); me.from_pydata(vs,[],fs); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
            if sum(f.normal.z for f in bm.faces)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
            bm.to_mesh(me); bm.free(); me.materials.append(mat); link(bpy.data.objects.new('h',me),root)
        half(-1,E['pol']); half(1,E['hsatin'])
        y0,y1=sh*.50,Ln*.86; wy=lambda y:(W*.34+(W-W*.34)*y/sh) if y<sh else W*(Ln-y)/(Ln-sh)
        lp=Polygon([(-wy(y0)*.36,y0),(-wy(sh)*.40,sh),(-wy(y1)*.30,y1),(wy(y1)*.30,y1),(wy(sh)*.40,sh),(wy(y0)*.36,y0)]); lp=Polygon([(-wy(y0)*.42,y0),(-wy(sh)*.50,sh),(-wy(y1)*.34,y1),(wy(y1)*.34,y1),(wy(sh)*.50,sh),(wy(y0)*.42,y0)])
        extrude('hf',lp.buffer(.045,join_style=2),.08,H+.010,(E['gap'],)*3,ch=.01,parent=root); extrude('hl',lp,.1,H+.03,(E['lum'],)*3,ch=.012,parent=root)
        lathe('hb',[(0,H+.02),(.42,H+.02),(.44,H+.05),(.50,H+.05),(.56,H-.02),(.56,-.02)],[E['onyx'],E['onyx'],E['pol'],E['pol'],E['pol']],parent=root,seg=96,matidx=[0,2,2,3,4])
    else:
        p=Polygon([(-.035,-1.75),(.035,-1.75),(.022,6.72),(-.022,6.72)]); extrude('sn',p,0,.06,(E['pol'],)*3,ch=.012,parent=root)
        c=annulus(.30,.40).union(annulus(0,.0001)); extrude('sr',disc(.36,n=96).difference(disc(.315,(0,-.125),n=96)),0,.09,(E['pol'],)*3,ch=.02,loc=(0,-2.05,0),parent=root)
        extrude('sbz',annulus(.12,.19,48),-.02,.10,(E['pol'],)*3,ch=.03,loc=(0,BEAD_R-.02,0),parent=root)
        lathe('bead',[(0,.13),(.06,.12),(.11,.07),(.125,0)],[E['beadm']],loc=(0,BEAD_R-.02,0),parent=root,seg=32,ang=70)
        lathe('scap',[(0,.30),(.16,.285),(.27,.22),(.33,.10),(.34,-.02)],[E['pol']],parent=root,seg=96,ang=60); lathe('sonx',[(0,.335),(.10,.325),(.17,.285)],[E['onyx']],parent=root,seg=64,ang=60)
    for q in root.children: q.visible_glossy=False
    return root
def handmats():
    E['hsatin']=metal('hsatin',(.70,.72,.76),.30,'liny',bump=.05,fscale=1.6); E['sunc']=metal('sunc',(.82,.83,.86),.22,'circ',aniso=.6,bump=.05)
    E['beadm']=dielectric('beadm',(.6,.8,1),.3,.5,emis=(.45,.72,1),es=9); nt=E['beadm'].node_tree; lp=N(nt,'ShaderNodeLightPath'); mr=N(nt,'ShaderNodeMapRange'); mr.inputs['To Min'].default_value=9; mr.inputs['To Max'].default_value=1.7; L(nt,lp.outputs['Is Camera Ray'],mr.inputs['Value']); L(nt,mr.outputs[0],nt.nodes['Principled BSDF'].inputs['Emission Strength'])
def orbit(deg,z=1.9,r=BEAD_R,e=170):
    l=bpy.data.lights.new('orb','POINT'); l.energy=e; l.color=(.55,.76,1); l.shadow_soft_size=.16; o=link(bpy.data.objects.new('orb',l)); a=math.pi/2-math.radians(deg); o.location=(r*math.cos(a),r*math.sin(a),z); return o
def static(hole=True,n=120):
    mats(); handmats(); g=guilloche(n=n,hole=hole); return g
def furniture(): rehaut(); bezel(); [index(i) for i in range(12)]; moonunit(); datewin(); dome()
def go(name,spp,res=860,tr=False,exr=True,mb=False):
    s=render_settings(res,spp,mb,tr); c=s.cycles; c.sample_clamp_direct=4; c.max_bounces=12; c.transmission_bounces=10; c.glossy_bounces=4
    if exr: s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='16'
    s.render.filepath=os.path.abspath(f'out/{name}'+('.exr' if exr else '.png')); import time; t=time.time(); bpy.ops.render.render(write_still=True); print(name,'sec',round(time.time()-t,1),flush=True)

def hands(hms,lift=0):
    h,m,sc=hms; am=(m+sc/60)*6; ah=((h%12)+(m+sc/60)/60)*30; o=[]
    for k,z,a in(('hour',.90,-ah),('min',1.25,-am),('sec',1.6,-sc*6)):
        q=hand(k); q.location=(0,0,z); q.rotation_euler=(0,0,math.radians(a)); o.append(q)
    return o
def dark(): 
    w=bpy.data.worlds.new('k'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1); bpy.context.scene.world=w
SC.engine_lights=lambda:None
HMS=(10,9,36)
if __name__=='__main__':
    mode=sys.argv[1]; reset(); mats(); handmats()
    if mode=='hero':      # everything together, high resolution
        guilloche(); furniture(); corona_ring(); moondisplay(.718); hands(HMS); orbit(HMS[2]*6); studio(''); keylight(); camera(half=HALF); go('hero',int(sys.argv[2]),int(sys.argv[3]))
    if mode=='dial':      # symmetric dial alone, studio light
        guilloche(hole=False); studio(''); keylight(); camera(half=HALF); go('A_dial',64)
        bpy.data.objects.remove(bpy.data.objects['key']); dark(); q=corona_ring(); go('C_dial',64); bpy.data.objects.remove(q)
        o=orbit(0); 
        for k in range(15):
            a=math.pi/2-math.radians(k*.2); o.location=(BEAD_R*math.cos(a),BEAD_R*math.sin(a),1.9); go(f'B_{k:02d}',24)
    if mode=='dial_hi':      # symmetric dial alone, studio light
        guilloche(hole=False); studio(''); keylight(); camera(half=HALF); go('XA_dial',80,1800)
        bpy.data.objects.remove(bpy.data.objects['key']); dark(); q=corona_ring(); go('XC_dial',64,1800); bpy.data.objects.remove(q)
        o=orbit(0); 
        for k in range(15):
            a=math.pi/2-math.radians(k*.2); o.location=(BEAD_R*math.cos(a),BEAD_R*math.sin(a),1.9); (os.path.exists(f'out/XB_{k:02d}.exr') or go(f'XB_{k:02d}',24,1800))
    if mode=='full':      # dial + fixed parts: studio, corona, lume only
        guilloche(); furniture(); moondisplay(.5); mo=bpy.data.objects['moon']; mo.hide_render=True; studio(''); keylight(); camera(half=HALF); q=corona_ring(); q.hide_render=True; go('A_full',96)
        bpy.data.objects['key'].hide_render=True; dark(); bpy.data.objects['sky'].hide_render=True; q.hide_render=False
        es={}
        for n in('lum','tick','tickm','red'): b=E[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; es[n]=b.default_value; b.default_value=0
        go('C_full',64); q.hide_render=True
        for n in es: E[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=es[n]
        go('L_full',48)
    if mode=='mask':      # coverage of the fixed parts
        furniture(); moondisplay(.5); studio(''); camera(half=HALF); go('M_furn',24,tr=True)
    if mode=='orb':       # fixed parts lit by the travelling light, every 6 degrees
        guilloche(); furniture(); camera(half=HALF); dark(); o=orbit(0)
        for n in('lum','tick','tickm','red'): E[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0
        for k in range(int(sys.argv[2]),int(sys.argv[3])):
            if os.path.exists(f'out/F_{k:02d}.exr'): continue
            a=math.pi/2-math.radians(k*6); o.location=(BEAD_R*math.cos(a),BEAD_R*math.sin(a),1.9); go(f'F_{k:02d}',14)
    if mode=='hands':     # sprites at 2x, pointing to 12
        studio(''); keylight(); camera(half=HALF)
        for k,z in(('hour',.9),('min',1.25),('sec',1.6)):
            q=hand(k); q.location=(0,0,z); go('H_'+k,48,1720,tr=True)
            for c in list(q.children): bpy.data.objects.remove(c)
            bpy.data.objects.remove(q)
    if mode in('macA','macB','macC'):   # close-ups: real depth of field, the seconds light travelling
        a0,a1,n=int(sys.argv[2]),int(sys.argv[3]),48; spp=int(sys.argv[4]) if len(sys.argv)>4 else 22
        cfg=dict(macA=dict(c0=(-1.9,-1.6,4.3),c1=(-1.2,-1.1,4.0),t0=(.75,3.9,.2),t1=(1.0,3.9,.2),fov=43,f=.040,s0=-8,s1=16,hms=(10,9,0)),
                 macB=dict(c0=(1.9,-10.6,5.3),c1=(.9,-10.9,5.0),t0=(.05,-5.05,.1),t1=(-.05,-5.05,.1),fov=40,f=.040,s0=198,s1=172,hms=(10,9,0)),
                 macC=dict(c0=(4.3,-4.3,6.4),c1=(4.8,-3.9,6.0),t0=(6.40,.25,.2),t1=(6.50,.40,.2),fov=36,f=.034,s0=76,s1=106,hms=(10,9,0)))[mode]
        guilloche(); furniture(); corona_ring(); moondisplay(.718); datetext(); hs=hands(cfg['hms']); o=orbit(0); studio(''); keylight(); nt=bpy.context.scene.world.node_tree; bg=[q for q in nt.nodes if q.type=='BACKGROUND'][0]; lp=N(nt,'ShaderNodeLightPath'); iv=N(nt,'ShaderNodeMath',operation='SUBTRACT'); iv.inputs[0].default_value=1; L(nt,lp.outputs['Is Camera Ray'],iv.inputs[1]); L(nt,iv.outputs[0],bg.inputs[1]); os.makedirs(f'out/{mode}',exist_ok=True)
        s0,s1=sorted((cfg['s0'],cfg['s1']))
        for i in range(a0,a1):
            if os.path.exists(f'out/{mode}/f{i:03d}.exr'): continue
            u=i/(n-1); e=u*u*(3-2*u)*.5+u*.5; mixv=lambda p,q:tuple(x+(y-x)*e for x,y in zip(p,q)); c=mixv(cfg['c0'],cfg['c1']); t=mixv(cfg['t0'],cfg['t1'])
            for q in[q for q in bpy.data.objects if q.type=='CAMERA']: bpy.data.objects.remove(q)
            cam=camera(loc=c,target=t,fov=cfg['fov']); d=cam.data; d.dof.use_dof=True; d.dof.focus_distance=(V(t)-V(c)).length; d.dof.aperture_fstop=50/1000/ (2*cfg['f'])*1.0; d.clip_start=.01
            dg=s0+(s1-s0)*u; a=math.pi/2-math.radians(dg); o.location=(BEAD_R*math.cos(a),BEAD_R*math.sin(a),1.9); hs[2].rotation_euler=(0,0,-math.radians(dg))
            sc=render_settings(648,spp,False); sc.render.resolution_y=810; sc.cycles.max_bounces=12; sc.cycles.sample_clamp_direct=3; sc.cycles.transmission_bounces=8; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='16'
            sc.render.filepath=os.path.abspath(f'out/{mode}/f{i:03d}.exr'); import time; t_=time.time(); bpy.ops.render.render(write_still=True); print(mode,i,'sec',round(time.time()-t_,1),flush=True)

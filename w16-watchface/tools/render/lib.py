import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from shapely.geometry import Polygon, Point, LineString, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
TAU=2*math.pi

# ------------------------------------------------------------------ materials
def _nt(name):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; b=nt.nodes.get('Principled BSDF')
    return m,nt,b
def L(nt,a,b): nt.links.new(a,b)
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,v in k.items(): setattr(n,a,v)
    return n

def metal(name,col,rough=.25,finish=None,aniso=0.0,bump=.12,coat=0,fscale=1.0):
    m,nt,b=_nt(name)
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=1
    b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat
    if finish:
        tc=N(nt,'ShaderNodeTexCoord'); noise=N(nt,'ShaderNodeTexNoise')
        noise.inputs['Detail'].default_value=3; noise.inputs['Roughness'].default_value=.65
        if finish in('linx','liny'):
            mp=N(nt,'ShaderNodeMapping')
            s=(.7,38,.7) if finish=='linx' else (38,.7,.7)
            mp.inputs['Scale'].default_value=[q*fscale for q in s]
            L(nt,tc.outputs['Object'],mp.inputs['Vector']); L(nt,mp.outputs[0],noise.inputs['Vector'])
            noise.inputs['Scale'].default_value=1
        else:
            sx=N(nt,'ShaderNodeSeparateXYZ'); L(nt,tc.outputs['Object'],sx.inputs[0])
            cmb=N(nt,'ShaderNodeCombineXYZ')
            if finish=='circ':
                l=N(nt,'ShaderNodeVectorMath',operation='LENGTH'); c2=N(nt,'ShaderNodeCombineXYZ')
                L(nt,sx.outputs[0],c2.inputs[0]); L(nt,sx.outputs[1],c2.inputs[1]); L(nt,c2.outputs[0],l.inputs[0])
                L(nt,l.outputs['Value'],cmb.inputs[0]); noise.inputs['Scale'].default_value=34*fscale
            else: # sunray
                at=N(nt,'ShaderNodeMath',operation='ARCTAN2'); L(nt,sx.outputs[1],at.inputs[0]); L(nt,sx.outputs[0],at.inputs[1])
                L(nt,at.outputs[0],cmb.inputs[0]); noise.inputs['Scale'].default_value=60*fscale
            L(nt,cmb.outputs[0],noise.inputs['Vector'])
        mr=N(nt,'ShaderNodeMapRange'); L(nt,noise.outputs['Fac'],mr.inputs['Value'])
        mr.inputs['From Min'].default_value=.3; mr.inputs['From Max'].default_value=.7
        mr.inputs['To Min'].default_value=rough*.65; mr.inputs['To Max'].default_value=rough*1.5
        L(nt,mr.outputs[0],b.inputs['Roughness'])
        bp=N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.02
        L(nt,noise.outputs['Fac'],bp.inputs['Height']); L(nt,bp.outputs[0],b.inputs['Normal'])
        if finish in('circ','sun') :
            tg=N(nt,'ShaderNodeTangent'); tg.direction_type='RADIAL'; tg.axis='Z'
            L(nt,tg.outputs[0],b.inputs['Tangent']); b.inputs['Anisotropic'].default_value=aniso
            if finish=='sun': b.inputs['Anisotropic Rotation'].default_value=.25
    return m

def geneva(name,col,rough=.22,period=.62,ang=.6):
    """Cotes de Geneve: alternating tilted bands."""
    m,nt,b=_nt(name)
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=1
    tc=N(nt,'ShaderNodeTexCoord'); mp=N(nt,'ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,ang)
    L(nt,tc.outputs['Object'],mp.inputs['Vector']); sx=N(nt,'ShaderNodeSeparateXYZ'); L(nt,mp.outputs[0],sx.inputs[0])
    mod=N(nt,'ShaderNodeMath',operation='FLOORED_MODULO'); mod.inputs[1].default_value=period; L(nt,sx.outputs[0],mod.inputs[0])
    dv=N(nt,'ShaderNodeMath',operation='DIVIDE'); dv.inputs[1].default_value=period; L(nt,mod.outputs[0],dv.inputs[0])
    pw=N(nt,'ShaderNodeMath',operation='POWER'); pw.inputs[1].default_value=2.; L(nt,dv.outputs[0],pw.inputs[0])
    ns=N(nt,'ShaderNodeTexNoise'); mp2=N(nt,'ShaderNodeMapping'); mp2.inputs['Scale'].default_value=(55,1.2,1); L(nt,mp.outputs[0],mp2.inputs[0]); L(nt,mp2.outputs[0],ns.inputs['Vector']); ns.inputs['Scale'].default_value=1
    ad=N(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); ad.inputs[1].default_value=.05; L(nt,ns.outputs['Fac'],ad.inputs[0]); L(nt,pw.outputs[0],ad.inputs[2])
    bp=N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=.42; bp.inputs['Distance'].default_value=.09
    L(nt,ad.outputs[0],bp.inputs['Height']); L(nt,bp.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=rough
    return m

def perlage(name,col,rough=.3,cell=.55):
    m,nt,b=_nt(name)
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=rough
    tc=N(nt,'ShaderNodeTexCoord'); fr=N(nt,'ShaderNodeVectorMath',operation='WRAP')
    fr.inputs[1].default_value=(cell/2,)*3; fr.inputs[2].default_value=(-cell/2,)*3
    L(nt,tc.outputs['Object'],fr.inputs[0]); sx=N(nt,'ShaderNodeSeparateXYZ'); L(nt,fr.outputs[0],sx.inputs[0])
    c=N(nt,'ShaderNodeCombineXYZ'); L(nt,sx.outputs[0],c.inputs[0]); L(nt,sx.outputs[1],c.inputs[1])
    l=N(nt,'ShaderNodeVectorMath',operation='LENGTH'); L(nt,c.outputs[0],l.inputs[0])
    s=N(nt,'ShaderNodeMath',operation='MULTIPLY'); s.inputs[1].default_value=70; L(nt,l.outputs['Value'],s.inputs[0])
    sn=N(nt,'ShaderNodeMath',operation='SINE'); L(nt,s.outputs[0],sn.inputs[0])
    bp=N(nt,'ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.02; L(nt,sn.outputs[0],bp.inputs['Height']); L(nt,bp.outputs[0],b.inputs['Normal'])
    return m

def dielectric(name,col,rough=.3,spec=.5,emis=None,es=0,coat=0):
    m,nt,b=_nt(name)
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    b.inputs['Specular IOR Level'].default_value=spec; b.inputs['Coat Weight'].default_value=coat
    if emis: b.inputs['Emission Color'].default_value=(*emis,1); b.inputs['Emission Strength'].default_value=es
    return m

def glass(name,col=(1,1,1),ior=1.5,rough=0.0,shadow=.9):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=N(nt,'ShaderNodeOutputMaterial'); g=N(nt,'ShaderNodeBsdfGlass'); g.inputs['Color'].default_value=(*col,1)
    g.inputs['IOR'].default_value=ior; g.inputs['Roughness'].default_value=rough
    t=N(nt,'ShaderNodeBsdfTransparent'); t.inputs['Color'].default_value=(shadow*col[0],shadow*col[1],shadow*col[2],1)
    lp=N(nt,'ShaderNodeLightPath'); mx=N(nt,'ShaderNodeMath',operation='MAXIMUM'); L(nt,lp.outputs['Is Shadow Ray'],mx.inputs[0]); L(nt,lp.outputs['Is Diffuse Ray'],mx.inputs[1])
    s=N(nt,'ShaderNodeMixShader'); L(nt,mx.outputs[0],s.inputs[0]); L(nt,g.outputs[0],s.inputs[1]); L(nt,t.outputs[0],s.inputs[2]); L(nt,s.outputs[0],o.inputs[0])
    return m

def flame(name):
    """emission driven by object colour (rgb*alpha)"""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    o=N(nt,'ShaderNodeOutputMaterial'); e=N(nt,'ShaderNodeEmission'); oi=N(nt,'ShaderNodeObjectInfo'); t=N(nt,'ShaderNodeBsdfTransparent')
    a=N(nt,'ShaderNodeAddShader'); L(nt,oi.outputs['Color'],e.inputs['Color'])
    mul=N(nt,'ShaderNodeMath',operation='MULTIPLY'); mul.inputs[1].default_value=9; L(nt,oi.outputs['Alpha'],mul.inputs[0]); 
    tc=N(nt,'ShaderNodeTexCoord'); sx=N(nt,'ShaderNodeSeparateXYZ'); L(nt,tc.outputs['Object'],sx.inputs[0]); c2=N(nt,'ShaderNodeCombineXYZ')
    L(nt,sx.outputs[0],c2.inputs[0]); L(nt,sx.outputs[1],c2.inputs[1]); ln=N(nt,'ShaderNodeVectorMath',operation='LENGTH'); L(nt,c2.outputs[0],ln.inputs[0])
    sc=N(nt,'ShaderNodeMath',operation='DIVIDE'); sc.inputs[1].default_value=.47; L(nt,ln.outputs['Value'],sc.inputs[0])
    iv=N(nt,'ShaderNodeMath',operation='SUBTRACT'); iv.inputs[0].default_value=1; iv.use_clamp=True; L(nt,sc.outputs[0],iv.inputs[1])
    ns=N(nt,'ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=5; L(nt,tc.outputs['Object'],ns.inputs['Vector'])
    p0=N(nt,'ShaderNodeMath',operation='POWER'); p0.inputs[1].default_value=1.7; L(nt,iv.outputs[0],p0.inputs[0])
    p=N(nt,'ShaderNodeMath',operation='MULTIPLY'); L(nt,p0.outputs[0],p.inputs[0]); L(nt,ns.outputs['Fac'],p.inputs[1])
    m2=N(nt,'ShaderNodeMath',operation='MULTIPLY'); L(nt,mul.outputs[0],m2.inputs[0]); L(nt,p.outputs[0],m2.inputs[1]); L(nt,m2.outputs[0],e.inputs['Strength'])
    L(nt,e.outputs[0],a.inputs[0]); L(nt,t.outputs[0],a.inputs[1]); L(nt,a.outputs[0],o.inputs[0])
    return m

# ------------------------------------------------------------------ 2D shapes
def disc(r,c=(0,0),n=48): return Point(c).buffer(r,quad_segs=n//4)
def annulus(a,b,n=128): return disc(b,n=n).difference(disc(a,n=n))
def sector(r,a0,a1,n=40):
    a=np.linspace(a0,a1,n); return Polygon([(0,0)]+[(r*math.cos(t),r*math.sin(t)) for t in a])
def arcband(r0,r1,a0,a1): return sector(r1+.0,a0,a1).difference(disc(r0,n=128))
def fillet(p,out=0,inn=0):
    if inn: p=p.buffer(inn).buffer(-inn)
    if out: p=p.buffer(-out).buffer(out)
    return p
def stroke(pts,w,flat=False): return LineString(pts).buffer(w/2,cap_style=2 if flat else 1,quad_segs=10)

def gear2d(N_,m=.07,spokes=5,rim=.16,hub=.3,sw=.16,bore=.1,curve=0.0,taper=1.0,windows=True,internal=False):
    r=N_*m/2; tip=r+m*.95; root=r-m*1.15
    pts=[]
    p=TAU/N_
    for i in range(N_):
        c=i*p
        for f,rr in ((-.5,root),(-.30,root),(-.235,r),(-.13,tip-.01*m),(-.06,tip),(.06,tip),(.13,tip-.01*m),(.235,r),(.30,root)):
            pts.append((rr*math.cos(c+f*p),rr*math.sin(c+f*p)))
    g=Polygon(pts)
    if windows:
        ri=root-rim
        if ri>hub+.1:
            sp=[]
            for k in range(spokes):
                a=TAU*k/spokes
                n=14; ts=np.linspace(0,1,n); rr=ts*(ri+.1)
                cen=[(q*math.cos(a+curve*(q/ri)),q*math.sin(a+curve*(q/ri))) for q in rr]
                L_=[];R_=[]
                for j,(x,y) in enumerate(cen):
                    ang=a+curve*(rr[j]/ri)+curve*(rr[j]/ri)*.8; w=sw/2*(1+(taper-1)*ts[j])
                    L_.append((x-w*math.sin(ang),y+w*math.cos(ang))); R_.append((x+w*math.sin(ang),y-w*math.cos(ang)))
                sp.append(Polygon(L_+R_[::-1]).buffer(0))
            win=disc(ri,n=96).difference(unary_union(sp+[disc(hub)]))
            win=win.buffer(-.035).buffer(.035)
            g=g.difference(win)
    if bore: g=g.difference(disc(bore,n=32))
    return g

def ringgear2d(N_,m,outer):
    r=N_*m/2; tip=r-m*.95; root=r+m*1.15; p=TAU/N_; pts=[]
    for i in range(N_):
        c=i*p
        for f,rr in ((-.5,root),(-.30,root),(-.235,r),(-.13,tip),(.13,tip),(.235,r),(.30,root)):
            pts.append((rr*math.cos(c+f*p),rr*math.sin(c+f*p)))
    return disc(outer,n=160).difference(Polygon(pts))

# ------------------------------------------------------------------ meshes
def link(o,parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o

def finish_mesh(me,mats,ang=28,bynormal=True,axis=2):
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    bm.normal_update()
    lim=math.radians(ang)
    for e in bm.edges:
        e.smooth = len(e.link_faces)==2 and e.calc_face_angle(3.2)<lim
    for f in bm.faces:
        f.smooth=True
        if bynormal and len(mats)>1:
            nz=f.normal[axis]
            f.material_index=0 if nz>.97 else (1 if nz>.15 else min(2,len(mats)-1))
    bm.to_mesh(me); bm.free()
    me.materials.clear()
    for m in mats: me.materials.append(m)

def extrude(name,poly,z0,z1,mats,ch=.04,loc=(0,0,0),parent=None,res=0,rot=None,simplify=.0):
    if simplify: poly=poly.simplify(simplify)
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'
    geoms=list(poly.geoms) if hasattr(poly,'geoms') else [poly]
    for p in geoms:
        if p.area<1e-4: continue
        for ring in [p.exterior,*p.interiors]:
            pts=np.array(ring.coords)[:-1]
            keep=np.r_[True,np.hypot(*(pts[1:]-pts[:-1]).T)>1e-4]; pts=pts[keep]
            if len(pts)<3: continue
            sp=cu.splines.new('POLY'); sp.points.add(len(pts)-1)
            sp.points.foreach_set('co',np.c_[pts,np.zeros(len(pts)),np.ones(len(pts))].astype(np.float32).ravel()); sp.use_cyclic_u=True
    ch=min(ch,(z1-z0)/2*.98)
    cu.extrude=(z1-z0)/2-ch; cu.bevel_depth=ch; cu.bevel_resolution=res; cu.offset=-ch
    tmp=bpy.data.objects.new(name+'_c',cu); bpy.context.scene.collection.objects.link(tmp)
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg)); 
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    me.transform(Matrix.Translation((0,0,(z0+z1)/2)))
    finish_mesh(me,mats)
    o=bpy.data.objects.new(name,me); o.location=loc
    if rot: o.rotation_euler=rot
    if len(me.polygons)<6000:
        w=o.modifiers.new('wn','WEIGHTED_NORMAL'); w.keep_sharp=True; w.weight=80
    return link(o,parent)

def lathe(name,prof,mats,loc=(0,0,0),parent=None,seg=48,axis='Z',ang=28,rot=None,matidx=None):
    """prof: list (r,z) revolve round Z"""
    vs=[];fs=[];mi=[]
    n=len(prof)
    for i in range(seg):
        a=TAU*i/seg
        for r,z in prof: vs.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(seg):
        j=(i+1)%seg
        for k in range(n-1):
            fs.append((i*n+k,j*n+k,j*n+k+1,i*n+k+1)); mi.append(matidx[k] if matidx else 0)
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs)
    me.materials.clear()
    bm=bmesh.new(); bm.from_mesh(me)
    for f,q in zip(bm.faces,mi): f.material_index=q
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    for e in bm.edges: e.smooth=len(e.link_faces)==2 and e.calc_face_angle(3.2)<math.radians(ang)
    for f in bm.faces: f.smooth=True
    if axis=='Y': bm.transform(Matrix.Rotation(-math.pi/2,4,'X'))   # z -> +y
    if axis=='X': bm.transform(Matrix.Rotation(math.pi/2,4,'Y'))
    bm.to_mesh(me); bm.free()
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    o=bpy.data.objects.new(name,me); o.location=loc
    if rot: o.rotation_euler=rot
    return link(o,parent)

def tube(name,pts,r,mat,parent=None,closed=False,res=6,nurbs=False,loc=(0,0,0)):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=res; cu.use_fill_caps=True
    sp=cu.splines.new('NURBS' if nurbs else 'POLY'); sp.points.add(len(pts)-1)
    sp.points.foreach_set('co',np.c_[np.array(pts),np.ones(len(pts))].astype(np.float32).ravel()); sp.use_cyclic_u=closed
    if nurbs: sp.order_u=4; sp.use_endpoint_u=True; sp.resolution_u=8
    sp.use_smooth=True
    cu.materials.append(mat)
    o=bpy.data.objects.new(name,cu); o.location=loc
    return link(o,parent)

def ribbon(name,pts,w,t,mat,parent=None,loc=(0,0,0)):
    """flat strip (hairspring): 2D polyline extruded in z"""
    p=LineString(pts).buffer(t/2,cap_style=2,quad_segs=2)
    return extrude(name,p,-w/2,w/2,(mat,mat,mat),ch=t*.2,parent=parent,loc=loc)

def inst(o,loc=(0,0,0),rot=(0,0,0),parent=None,scale=None):
    q=bpy.data.objects.new(o.name+'_i',o.data); q.location=loc; q.rotation_euler=rot
    if scale: q.scale=scale
    return link(q,parent)

def empty(name,loc=(0,0,0),parent=None):
    e=bpy.data.objects.new(name,None); e.location=loc; return link(e,parent)

def text(name,s,size,mat,loc,font=None,ext=.01,rot=(0,0,0),align='CENTER',spacing=1.0,parent=None):
    cu=bpy.data.curves.new(name,'FONT'); cu.body=s; cu.size=size; cu.extrude=ext; cu.align_x=align; cu.align_y='CENTER'; cu.space_character=spacing
    if font: cu.font=font
    cu.materials.append(mat); o=bpy.data.objects.new(name,cu); o.location=loc; o.rotation_euler=rot
    return link(o,parent)

def discs(name,r,n,mat,seg=32):
    vs=[];fs=[]
    for i in range(n):
        z=(i+.5)/n; o=len(vs)
        vs+= [(r*math.cos(TAU*k/seg),r*math.sin(TAU*k/seg),z) for k in range(seg)]; fs.append(tuple(range(o,o+seg)))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(mat)
    return link(bpy.data.objects.new(name,me))

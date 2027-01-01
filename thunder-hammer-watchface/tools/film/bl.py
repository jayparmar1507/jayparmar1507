"""small helpers round Blender"""
import bpy, numpy as np, os, math
S=None
def start(w=600,h=600,spp=32,volume=False):
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; c=S.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'
    c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=2; c.transparent_max_bounces=8; c.volume_bounces=0; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=6; c.sample_clamp_direct=0; c.use_light_tree=True
    r=S.render; r.resolution_x=w; r.resolution_y=h; r.resolution_percentage=100; r.use_persistent_data=True; r.threads_mode='FIXED'; r.threads=int(os.environ.get('THREADS','4')); S.view_settings.view_transform='Raw'; S.world=bpy.data.worlds.new('w'); S.world.use_nodes=True; return S
def mesh(name,v,f,uv=None,mat=None,smooth=True):
    m=bpy.data.meshes.new(name); v=np.asarray(v,np.float32); f=np.asarray(f)
    if f.ndim==2:
        k=f.shape[1]; tri=(f[:,3]==f[:,0]) if k==4 else np.zeros(len(f),bool); n=np.where(tri,3,k); st=np.concatenate([[0],np.cumsum(n)[:-1]]); loop=f[np.arange(k)[None,:]<n[:,None]]
        keep=np.arange(k)[None,:]<n[:,None]
    m.vertices.add(len(v)); m.vertices.foreach_set('co',v.ravel()); m.loops.add(len(loop)); m.loops.foreach_set('vertex_index',loop.astype(np.int32)); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start',st.astype(np.int32)); m.polygons.foreach_set('use_smooth',np.full(len(f),smooth))
    if uv is not None: u=m.uv_layers.new(name='uv'); u.data.foreach_set('uv',np.asarray(uv,np.float32)[keep].ravel())
    m.update(calc_edges=True); o=bpy.data.objects.new(name,m); S.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o
def move(o,v): o.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); o.data.update()
def material(name): m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; n.nodes.clear(); return m,Tree(n)
class Tree:
    """t.add('ShaderNodeBsdfPrincipled',Roughness=.4,**inputs) : a number, a colour or another node's socket"""
    def __init__(s,t): s.t=t
    def add(s,kind,_=None,**k):
        n=s.t.nodes.new(kind if kind.startswith('Shader') else 'ShaderNode'+kind)
        for a,b in (_ or {}).items(): setattr(n,a,b)
        for a,b in k.items(): s.set(n,a.replace('_',' ') if not a.startswith('i') or not a[1:].isdigit() else int(a[1:]),b)
        return n
    def set(s,n,a,b):
        i=n.inputs[a]
        if isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,i)
        elif isinstance(b,bpy.types.Node): s.t.links.new(b.outputs[0],i)
        else: i.default_value=(tuple(b)+(1,) if hasattr(b,'__len__') and len(b)==3 and len(i.default_value)==4 else b)
    def math(s,op,a,b=0,c=0,clamp=False): n=s.add('Math',{'operation':op,'use_clamp':clamp}); s.set(n,0,a); s.set(n,1,b); (s.set(n,2,c) if c else None); return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'): n=s.add('Mix',{'data_type':'RGBA','blend_type':mode}); s.set(n,0,f); s.set(n,6,a); s.set(n,7,b); return n.outputs[2]
    def ramp(s,f,*stops):
        n=s.add('ValToRGB'); s.set(n,0,f); e=n.color_ramp.elements
        while len(e)<len(stops): e.new(.5)
        for q,(p,c) in zip(e,stops): q.position=p; q.color=(c,c,c,1) if not hasattr(c,'__len__') else tuple(c)+(1,)
        return n.outputs[0]
    def range(s,v,a,b,c=0,d=1): n=s.add('MapRange'); s.set(n,0,v); s.set(n,1,a); s.set(n,2,b); s.set(n,3,c); s.set(n,4,d); return n.outputs[0]
    def image(s,f,data=False,vec=None,ext='REPEAT'):
        i=bpy.data.images.load(f,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; n=s.add('TexImage',{'image':i,'extension':ext}); (s.set(n,0,vec) if vec is not None else None); return n
    def out(s,shader,disp=None): o=s.add('OutputMaterial'); s.set(o,0,shader); (s.set(o,2,disp) if disp is not None else None)
def light(name,kind,at,power,col=(1,1,1),size=1,look=None):
    l=bpy.data.lights.new(name,kind); l.energy=power; l.color=col
    if kind=='AREA': l.size=size
    elif kind=='SUN': l.angle=size
    else: l.shadow_soft_size=size
    o=bpy.data.objects.new(name,l); o.location=at; S.collection.objects.link(o)
    if look is not None: aim(o,look)
    return o
def aim(o,to):
    from mathutils import Vector
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector(to)-o.location).to_track_quat('-Z','Y')
def camera(at,to,lens=35,roll=0,focus=None,f=2.8):
    c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); S.collection.objects.link(o); S.camera=o; view(o,at,to,lens,roll,focus,f); return o
def view(o,at,to,lens=35,roll=0,focus=None,f=2.8):
    from mathutils import Quaternion,Vector
    o.location=at; aim(o,to); o.rotation_quaternion=o.rotation_quaternion@Quaternion((0,0,1),math.radians(roll)); o.data.lens=lens; o.data.sensor_width=36; o.data.clip_start=.01; o.data.clip_end=5000
    if focus: o.data.dof.use_dof=True; o.data.dof.focus_distance=focus; o.data.dof.aperture_fstop=f
def shoot(f,exr=False):
    s=S.render.image_settings; S.render.filepath=f
    if exr: s.file_format='OPEN_EXR'; s.color_depth='16'; s.exr_codec='ZIP'
    else: s.file_format='PNG'; S.view_settings.view_transform='AgX'
    bpy.ops.render.render(write_still=True)

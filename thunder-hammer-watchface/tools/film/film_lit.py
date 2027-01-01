"""film.py outdir size samples frame,frame,...  : one picture of the film for every number given (48 each second)"""
import sys,os,time; from stage import *; import path,act,pose,hero,hair,cape; from path import *
out,size,spp,frames=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; frames=[int(x) for x in (open(frames[1:]).read() if frames[0]=='@' else frames).replace('\n',',').split(',') if x.strip()]; os.makedirs(G+out,exist_ok=True)
t0=time.time(); st=Stage(size,size,spp,360,900); S=st.S; him=bpy.data.objects.new('him',None); S.collection.objects.link(him); him.location=HERO
before=set(bpy.data.objects); X=hero.Hero(bl,bpy); HR=hair.Hair(bl,bpy); CP=cape.Cape(bl,bpy); his=[o for o in bpy.data.objects if o not in before]
for o in his: o.parent=him
# the crest he stands on, finer
t_=np.linspace(-1,1,520); g=np.sign(t_)*(1.6*np.abs(t_)+5.4*np.abs(t_)**3); XX,YY=np.meshgrid(HERO[0]+g,HERO[1]+g,indexing='ij'); act.at(8.); ft=[B.R[I['foot.'+s]]@B.head[I['foot.'+s]]+B.T[I['foot.'+s]] for s in 'LR']; Z=sand.ground(XX,YY)+sand.ripples(XX,YY)*1.25+.004*fbm_(XX*9,YY*9) if 'fbm_' in globals() else sand.ground(XX,YY)+sand.ripples(XX,YY)*1.25
for f_ in ft: d=np.hypot(XX-HERO[0]-f_[0],(YY-HERO[1]-f_[1]+.07)*.8); Z=Z+.050*np.exp(-((d-.17)/.07)**2)+.018*np.exp(-(d/.14)**2)
i=np.arange(520*520).reshape(520,520); stand=bl.mesh('stand',np.stack([XX,YY,Z],-1).reshape(-1,3),np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4),None,st.sand)
far=bpy.data.objects['far']; v=np.empty(len(far.data.vertices)*3,np.float32); far.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); v[:,2]-=.14*np.exp(-(np.maximum(np.abs(v[:,0]-HERO[0]),np.abs(v[:,1]-HERO[1]))/6.2)**10); bl.move(far,v)
# flying grains
gr=np.load(G+'cache_grains.npy',mmap_mode='r'); ng=gr.shape[1]; pm=bpy.data.meshes.new('grains'); pm.vertices.add(ng); ra=pm.attributes.new('rad','FLOAT','POINT'); po=bpy.data.objects.new('grains',pm); S.collection.objects.link(po); gm,t=bl.material('grain'); hi=t.add('Attribute',{'attribute_name':'rad'}); em=t.add('Emission',Color=(.60,.50,.40,1),Strength=.030); ad=t.add('AddShader'); t.set(ad,0,t.add('BsdfDiffuse',Color=(.80,.66,.50,1))); t.set(ad,1,em); t.out(ad)
ng_=bpy.data.node_groups.new('pts','GeometryNodeTree'); ng_.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng_.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); nn=ng_.nodes; a=nn.new('NodeGroupInput'); z=nn.new('NodeGroupOutput'); q=nn.new('GeometryNodeMeshToPoints'); at=nn.new('GeometryNodeInputNamedAttribute'); at.data_type='FLOAT'; at.inputs[0].default_value='rad'; cm=nn.new('FunctionNodeCompare'); cm.data_type='FLOAT'; cm.operation='GREATER_THAN'; cm.inputs[1].default_value=1e-6; sm=nn.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value=gm; L=ng_.links
L.new(a.outputs[0],q.inputs['Mesh']); L.new(at.outputs[0],q.inputs['Radius']); L.new(at.outputs[0],cm.inputs[0]); L.new(cm.outputs[0],q.inputs['Selection']); L.new(q.outputs[0],sm.inputs[0]); L.new(sm.outputs[0],z.inputs[0]); po.modifiers.new('p','NODES').node_group=ng_
# lights: both sides of the hammer, the bolt, the storm behind him, a cold sky in front, his eyes
blue=(.42,.66,1.); g2=bl.light('glow2','POINT',(0,0,0),0,blue,.05); bolt=bl.light('bolt','POINT',(0,0,0),0,(.62,.78,1),.12); rim=bl.light('rim','AREA',HERO+np.array([2.6,3.6,3.4]),0,(.52,.70,1.),2.2,HERO+np.array([0,0,1.4])); rim2=bl.light('rim2','AREA',HERO+np.array([-3.2,2.6,2.2]),0,(.60,.76,1.),1.6,HERO+np.array([0,0,1.5])); key=bl.light('key','AREA',HERO+np.array([-3.5,-2.9,3.3]),0,(.90,.94,1.),1.0,HERO+np.array([0,0,1.6])); ey=bl.light('eyes','POINT',(0,0,0),0,(.40,.70,1.),.02); low=bl.light('low','AREA',HERO+np.array([.55,-2.3,1.35]),0,(.80,.89,1.),.8,HERO+np.array([0,0,1.93])); hl=[rim,rim2,key,ey,low]
# two soft boxes that only the steel can see
for nm,at_,to_,pw_,sz in (('box1',(-1.3,-1.3,1.25),(0,0,.25),5.,.55),('box2',(1.5,-.7,1.1),(0,0,.25),4.5,.45)): q_=bl.light(nm,'AREA',at_,pw_,(.66,.80,1.),sz,to_); q_.visible_diffuse=False; q_.visible_camera=False
# motion of camera and hammer between the pictures, for the blur
S.render.fps=48; S.render.use_motion_blur=True; S.render.motion_blur_shutter=.7; bl.S.render.motion_blur_position='CENTER'
lin=lambda o:[setattr(k,'interpolation','LINEAR') for c in o.animation_data.action.fcurves for k in c.keyframe_points]
need=sorted({f+d for f in frames for d in (-.5,0,.5)}); prev=None
for f in need:
    t=max(f/48,0)
    p,lk,ln,foc,fs=cam(t); bl.view(st.cam,p,lk,ln,0,foc,fs); R,hp=ham(t); qh=Matrix(R.tolist()).to_quaternion(); st.h.location=hp
    if prev and prev.dot(qh)<0: qh.negate()
    prev=qh.copy(); st.h.rotation_quaternion=qh
    for o,w in ((st.cam,('location','rotation_quaternion')),(st.h,('location','rotation_quaternion'))): [o.keyframe_insert(k,frame=f) for k in w]
    for k in ('lens','dof.focus_distance'): st.cam.data.keyframe_insert(k,frame=f)
for o in (st.cam,st.h,st.cam.data): lin(o)
# picture and distance go to files of their own
S.view_layers[0].use_pass_z=True; S.use_nodes=True; n=S.node_tree; n.nodes.clear(); rl=n.nodes.new('CompositorNodeRLayers'); fo=n.nodes.new('CompositorNodeOutputFile'); fo.base_path=G+out; fo.format.file_format='OPEN_EXR'; fo.format.color_depth='16'; fo.format.exr_codec='ZIP'; fo.file_slots.clear(); fo.file_slots.new('i'); fo.file_slots.new('z'); zs=fo.file_slots['z']; zs.use_node_format=False; zs.format.file_format='OPEN_EXR'; zs.format.color_depth='32'; zs.format.exr_codec='ZIP'; n.links.new(rl.outputs['Image'],fo.inputs[0]); n.links.new(rl.outputs['Depth'],fo.inputs[1]); cmp=n.nodes.new('CompositorNodeComposite'); n.links.new(rl.outputs['Image'],cmp.inputs[0])
for o in bpy.data.objects:
    if o.type in ('MESH','CURVES'): o.cycles.use_deform_motion=False; o.cycles.use_motion_blur=o.name in ('head','grip','fittings')
for m_ in bpy.data.materials: m_.cycles.emission_sampling='NONE'
S.cycles.sample_clamp_indirect=4; S.cycles.blur_glossy=.5; print('built',round(time.time()-t0,1),flush=True); up=0.
for f in frames:
    if os.path.exists(G+out+f'/z{f:04d}.exr') and os.path.exists(G+out+f'/i{f:04d}.exr'): continue
    t1=time.time(); t=f/48; S.cycles.samples=30 if 8.87<t<9.75 else 24 if 8.25<t<9.75 else (18 if CATCH<t<END else spp); S.cycles.denoising_prefilter='ACCURATE' if CATCH-.3<t<END else 'FAST'; S.frame_set(f); R,hp=ham(t); hc=hp+R@HD; c=crater(t)
    if c!=up: bl.move(st.near,st.ground(c)); up=c
    pw=float(os.environ.get("PW",power(t))); fl=np.array(eval(os.environ["FLS"])) if "FLS" in os.environ else flash(t); st.power.default_value=pw*.75; [setattr(a,'default_value',float(b)*.20) for a,b in zip(st.fl,fl)]
    em.inputs[1].default_value=.03+(min(pw,14)*.020 if OUT-.5<t<CATCH else (.0045*min(float(fl.sum()),30)+.05 if CATCH<=t<END else 0.)); bp=pulse(t,BOLT,.30) if t<END else 0.
    for l,s in ((st.glow,-1),(g2,1)): l.location=Vector(hc+R@np.array([0,s*.20,0])); l.data.energy=pw*.24
    show=SHOW<=t<END; tot=float(fl.sum())
    for o in his+hl+[stand]: o.hide_render=not show if o is not stand else False
    st.fill.data.energy=.075+.05*min(tot,20); st.moon.data.energy=1.45
    bolt.location=Vector(hc+R@np.array([0,-.02,.42])); bolt.data.energy=2600*bp+(0 if t<BOLT or t>=END else 46*(1+.6*n1(t*12,41))); bolt.hide_render=bolt.data.energy<1
    if show:
        act.at(t); X.put(); wsp=act.wind(t); HR.put(t,wsp); CP.put(t); e=act.eyes(t); X.M['eyes'].default_value=e*3.4; fw=B.R[I['head']]@np.array([0,-1.,0]); ey.location=Vector(HERO+B.R[I['head']]@np.array([0,-.245,2.018])+B.T[I['head']]); ey.data.energy=e*.09
        low.data.energy=.01+15*float(soft(8.72,9.03,t)*(1-soft(9.6,10.,t)))
        rim.data.energy=84+30*min(tot,25); rim2.data.energy=92+22*min(tot,25); key.data.energy=30+7*min(tot,20)+24*float(soft(CATCH,CATCH+.3,t))+40*float(soft(8.2,8.5,t)*(1-soft(9.55,10.,t)))
    k=gr[f]; pm.vertices.foreach_set('co',k[:,:3].ravel()); ra.data.foreach_set('value',k[:,3].copy()); pm.update(); po.data.update_tag()
    S.render.filepath=G+out+'/_x%d'%os.getpid(); bpy.ops.render.render(write_still=False); print(f,round(time.time()-t1,1),flush=True)

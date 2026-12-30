
# anim.py mode outdir [f0 f1]  -- resumable: existing frames are skipped
import sys,time,os; from scene import *
mode,od=sys.argv[1:3]; os.makedirs(od,exist_ok=True); s=reset()
rng=lambda n:(range(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else range(n))
def loop(fs,pre='f'):
    for f in fs:
        p=f'{od}/{pre}{f:03d}.png'
        if os.path.exists(p): continue
        s.frame_set(f); s.render.filepath=p; t=time.time(); bpy.ops.render.render(write_still=True); print(pre,f,round(time.time()-t,1),flush=True)
bez=mode in('macA','macB'); bal,hs=build_all(bez); studio(''); keylight()
if mode in('test','idle'):
    for f in range(-1,63): pose(f,bal,hs)
    cam=camera(); 
    if mode=='test': render_settings(100,3,False); s.cycles.use_denoising=True; crop_cam(cam,0,0,9.5,9.5,18); loop(list(range(0,61,1)))
    else: render_settings(100,26,True); s.cycles.adaptive_threshold=.035; crop_cam(cam,0,0,816/86,816/86,43); loop(rng(60))
elif mode=='rev':
    n=54; f=np.arange(-1,n+2); x=np.clip(f/n,0,1); sp=1+ (np.clip(x/.28,0,1)**2*(3-2*np.clip(x/.28,0,1)))*(1-np.clip((x-.55)/.45,0,1)**2*(3-2*np.clip((x-.55)/.45,0,1)))*4
    a=(sp-1).sum()/60; k=(3-n/60)/a*1.0; sp=1+(sp-1)*k; ph=np.cumsum(sp)/60; ph-=ph[1]; ph*=3/ph[n+1]; print('peak x',sp.max())
    mx=(sp-1)/(sp.max()-1)
    for i,fr in enumerate(f):
        m=float(mx[i]); col=tuple((1-m)*a_+m*b_ for a_,b_ in zip((.015,.20,1.0),(1.0,.115,.004)))
        pose(int(fr),bal,hs,gain=.6+.9*m,col=col,te=float(ph[i]),dur=1+.9*m)
    cam=camera(); render_settings(100,26,True); s.cycles.adaptive_threshold=.035; crop_cam(cam,0,-5.0,370/86,284/86,43); loop(rng(n))
elif mode in('macA','macB'):
    N_=40
    for f in range(-1,N_+2): pose(f*.5,bal,hs) if False else None
    # slow motion: half speed
    for f in range(-1,N_+2):
        pose(f,bal,hs,te=f/LOOP*.55,loops=.55,gain=.9)
    A=((5.0,-15.8,6.6),(3.0,-15.0,8.6),(.4,-4.7,-1.1),(-.2,-4.6,-1.1),30) if mode=='macA' else ((-7.0,-1.0,7.4),(-4.6,-2.0,9.0),(.2,5.3,-.5),(0,5.3,-.4),33)
    cam=camera(loc=A[0],target=A[2],fov=A[4],fstop=.6)
    for f in range(-1,N_+2):
        u=f/N_; u=u*u*(3-2*u)*.5+u*.5; lo=V(A[0]).lerp(V(A[1]),u); tg=V(A[2]).lerp(V(A[3]),u); cam.location=lo; cam.rotation_euler=(tg-lo).to_track_quat('-Z','Y').to_euler(); cam.data.dof.focus_distance=(tg-lo).length*.985
        cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f); cam.data.dof.keyframe_insert('focus_distance',frame=f)
    render_settings(100,15,True); s.cycles.adaptive_threshold=.045; s.render.resolution_x=720; s.render.resolution_y=900; s.view_settings.exposure=-.55; loop(rng(N_))

import sys,time; from scene import *
out=sys.argv[1]; res=int(sys.argv[2]); spp=int(sys.argv[3]); fr=int(sys.argv[4]) if len(sys.argv)>4 else 7; hands=len(sys.argv)>5 and sys.argv[5]=='h'
t0=time.time(); s=reset(); bal,hs=build_all(); studio(''); keylight(); camera()
if hands:
    h=empty('H'); h.rotation_euler=(0,0,math.radians(-(10+9/60)*30)); hand('hh',5.3,.95,1.05,1.75,1.0,h)
    m=empty('Mn'); m.rotation_euler=(0,0,math.radians(-9*6)); hand('mh',8.35,.80,.92,2.3,1.42,m); handcap(1.70)
pose(fr,bal,hs,key=False); render_settings(res,spp,False); s.render.filepath=out
print('build',time.time()-t0,'polys',sum(len(o.data.polygons) for o in s.objects if o.type=='MESH')); t0=time.time()
bpy.ops.render.render(write_still=True); print('render',time.time()-t0)

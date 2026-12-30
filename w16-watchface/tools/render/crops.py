# usage: crops.py spp frame hands name:cx,cy,half[,px] ...   (all crops rendered from one scene build)
import sys,time; from scene import *
spp=int(sys.argv[1]); fr=float(sys.argv[2]); hands=sys.argv[3]=='h'
s=reset(); bal,hs=build_all(); studio(''); keylight(); cam=camera()
if hands:
    h=empty('H'); h.rotation_euler=(0,0,math.radians(-(10+9/60)*30)); hand('hh',5.3,.95,1.05,1.75,1.0,h)
    m=empty('Mn'); m.rotation_euler=(0,0,math.radians(-9*6)); hand('mh',8.35,.80,.92,2.3,1.42,m); handcap(1.70)
pose(fr,bal,hs,key=False)
for a in sys.argv[4:]:
    n,q=a.split(':'); q=[float(x) for x in q.split(',')]; cx,cy,hf=q[:3]; px=int(q[3]) if len(q)>3 else 700
    render_settings(px,spp,False); f=10/hf
    cam.data.angle=2*math.atan(hf/62); cam.data.shift_x=cx/(2*hf); cam.data.shift_y=cy/(2*hf)
    s.render.filepath=f'out/{n}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print(n,round(time.time()-t,1),'s')

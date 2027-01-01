"""what every picture of the film shares: hammer, desert, sky, moon"""
import sys; sys.path.insert(0,__import__('os').environ['FILM']); import bl,bpy,hammer,sand,numpy as np,time,os
from mathutils import Euler,Matrix,Vector,Quaternion
G= __import__('os').environ['FILM']+'/'
LEAN=Matrix.Rotation(np.radians(-16),3,'X')@Matrix.Rotation(np.radians(23),3,'Y')@Matrix.Rotation(np.radians(13),3,'Z')@Matrix.Rotation(np.radians(180),3,'Y'); REST=Vector((-.035,.02,.212))-LEAN@Vector((0,0,hammer.HEAD)); RQ=LEAN.to_quaternion()
def sun(name,frm,power,col,angle): o=bl.light(name,'SUN',(0,0,0),power,col,angle); o.rotation_mode='QUATERNION'; o.rotation_quaternion=(-Vector(frm)).to_track_quat('-Z','Y'); return o
class Stage:
    def __init__(s,w=640,h=640,spp=32,N=360,near=900,hero=False):
        s.S=bl.start(w,h,spp); s.h,s.power=hammer.build(bl,bpy,N); s.fl=sand.world(bl,bpy,G+'w'); s.sand=sand.look(bl); s.X,s.Y,F=sand.patch(0,0,9,near,.9); s.near=bl.mesh('near',s.ground(0),F,None,s.sand); X,Y,F=sand.patch(0,20,260,420,40); Z=sand.ground(X,Y)-.12*np.exp(-(np.hypot(X,Y)/9)**8); bl.mesh('far',np.stack([X,Y,Z],-1).reshape(-1,3),F,None,s.sand)
        s.moon=sun('moon',(-.80,.42,.62),2.6,(.62,.78,1),.010); s.fill=sun('fill',(-.25,-.9,.75),.16,(.50,.68,1),1.2); s.S.world.cycles.sampling_method='NONE'
        s.h.location=REST; s.h.rotation_quaternion=RQ; s.cam=bl.camera((0,-1.7,.5),(0,0,.27),42)
        # light that comes out of the hammer
        s.glow=bl.light('glow','POINT',(0,-.2,.3),0,(.42,.66,1),.06)
    def ground(s,up): return np.stack([s.X,s.Y,sand.height(s.X,s.Y,up)],-1).reshape(-1,3)

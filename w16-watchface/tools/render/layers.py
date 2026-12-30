
import sys,time; from scene import *
PPU=43; mode=sys.argv[1]
s=reset()
def go(p,trans=False,spp=48,ppu=PPU,cx=0,cy=0,hx=10,hy=10,mb=False):
    render_settings(100,spp,mb,trans); crop_cam(cam,cx,cy,hx,hy,ppu); s.render.filepath='out/'+p+'.png'; t=time.time(); bpy.ops.render.render(write_still=True); print(p,round(time.time()-t,1),'s')
if mode=='sprites':
    materials(); studio(''); k=keylight(); cam=camera(); build_bezel(); go('L_bezel',True,64)
    for o in list(s.objects):
        if o.type in('MESH','EMPTY'): bpy.data.objects.remove(o)
    hand('hh',5.3,.95,1.05,1.75,1.0); go('L_hour',True,64,ppu=PPU*2)
    for o in list(s.objects):
        if o.type=='MESH': bpy.data.objects.remove(o)
    hand('mh',8.35,.80,.92,2.3,1.0); go('L_min',True,64,ppu=PPU*2)
    for o in list(s.objects):
        if o.type=='MESH': bpy.data.objects.remove(o)
    handcap(1.0); go('L_cap',True,64,ppu=PPU*2,hx=1,hy=1)
    for o in list(s.objects):
        if o.type=='MESH': bpy.data.objects.remove(o)
    nd=unary_union([Polygon([(-.11,-.38),(.11,-.38),(.045,1.24),(-.045,1.24)]),disc(.16)]); extrude('nd',nd,.9,1.0,(M['bluepol'],M['bluepol'],M['bluepol']),ch=.03); lathe('ndc',[(0,1.06),(.07,1.06),(.10,1.0)],[M['pol']],seg=24)
    go('L_needle',True,64,ppu=PPU*3,hx=1.4,hy=1.4)
elif mode=='case':
    materials(); studio(''); keylight(); cam=camera(); build_case(); cam.location.z=90
    render_settings(100,64,False); r=s.render; r.resolution_x=1080; r.resolution_y=1350
    m=1350/2/PPU; cam.data.angle=2*math.atan(m/90); s.render.filepath='out/L_case.png'; bpy.ops.render.render(write_still=True)
elif mode=='mv':   # single movement test
    bal,hs=build_all(False); studio(''); keylight(); cam=camera(); pose(float(sys.argv[2]),bal,hs,key=False); go('mvtest',False,32,hx=9.5,hy=9.5)
elif mode=='macro':
    bal,hs=build_all(True); studio(''); keylight(); pose(7,bal,hs,key=False)
    for n,loc,tg,fov,fs in (('mA',(4.2,-15.5,7.5),(.1,-4.9,-1.0),30,.55),('mB',(-6.0,-1.5,8.2),(.1,5.3,-.5),34,.6)):
        cam=camera(loc=loc,target=tg,fov=fov,fstop=fs); render_settings(100,20,False); s.render.resolution_x=720; s.render.resolution_y=900; s.render.filepath=f'out/{n}.png'; t=time.time(); bpy.ops.render.render(write_still=True); print(n,round(time.time()-t,1),'s')

elif mode=='aod':
    bal,hs=build_all(True); studio('',k=.022); cam=camera(); pose(20,bal,hs,key=False,gain=.35)
    for o in list(s.objects):
        if o.type=='LIGHT': bpy.data.objects.remove(o)
    go('L_aod',False,64)
elif mode=='date':
    materials(); studio(''); keylight(); cam=camera()
    a=fillet(box(-1.36,-8.76,1.36,-7.96),out=.12); b=fillet(box(-1.24,-8.66,1.24,-8.06),out=.08)
    extrude('df',a.difference(b),.1,.30,(M['steelc'],M['pol'],M['pol']),ch=.055); extrude('dw',a.buffer(-.04),.1,.16,(M['slot'],)*3,ch=.004)
    for sx in(-1,1): pass
    go('L_date',True,64)

elif mode=='needle':
    materials(); studio(''); keylight(); cam=camera()
    for k in('bluepol',): pass
    nm=metal('nb',(.06,.34,1.0),.3)
    nd=unary_union([Polygon([(-.11,-.38),(.11,-.38),(.045,1.24),(-.045,1.24)]),disc(.20)]); extrude('nd',nd,.9,1.0,(nm,nm,nm),ch=.03); lathe('ndc',[(0,1.06),(.08,1.06),(.12,1.0)],[M['pol']],seg=24)
    go('L_needle',True,64,ppu=PPU*3,hx=1.4,hy=1.4)

elif mode=='bezel':
    materials(); studio(''); keylight(); cam=camera(); build_bezel(); go('L_bezel',True,64)

"""the night desert: heights of the sand, its look, and the sky"""
import numpy as np; from noise import *
WIND=np.array([.94,.34]); HERO=np.array([3.5,27.,0.])
def ripples(x,y):
    u=x*WIND[0]+y*WIND[1]; v=-x*WIND[1]+y*WIND[0]; w=u+.055*fbm(x*2.3,y*2.3,0.,3,21)+.020*fbm(u*5,v*2.1,0.,3,22); p=(w/.066)%1; sh=np.where(p<.66,soft(0,.66,p)**1.15,1-soft(.66,1,p)); amp=.5+.5*soft(-.45,.35,fbm(x*.9,y*.9,0.,3,23)); return (sh-.5)*.0088*amp
def dunes(x,y):
    a=1.9*fbm(x*.030+4,y*.045+2,0.,3,31)+.35*fbm(x*.13,y*.11,0.,3,32)+.05*fbm(x*.7,y*.7,0.,3,33); r=np.hypot(x,y); return a*soft(1.2,16,r)
def ridge(x,y):
    """the crest on which he stands"""
    d=np.hypot((x-HERO[0])/9,(y-HERO[1])/5.5); return 2.3*np.exp(-d*d)
def ground(x,y): return dunes(x,y)+ridge(x,y)
def mound(x,y,up=0.):
    """the bump round the hammer; up: 0 as the wind left it, 1 after the hammer is out"""
    r=np.hypot(x+.02,(y-.02)*1.12); m=.150*np.exp(-(r/.40)**2)+.035*np.exp(-(r/.85)**2); tail=.055*np.exp(-((y+.10*x-.03)/.17)**2)*soft(-.05,.25,x)*np.exp(-np.clip(x,0,9)/.7); pile=.030*np.exp(-((x+.19)**2/.020+(y+.13)**2/.010))+.040*np.exp(-((x-.17)**2/.014+(y+.11)**2/.009))+.018*fbm(x*9,y*9,0.,3,44)*np.exp(-(r/.33)**2)
    hole=-.20*np.exp(-(r/.21)**2)+.050*np.exp(-((r-.33)/.085)**2)*(1+.35*fbm(x*7,y*7,0.,3,41)); return (m+tail+pile)*(1-.55*up)+hole*up
def height(x,y,up=0.): 
    r=np.hypot(x,y); calm=1-.65*np.exp(-(r/.30)**2); calm=calm*(1-.8*up*np.exp(-(r/.45)**2)); return ground(x,y)+mound(x,y,up)+ripples(x,y)*calm+.0022*fbm(x*21,y*21,0.,4,42)*(1+1.5*np.exp(-(r/.4)**2))
def patch(cx,cy,half,n,fine):
    """a net of points that is fine in the middle"""
    t=np.linspace(-1,1,n); g=np.sign(t)*(fine*np.abs(t)+(half-fine)*np.abs(t)**3.2); X,Y=np.meshgrid(cx+g,cy+g,indexing='ij'); i=np.arange(n*n).reshape(n,n); return X,Y,np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
def look(bl,name='sand'):
    m,t=bl.material(name); ge=t.add('NewGeometry').outputs[0]; grain=t.add('TexWhiteNoise',{'noise_dimensions':'3D'}); sn=t.add('VectorMath',{'operation':'SNAP'}); t.set(sn,0,ge); sn.inputs[1].default_value=(.0011,)*3; t.set(grain,0,sn); f=t.add('TexNoise',Vector=ge,Scale=420.,Detail=3.,Roughness=.7); b=t.add('TexNoise',Vector=ge,Scale=3.2,Detail=5.,Roughness=.6); dark=t.add('TexNoise',Vector=ge,Scale=55.,Detail=4.,Roughness=.65)
    c=t.ramp(grain.outputs[0],(0,(.20,.145,.095)),(.5,(.42,.315,.215)),(.93,(.55,.43,.31)),(1,(.80,.72,.62))); c=t.mix(t.range(b.outputs[0],.35,.7,0,.35),c,(.26,.185,.12)); c=t.mix(t.range(dark.outputs[0],.5,.75,0,.35),c,(.14,.10,.07)); h=t.math('ADD',f.outputs[0],t.math('MULTIPLY',grain.outputs[0],.55)); bu=t.add('Bump',Strength=.55,Distance=.0016,Height=h)
    gl=t.range(grain.outputs[0],.985,1.,0,1); t.out(t.add('BsdfPrincipled',Base_Color=c,Roughness=t.math('MULTIPLY_ADD',gl,-.65,.92),Normal=bu.outputs[0],Specular_IOR_Level=t.math('MULTIPLY_ADD',gl,.6,.25))); return m
def sky(w=4096,seed=5):
    """stars with a thin band of the galaxy, and a storm along the horizon with three places where it can light up. Arrays w/2 x w, top row first."""
    h=w//2; el=(np.pi/2-(np.arange(h)+.5)/h*np.pi)[:,None]*np.ones((1,w)); az=((np.arange(w)+.5)/w*2*np.pi-np.pi)[None]*np.ones((h,1)); rs=np.random.RandomState(seed); X=np.cos(el)*np.sin(az); Y=np.cos(el)*np.cos(az); Z=np.sin(el)
    base=np.stack([.0016+.0030*np.exp(-np.clip(el,0,2)/.25),.0030+.0062*np.exp(-np.clip(el,0,2)/.25),.0068+.0125*np.exp(-np.clip(el,0,2)/.27)],-1); g=np.array([.45,.35,.82]); g/=np.linalg.norm(g); d=X*g[0]+Y*g[1]+Z*g[2]; neb=fbm(X*4+Z*3,Y*4-Z*2,0.,6,51); band=np.exp(-(d/.16)**2)*(.35+.9*soft(-.3,.5,neb)); lane=soft(.05,.35,fbm(X*6,Y*6+Z*6,0.,6,52))*np.exp(-(d/.07)**2); base+=(band*(1-.75*lane))[...,None]*np.array([.0065,.0072,.0102])
    S=np.zeros((h,w,3)); n=9000; zz=rs.uniform(-.02,1,n); pick=rs.uniform(0,1,n); row=((np.pi/2-np.arcsin(np.clip(zz,-1,1)))/np.pi*h).astype(int)%h; col=rs.randint(0,w,n); mag=.012*(pick+.004)**-.72; tint=np.stack([1+.25*rs.randn(n)*.6,np.ones(n),1.1+.25*rs.randn(n)*.6],1); np.add.at(S,(row,col),mag[:,None]*tint)
    from scipy.ndimage import gaussian_filter as G; S=np.stack([G(S[...,k],.75)+.05*G(S[...,k],2.2) for k in range(3)],-1)*2.2
    # the storm: heaps of cloud, high in the middle, lit from inside
    import storm; R=storm.storm(h,w); T=R[...,0:1]; fl=R[...,2:]; moon=R[...,1:2]*np.array([.0085,.0128,.0200])
    return (base+S)*T+moon,fl,1-R[...,0]
def world(bl,bpy,path):
    import os
    t=bl.Tree(bl.S.world.node_tree); bl.S.world.node_tree.nodes.clear()
    if not os.path.exists(path+'_sky.npy'): a,b,c=sky(); np.save(path+'_sky.npy',a.astype(np.float32)); np.save(path+'_flash.npy',b.astype(np.float32))
    im=[]
    for n in ('_sky','_flash'): a=np.load(path+n+'.npy')[::-1]; a=np.roll(a,-a.shape[1]//4,1); i=bpy.data.images.new(n,a.shape[1],a.shape[0],float_buffer=True); i.colorspace_settings.name='Non-Color'; i.pixels.foreach_set(np.dstack([a,np.ones(a.shape[:2],np.float32)]).ravel()); im.append(i)
    co=t.add('TexCoord').outputs[0]; n=[t.add('TexEnvironment',{'image':i}) for i in im]; [t.set(q,0,co) for q in n]; sp=t.add('SeparateColor'); t.set(sp,0,n[1].outputs[0]); v=[]; tot=0
    for k in range(3): q=t.add('Value'); q.name='flash%d'%k; v.append(q.outputs[0]); m=t.math('MULTIPLY',sp.outputs[k],q.outputs[0]); tot=m if k==0 else t.math('ADD',tot,m)
    c=t.mix(1.,n[0].outputs[0],t.mix(1.,(.50,.70,1.),t.add('CombineColor',Red=tot,Green=tot,Blue=tot),'MULTIPLY'),'ADD'); bg=t.add('ShaderNodeBackground',Color=c,Strength=1.); o=t.add('OutputWorld'); t.set(o,0,bg); return v

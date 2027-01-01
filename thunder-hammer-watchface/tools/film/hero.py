"""puts him on the stage: skin, armour, and the way both move with a pose"""
import pickle,numpy as np,pose,mhp; from pose import B,I,U; G= __import__('os').environ['FILM']+'/'; T=mhp.A+'textures/'
def mats(bl):
    M={}
    def base(name): m,t=bl.material(name); at=lambda n:t.add('Attribute',{'attribute_name':n}).outputs[2]; co=t.add('Attribute',{'attribute_name':'rest'}).outputs[1]; M[name]=m; return t,at,co
    def steel(name,dark,bright,rim=(.55,.57,.60)):
        t,at,co=base(name); big=t.add('TexNoise',Vector=co,Scale=11.,Detail=7.,Roughness=.62); w=t.math('ADD',at('worn'),t.math('MULTIPLY_ADD',big.outputs[0],.5,-.27),clamp=True); c=t.mix(w,dark,bright); c=t.mix(t.math('MULTIPLY',at('hollow'),.9),c,(.010,.010,.012)); ro=t.math('ADD',t.math('MULTIPLY_ADD',big.outputs[0],.34,.18),t.math('MULTIPLY',at('hollow'),.25)); return t,at,co,c,ro
    t,at,co,c,ro=steel('steel',(.17,.18,.20),(.60,.62,.65)); gl=t.add('Value'); gl.name='power'; t.out(t.add('BsdfPrincipled',Base_Color=c,Metallic=1.,Roughness=ro))
    t,at,co,c,ro=steel('bluesteel',(.020,.055,.115),(.20,.34,.50)); t.out(t.add('BsdfPrincipled',Base_Color=c,Metallic=.85,Roughness=t.math('ADD',ro,.06)))
    def hide(t,at,co,a,b): n=t.add('TexNoise',Vector=co,Scale=45.,Detail=6.,Roughness=.65); v=t.add('TexVoronoi',Vector=co,Scale=330.); c=t.mix(t.math('ADD',t.math('MULTIPLY',at('worn'),.75),t.math('MULTIPLY_ADD',n.outputs[0],.6,-.28),clamp=True),a,b); c=t.mix(t.math('MULTIPLY',at('hollow'),.85),c,(.004,.004,.004)); bu=t.add('Bump',Strength=.35,Distance=.0008,Height=t.math('ADD',n.outputs[0],t.math('MULTIPLY',v.outputs[0],.5))); return c,t.math('MULTIPLY_ADD',n.outputs[0],-.30,.66),bu.outputs[0]
    for name,a,b in (('leather',(.040,.019,.011),(.20,.105,.058)),('boots',(.022,.014,.010),(.09,.055,.035))): t,at,co=base(name); c,r,nb=hide(t,at,co,a,b); st=t.math('LESS_THAN',at('rune'),-.5); t.out(t.add('BsdfPrincipled',Base_Color=t.mix(st,c,(.52,.54,.57)),Metallic=st,Roughness=r,Normal=nb))
    for name,a,b in (('armour',(.0075,.0200,.0480),(.045,.095,.165)),('mixed',(.018,.016,.020),(.085,.062,.048))):
        t,at,co,c,ro=steel(name,(.20,.215,.235),(.66,.68,.71)); c2,r2,nb=hide(t,at,co,a,b); st=t.math('LESS_THAN',at('rune'),-.5); t.out(t.add('BsdfPrincipled',Base_Color=t.mix(st,c,c2),Metallic=t.math('SUBTRACT',1,t.math('MULTIPLY',st,.85)),Roughness=t.math('ADD',t.math('MULTIPLY',st,.14),ro),Normal=nb,Specular_IOR_Level=.6))
    for name,a,b in (('wool',(.0060,.0105,.0200),(.020,.030,.050)),('wrap',(.030,.022,.017),(.11,.085,.065))): t,at,co=base(name); n=t.add('TexNoise',Vector=co,Scale=420.,Detail=2.); n2=t.add('TexNoise',Vector=co,Scale=16.,Detail=5.); c=t.mix(t.math('ADD',at('worn'),t.math('MULTIPLY',n2.outputs[0],.4),clamp=True),a,b); c=t.mix(t.math('MULTIPLY',at('hollow'),.8),c,(.003,.003,.003)); t.out(t.add('BsdfPrincipled',Base_Color=c,Roughness=.9,Sheen_Weight=.25,Normal=t.add('Bump',Strength=.5,Distance=.0012,Height=n.outputs[0]).outputs[0]))
    t,at,co=base('skin'); uv=t.add('UVMap').outputs[0]; im=t.image(T+'skin_young_caucasian_male.jpg',vec=uv); mi=t.image(T+'skin_middleage_caucasian_male.jpg',vec=uv); ol=t.image(T+'skin_old_caucasian_male.jpg',True,vec=uv); red=at('red'); vein=at('vein')
    n=t.add('TexNoise',Vector=co,Scale=210.,Detail=6.,Roughness=.66); n2=t.add('TexNoise',Vector=co,Scale=8.,Detail=6.,Roughness=.6); n3=t.add('TexNoise',Vector=co,Scale=48.,Detail=5.,Roughness=.62); po=t.add('TexVoronoi',{'feature':'F1'},Vector=co,Scale=640.); po2=t.add('TexVoronoi',{'feature':'DISTANCE_TO_EDGE'},Vector=co,Scale=420.)
    c=t.mix(.5,im.outputs[0],mi.outputs[0]); c=t.mix(.55,c,(.60,.37,.255),'MULTIPLY'); c=t.mix(t.range(n2.outputs[0],.42,.72,0,.45),c,(.235,.120,.075)); c=t.mix(t.math('MULTIPLY',red,.48),c,(.46,.125,.085)); c=t.mix(t.range(n3.outputs[0],.52,.74,0,.30),c,(.17,.080,.050)); c=t.mix(t.math('MULTIPLY',vein,.30),c,(.145,.120,.135)); c=t.mix(t.range(po.outputs[0],0,.34,.30,0),c,(.14,.065,.045)); dust=t.add('TexNoise',Vector=co,Scale=5.5,Detail=9.,Roughness=.72); c=t.mix(t.range(dust.outputs[0],.56,.70,0,.42),c,(.155,.110,.080))
    oil=t.range(n2.outputs[0],.35,.65,.30,.50); ro=t.math('ADD',oil,t.math('MULTIPLY_ADD',n.outputs[0],.24,-.10)); ro=t.math('ADD',ro,t.range(dust.outputs[0],.56,.70,0,.18)); hh=t.math('ADD',t.math('MULTIPLY',n.outputs[0],.9),t.math('MULTIPLY',t.range(po.outputs[0],0,.5),.85)); hh=t.math('ADD',hh,t.math('MULTIPLY',t.range(po2.outputs[0],0,.12),.35)); b1=t.add('Bump',Strength=.85,Distance=.00055,Height=hh); sp=t.add('SeparateColor'); t.set(sp,0,ol.outputs[0]); b2=t.add('Bump',Strength=.95,Distance=.0026,Height=sp.outputs[1],Normal=b1.outputs[0])
    t.out(t.add('BsdfPrincipled',Base_Color=c,Roughness=ro,Subsurface_Weight=.13,Subsurface_Radius=(.0105,.0042,.0022),Subsurface_Scale=1.,Specular_IOR_Level=.46,Normal=b2.outputs[0]))
    # his eyes: an iris of rays burns brightest, then the whole eye shines
    t,at,co=base('eye'); uv=t.add('UVMap').outputs[0]; im=t.image(T+'eyes_ice.png',vec=uv); v=t.add('Value'); v.name='eyes'; w=t.mix(.25,im.outputs[0],(.75,.62,.58),'MULTIPLY'); ro_=at('iris'); ray=t.add('TexNoise',Vector=co,Scale=900.,Detail=3.); sh=t.add('BsdfPrincipled',Base_Color=w,Roughness=.22); glow=t.ramp(ro_,(0,(.75,.90,1.)),(.16,(.80,.93,1.)),(.30,(.10,.30,.95)),(.46,(.45,.75,1.)),(.55,(.05,.16,.55)),(.62,(.16,.40,1.)),(1,(.07,.22,.80))); t.set(sh,'Emission Color',t.mix(.45,glow,ray.outputs[0],'MULTIPLY')); t.set(sh,'Emission Strength',v.outputs[0]); cl=t.add('BsdfTransparent'); gl=t.add('BsdfGlossy',Roughness=.03); fr=t.add('Fresnel',IOR=1.38); m1=t.add('MixShader'); t.set(m1,0,fr); t.set(m1,1,cl); t.set(m1,2,gl); m2=t.add('MixShader'); t.set(m2,0,im.outputs[1]); t.set(m2,1,m1); t.set(m2,2,sh); t.out(m2); M['eyes']=v.outputs[0]
    return M
class Hero:
    def __init__(s,bl,bpy):
        s.bl,s.bpy=bl,bpy; s.M=mats(bl); s.P=pickle.load(open(G+'cache_wear.pkl','rb')); s.o={}
        for n,(V,F,A,stuff,W) in s.P.items():  # boots and the rest
            pass
            o=bl.mesh(n,V,F,None,s.M[stuff]); s.o[n]=o; s.rest(o,V)
            for i,k in enumerate(('hollow','worn','rune')): a=o.data.attributes.new(k,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(A[:,i],np.float32))
        # the skin that is seen: head, neck, arms, hands, from skin.py
        import skin; s.SK=pickle.load(open(G+'cache_skin.pkl','rb')); s.place=skin.Skin.place; s.sk=[]
        for p in s.SK:
            o=bl.mesh('skin_'+p['name'],p['rest'],p['F'],p['uv'],s.M['skin']); s.sk.append(o); s.rest(o,p['rest'])
            for i,k in enumerate(('vein','red')): a=o.data.attributes.new(k,'FLOAT','POINT'); a.data.foreach_set('value',p['A'][:,i].astype(np.float32))
        m,a=mhp.load('proxies/eyes_high-poly.pack'); r=a['refs'].reshape(-1,3); w=a['weights'].reshape(-1,3); off=a['offsets'].reshape(-1,3) if 'offsets' in a else 0
        fa=[x for x in a if 'ace' in x]; s.eyeinfo={x:(y.shape,y.dtype.str) for x,y in a.items()}; s.er,s.ew=r,w; sc=[abs(B.rest[i,j]-B.rest[k,j])*10/d for (i,k,d),j in zip(m['scale'],(0,2,1))]; off=np.asarray(off,float); s.eoff=np.stack([off[:,0]*sc[0],-off[:,2]*sc[2],off[:,1]*sc[1]],1)/10 if off.ndim==2 else 0
        F=a['faceVerts'].reshape(-1,4); FU=a['faceUVs'].reshape(-1,4); UV=a['uvs'].reshape(-1,2); s.erest=(B.rest[r]*w[...,None]).sum(1)+s.eoff; s.eye=bl.mesh('eyes',s.erest,F,UV[FU],s.M['eye']); s.rest(s.eye,s.erest); q=s.erest.copy(); q[:,0]=np.abs(q[:,0]); d=q-B.head[I['eye.L']]; a_=U(B.tail[I['eye.L']]-B.head[I['eye.L']]); ang=np.degrees(np.arccos(np.clip((d@a_)/np.linalg.norm(d,axis=1),-1,1))); a=s.eye.data.attributes.new('iris','FLOAT','POINT'); a.data.foreach_set('value',np.clip(ang/50,0,1).astype(np.float32)); print('eye',np.linalg.norm(d,axis=1).min().round(4),np.linalg.norm(d,axis=1).max().round(4),ang.min().round(1)); s.eW=np.einsum('vk,vkb->vb',w,B.W[r]); s.eW/=s.eW.sum(1,keepdims=True)
        s.W={n:(v[0],v[4]) for n,v in s.P.items()}
    def rest(s,o,V): a=o.data.attributes.new('rest','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.asarray(V,np.float32).ravel())
    def put(s):
        """everything to where the bones of B are now"""
        mv=s.bl.move; c=B.skin()[:13380]; [mv(o,s.place(None,c,p)) for o,p in zip(s.sk,s.SK)]; mv(s.eye,B.skin(s.erest,s.eW))
        for n,(V,W) in s.W.items():
            i,w=W; M=np.concatenate([B.R.reshape(len(B.R),9),B.T],1).astype(np.float32); A=np.einsum('vk,vkm->vm',w,M[i]); mv(s.o[n],np.einsum('vij,vj->vi',A[:,:9].reshape(-1,3,3),V)+A[:,9:])

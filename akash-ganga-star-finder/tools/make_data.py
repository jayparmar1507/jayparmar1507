"""Builds the star finder's assets: galaxy picture, planet maps, land, letters, star tables and the list of things to find.
Run from the galaxy render folder:  python make_data.py PROJECT_DIR STELLARIUM_DIR"""
import sys,os,json,math,struct,re,numpy as np,cv2; sys.path[:0]=[os.getcwd(),'../sky2']; from PIL import Image,ImageDraw,ImageFont; from gsky import eqv,AG,bvc,gv
A=sys.argv[1]; ST=sys.argv[2]; O=f'{A}/assets'; D='../data/sky/package/data/'; J=lambda f:json.load(open(D+f))
jpg=lambda n,a,q:Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f'{O}/{n}.jpg',quality=q,subsampling=0,optimize=True)
def venus():
    """Venus as the eye meets it: cream cloud tops drawn out into the great sideways V by its fast winds"""
    from planet import noise; n,m=1024,512; X,Y=np.meshgrid(np.arange(n,dtype=np.float32),np.arange(m,dtype=np.float32)); la=(Y/m-.5)*2; a=noise(n,m,5,6,17,.62,4.5)*.75+noise(n,m,14,5,29,.6,7.)*.45; sh=-150*np.abs(la)**1.25*2+22*noise(n,m,4,3,41,.6,1.5); a=cv2.remap(np.hstack([a,a,a]),X+n+sh.astype(np.float32),Y+7*noise(n,m,6,3,53,.6,1.),cv2.INTER_CUBIC); v=np.clip(.5+a*.20,0,1)[...,None]; c=np.array([.80,.64,.40],np.float32)*(1-v)+np.array([1.,.94,.78],np.float32)*v; jpg('venus',c*(1-.10*np.abs(la)[...,None]**3),92)
only=sys.argv[3:]; do=lambda k:not only or k in only
if do('maps'):
    g=np.load('gmap.npy').astype(np.float32); g=cv2.resize(g,(3072,1536),interpolation=cv2.INTER_AREA); jpg('galaxy',(np.clip(g,0,2.2)/2.2)**(1/2.4),93)      # linear light, top = north galactic pole, middle = galactic centre
    t='dl/E/package/src/assets/textures/'; r=lambda f,n:cv2.resize(cv2.imread(t+f+'.jpg')[...,::-1].astype(np.float32)/255,(n,n//2),interpolation=cv2.INTER_AREA); us=lambda a,k,s:np.clip(a+k*(a-cv2.GaussianBlur(a,(0,0),s)),0,1)
    jpg('jupiter',us(r('jupiter-2k',1536),.6,1.6),90); s=r('saturn-2k',1024); jpg('saturn',np.clip(s+.8*(s-cv2.blur(s,(1,15))),0,1),90); jpg('mars',us(r('mars-2k',1024),.6,1.4),90); jpg('moon',us(r('moon-lroc-2k',1536),.45,1.4),90); jpg('mercury',us(r('mercury-2k',512),.4,1.2),90); venus(); jpg('uranus',r('uranus-2k',256),90); jpg('neptune',r('neptune-2k',512),90)
    q=np.load('../sky2/cu/ring.npy').astype(np.float32); n=1024; q=cv2.resize(q[None],(n,1),interpolation=cv2.INTER_AREA)[0]; Image.fromarray((np.clip(np.dstack([q[None,:,:3]**(1/2.2),q[None,:,3:]]),0,1)*255).astype(np.uint8).repeat(4,0)).save(f'{O}/ring.png')
    p=np.load('../sky2/out/pano_night.npy').astype(np.float32); print('land',p.shape,p[...,3].mean(1)[::25].round(2)); p=p[:600]; c=cv2.resize(p[...,:3],(3072,512),interpolation=cv2.INTER_AREA); a=cv2.resize(p[...,3],(3072,512),interpolation=cv2.INTER_AREA); m=c.mean(-1,keepdims=True); c=(m+(c-m)*.45)*np.array([.92,.96,1.06],np.float32); Image.fromarray((np.clip(np.dstack([np.clip(c*2.2,0,1)**(1/2.2),a]),0,1)*255+.5).astype(np.uint8)).save(f'{O}/land.png',optimize=True)
CON={'And':'Andromeda','Aql':'Aquila','Aqr':'Aquarius','Ara':'Ara','Ari':'Aries','Aur':'Auriga','Boo':'Boötes','CMa':'Canis Major','CMi':'Canis Minor','CVn':'Canes Venatici','Cap':'Capricornus','Car':'Carina','Cas':'Cassiopeia','Cen':'Centaurus','Cep':'Cepheus','Cet':'Cetus','Cnc':'Cancer','Col':'Columba','CrA':'Corona Australis','CrB':'Corona Borealis','Cru':'Southern Cross','Crv':'Corvus','Crt':'Crater','Cyg':'Cygnus','Del':'Delphinus','Dra':'Draco','Eri':'Eridanus','Gem':'Gemini','Gru':'Grus','Her':'Hercules','Hya':'Hydra','Hyi':'Hydrus','Ind':'Indus','Leo':'Leo','Lep':'Lepus','Lib':'Libra','Lup':'Lupus','Lyr':'Lyra','Mus':'Musca','Oph':'Ophiuchus','Ori':'Orion','Pav':'Pavo','Peg':'Pegasus','Per':'Perseus','Phe':'Phoenix','PsA':'Piscis Austrinus','Psc':'Pisces','Pup':'Puppis','Sco':'Scorpius','Ser':'Serpens','Sge':'Sagitta','Sgr':'Sagittarius','Tau':'Taurus','TrA':'Triangulum Australe','Tri':'Triangulum','Tuc':'Tucana','UMa':'Ursa Major','UMi':'Ursa Minor','Vel':'Vela','Vir':'Virgo','Vol':'Volans','Lac':'Lacerta','Lyn':'Lynx','Mon':'Monoceros','Aps':'Apus','Cir':'Circinus','Dor':'Dorado','For':'Fornax','Pic':'Pictor','Ret':'Reticulum','Scl':'Sculptor','Tel':'Telescopium','Vul':'Vulpecula','Sct':'Scutum','Equ':'Equuleus','LMi':'Leo Minor','Com':'Coma Berenices','Cam':'Camelopardalis','Sex':'Sextans','Ant':'Antlia','Pyx':'Pyxis','Cha':'Chamaeleon','Hor':'Horologium','Nor':'Norma','Mic':'Microscopium','Men':'Mensa','Oct':'Octans','Cae':'Caelum'}
# traditional Indian names, by Hipparcos number (Stellarium's Indian sky culture, plus the junction stars of the nakshatras)
IND={11767:'Dhruva',21421:'Rohini',27989:'Ardra',49669:'Magha',65474:'Chitra',69673:'Swati',5737:'Revati',97649:'Shravana',24608:'Brahmahridaya',32349:'Lubdhaka',54061:'Kratu',53910:'Pulaha',58001:'Pulastya',59774:'Atri',62956:'Angiras',65378:'Vasishtha',67301:'Marichi',91262:'Abhijit',80763:'Jyeshtha',30438:'Agastya',25428:'Agni',37826:'Punarvasu',36850:'Punarvasu',17702:'Krittika',8903:'Ashvini',26207:'Mrigashira',42911:'Pushya',54872:'Purva Phalguni',57632:'Uttara Phalguni',60965:'Hasta',72622:'Vishakha',78401:'Anuradha',85927:'Mula',89931:'Purva Ashadha',92855:'Uttara Ashadha',113963:'Purva Bhadrapada',1067:'Uttara Bhadrapada',101769:'Dhanishta',13209:'Bharani'}
def catalogue():
    """parallax (0.01 mas) and spectral type from Stellarium's Hipparcos tables"""
    sp=open(f'{ST}/stars/default/stars_hip_sp_0v0_4.cat','rb').read().split(b'\n'); P={}
    for l,f in((0,'stars_0_0v0_8.cat'),(1,'stars_1_0v0_8.cat')):
        b=open(f'{ST}/stars/default/{f}','rb').read(); o=28+4*(20*4**l+1)
        for i in range(o,len(b)-27,28): h=int.from_bytes(b[i:i+3],'little')&0x1FFFF; s=struct.unpack_from('<H',b,i+14)[0]; P[h]=(struct.unpack_from('<i',b,i+24)[0]/100,sp[s].decode() if s<len(sp) else '')
    return P
if do('stars'):
    S=J('stars.6.json')['features']; NM=J('starnames.json'); P=catalogue(); print({k:P[k] for k in(32349,91262,80763,27989,69673)})
    ra,de=np.array([f['geometry']['coordinates'] for f in S],float).T; V=eqv(ra,de); M=np.array([f['properties']['mag'] for f in S]); BV=np.array([float(f['properties']['bv'] or .5) for f in S]); C=bvc(BV)
    r=np.random.default_rng(3); d=np.load('dens.npy').astype(float); h,w=d.shape; la=np.radians(90-(np.arange(h)+.5)/h*180); Q=((d/d.max())**.62+.016)*np.cos(la)[:,None]; n=26000; i=r.choice(h*w,n,p=(Q/Q.sum()).ravel()); y,x=i//w,i%w; l=180-(x+r.random(n))/w*360; b=90-(y+r.random(n))/h*180; m=6.3+2.6*r.random(n)**.6; FV=gv(l,b)@AG; FC=bvc(r.normal(.45,.42,n))
    o=np.argsort(M); V,M,C,BV=V[o],M[o],C[o],BV[o]; S=[S[k] for k in o]; a=np.concatenate([np.c_[V,M,C],np.c_[FV,m,FC]]).astype('<f4'); open(f'{O}/stars.bin','wb').write(struct.pack('<ii',len(V),len(a))+a.tobytes()); print('stars',len(V),'+ dust',n)
    L=[]
    for f in J('constellations.lines.json')['features']:
        for ln in f['geometry']['coordinates']:
            v=eqv(*np.array(ln)[:,:2].T.astype(float))
            for p,q in zip(v,v[1:]):
                k=max(1,math.ceil(math.degrees(math.acos(min(1,p@q)))/6)); z=[p+(q-p)*t/k for t in range(k+1)]; z=[u/np.linalg.norm(u) for u in z]; L+=[(f['id'],z[t],z[t+1],t==0,t==k-1) for t in range(k)]
    ids=sorted({x[0] for x in L}); open(f'{O}/lines.bin','wb').write(struct.pack('<i',len(L))+b''.join(np.r_[p,q,float(ids.index(c)),float(e0)+2*float(e1)].astype('<f4').tobytes() for c,p,q,e0,e1 in L)); print('lines',len(L),'figures',len(ids))
    RASHI=dict(Ari='Mesha',Tau='Vrishabha',Gem='Mithuna',Cnc='Karka',Leo='Simha',Vir='Kanya',Lib='Tula',Sco='Vrishchika',Sgr='Dhanu',Cap='Makara',Aqr='Kumbha',Psc='Meena',UMa='Saptarishi',Ori='Mriga')
    F=[]
    for n,c in enumerate(ids): z=np.mean([(p+q)/2 for k,p,q,_,_ in L if k==c],0); z=z/np.linalg.norm(z); F.append('\t'.join([CON[c],RASHI.get(c,''),*(f'{x:.5f}' for x in z)]))
    open(f'{O}/figures.tsv','w').write('\n'.join(F)+'\n')
    T=[]
    for k,f in enumerate(S):
        id_=f['id']; q=NM.get(str(id_),{}); mg=M[k]
        if not q.get('name') or (mg>3.55 and id_ not in IND): continue
        plx,sp=P.get(id_,(0,'')); ly=3261.56/plx if plx>.8 else 0; bv=BV[k]; am=mg+5-5*math.log10(ly/3.2616) if ly else 0; big=re.search(r'(Ia|Ib|II|III|IV|V)',sp); cl=big[1] if big else ''; giant='supergiant' if cl in('Ia','Ib') or (am<-4.6 and ly) else ('giant' if cl in('II','III') or (bv>.75 and am<2.2) else 'star'); hue='Blue-white' if re.match('A[01]',sp) else {'O':'Blue','B':'Blue-white','A':'White','F':'Yellow-white','G':'Yellow','K':'Orange','M':'Red'}.get(sp[:1]) or ('Blue-white' if bv<.0 else 'White' if bv<.3 else 'Yellow-white' if bv<.58 else 'Yellow' if bv<.81 else 'Orange' if bv<1.42 else 'Red'); ly_=round(ly,1) if ly<20 else round(ly) if ly<100 else round(ly/5)*5 if ly<400 else round(ly/10)*10 if ly<1000 else round(ly/100)*100
        T.append('\t'.join([q['name'].replace('Rigil Kentaurus','Alpha Centauri'),IND.get(id_,''),CON.get(q.get('c',''),''),str(ids.index(q['c']) if q.get('c') in ids else -1),*(f'{x:.6f}' for x in V[k]),f'{mg:.2f}',f'{bv:.2f}',f'{hue} {giant}',f'{ly_:g}']))
    open(f'{O}/targets.tsv','w').write('\n'.join(T)+'\n'); print('targets',len(T)); print('\n'.join(T[:14]))
if do('places'):
    o=[]                                                                                  # a starting position for every time zone, used until GPS answers
    for l in open('/usr/share/zoneinfo/zone.tab'):
        if l[0]=='#': continue
        c,p,z=l.rstrip('\n').split('\t')[:3]; m=re.match(r'([+-])(\d\d)(\d\d)(\d\d)?([+-])(\d\d\d)(\d\d)(\d\d)?$',p); v=lambda s,d,mi,se:(-1 if s=='-' else 1)*(int(d)+int(mi)/60+int(se or 0)/3600); o.append(f'{z}\t{v(*m.groups()[:4]):.2f}\t{v(*m.groups()[4:]):.2f}')
    o+=[f'{a}\t'+next(x for x in o if x.startswith(b+'\t')).split('\t',1)[1] for a,b in(('Asia/Calcutta','Asia/Kolkata'),('Asia/Saigon','Asia/Ho_Chi_Minh'),('Asia/Katmandu','Asia/Kathmandu'),('Asia/Rangoon','Asia/Yangon'))]; o=[x if not re.match('Asia/(Kolkata|Calcutta)\t',x) else x.split('\t')[0]+'\t22.50\t79.00' for x in o]; open(f'{O}/places.tsv','w').write('\n'.join(o)+'\n'); print('zones',len(o),[x for x in o if x.split('\t')[0] in('Asia/Calcutta','Asia/Kuala_Lumpur','America/Toronto')])
if do('letters'):
    # letters as distance fields: crisp at any size
    ch=''.join(chr(c) for c in range(32,127))+'·°–’—ö→'; out=[]; W=1024; im=np.zeros((512,W),np.uint8); x=y=2; rowh=0
    for fi,fn in enumerate(('geob','geo')):
        F=ImageFont.truetype(f'../sky2/fonts/{fn}.ttf',160)
        for c in ch:
            adv=F.getlength(c)/160; bb=F.getbbox(c,anchor='ls'); gw,gh=bb[2]-bb[0],bb[3]-bb[1]
            if gw<=0 or gh<=0: out.append(f'{fi}\t{ord(c)}\t{adv:.4f}\t0\t0\t0\t0\t0\t0'); continue
            p=24; G=Image.new('L',(gw+2*p,gh+2*p),0); ImageDraw.Draw(G).text((p-bb[0],p-bb[1]),c,font=F,fill=255,anchor='ls'); a=np.asarray(G)>127; d=cv2.distanceTransform(a.astype(np.uint8),cv2.DIST_L2,5)-cv2.distanceTransform((~a).astype(np.uint8),cv2.DIST_L2,5); s=4; ww,hh=math.ceil(d.shape[1]/s),math.ceil(d.shape[0]/s); d=np.pad(d,((0,hh*s-d.shape[0]),(0,ww*s-d.shape[1])),mode='edge'); d=cv2.resize(d,(ww,hh),interpolation=cv2.INTER_AREA); v=np.clip(128+d/p*127,0,255).astype(np.uint8)
            if x+ww+2>W: x=2; y+=rowh+2; rowh=0
            im[y:y+hh,x:x+ww]=v; out.append(f'{fi}\t{ord(c)}\t{adv:.4f}\t{x}\t{y}\t{ww}\t{hh}\t{(bb[0]-p)/160:.4f}\t{(bb[1]-p)/160:.4f}'); x+=ww+2; rowh=max(rowh,hh)
    im=im[:512]; Image.fromarray(im).save(f'{O}/letters.png',optimize=True); open(f'{O}/letters.tsv','w').write('\n'.join(out)+'\n'); print('letters used height',y+rowh)

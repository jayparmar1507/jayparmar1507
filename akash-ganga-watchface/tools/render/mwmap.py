from geo import *
WS,HS=3600,1800
def milky():
    n=2700; dm=-80.; P=lambda ra,de:(n/2+(90-de)/(90-dm)*n/2*np.sin(np.radians(ra)),n/2-(90-de)/(90-dm)*n/2*np.cos(np.radians(ra))); w=np.zeros((n,n),np.float32)
    for k,f in enumerate(J('mw.json')):
        for poly in f['geometry']['coordinates']:
            q=[np.clip(np.stack(P(*np.array(r,float).T),1),-3*n,4*n).round().astype(np.int32) for r in poly]; m=np.zeros((n,n),np.uint8); cv2.fillPoly(m,q,1); w+=cv2.GaussianBlur(m.astype(np.float32),(0,0),(13,15,20,27,30)[k])*(.10,.14,.18,.24,.30)[k]
    Y,X=np.mgrid[0:HS,0:WS].astype(np.float32); ra=(X+.5)/WS*360; de=90-(Y+.5)/HS*180; cov=np.ones((HS,WS),np.float32); px,py=P(ra,de); g=cv2.remap(w,px.astype(np.float32),py.astype(np.float32),cv2.INTER_LINEAR)
    a,d=np.radians(ra),np.radians(de); gp=(math.radians(192.859),math.radians(27.128)); sb=np.sin(d)*math.sin(gp[1])+np.cos(d)*math.cos(gp[1])*np.cos(a-gp[0]); b=np.degrees(np.arcsin(np.clip(sb,-1,1))); l=(122.932-np.degrees(np.arctan2(np.cos(d)*np.sin(a-gp[0]),np.sin(d)*math.cos(gp[1])-np.cos(d)*math.sin(gp[1])*np.cos(a-gp[0]))))%360; l=np.where(l>180,l-360,l)
    C3=[np.cos(np.radians(de))*np.cos(np.radians(ra)),np.cos(np.radians(de))*np.sin(np.radians(ra)),np.sin(np.radians(de))]     # noise on the sphere, so nothing breaks where the sheet closes
    def sph(o,c,s):
        n_=2048; t=[fb(n_,o,c,s+100*q,.68) for q in range(3)]; q=[cv2.remap(t[i],((C3[i-2]*.5+.5)*(n_-1)).astype(np.float32),((C3[i-1]*.5+.5)*(n_-1)).astype(np.float32),cv2.INTER_LINEAR) for i in range(3)]; w=[np.abs(C3[i])**4 for i in range(3)]; return sum(a*b for a,b in zip(q,w))/np.sqrt(sum(b*b for b in w))
    n1,n2,n3=sph(16,7,5),sph(30,6,55),sph(10,7,90)
    band=np.exp(-(b/11)**2)*(.30+.85*np.exp(-(l/62)**2)); g=.62*g+.42*band*(.5+.5*np.clip(g*2.2,0,1)); cl=np.clip(g*(1+.34*n1+.22*n2),0,2)
    rift=np.exp(-((b-1.5-3.2*n3-1.6*n2)/(2.4+1.2*np.clip(n1,-1,2)))**2)*ss(-75,-30,l)*(1-ss(70,105,l)); lanes=np.clip(1-np.abs(n2+.35*n1)/.42,0,1)**2*np.exp(-(b/8)**2); cl=cl*(1-.80*np.clip(rift,0,1))*(1-.55*lanes)
    core=np.clip(cl-.34,0,1)**1.35; im=(cl**1.45)[...,None]*np.array([.060,.078,.130],np.float32)*1.9+core[...,None]*np.array([.52,.36,.27],np.float32)*(.45+.75*np.exp(-(l/45)**2))[...,None]
    r=np.random.default_rng(9); k=900000; xi,yi=r.integers(0,WS,k),r.integers(0,HS,k); q=r.random(k)<np.clip(cl[yi,xi]*1.3,.012,1); u=np.zeros((HS,WS),np.float32); np.add.at(u,(yi[q],xi[q]),r.random(q.sum())**7*2.6); return np.dstack([(im+cv2.GaussianBlur(u,(0,0),1.25)[...,None]*np.array([.80,.88,1.],np.float32))*cov[...,None],cov])

if __name__=='__main__':
    # the polar chart covers the sky down to -80; near the south pole there is nothing bright to lose
    o=milky()[...,:3]; np.save('out/mwmap.npy',o.astype(np.float16)); print(o.shape,o.max())

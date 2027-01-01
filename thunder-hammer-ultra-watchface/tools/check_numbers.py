"""Looks for a box round the small numbers while the film runs: along the border of their place the face may not step more than the untouched film does.
usage: check_numbers.py WORK   (the same folder that make_art.py uses)"""
import os,sys; T=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T); import render_check as r; WORK=sys.argv[1]; sys.argv=['make_art.py',WORK,'nothing']; exec(compile(open(f'{T}/make_art.py').read(),f'{T}/make_art.py','exec'))
y,x=np.mgrid[0:N,0:N]+.5; X,Y=(x-240)/240,(y-240)/240; lum=lambda i:i@np.array([.2126,.7152,.0722])*255; G7=Grid(720); P=plan(); at=[round((f-173)/48*1000)+24 for f in P]; bad=0
far=np.maximum(np.abs(X)-PW,np.abs(Y-PY)-PH); gy,gx=np.nonzero(np.abs(far+.010)<.0025); h=(np.abs(X)-PW>np.abs(Y-PY)-PH)[gy,gx]; dx=np.where(h,np.sign(X[gy,gx]),0).astype(int); dy=np.where(h,0,np.sign(Y[gy,gx]-PY)).astype(int)
step=lambda p:[float(np.median((p[gy-3*dy,gx-3*dx]-p[gy+3*dy,gx+3*dx])[q])) for q in (dx<0,dx>0,dy<0)]      # left, right, top
for t in (1.9,2.5,4.4,5.6,6.5,7.16,7.5,8.,8.6,9.,9.6):
    f=P[int(np.searchsorted(at,t*1000,'right'))-1]; a=step(lum(r.render(film_=t,time='10:08:00'))); b=step(lum(cv2.resize(sink(crisp(mixed(f),1.,.35),G7.r),(N,N),interpolation=cv2.INTER_AREA))); more=max(abs(u)-abs(v) for u,v in zip(a,b)); bad+=more>4
    print('PASS' if more<=4 else 'FAIL',f'{t} s: left, right, top',[round(v) for v in a],'in the film alone',[round(v) for v in b])
sys.exit(bad>0)

"""Checks the finished face on a computer: black edge, hands that tell the time, a film that starts and ends without a jump, numbers that are seen only while it runs, a dim always-on picture."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import numpy as np,render_check as r; from PIL import Image
bad=0
def say(ok,s):
    global bad; print(('PASS ' if ok else 'FAIL ')+s); bad+=not ok
y,x=np.mgrid[0:480,0:480]+.5; X,Y=(x-240)/240,(y-240)/240; D=np.hypot(X,Y); P=lambda **k:r.render(**k); lum=lambda i:i@np.array([.2126,.7152,.0722]); real=lambda i:(i**2.2)@np.array([.2126,.7152,.0722])      # lum: as written in the picture; real: light that leaves the glass
rest=P(); film=Image.open(f'{r.R}/res/drawable-nodpi/film.webp'); n=film.n_frames; du=[]; mid=[]
for k in range(n): film.seek(k); film.load(); du.append(film.info['duration']); mid.append(sum(du)/1000-du[-1]/2000)
say(all(20<=d<=100 for d in du),f'the film has {n} pictures, {sum(du)/1000:.2f} seconds, each {min(du)} to {max(du)} ms')
# the edge
seen=[P(**k)[D>.998] for k in [dict(),dict(ambient=True)]+[dict(film_=t) for t in (.5,4.4,7.16,9.99,10.1,11.)]]; out=max(float(i.max()) for i in seen); say(out**2.2<.0005,f'outside the dial nothing is lit (most {out*255:.1f} of 255 as written, {out**2.2*100:.3f} % of the light of white)'); ring=float(real(rest)[(D>.93)&(D<.955)].mean()); say(ring<.03,f'the night has nearly gone at the rim ({ring*100:.2f} % of the light of a white screen, {float(lum(rest)[(D>.93)&(D<.955)].mean())*255:.0f} of 255 as written)')
# the film lies over the face without being noticed
a=r.load('film_still')[...,3]; still=r.load('film_still'); i=int((.772+1)*a.shape[0]/2); say(a[:i].max()<.01,'before the tap the film is clear down to the numbers, so it covers no hand'); first=r.film('film',0.); last=r.film('film',sum(du)/1000-.01); say(np.abs(first-last).max()<.02,f'first and last picture are the same ({np.abs(first-last).max()*255:.0f} of 255)')
base=r.load('night'); K=(np.abs(X)<.20)&(np.abs(Y-.85)<.08)&(np.abs(X)>.03); full=rest.copy(); g=r.cv2.resize(still,(480,480),interpolation=r.cv2.INTER_LINEAR); o=base[...,:3]*(1-g[...,3:])+g[...,:3]; s=np.abs(o-base[...,:3])[K]; say(s.mean()<.006 and s.max()<.06,f'the piece that hides the numbers looks like the night round it (mean difference {s.mean()*255:.1f}, most {s.max()*255:.0f} of 255)')
for t,w in ((.012,'start'),(sum(du)/1000-.07,'end')): q=np.abs(P(film_=t)-rest).mean(); say(q<.004,f'no jump at the {w}: mean difference to the resting face {q*255:.2f} of 255')
# the numbers
A,B=P(time='22:09:36'),P(time='22:09:36',h24=True); say(np.abs(A-B).max()<.02,f'the numbers are not seen while the face rests ({np.abs(A-B).max()*255:.0f} of 255)'); A,B=P(time='22:09:36',film_=5.),P(time='22:09:36',film_=5.,h24=True); say(np.abs(A-B).max()>.5,'and they are clear while the film runs')
for t in (2.5,5.6,7.2,8.,9.): p=lum(P(film_=t,time='10:08:00')); z=(np.abs(X)<.13)&(np.abs(Y-.85)<.042); v=np.sort(p[z]); say(v[-60:].mean()-np.median(p[z])>.35,f'numbers at {t} s: {v[-60:].mean():.2f} against {np.median(p[z]):.2f}')
# hands: bright where they should point, and nowhere beside it
for tm in ('10:09:36','01:52:07.5','06:30:30','09:31:28.6','12:00:45','04:47:15'):
    h,m,s=[float(v) for v in tm.split(':')]; p=np.abs(lum(P(time=tm))-lum(P(time='%02d:%02d:%04.1f'%((h+5)%12,(m+23)%60,(s+19)%60)))); ok=[]      # what the hands change, so letters and sand do not count
    for an,rr in ((h*30+m/2+s/120,(.30,.48)),(m*6+s/10,(.56,.74)),(s*6,(.60,.75))):
        R=np.linspace(*rr,60)*240; g=lambda a:np.mean([max(p[int(240-c*np.cos(a)+d),int(240+c*np.sin(a)+e)] for d in (-1,0,1) for e in (-1,0,1)) for c in R]); t=np.radians(an); ok.append(g(t)>max(g(t-np.radians(9)),g(t+np.radians(9)))*1.25)
    say(all(ok),f'hands at {tm}: {ok}')
# quiet
q=P(ambient=True); L=real(q); say((q.max(-1)>.03).mean()<.12 and L.mean()<.02,f'always-on: {(q.max(-1)>.03).mean()*100:.1f} % of the points lit, {L.mean()*100:.2f} % of the light of a white screen; hands {q.max():.2f}')
sky=(Y<-.55)&(D<.93); lit=[255*lum(P(time=f'10:09:{s:05.2f}'))[sky].mean() for s in (.5,2.72,3.42,9.42)]; say(1.3<max(lit)/lit[0]<4,f'distant lightning: the sky goes from {lit[0]:.0f} to {max(lit):.0f} of 255')
print('ALL GOOD' if not bad else f'{bad} BAD'); sys.exit(bad>0)

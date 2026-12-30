"""Checks the finished face: planet places, black edge, always-on light, and no jumps at minute, hour or midnight."""
import sys,os,re,math,datetime as DT; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,ephem; from render_check import render,R,FN; import make_xml as X
which=sys.argv[1]; ok=lambda n,c,t:print(('PASS ' if c else 'FAIL ')+n,t,flush=True)
if which=='planets':
    worst={}
    for k in X.EL:
        e=X.longitude(k)
        for i in range(0,60):
            d=DT.datetime(2026,1,1,12)+DT.timedelta(days=i*97.3); S=dict(YEAR=d.year,DAY_OF_YEAR=d.timetuple().tm_yday,HOUR_0_23=d.hour); v=eval(re.sub(r'\[([A-Z_0-9]+)\]',lambda q:repr(S[q[1]]),e),{'__builtins__':{}},FN)
            t=ephem.Date(d.replace(minute=0,second=0))
            if k=='earth': s=ephem.Sun(); s.compute(t,epoch='2000'); a=(math.degrees(ephem.Ecliptic(s,epoch='2000').lon)+180)
            else: b=getattr(ephem,k.title())(); b.compute(t,epoch='2000'); a=math.degrees(b.hlon)-.013969*(d.year+d.month/12-2000)      # that library counts from the equinox of the date
            worst[k]=max(worst.get(k,0),abs((v-a+180)%360-180))
    ok('planet places against the ephemeris, worst error in degrees, 2026-2041',max(worst.values())<.4,{k:round(v,2) for k,v in worst.items()})
if which=='edge':
    m=0
    for kw in(dict(time='10:09:36',ax=45,ay=60),dict(time='01:26:09.5',ax=-45,ay=-60),dict(time='16:40:50',wake=12),dict(time='05:05:20',ax=45,ay=-60),dict(ambient=True,time='20:15:00')):
        a=render(**kw); y,x=np.mgrid[0:450,0:450]+.5-225; r=np.hypot(x,y); m=max(m,a[r>213].max()*255)
        if kw.get('ambient'): lit=(a.max(-1)>.04)[r<225].mean(); av=a[r<225].mean()
        print('  ring brightness 190-205:',round(float(a[(r>190)&(r<205)].mean()*255),1),' last 12 px max:',round(float(a[r>213].max()*255),1))
    ok('last 12 pixels are black',m<3,round(float(m),2)); ok('always-on light',av<.10,f'{lit*100:.0f}% of pixels lit, mean level {av*100:.1f}%')
if which=='jumps':
    for n,a,b in(('minute',dict(time='10:09:59.97'),dict(time='10:10:00.0')),('hour',dict(time='10:59:59.97'),dict(time='11:00:00.0')),('noon',dict(time='11:59:59.97'),dict(time='12:00:00.0')),('midnight',dict(date='2026-12-31',time='23:59:59.97'),dict(date='2027-01-01',time='00:00:00.0'))):
        A,B=render(**a),render(**b); y,x=np.mgrid[0:450,0:450]+.5-225; r=np.hypot(x,y); d=np.abs(A-B).max(-1); d[int(225+180):int(225+210),205:246]=0; ref=np.abs(render(**{**a,'time':a['time'].replace('59.97','59.94')})-A).max(-1); ok(f'smooth over the {n}',d.mean()<ref.mean()*4+.0035,f'change {d.mean()*255:.2f}, normal frame step {ref.mean()*255:.2f}')

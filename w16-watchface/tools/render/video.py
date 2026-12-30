# video.py [draft] : composite every frame in parallel workers, then encode
import sys,os,subprocess,multiprocessing as mp
from comp import *
W,H=1080,1350; X0,Y0=110,245
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
MA=len([f for f in os.listdir('out/macA')]) if os.path.isdir('out/macA') else 0
MB=len([f for f in os.listdir('out/macB')]) if os.path.isdir('out/macB') else 0
nA,nB=MA,MB
# front-on section timeline (frames from its start)
AOD=42; WAKE=AOD+20; TILT0=WAKE+126; TILT1=TILT0+84
IDLE0=AOD-10
def nextloop(f): 
    k=(f-IDLE0)%60; return f+(60-k)%60
TAP1=nextloop(TILT1+20); TAP2=TAP1+60+60; END0=TAP2+54+44; END=END0+34
CAPS=[(8,AOD+2,'Always-on display'),(WAKE+16,TILT0-8,'Steps on the left, battery on the right'),(TILT0,TILT1-2,'Tilt your wrist and the layers shift'),(TAP1-26,TAP2+50,'Tap the engine to rev it')]
TOTAL=nA+nB+END
G={}
def init():
    G['fc']=Face(); G['case']=np.asarray(Image.open('out/L_case.png').convert('RGB')).astype(np.float32)/255
def caption(im,txt,al):
    if al<=0: return im
    t=Image.new('L',(W*2,120),0); d=ImageDraw.Draw(t); d.text((W,60),txt,font=ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf',68),fill=255,anchor='mm')
    a=np.asarray(t.resize((W,60),Image.LANCZOS)).astype(np.float32)/255*al; y=1258; im[y:y+60]=im[y:y+60]*(1-a[...,None])+np.array([.93,.95,.98])*a[...,None]; return im
def front(f):
    fc=G['fc']; sec0=36-(WAKE/30)%1; t=f/30; hms=(10,9,(sec0+t)%60 if sec0+t<60 else sec0+t-60)
    if sec0+t>=60: hms=(10,10,hms[2])
    on=ss(AOD,WAKE,f)*(1-ss(END0-14,END0,f)); tilt=(0,0)
    if TILT0<=f<TILT1:
        u=(f-TILT0)/(TILT1-TILT0); e=ss(0,.18,u)*(1-ss(.82,1,u)); tilt=(e*math.sin(u*TAU_*1.0),e*.75*math.sin(u*TAU_*2+.0)*.8)
    rev,mix,tapa=None,0,None
    for T0 in(TAP1,TAP2):
        k=f-T0
        if 0<=k<54: rev=k; mix=min(1,(k+1)/3)*min(1,(54-k)/5)
        if -5<=k<16: tapa=k+5
    face=0
    if on<1: face=face+(1-on)*finish(fc.ambient(hms))
    if on>0:
        wk=ss(AOD,WAKE+24,f); st=.65*wk; bt=.82*wk
        a=finish(fc.active((f-IDLE0)%60,hms,steps=(st,'6,482'),bat=(bt,'82'),tilt=tilt,rev=rev,revmix=mix))
        face=face+on*a
    c=G['case'].copy(); q=c[Y0:Y0+S,X0:X0+S]; q*=1-fc.disc; q+=face*fc.disc
    # screen light spilling onto the case edge
    if tapa is not None:
        cx,cy=X0+C,Y0+C+5.05*U; yy,xx=np.mgrid[0:H,0:W]; r=np.hypot(xx-cx,yy-cy); u=tapa/21; R=26+70*ss(0,1,u); al=(1-u)**1.4
        ring=np.clip(np.exp(-((r-R)/3.6)**2)*1.5*al+np.clip(R-r,0,1)*.30*al,0,.95); c=c*(1-ring[...,None])+ring[...,None]
    z=1+.045*ss(0,END,f)
    M=np.float32([[z,0,(1-z)*(X0+C)],[0,z,(1-z)*(Y0+C)]]); c=cv2.warpAffine(c,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    for a,b,tx in CAPS: c=caption(c,tx,ss(a,a+9,f)*(1-ss(b-9,b,f))*.92)
    c*=ss(-1,7,f)*(1-ss(END-9,END-1,f))
    return c
TAU_=2*math.pi
def macro(d,i,n):
    im=cv2.imread(f'out/{d}/f{i:03d}.png')[...,::-1].astype(np.float32)/255; im=im[0:820,44:700] if d=='macA' else im; im=np.clip(cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4),0,1)
    b=cv2.GaussianBlur(im,(0,0),1.6); im=np.clip(im+.35*(im-b),0,1)
    return finish(im)
def job(f):
    if f<nA: im=macro('macA',f,nA)*ss(-1,7,f)
    elif f<nA+nB: im=macro('macB',f-nA,nB)*(1-ss(nB-6,nB,f-nA))
    else: im=front(f-nA-nB)
    rng=np.random.default_rng(f); im=np.clip(im,0,1)*255+rng.uniform(-.5,.5,im.shape[:2]+(1,))
    Image.fromarray(np.clip(im+.5,0,255).astype(np.uint8)).save(f'out/vid/v{f:04d}.png',compress_level=1); return f
if __name__=='__main__':
    os.makedirs('out/vid',exist_ok=True)
    if len(sys.argv)>1 and sys.argv[1]=='pick':
        init(); [job(int(x)) for x in sys.argv[2:]]; sys.exit()
    for q in os.listdir('out/vid'): os.remove('out/vid/'+q)
    print('frames',TOTAL,round(TOTAL/30,1),'s',dict(TAP1=TAP1,TAP2=TAP2,END=END))
    with mp.Pool(4,init) as p:
        for _ in p.imap_unordered(job,range(TOTAL),4): pass
    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','30','-i','out/vid/v%04d.png','-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709:out_range=tv','-movflags','+faststart','out/W16_watchface_preview.mp4'],check=True)
    print(os.path.getsize('out/W16_watchface_preview.mp4')/1e6,'MB')

"""make_prithvi.py PART ASSETS SOURCES...: the pictures and numbers of the Earth face.

maps ASSETS DAY.jpg NIGHT.jpg CLOUDS.jpg   the Earth: earth.jpg (land and sea by day) and earth.png (red: clouds, green: city lights, blue: sea)
ground ASSETS DEM.npy ALBEDO.npy           the mountains of the Moon: ground.png, from heights measured from orbit
light ASSETS HEMI.npy                      what the steel mirrors: light.png
dates ASSETS FONT.ttf                      the numbers 1 to 31: dates.bin
clear ASSETS                               prints how far to turn the clouds so that the land of each time zone (-12 to 14) can be seen: CLEAR in PrithviSky

DAY, NIGHT and CLOUDS are 4096 x 2048 pictures of the whole Earth (NASA Blue Marble, Black Marble and cloud pictures), 180 degrees west at the left edge.
DEM is the lunar height map of LOLA, 64 points a degree, in steps of half a metre, from 95 degrees west and 90 degrees north; ALBEDO the same area from Clementine.
"""
import sys, math, numpy as np, cv2


def round_poles(a):
    """near the poles a row of the map goes round a very small circle: made soft along the row, so that nothing sparkles or pinches there"""
    h, w = a.shape[:2]; o = a.astype(np.float32).copy()
    for y in range(h):
        c = math.cos(math.pi * ((y + .5) / h - .5)); s = .5 * (1 / max(c, .004) - 1)
        if s < .15: continue
        s = min(s, w / 8); f = np.fft.rfftfreq(w); k = np.exp(-2 * (math.pi * f * s) ** 2); r = np.fft.irfft(np.fft.rfft(a[y].astype(np.float64), axis=0) * (k[:, None] if a.ndim == 3 else k), n=w, axis=0); o[y] = r
    return o


def maps(out, day, night, cloud):
    half = lambda f, g=False: cv2.imread(f, 0 if g else 1).astype(np.float32) / 255
    small = lambda a: cv2.resize(a, (2048, 1024), interpolation=cv2.INTER_AREA)
    d = half(day); lin = d ** 2.2; grey = lin @ np.array([.1, .6, .3], np.float32); lin = grey[..., None] * .08 + lin * .92
    sea = lin[..., 0] - lin[..., 2] * 1.05; sea = np.clip((sea - .02) / .08, 0, 1); sea = small(sea * sea * (3 - 2 * sea))
    # stored brighter than usual, because the sea is very dark and eight bits are few
    d = round_poles(small(lin)); cv2.imwrite(out + '/earth.jpg', np.clip(np.clip(d, 0, 1) ** (1 / 2.2) * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    n = half(night); b, r = n[..., 0], n[..., 2]; v = np.clip((r - .075 - np.maximum(b - r, 0) * .55) * 2, 0, 1) ** 1.35; v = small(v) ** .5
    c = small(half(cloud, True)); m = round_poles(np.dstack([sea, v, c])); cv2.imwrite(out + '/earth.png', np.clip(m * 255 + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])


GROUND = '''#version 330
precision highp float; out vec4 o; uniform sampler2D uLand; uniform vec4 uBox,uView; uniform vec3 uPos,uFwd,uRight,uUp,uSun[3],uRel,uE0,uN0; uniform float uFoc,uPx,uHz; const float R0=1737.4;
float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
vec2 at(vec3 P,float r){ float la=asin(clamp(P.y/r,-1.,1.)),lo=atan(P.x,P.z); return vec2((degrees(lo)-uBox.x)/uBox.z,(degrees(la)-uBox.y)/uBox.w); }
vec2 L2(vec3 P,float lod){ return textureLod(uLand,at(P,length(P)),lod).rg; }
// small craters and stones that the map is too coarse for; u in km
float fine(vec2 u,float px){ float s=0.,a=.058,f=.62; for(int k=0;k<6;k++){ float w=smoothstep(.34,.10,px*f); if(w>0.){ vec2 x=u*f+float(k)*13.7,i=floor(x),q=fract(x); float m=0.; for(int y=-1;y<2;y++) for(int z=-1;z<2;z++){ vec2 g=vec2(z,y); float h=hash(i+g); vec2 c=g+.5+(vec2(hash(i+g+3.7),hash(i+g+9.1))-.5)*.8-q; float R=.10+.36*h*h,d=length(c)/R; if(hash(i+g+5.3)>.35) m+=R*(d<1.?(d*d-1.)*1.0+.25:.25*exp(-(d-1.)*3.2)); } s+=a*w*m*2.6; } a*=.52; f*=1.93; } return s; }
void main(){ vec2 p=uView.xy+gl_FragCoord.xy*uPx; vec3 d=normalize(uFwd*uFoc+uRight*p.x+uUp*p.y); float ang=uPx/uFoc,b=dot(uPos,d),cc=dot(uPos,uPos)-(R0+7.5)*(R0+7.5),D=b*b-cc; o=vec4(0.); if(D<=0.||p.y>uHz+24.) return;
  bool land=false; vec3 P; float t=-b-sqrt(D),te=-b+sqrt(D),last=t; for(int i=0;i<260;i++){ P=uPos+d*t; float r=length(P),lod=max(0.,log2(t*ang/.474)-.5),a=r-R0-textureLod(uLand,at(P,r),lod).r; if(a<.0002*t+.01){ land=true; break; } last=t; t+=max(a*.55,.06+t*.0005); if(t>te) break; } if(!land) return;
  float lo=last,hi=t; for(int i=0;i<7;i++){ float m=.5*(lo+hi); P=uPos+d*m; float r=length(P); if(r-R0-textureLod(uLand,at(P,r),max(0.,log2(m*ang/.474)-.5)).r<0.) hi=m; else lo=m; } t=hi; P=uPos+d*t;
  float r=length(P); vec3 U=P/r,E=normalize(vec3(U.z,0.,-U.x)),N=cross(U,E); float px=t*ang,lod=max(0.,log2(px/.474)-.35),e=max(.474,px),hx=L2(P+E*e,lod).r-L2(P-E*e,lod).r,hy=L2(P+N*e,lod).r-L2(P-N*e,lod).r; vec3 Pr=uRel+d*t; vec2 w=vec2(dot(Pr,uE0),dot(Pr,uN0)); float fp=px/sqrt(max(dot(U,-d),.04)),q=max(fp*.8,.05); vec2 sf=vec2(fine(w+vec2(q,0.),fp)-fine(w-vec2(q,0.),fp),fine(w+vec2(0.,q),fp)-fine(w-vec2(0.,q),fp))/(2.*q);
  vec3 n=normalize(U-E*(hx/(2.*e)+sf.x)-N*(hy/(2.*e)+sf.y)); float al=L2(P,lod).g,sky=al*.0105*max(dot(n,normalize(uUp*.4+d*.2+uFwd*.7)),0.);
  for(int k=0;k<3;k++){ vec3 S=uSun[k],Sw=normalize(uRight*S.x+uUp*S.y-uFwd*S.z); float m0=max(dot(n,Sw),0.),open=1.; if(m0>0.){ float s=px*1.5+.25; for(int i=0;i<60;i++){ vec3 Q=P+U*.02+Sw*s; float rr=length(Q),a=rr-R0-textureLod(uLand,at(Q,rr),lod+min(float(i)*.04,1.5)).r; open=min(open,.5+a/(s*.012)); if(open<0.||rr>R0+8.) break; s=s*1.085+.2; } }
    float mu=max(dot(n,-d),.05),ref=.58*2.*m0/(m0+mu)+.42*m0; o[k]=pow(al,1.5)*ref*clamp(open,0.,1.)*.62+sky; } o.a=1.; }'''


def ground(out, dem, albedo):
    """one place 112 km above the southern highlands, with the Sun from the left (red), from behind (green) and from the right (blue)"""
    import os; os.environ.setdefault('EGL_PLATFORM', 'surfaceless'); import moderngl; rad = math.radians; R0 = 1737.4; LA, LO = (-74, -12), (-46, 26); y0, y1, x0, x1 = int((90 - LA[1]) * 64), int((90 - LA[0]) * 64), int((LO[0] + 95) * 64), int((LO[1] + 95) * 64)
    h = np.array(np.load(dem, mmap_mode='r')[y0:y1, x0:x1], np.float32) * .0005; c = np.array(np.load(albedo, mmap_mode='r')[y0:y1, x0:x1], np.float32); c = cv2.GaussianBlur(cv2.medianBlur(np.clip(c, 1, 254).astype(np.uint8), 3).astype(np.float32), (0, 0), 1.2); land = np.ascontiguousarray(np.dstack([h, np.clip(c / np.percentile(c, 97), .2, 1.2)])[::-1])
    la, lo, head, H, hz, foc = -34.8, -8.9, 186., 112., -80., 620.; pitch = -math.acos(R0 / (R0 + H)) - math.atan(hz / foc); frame = lambda a, b: (lambda U, E: (U, E, np.cross(U, E)))(np.array([math.cos(a) * math.sin(b), math.sin(a), math.cos(a) * math.cos(b)]), np.array([math.cos(b), 0, -math.sin(b)]))
    U, E, N = frame(rad(la), rad(lo)); F = N * math.cos(rad(head)) + E * math.sin(rad(head)); right = np.cross(F, U); f = F * math.cos(pitch) + U * math.sin(pitch); up = np.cross(right, f); P = U * (R0 + H)
    # stones are placed from a fixed point on the ground: counted from the centre of the Moon the numbers are too large to be exact
    U0, E0, N0 = frame(rad(-43), rad(-9)); sun = np.array([[-.86, .155, .44], [.42, .20, .88], [.86, .155, .44]], np.float32); sun /= np.linalg.norm(sun, axis=1)[:, None]
    X0, X1, Y0, Y1, K, SS = -280, 280, -256, -56, 2, 3; w, hh = (X1 - X0) * K * SS, (Y1 - Y0) * K * SS; g = moderngl.create_standalone_context(backend='egl', require=330); t = g.texture((land.shape[1], land.shape[0]), 2, land.tobytes(), dtype='f4'); t.repeat_x = t.repeat_y = False; t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.use(0)
    p = g.program('#version 330\nvoid main(){ gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.); }', GROUND); v = g.vertex_array(p, [])
    for k, x in dict(uBox=(LO[0], LA[0], LO[1] - LO[0], LA[1] - LA[0]), uPos=P, uFwd=f, uRight=right, uUp=up, uSun=sun, uRel=P - U0 * R0, uE0=E0, uN0=N0, uFoc=foc, uPx=1 / (K * SS), uHz=hz).items(): p[k].write(np.asarray(x, 'f4').tobytes())
    rows = []; s = 100
    for y in range(0, hh, s): b = g.simple_framebuffer((w, s), 4, dtype='f4'); b.use(); p['uView'].value = (X0, Y0 + y / (K * SS), 0, 0); v.render(vertices=3); rows.append(np.frombuffer(b.read(components=4, dtype='f4'), 'f4').reshape(s, w, 4).copy()); b.release()
    a = np.vstack(rows)[::-1].astype(np.float64); a = a.reshape(hh // SS, SS, w // SS, SS, 4).mean((1, 3)); al = a[..., 3]; c = a[..., :3] / np.maximum(al, 1e-6)[..., None]
    for _ in range(12):      # beyond the edge the same light goes on, so the edge stays clean when it is made smaller
        q = np.where(al[..., None] > 0, 1., 0.); n = cv2.blur(q, (3, 3)); n = n[..., None] if n.ndim == 2 else n; s = cv2.blur(c * q, (3, 3)); z = (al <= 0) & (n[..., 0] > 0); c[z] = (s / np.maximum(n, 1e-6))[z]; al = np.where(z, 1e-9, al)
    print('light at most', c.max((0, 1)), 'usual', np.percentile(c[al > .5], [5, 50, 95])); r = np.random.default_rng(1).uniform(-.5, .5, c.shape[:2])[..., None]; o = np.dstack([np.clip(np.clip(c, 0, 1) ** (1 / 2.2) * 255 + .5 + r * .7, 0, 255), np.clip(al * 255 + .5, 0, 255)]).astype(np.uint8); cv2.imwrite(out + '/ground.png', o[..., [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 9])


def light(out, hemi):
    """square root of a twelfth of the light, so that eight bits are enough for dark corners and lamps"""
    a = np.load(hemi).astype(np.float32); k = a.shape[0] // 128; a = a.reshape(128, k, 128, k, 3).mean((1, 3)); cv2.imwrite(out + '/light.png', np.clip(np.sqrt(np.clip(a / 12, 0, 1)) * 255 + .5, 0, 255).astype(np.uint8)[::-1, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])


def dates(out, font):
    """how far each point is inside the edge: 8 x 4 numbers, each 28 x 14 units, 4 points a unit, 32 steps a unit"""
    from PIL import Image, ImageDraw, ImageFont; k = 24; f = ImageFont.truetype(font, round(16.2 * k)); s = np.zeros((4 * 56, 8 * 112), np.uint8)
    for n in range(1, 32):
        i = Image.new('L', (28 * k, 14 * k)); ImageDraw.Draw(i).text((14 * k, 7 * k), str(n), font=f, fill=255, anchor='mm'); m = (np.asarray(i) > 127).astype(np.uint8); d = (cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)) / k; y, x = divmod(n - 1, 8); s[y * 56:y * 56 + 56, x * 112:x * 112 + 112] = np.clip(cv2.resize(d, (112, 56), interpolation=cv2.INTER_AREA) * 32 + 128.5, 0, 255)
    open(out + '/dates.bin', 'wb').write(s.tobytes())


def clear(out):
    c = np.clip((cv2.imread(out + '/earth.png')[..., 2] / 255 - .06) / .86, 0, 1); c = c * c * (3 - 2 * c); d = cv2.imread(out + '/earth.jpg').astype(float); land = d[..., 2] * 1.05 > d[..., 0]; h, w = c.shape; lat = 90 - (np.arange(h) + .5) / h * 180; lon = (np.arange(w) + .5) / w * 360 - 180; o = []
    for z in range(-12, 15):
        m = np.exp(-(((lon - z * 15 - 6 + 180) % 360 - 180) / 26) ** 2)[None] * (np.exp(-((lat - (36 if -8 <= z <= -4 else 24)) / 18) ** 2) * np.cos(np.radians(lat)))[:, None] * (.25 + land); k = int(np.argmin([(m * np.roll(c, -k, 1)).sum() for k in range(0, w, 16)])) * 16 / w; o.append(round(k - (k > .5), 3))
    print(o)


if __name__ == '__main__': dict(maps=maps, ground=ground, light=light, dates=dates, clear=clear)[sys.argv[1]](*sys.argv[2:])

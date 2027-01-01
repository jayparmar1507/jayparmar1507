"""Adds up picture memory the way Google's rules do: 4 bytes a point, every picture of a film counted. Limits: 100 MB in use, 10 MB always-on."""
import os,re,sys; from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t=open(f'{R}/res/raw/watchface.xml').read(); a,b=t.split('<Group name="always_on"')
def size(n): i=Image.open(f'{R}/res/drawable-nodpi/{n}.webp'); return i.width*i.height*4*getattr(i,'n_frames',1)
use=lambda s:{n:size(n)/2**20 for n in set(re.findall(r'(?:resource|thumbnail)="(\w+)"',s))}
A,B=use(a),use(b); print('  '.join(f'{n} {v:.2f}' for n,v in sorted(A.items(),key=lambda q:-q[1]))); print(f'in use {sum(A.values()):.1f} MB of 100, always-on {sum(B.values()):.1f} MB of 10'); sys.exit(sum(A.values())>100 or sum(B.values())>10)

"""Adds up picture memory the way Google's rules do: 4 bytes a pixel, every frame counted. Limits: 100 MB in use, 10 MB always-on."""
import os,re,sys; from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t=open(f'{R}/res/raw/watchface.xml').read(); a,b=t.split('<Group name="always_on"'); size=lambda n:(lambda i:i.width*i.height*4)(Image.open(f'{R}/res/drawable-nodpi/{n}.webp'))
use=lambda s:sum(size(n) for n in set(re.findall(r'resource="(\w+)"',s)))/2**20
A,B=use(a),use(b); print(f'in use {A:.1f} MB of 100, always-on {B:.1f} MB of 10'); sys.exit(A>100 or B>10)

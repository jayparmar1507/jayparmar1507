"""Draws the picture for the watch face picker and the icon from the watch face file itself."""
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import numpy as np; from PIL import Image; from render_check import R,picture
os.makedirs(f'{R}/res/mipmap-nodpi',exist_ok=True); picture(time='10:09:36').save(f'{R}/res/drawable-nodpi/preview.png',optimize=True)
i=picture(time='10:09:36',ss=2).resize((192,192),Image.LANCZOS).convert('RGBA'); y,x=np.mgrid[0:192,0:192]+.5-96; i.putalpha(Image.fromarray((np.clip(96-np.hypot(x,y),0,1)*255).astype(np.uint8))); i.save(f'{R}/res/mipmap-nodpi/ic_launcher.png',optimize=True); print('preview and icon written')

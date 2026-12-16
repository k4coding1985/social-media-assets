"""Base helpers for the isometric Reel scenes (tools/iso_scenes.py).
Subset of /workspace/k4a/lib2d_base.py (long-video engine, approved Dec 16 2026) without the K2D_DIR
dependency; fonts come from tools/fonts. W, H are the size of the stage canvas and are set per panel
by iso_scenes.IsoPanel (they are NOT the video size). Opens no image files."""
import os, math
from PIL import Image, ImageDraw, ImageFont
_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
def F(w, s):
    w = {'Regular': 'Medium', 'Light': 'Medium'}.get(w, w)
    return ImageFont.truetype(os.path.join(_FONTS, f'Poppins-{w}.ttf'), int(s))
W, H, FPS = 1000, 800, 30
AMBER=(255,200,87); GREEN=(61,220,151); RED=(230,57,70); WHITE=(255,255,255); CYAN=(80,200,255); PINK=(255,120,170); VIOLET=(170,140,255)
def hexrgb(h): return tuple(int(h[i:i+2],16) for i in (1,3,5))
def clamp(x,a=0,b=1): return max(a,min(b,x))
def eo3(x): x=clamp(x); return 1-(1-x)**3
def eio(x): x=clamp(x); return 3*x*x-2*x**3
def back(x,s=1.70158): x=clamp(x); return 1+(s+1)*(x-1)**3+s*(x-1)**2
def paste_clip(c,img,x,y):
    x0=max(0,x);y0=max(0,y);x1=min(c.width,x+img.width);y1=min(c.height,y+img.height)
    if x1<=x0 or y1<=y0: return
    c.alpha_composite(img.crop((x0-x,y0-y,x1-x,y1-y)),(x0,y0))
def paste_t(c,img,cx,cy,scale=1.0,angle=0.0,alpha=1.0):
    if alpha<=0.005 or scale<=0.005: return
    if scale!=1.0: img=img.resize((max(1,int(img.width*scale)),max(1,int(img.height*scale))),Image.BILINEAR)
    if angle: img=img.rotate(angle,resample=Image.BICUBIC,expand=True)
    if alpha<1:
        a=img.getchannel('A').point(lambda v:int(v*alpha)); img=img.copy(); img.putalpha(a)
    paste_clip(c,img,int(cx-img.width/2),int(cy-img.height/2))
def text_layer(txt,font,fill,pad=6):
    d=ImageDraw.Draw(Image.new('RGBA',(1,1))); b=d.textbbox((0,0),txt,font=font)
    im=Image.new('RGBA',(b[2]-b[0]+2*pad,b[3]-b[1]+2*pad),(0,0,0,0))
    ImageDraw.Draw(im).text((pad-b[0],pad-b[1]),txt,font=font,fill=fill); return im
def pill(txt,font,fg,bg,padx=28,pady=12):
    t=text_layer(txt,font,fg,pad=0); w=t.width+2*padx; h=t.height+2*pady+8
    im=Image.new('RGBA',(w,h),(0,0,0,0)); ImageDraw.Draw(im).rounded_rectangle([0,0,w-1,h-1],h//2,fill=bg)
    im.alpha_composite(t,(padx,(h-t.height)//2)); return im

import sys, subprocess, time, shutil
from pathlib import Path
from film import *
from motion import draw, PAL
from PIL import Image,ImageFont,ImageDraw, ImageFilter, ImageColor
import numpy as np
from functools import lru_cache
W,H=1920,1080
def font(n,size):
    return ImageFont.truetype('C:/Windows/Fonts/'+n,size)
con=font('consolab.ttf',29)
han=font('msyh.ttc',29)
sub=font('msyhbd.ttc',39)
tag=font('consola.ttf',25)
colors=[ImageColor.getrgb('#'+v) for v in PAL]
# Subtle phosphor falloff
yy,xx=np.ogrid[-1:1:1080j,-1:1:1920j]
base=np.maximum(0,1-xx**2*.62-yy**2*.86)
bg=Image.fromarray((np.array([4,10,14])+base[:,:,None]*[5,13,14]).astype('uint8'))
# Soft pools of light underneath the paired voices. Keep the stage dark.
def lamp(center):
    return np.exp(-((xx-center)**2*5.7+yy**2*2.1))[:,:,None]
warm=lamp(-.48)*[13,6,1]
cool=lamp(.48)*[0,9,9]
stages=[Image.fromarray((np.asarray(bg)+(warm+cool)*i/8).astype('uint8')) for i in range(9)]
def stage(t):
    glow=0
    for start,end in [(21.5,35.22),(95.22,101.22),(156.93,184.36),
                      (195.5,198.94),(205.79,246.08),(256.36,263.22)]:
        if start<=t<end:
            glow=min(span(t,start,start+1.2),1-span(t,end-2.5,end))
    return stages[round(glow*8)]
@lru_cache(2500)
def glyph(ch,c,k):
    f=[con,han,sub,tag][k]
    a=Image.new('L',(56,52))
    dr=ImageDraw.Draw(a)
    dr.text((28,25),ch,fill=255,font=f,anchor='mm')
    box=a.getbbox()
    if not box:return None
    return a.crop(box),box[0]-28,box[1]-25
@lru_cache(850)
def strip(s,c,k):
    step=[17,17,21,17][k]
    im=Image.new('L',(width(s)*step+10,52))
    x=5
    for ch in s:
        cw=width(ch)*step
        if ch!=' ':
            g=glyph(ch,c,1 if cw>step and k!=2 else k)
            if g:
                mask,l,top=g
                im.paste(mask,(x+cw//2+l,26+top))
        x+=cw
    bounds=im.getbbox()
    if not bounds:return None
    return im.crop(bounds),bounds[0]-5,bounds[1]-26
@lru_cache(650)
def halo(s,c,k):
    mask,l,u=strip(s,c,k)
    pad=13
    a=Image.new('L',(mask.width+pad*2,mask.height+pad*2))
    a.paste(mask,(pad,pad))
    return a.filter(ImageFilter.GaussianBlur(5)).point([v//4 for v in range(256)]),l-pad,u-pad

def video(t):
    f=draw(t)
    im=stage(t).copy()
    for x,y,s,c in f.items:
        speech=f.lines.get((y,s))
        k=2 if speech or y==f.h-3 or (t>=277.4 and y==f.row(-2)) else 3 if y in (1,0,f.h-1,f.h-5) and s.isascii() else 0
        run=strip(s,c,k)
        if not run: continue
        mask,l,u=run
        left=42+x*17 if k!=2 else W//2-(speech or width(s))*21//2
        top=44+y*32
        if c in (4,5,6,13,18,22) and (k==2 or len(s)>2 or s in ('+','*')):
            blur,dx,dy=halo(s,c,k)
            im.paste(colors[c],(left+dx,top+dy),blur)
        im.paste(colors[c],(left+l,top+u),mask)
    fade=clamp((t-.03)*3)*clamp((281.95-t)/2.3)
    if fade<1: im=im.point([int(x*fade) for x in range(256)]*3)
    return im
def sheet():
    times=[6.1,9.5,12.7,25.7,33.95,41.5,47,54.7,67,82,88.5,98,105,113.8,117,120,127.8,146,154,160,176,182,190.75,197.5,211,218,231,244,254.2,258.75,265,273.75]
    out=Image.new("RGB",(4*410,8*235),'#1b2930')
    for i,t in enumerate(times):
        frame=video(t)
        out.paste(frame.resize((400,225),Image.Resampling.LANCZOS),(i%4*410+5,i//4*235+5))
    out.save(ROOT/'build'/'frames.png')
if __name__=='__main__':
    (ROOT/'build').mkdir(exist_ok=True)
    if 'render' not in sys.argv:sheet()
    else:
        ff=shutil.which('ffmpeg')
        if not ff: raise SystemExit('FFmpeg is required on PATH')
        fps=20
        args=[ff,'-loglevel','error','-nostdin','-y','-f','rawvideo','-s','1920x1080','-pixel_format','rgb24','-r',str(fps),'-i','pipe:0','-i',str(ROOT/'tea.wav'),'-map','0:v','-map','1:a','-c:v','libx264','-crf','15','-threads','5','-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',str(ROOT/'build'/'The-Second-Cup.mp4')]
        start=time.monotonic()
        with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
            for i in range(round(fps*DURATION)):
                proc.stdin.write(video(i/fps).tobytes())
                if i%500==0:print(i,round(time.monotonic()-start,2),flush=True)
            proc.stdin.close()
            if proc.wait():raise RuntimeError('FFmpeg failed')

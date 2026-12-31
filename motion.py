"""Final cut. Nonverbal, seekable animation on the unused cells of the original film."""
from math import sin, cos, pi, exp, tau
from functools import lru_cache
import film
from film import width, BEAT, span, clamp

# The two light sources are the desk lamp and the terminal.
PAL = film.PAL + ['193d42','28605f','44978b','adffeb',
                  '433226','795235','cc8956','ffe3ab','793e3b','bc5b4e']
JADE = (1,15,16,17,4,18)
LAMP = (19,12,20,21,5,22)
FAULT = (19,23,24,6,6,13)

@lru_cache(400)
def unit_circle(n):
    return [(sin(tau*i/n),-cos(tau*i/n)) for i in range(n)]

def noise(i):
    # A point retains its identity across frames, including after a seek.
    return ((i*1103515245+12345) ^ (i*i*67211)) % 65521 / 65521.

class Layer:
    def __init__(self, g):
        self.g, self.t = g, g.t
        self.w, self.h, self.x, self.y = g.w, g.h, g.x, g.row(0)
        self.row, self.top, self.bottom = g.row, g.top, g.bottom
        self.r = min((g.bottom-g.top)*.44,g.w*.17)
        self.b = (g.t-7.79)/BEAT
        self.pulse = exp(-5*(self.b%1))*(.55+g.spec[2]*.005)
        self.cells = {}
        self.lock = [bytearray(g.w) for _ in range(g.h)]
        for x,y,s,c in g.items:
            n = width(s)
            # Protect the entire typed line, including its not-yet-written portion.
            if (y,s) in g.lines:
                n = g.lines[y,s]
                padding = 3 + n//8
            elif c in (1,9,11,12) and len(s)==1:
                padding = 0
            else:
                padding = 2 if not s.isascii() else 1
            a,z = max(0,x-padding),min(g.w,x+n+padding)
            self.lock[y][a:z]=b'\1'*(z-a)

    def point(self,x,y,ch,c):
        x,y=round(x),round(y)
        if 1<x<self.w-2 and self.top<=y<=self.bottom and not self.lock[y][x]:
            self.cells[y,x]=(ch,c)

    def finish(self):
        last = -1
        items = self.g.items
        for y,x in sorted(self.cells):
            ch,c = self.cells[y,x]
            if last==x-1 and items[-1][1]==y and items[-1][-1]==c:
                a,_,s,_ = items[-1]
                items[-1] = a,y,s+ch,c
            else:
                items.append((x,y,ch,c))
            last=x
        return self.g

    def line(self,x,y,end,v,pal,u=1,level=2):
        # Travelling glint and wake, laid down in the direction of the signal.
        n=round(max(abs(end-x),abs(v-y)))
        for i in range(min(n+1,max(0,int(n*u)+1))):
            f=i/max(1,n)
            d=n*u-i
            c=pal[4 if d<1 else 3 if d<3 else level]
            self.point(x+(end-x)*f,y+(v-y)*f,
                       '+' if d<1 else ('|' if end==x else '-' if y==v else '.'),c)

    def dial(self,x,y,r,phase,pal,hand=False):
        count=60 if r>7 else 36
        for j,(a,b) in enumerate(unit_circle(count)):
            gap=(phase-j/count)%1
            major=j%(count//12)==0
            if not major and r<5 and gap>.13:continue
            self.point(x+a*r*1.9,y+b*r,'+' if major else '.',
                       pal[4 if gap<.026 else 3 if gap<.12 else 2 if major else 1])
        if hand:
            a,b=sin(phase*tau),-cos(phase*tau)
            self.line(x,y,x+1.68*r*a,y+.88*r*b,pal,1,2)
            self.line(x,y,x+.94*r,y+.29*r,pal,1.5,2)
            self.point(x,y,'+',pal[3])

    def bloom(self,u,scale=1,split=True):
        # Project rays out from the central '+' on the downbeat.
        for j,(a,b) in enumerate(unit_circle(min(128,self.w))):
            pal=LAMP if split and a<0 else JADE
            z=(u*.52+noise(j+1))%1
            rad=(.09+z*z)*scale
            if u<z/.52 or (239.65<=self.t<246.08 and abs(a*rad)<.29):continue
            for k in range(1+int(z*4)):
                v=rad*(1-.043*k)
                x=self.x+a*v*self.w*.59
                y=self.y+b*v*self.r*1.53
                self.point(x,y,('.','.',':','+','*')[min(4,int(5*noise(51+j)))] if k==0 else '.',
                           pal[1 if k else min(4,1+int(z*2.3+1.45*self.pulse))])

    def edge(self,u,side,pal):
        # Each instrument has a scale that grows from the bottom up.
        n=min(self.r*2,self.g.bottom-self.g.top-3)
        center=self.x+side*int(self.w*.42)
        for j in range(int(n)+1):
            v=j/n
            y=self.y+round(n*.5)-j
            level=3 if abs(u-v)<.049 else 2 if v<u else 0
            for k in range(4 if j%4==0 else 2):
                self.point(center+k*side,y,'-' if j%4==0 else '.',pal[level])
        self.point(center-side*2,self.y+round(n*.5)-round(u*n),'>' if side==1 else '<',pal[4])

    def logs(self,starts,colors):
        # Signals run in from the margins; there is never a new line of dialogue.
        d=min((self.w-2*self.g.reserve-6)//2,max(19,self.w//5))
        for j,start in enumerate(starts):
            u=self.t-start
            if u<0:continue
            y=self.row(j*2-len(starts)+1)
            pal=colors[j]
            for side in (-1,1):
                a=self.x+side*(d+3)
                z=3 if side<0 else self.w-4
                if side==1 and d<17:continue
                self.line(z,y,a,y,pal,u*2,0)
                self.point(a,y,']' if side==1 else '[',pal[3 if u<1 else 2])
                if u>1:
                    self.point(a+side*2,y,'+',pal[3 if u<1.55 else 1])

    def count(self):
        t=self.t
        if t<7.79:
            self.logs([.1,1.8,3.54,5.25,6.95],[JADE,JADE,LAMP,JADE,LAMP])
        elif t<21.5 or 48.94<=t<55.79:
            second=t>=48.94
            u=t-48.94 if second else (t-7.79)%3.43
            pal=LAMP if t>=53.22 else JADE
            r=self.r*(.69+.27*span(u,0,.55))
            if second:
                for s in (-1,1):
                    if s==1 and 50.65<=t<53.22:continue
                    self.dial(self.x+s*self.w*.355,self.y,min(r*.59,self.w*.058),
                              s*u*.29,pal)
                    self.point(self.x+s*self.w*.355,self.y,'+',pal[4])
            else:
                self.dial(self.x,self.y,r,u/3.43,JADE)
                if t<11.22:
                    for side in (-1,1):self.edge(clamp(u/3.43),side,JADE)
                else:
                    for side in (-1,1):
                        y=self.row(4.6)
                        a=self.x+side*(self.w//5+3)
                        self.line(a,y,a+side*self.w*.21,y,JADE,u/1.55)
        elif t<28.36:
            self.bloom(t-21.5,1.04)
            self.strings(t-21.5,0,True)
        elif 35.22<=t<42.08:
            self.logs([35.22,36.07,37.36,38.22,39.08,40.36],
                      [JADE,LAMP,JADE,JADE,JADE,LAMP])
        elif 42.08<=t<48.94:
            d=min(self.w//4,32)
            for j in range(5):
                u=t-42.08-1.1*j
                if u<0:continue
                y=self.row(-4+j*2)
                pal=LAMP if j in (2,4) else JADE
                for a,z in [(self.x-d+8,self.x-6),(self.x+1,self.x+d-13)]:
                    if z>a:
                        self.line(a,y,z,y,pal,u*2.1,1)
                for s in (-1,1):
                    x=self.x+s*(d+4)
                    self.point(x,y,'[' if s<0 else ']',pal[4 if u<1.1 else 2])
                    for k in range(1+(j in (2,4) and u>.42)):
                        self.point(x+s*(3+2*k),y,'*',pal[4 if u<1.1 else 3])
        else:
            self.logs([55.79,56.4,57.72,59.43,61.15],[JADE,JADE,JADE,FAULT,LAMP])

    def window(self,light):
        # Slatted afternoon light and motes drifting through the window.
        for side in (-1,1):
            pal=LAMP if side<0 else JADE
            for j in range(self.bottom-self.top-1):
                left=self.w*.034+self.w*.068*(1-j/(self.bottom-self.top))
                for k in (0,1,3,7):
                    x=round(left+k)
                    if side==1:x=self.w-1-x
                    c=pal[1 if k in (0,7) or light<.45 else 2]
                    if k==1 and j%2:continue
                    self.point(x,self.top+j,"'" if k%2 else '.',c)
            for i in range(16):
                h=(noise(i+93)+self.t*(.022+noise(i)*.026))%1
                x=(.02+.18*noise(i+18))*self.w+sin(self.t+i)*1.4
                y=self.row(4)-h*(self.row(4)-self.top)
                bright=sin(i+2*self.t)>.86 and light>.25
                self.point(x if side<0 else self.w-1-x,y,'+' if bright else '.',pal[3 if bright else 1])

    def table(self):
        t=self.t
        idle=62.65<=t<76.36
        light=1-span(t,259.79,263.22)
        if idle:
            # The second hand keeps sweeping over the empty place.
            u=t-62.65
            self.dial(self.x-self.w//5,self.row(-1),min(self.w*.073,self.r*.76),
                      u*.32+u*u*.039,LAMP,True)
        else:self.window(light)
        height=min(max(4,self.row(4)-self.row(-1)),self.w//8)
        half=max(5,min((self.w-17)//8,round(height*1.25)))
        for s,pal in ((-1,LAMP),(1,JADE)):
            if (idle and s<0) or (s>0 and t<30.08):continue
            x=self.x+s*(self.w//5)
            y=self.row(4)
            # Set the cups down on paired glints of reflected light.
            u=t-(256.36 if t>=256.36 else 177.51 if t>=177.51 else 62.65 if idle else 28.36 if s<0 else 30.08)
            for d in (-1,1):
                a=x+d*(half+2)
                self.line(a,y,a+6*d,y,pal,u*2,1 if light else 0)
            if self.row(5)-y>1:
                for k in range(-half,half+1):
                    self.point(x+k,y+1,'.' if abs(k)>half*.6 else '-',pal[int(light>.25)])
            # Catch the light on the handle as it turns.
            if s==1 and 180.38<t<182.7:
                d=1 if t>=180.94 else -1
                self.point(x+d*(half+height//2+2),y-height+1,'*',LAMP[4 if t<181.6 else 2])

    def history(self):
        t=self.t
        if t<83.22:
            for i in range(8):
                d=max(0,min(30,int((t-76.36)*6))+i-7)
                if not d: continue
                pal=JADE if d%2 else LAMP
                for s in (-1,1):
                    y=self.row(i-4)
                    a=self.x+s*24
                    self.point(a,y,'>' if s<0 else '<',pal[4 if i==7 else 2])
                    if self.w>70:
                        self.line(a+s*2,y,a+s*min(9,self.w//2-28),y,pal,
                                  (t-76.36-d/6)*3,0)
        elif t<90.08:
            for s in (-1,1):
                a=self.x+s*18
                for j,(start,pal) in enumerate(((83.22,JADE),(84.94,LAMP))):
                    u=t-start
                    if u<0:continue
                    y=self.row(-2+j*3)
                    self.line(a,y,self.x+s*(self.x-5),y,pal,u*.68,1)
                    self.point(a,y,'+' if j else '-',pal[4])
            if t>87.08:
                self.dial(self.x+4,self.row(1),min(7,self.r*.63),(t-87.08)*.47,LAMP)
        elif t>=93.52:
            for s in (-1,1):
                for j in range(-2,3):
                    a=self.x+s*(20+abs(j)*2)
                    self.line(self.x+s*(self.x-3),self.y+j,a,self.y+j,LAMP,
                              (t-93.52)*.77-.06*abs(j),0)

    def optics(self):
        t=self.t
        if t<101.22:
            self.bloom(t-95.22)
            for s,pal in ((-1,LAMP),(1,JADE)):
                self.dial(self.x+s*self.w*.25,self.y,self.r*(.88+.1*self.pulse),s*self.b*.085,pal)
        elif t<108.08:
            u=span(t,102.9,106.9)
            for s in (-1,1):
                y=self.row(4.8)
                a=self.x+s*4
                self.line(a,y,a+s*self.w*.37,y,JADE,u,2)
                for j in range(10):
                    self.point(a+s*j*self.w*.041,y-1,'|' if j%3==0 else '.',JADE[3 if j<10*u else 1])
            self.dial(self.x,self.y,self.r*.93,(t-101.22)*.17,JADE)
        elif t<114.94:
            self.logs([108.08,109.15,110.22,111.5,112.8],[JADE,JADE,JADE,JADE,LAMP])
            for s in (-1,1):
                a=self.x+s*self.w*.36
                pal=JADE if s>0 or t<112.8 else LAMP
                r=min(self.w*.057,self.r*.62)
                self.dial(a,self.y,r,s*self.b*.13,pal)
                self.dial(a,self.y,r*.52,-s*self.b*.21,pal)
                self.point(a,self.y,'o' if t>=112.8 and s<0 else '+',pal[4])
        elif t<123.51:
            # Fault fragments settle into drops. No flashing or displacement of letters.
            for i in range(self.w):
                u=(noise(i)+t*(.21 if t<118.36 else .13))%1
                x=3+noise(i+42)*(self.w-6)
                if t<118.36:
                    y=self.y+(u-.5)*self.r*2
                    for k in range(2+int(4*noise(i))):
                        self.point(x+k+int(t*5+i)%5,y,'-' if k else '/',FAULT[1 if k else 3])
                else:
                    y=self.top+(self.bottom-self.top)*u
                    self.point(x,y,':' if u<.7 else '.',LAMP[3 if i%8==0 else 2])
                    if i%3==0:self.point(x,y-1,"'",LAMP[1])
        else:
            u=span(t,123.51,129.51) if t<129.51 else span(t,129.51,136.36)
            y=self.row(3)
            if u<.45:
                for i in range(1,6):
                    v=max(0,(u-.018*i)/.45)
                    self.point(self.x,self.row(-4)+(y-self.row(-4))*v*v,
                               "'" if i>1 else ':',JADE[max(1,4-i)])
            else:
                for j in range(3):
                    k=(u-.45-.085*j)*1.75
                    if k<0:continue
                    r=k*self.w*.49
                    for a,b in unit_circle(128):
                        pal=JADE if t<129.51 or j!=1 else LAMP
                        level=int(3-2*k) if abs(a)>.86 else 1
                        self.point(self.x+a*r,y+b*k*min(5,self.r*.5),
                                   '-' if abs(a)<.8 else '.',pal[level])
                if u<.61:
                    v=(u-.45)/.16
                    for s in (-1,1):
                        for j in range(1,5):
                            self.point(self.x+s*v*j*3,y-4*v*(1-v)*j,"'",JADE[3 if j%2 else 2])

    def memory(self):
        t=self.t
        i=int((t-136.36)/(48/7))
        u=t-136.36-i*48/7
        if i<2:
            # The very same two seconds of measured energy in both memories.
            pal=LAMP if i==0 else JADE
            play=(u/2)%1
            n=min(self.w-12,2*(self.x-3))
            for j in range(n):
                v=j/n
                level=film.ENERGY[int(137.6*20)+int(v*40)]
                peak=min(4,1+int((level[1]+level[5]+level[10]-75)*.027))
                peak=max(1,peak)
                y=self.row(5)
                d=abs(play-v)*n
                for k in range(peak):
                    self.point(self.x-n//2+j,y-k,
                               '|' if d<1 else ':' if k else '.',
                               pal[4 if d<1 else 3 if v<play else 1])
            for s in (-1,1):
                self.line(self.x+s*(n//2),self.row(-5),self.x,self.row(-5),pal,u*.64,1)
        elif i==2:
            d=int(self.w*.28)-18
            for j in range(9):
                v=(u-j*.32)*1.15
                if v<0:continue
                y=self.row(j-4)
                for s,pal in ((-1,LAMP),(1,JADE)):
                    if d>1:self.line(self.x+s*d,y,self.x,y,pal,v,1)
                    a=self.x+s*(int(self.w*.28)+2)
                    self.line(a,y,a+s*(3+6*sin(j*.6+u)**2),y,pal,v,1)
                if v>1 and d>0:self.point(self.x,y,'+',3 if j==self.g.tick%9 else 9)
        else:
            self.bloom(u)
            self.strings(u,3,True)

    def letter(self):
        # Folds on a sheet and the two different seat heights from the room inventory.
        u=self.t-163.79
        d=min(self.x-5,max(23,round(self.w*.255)))
        for s in (-1,1):
            a=self.x+s*d
            lo,hi=self.row(-5),self.row(5)
            self.line(a,lo,a,hi,LAMP,u*.79,1)
            for y in (lo,hi):
                self.line(a,y,a-s*6,y,LAMP,u*.87,2)
            for j in range(4):
                y=self.row(-3+2*j)
                if self.t>=(164.37,166.85,170.48,174)[j]:
                    self.point(a-s*2,y,'.',LAMP[3])
            if self.w<85 or u<3:continue
            chair=self.x+s*round(self.w*.38)
            floor=self.row(3)
            seat=floor-max(2,round(self.r*.48))
            if s>0:seat+=round(min(2,self.r*.22)*span(u,4.1,6.6))
            for j in (-1,1):
                a=chair+j*4
                self.line(a,floor-1,a,seat-round(self.r*.52) if j==s else seat,LAMP,u-3,2)
            self.line(chair-4,seat,chair+4,seat,LAMP,u-3.45,3)
            self.line(chair-7,floor,chair+7,floor,LAMP,u-3,1)
            if s>0:
                self.line(chair+7,floor,chair+7,seat,JADE,u-4,2)
                self.point(chair+7,seat,'+',JADE[3])

    def strings(self,u,i,title=False):
        # Two voices. The archive starts high, the response starts low.
        # Let the paths meet as each answer arrives, keeping the centre clear.
        enter=0 if title else 2.58
        n=self.x-3
        for side in (-1,1):
            for s,pal in ((-1,LAMP),(1,JADE)):
                v=u-(enter if s>0 else 0)
                if v<0:continue
                for j in range(n):
                    f=j/n
                    if (not title or self.t>=239.65) and j<min(18,n*.53):continue
                    if f>v*.88+.08:continue
                    amp=sin(pi*f)**.65
                    phase=side*.31+v*2.4-f*(6+i*1.5)
                    wave=sin(phase)*(.64+.15*self.pulse)+.17*sin(phase*2)
                    envelope=self.r*(.34+amp*.48)
                    yc=self.y+s*envelope*(.48+wave)
                    x=self.x+side*j
                    dash=(v*.85-f)%1
                    bright=dash<.045
                    c=4 if bright else 3 if dash<.16 else 2
                    self.point(x,yc,'*' if bright else '+' if dash<.14 else ':',pal[c])
                    for k in range(1,2 if title else 3):
                        y=yc+s*k*(.7+sin(phase*.8)**2)
                        self.point(x,y,'.' if k==2 else "'",pal[2 if bright else 1])
                    if not title and j%5==0 and f>.62:
                        for k in range(3+int(self.g.spec[(i+j)%19]*.045)):
                            self.point(x,self.y+s*(self.r-k),'.',pal[1])
        if not title:
            for s,pal in ((-1,LAMP),(1,JADE)):
                v=u-(enter if s>0 else 0)
                y=self.row(s*4.5)
                if v<0:continue
                for j in range(i+1):
                    x=self.x+round((j-i*.5)*4)
                    self.point(x,y,'+' if j==i else '.',pal[4 if j==i else 3])

    def reply(self):
        t=self.t
        if t<198.94:
            if t<194.08:
                for s in (-1,1):
                    self.line(self.x+s*12,self.row(2),self.x+s*(self.x-4),self.row(2),JADE,t-192.08,1)
            elif t<195.5:
                for j in range(8):
                    v=t-194.08-j/9
                    if v<0:continue
                    self.point(self.x+7-2*j+sin(j)*v*8,self.row(2)-v*5,".",JADE[max(1,int(4-3*v))])
            else:
                for s,pal in ((-1,LAMP),(1,JADE)):
                    self.line(self.x+s*(self.x-4),self.y,self.x+s,self.y,pal,(t-195.5)*.51,1)
        elif t<205.79:
            self.logs([198.94,199.79,201.51,202.37,203.5],[JADE,JADE,FAULT,JADE,LAMP])
            if t>201.51:
                for s in (-1,1):
                    x=self.x+s*(self.x-7)
                    for j in range(-2,3):
                        self.point(x+j,self.y+j,'\\',FAULT[2])
                        self.point(x-j,self.y+j,'/',FAULT[2])
        elif t<233.22:
            i=min(3,int((t-205.79)/(48/7)))
            self.strings(t-205.79-i*48/7,i)
        else:
            u=t-233.22
            if t<239.65:
                for s,pal in ((-1,LAMP),(1,JADE)):
                    a=self.x+s*17
                    for j in range(7):
                        y=self.row(j-3)
                        self.line(self.x+s*(self.x-4),y,a,y,pal,u*.47-abs(j-4)*.15,0)
                        if u>2:
                            self.point(a+s*int((self.x-21)*((j*.125-u*.44)%1)),y,
                                       '+' if j==4 else '.',pal[4 if j==4 else 2])
            else:
                self.bloom(t-239.65)
                self.strings(t-239.65,2,True)

    def close(self):
        t=self.t
        if t<256.36:
            for j,end in enumerate((247.79,252.94,255.51,257.5)):
                n=int((self.x-18)*(1-span(t,end-.95,end)))
                pal=LAMP if j==3 else JADE
                y=self.row(-3+2*j)
                for k in range(n):
                    d=(k/16-t*.77)%1
                    for s in (-1,1):
                        x=self.x+s*(17+k)
                        self.point(x,y,'+' if d<.07 else '.',pal[3 if d<.1 else 1])
        elif t<266.65:
            self.table()
        elif 271.88<=t<277.4:
            # Only the HEART row is still running.
            u=((t-271.88)%1.72)/1.72
            for s in (-1,1):
                n=min(22,self.x-17)
                for k in range(n):
                    d=u-k/n*.62
                    if 0<=d<.32:
                        self.point(self.x+s*(16+k),self.row(4),
                                   '+' if d<.08 else '.',LAMP[int(4-d*12)])

def draw(t,w=108,h=32):
    g=film.draw(t,w,h)
    t=g.t
    if 184.36<=t<192.08 or t>=277.4:return g
    a=Layer(g)
    if 28.36<=t<35.22 or 62.65<=t<76.36 or 177.51<=t<184.36:a.table()
    elif t<62.65:a.count()
    elif t<95.22:a.history()
    elif t<136.36:a.optics()
    elif t<163.79:a.memory()
    elif t<177.51:a.letter()
    elif t<246.08:a.reply()
    else:a.close()
    return a.finish()

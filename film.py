"""第二只杯子 / a typeset terminal film. Time in recording seconds."""
import math, json, bisect, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parent
DURATION, ENERGY = json.loads((ROOT/'env.json').read_text())
BEAT=60/140
CHAPTERS=[(0,'BOOT','开机'),(35.22,'ROUTINE','惯例'),(62.65,'IDLE','待机'),(90.08,'KOKORO','心'),(136.36,'REPLAY','回放'),(163.79,'READ ME','附言'),(192.08,'REPLY','回信'),(246.08,'AFTER','余温')]
# Background, fine rules, secondary, main, machine, maker, diagnostic, muted cyan, muted gold.
PAL=['081317','20363b','83a1a5','f8f1db','70e8cf','ffbf70','ff8271','3c8c86','aa764b']
FONT=dict(zip('0123456789:?.ABCDEFGHIJKLMNOPQRSTUVWXYZ-+',[
'0e11131519110e','040c040404040e','0e11010204081f','1e01010e01011e','02060a121f0202',
'1f10101e01011e','0710101e11110e','1f010204080808','0e11110e11110e','0e11110f01011e',
'00040000000400','0e110102040004','00000000000606',
'0e11111f111111','1e11111e11111e','0f10101010100f','1e11111111111e','1f10101e10101f',
'1f10101e101010','0f10101311110f','1111111f111111','0e04040404040e','0702020212120c',
'11121418141211','1010101010101f','111b1515111111','11191915131311','0e11111111110e',
'1e11111e101010','0e11111115120d','1e11111e141211','0f10100e01011e','1f040404040404',
'1111111111110e','11111111110a04','11111115151b11','11110a040a1111','11110a04040404','1f01020408101f',
'0000001f000000','0004041f040400']))
def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s)
def clamp(x):
    return min(1.,max(0.,x))
def clock(t):
    return f'{int(t)//60:02}:{int(t)%60:02}'
def chapter(t):
    return bisect.bisect_right([a for a,*_ in CHAPTERS],t)-1

CAPTIONS=[
(2,6.7,'每天四点，他都要我烧一壶水。'),
(11.22,14.4,'水温，八十五度。'),(14.65,18,'茶叶，三克。'),(18.08,21.4,'房间里的人，一位。'),
(35.22,41.65,'他做了我。工作台就在窗边。'),(42.08,48.65,'我学会的第一件事，是数数。'),
(56,61.95,'有一行程序，他写了很久。'),
(63,69,'后来，窗边的椅子一直空着。'),(70,75.8,'我把水烧开，再等它凉。'),
(76.4,82.5,'第三百一十二年，我把他的改动全找了出来。'),
(83.22,89,'每次，都是同一行。'),
(95.2,101,'我试着照他的意思改了一次。'),(102.1,108.2,'水还没有烧开。'),
(109,115.1,'为什么，桌上已经有水了？'),(116.6,122.2,'我第一次没有执行修复。'),
(125,129.3,'一滴。'),(130.2,135.9,'又一滴。'),
(137,142.5,'钥匙转了半圈，我就知道是他。'),
(143.5,149.4,'我倒回去，又听了一遍那半圈。'),
(150.6,156.4,'可它们为什么在同一秒发生？'),
(164,166.9,'最后一次保存，他留了张字条。'),
(177.55,180.8,'那天，我照旧站在他身后，等下一条指令。'),
(181,184.35,'他把杯柄转向了我的右手。'),
(199.25,204.85,'收件人那一栏，已经灰了。'),
(235,242.9,'我把回信写在了他每天都要改的那一行。'),
]

# The stage has 15 logical rows. Only the typesetting uses cells.
PAL += ['38606a','df995e','254751','654d38','f9d8a1','508a87']
def span(t,a,b):
    return clamp((t-a)/(b-a))

class Frame:
    def __init__(self,t,w=108,h=32):
        self.t=t
        self.w,self.h=w,h
        self.x=w//2
        self.top=2
        self.bottom=h-6 if h<27 else h-7
        self.y=(self.top+self.bottom)//2
        self.space=(self.bottom-self.top)/14
        self.items=[]
        self.lines={}
        self.spec=ENERGY[min(int(t*20),len(ENERGY)-1)]
        self.tick=int((t-7.79)/BEAT)
        self.blink=t%1<.58
        self.reserve=0

    def row(self,r):
        return self.top+round((7+r)*self.space)

    def put(self,x,y,s,c=3):
        if not s.strip():return
        x+=len(s)-len(s.lstrip())
        s=s.strip()
        if x<0 or x+width(s)>self.w or not 0<=y<self.h:
            raise ValueError((self.t,x,y,s,self.w,self.h))
        self.items.append((x,y,s,c))

    def at(self,x,r,s,c=3):
        self.put(x,self.row(r),s,c)

    def mid(self,r,s,c=3):
        self.at((self.w-width(s))//2,r,s,c)

    def say(self,r,s,start,c=3,rate=6,erase=None):
        # Anchor to the complete line so the cursor never shifts earlier letters.
        if self.t<start:return
        n=min(len(s),int((self.t-start)*rate))
        cursor=n<len(s) or (self.blink and self.t-start<len(s)/rate+.65)
        if erase is not None and self.t>=erase:
            n=max(0,len(s)-int((self.t-erase)*9))
            cursor=n>0
        line=s[:n]+('_' if cursor else '')
        if line:
            self.at((self.w-width(s))//2,r,line,c)
            self.lines[self.row(r),line]=width(s)

    def type(self,x,r,s,start,c=3,rate=18,wait=.6):
        u=self.t-start
        if u<0:return
        n=int(u*rate)
        cursor=n<len(s) or self.blink and u<len(s)/rate+wait
        self.at(x,r,s[:n]+('_' if cursor else ''),c)

    def header(self):
        t=self.t
        i=chapter(t)
        _,name,cn=CHAPTERS[i]
        self.put(1,0,'K O K O R O',4)
        self.put(15,0,f'{i+1:02}  /  {name}   {cn}',3)
        self.put(self.w-14,0,clock(t)+' / '+clock(DURATION),2)
        if self.w>=84:
            self.put(self.w-38,0,' '.join('+' if k==i else '-' if k<i else '.' for k in range(8)),5)
        if self.w>=119:
            self.put(self.x-8,0,'第 二 只 杯 子',2)
        self.put(1,1,'-'*(self.w-2),11)
        n=int((self.w-3)*t/DURATION)
        self.put(1,self.h-1,'='*n,7)
        self.put(n+1,self.h-1,'+',5)
        self.put(n+2,self.h-1,'-'*(self.w-3-n),11)

    def spectrum(self):
        # A real time window across the recording; mark the playhead in the middle.
        t=self.t
        if 90.08<=t<93.52 or 163.79<=t<192.08 or t>=246.08:return
        side=self.w//2-4
        lines=1 if self.h<27 else min(2,1+(self.h-26)//10)
        levels=' .:-=+xX#'
        for d in range(lines):
            for i in (0,1):
                s=''
                for j in range(side):
                    k=j if i else side-1-j
                    band=(k*19//side)
                    frame=ENERGY[max(0,min(len(ENERGY)-1,int(t*20)-int(k*9/side)))]
                    level=frame[band]/100
                    v=int(clamp(level*lines-d)*8.99)
                    s+=levels[v] if v else ('.' if not d else ' ')
                c=(8 if i==0 else 7) if t>=95.22 else 9
                self.put(2 if not i else self.w-2-side,self.h-5-d,s,c if d==0 else 11)
        self.put(self.x-1,self.h-5,'||' if t<95.22 else '++',5 if self.spec[2]>60 else 7)

    def big(self,s,c=4,progress=1,grain=False,mask=None):
        # Keep a 2:1 cell aspect ratio, enlarge both axes on tall consoles.
        avail=self.w-2*self.reserve-4
        sh=max(1,(self.row(5)-self.row(-5)-1)//7)
        sw=max(1,min(avail//(len(s)*6-1),2*sh+int(self.w>=118)))
        sh=min(sh,(sw+1)//2)
        x=(self.w-(len(s)*6-1)*sw)//2
        y=self.row(0)-7*sh//2
        for r in range(7):
            parts=[]
            for i,letter in enumerate(s):
                bits=int(FONT.get(letter,'00'*7)[r*2:r*2+2],16)
                pair='#'
                if grain:pair='++X#@@'[min(5,int(self.spec[(i*3+r)%19]/17))]
                cells=''.join((pair if bits&(16>>j) else ' ')*sw for j in range(5))
                parts.append(cells)
            line=(' '*sw).join(parts)
            n=int(clamp(progress)*len(line))
            for j in range(sh):
                if mask:
                    for i,part in enumerate(parts):
                        self.put(x+i*6*sw,y+r*sh+j,part[:max(0,n-i*6*sw)],mask[i])
                else:
                    self.put(x,y+r*sh+j,line[:n],c)

    def notes(self,left,right,delay=0):
        # In the margins: a saved record or a note on the back of it.
        if self.w<94:return
        self.reserve=min(23,self.w//6)+3
        for i,(title,rows) in enumerate((left,right)):
            c=8 if i==0 else 7
            x=2 if not i else self.w-self.reserve+1
            self.at(x,-4,title,c)
            self.at(x,-3,'-'*(self.reserve-4),12 if not i else 11)
            for j,line in enumerate(rows):
                self.type(x,-1+j*2,line,delay+.38*j,c if j==0 else 2,13,0)

    def logs(self,rows):
        half=min((self.w-2*self.reserve-6)//2,max(19,self.w//5))
        for i,(t,c,line) in enumerate(rows):
            if t>self.t:continue
            r=2*i-len(rows)+1
            self.at(self.x-half,r,{5:'+',4:'>',6:'!'}.get(c,'.'),c)
            self.type(self.x-half+3,r,line,t,c,22)

    def cups(self,show,hot,turn=False,ghost=False):
        # 07 returns the doctor's gesture when setting the table.
        t=self.t
        height=min(max(4,self.row(4)-self.row(-1)),self.w//8)
        half=max(5,min((self.w-17)//8,round(height*1.25)))
        gap=self.w//5
        bottom=self.row(4)
        for i in range(2):
            x=self.x+(gap if i else -gap)
            if not show[i]:
                if ghost:self.put(x-half,bottom,' .'*half,12)
                continue
            c=4 if i else 5
            dim=7 if i else 8
            top=bottom-height
            flip=(i and not turn) or (not i and t>=256.36)
            handle=min(gap-half-2,half-2,max(3,height//2))
            bh=height-2
            for j in range(height+1):
                if j==0:
                    # The doctor's cup keeps the little nick from the inventory.
                    rim='_'*(half*2-1)
                    if not i:rim=rim[:3]+'v'+rim[4:]
                    s=' '+rim+' '
                elif j==height:s='-'*(half*2+1)
                elif j==height-1:s='  \\'+'_'*(half*2-5)+'/  '
                else:
                    filling=' '*(half*2-3)
                    if j==1 and (hot[i] or t>=256.36):filling='~'*(half*2-3)
                    if j==height//2 and height>=5:
                        sign='S' if not i else ('70' if flip else '07')
                        filling=sign.center(half*2-3)
                    s=' |'+filling+'| '
                if 1<=j<=bh:
                    edge=('-'*(handle-1)+('.' if j==1 else "'")) if j in (1,bh) else ' '*(handle-1)+'|'
                    s=s[:-1]+edge
                if flip:s=s[::-1].translate(str.maketrans('/\\','\\/'))
                self.put(x-half-(len(s)-2*half-1 if flip else 0),top+j,s,c if j<height else dim)
            if hot[i]:
                for j in range(1,top-self.row(-5)+1):
                    a=math.sin(t*2.7-j*.92+i)*1.4
                    self.put(x-half//2+round(a),top-j,(')' if a>0 else '(')+' '*(half-1)+('(' if a>0 else ')'),dim if j<=3 else (11 if i else 12))
        self.mid(5,'-'*(self.w-6),9 if not ghost else 11)

    def ambient(self):
        # Peripheral paper marks and falling rain. Do not cross any typeset text.
        t=self.t
        if self.w<73 or 90<=t<95.22 or 163.79<=t<192.08 or t>=246.08:return
        rain=62.65<=t<76.36 or 123.51<=t<136.36 or 143.22<=t<150.08
        busy={y:[] for y in range(self.h)}
        for x,y,s,c in self.items:busy[y].append((x-2,x+width(s)+1))
        wide=self.w//5 if not self.reserve else self.w//2
        a,b=self.row(-7),self.row(7)
        for y in range(a,b+1):
            for i in range(2):
                j=(y-a)*31+i*103
                if rain:
                    j=(j-int(t*5)*31)%311
                u=(j*67+13)%wide
                x=1+u if not i else self.w-2-u
                if not rain and (j%5>1 or self.reserve and u<self.reserve):continue
                if any(lo<=x<=hi for lo,hi in busy[y]):continue
                busy[y].append((x-1,x+1))
                if rain:s='|:.'[j%3]
                else:s='+' if (j+int(t*1.6))%13==0 else '.'
                self.put(x,y,s,9 if s=='+' else 1)

    def rails(self):
        # Docket marks at the edge of the active frame, not a second progress bar.
        if self.w<76 or self.t>=246.08 or 184.36<=self.t<192.08:return
        for row in [-7,7]:
            self.at(1,row,'+' if row<0 else "'",9)
            self.at(self.w-2,row,'+' if row<0 else "'",9)
        if self.h>=35:
            for side in (1,self.w-2):
                for r in [-5,-3,-1,1,3,5]:self.at(side,r,'.',9)

INVITE='07，喝茶了。'
REPORT='收到。水温，八十五度。'

def opening(g):
    t,x=g.t,g.x
    if t<7.79:
        g.notes(('DR.S',['15:59:58','窗边']),('UNIT 07',['16:00:00','准时']),1.75)
        g.logs([(.1,2,'LAB  07    /    AUTO START'),(1.8,4,'open  kitchen.cfg'),(3.54,3,'CLOCK         16:00'),(5.25,3,'REPEAT        EVERY DAY'),(6.95,5,'run')])
    elif t<21.5:
        i=min(3,int((t-7.79)/3.43))
        u=(t-7.79)%3.43
        g.mid(-6,['01   /   ALARM','02   /   WATER     C','03   /   LEAVES     g','04   /   HUMAN'][i],2)
        if i>0:g.notes(('KITCHEN',['16:00','85 C','3 g'][:i]),('COUNT',['时刻','水温','茶叶'][:i]),7.79+3.43*i)
        g.big(['16:00',str(round(85*(1-(1-clamp(u/1.55))**3))).zfill(2),'0'+str(min(3,int(u*2))),'01'][i],4,u*2.8)
        g.mid(6,'  /  '.join(['16:00','85 C','3 g','1 HUMAN'][:i+1]),2)
    elif t<28.36:
        g.mid(-6,'L A B   /   0 7',5)
        g.big('KOKORO',4,(t-21.5)*1.8,True)
        g.mid(6,'第 二 只 杯 子',3)
    elif t<35.22:
        g.cups((True,t>=30.08),(True,True))
        g.say(-6,INVITE,30.08,5,5)
        g.say(6,REPORT,31.93,4,7)
    elif t<42.08:
        g.notes(('DR.S',['工作台','灯没关']),('UNIT 07',['BUILD 01','初次启动']),35.3)
        g.logs([(35.22,2,'BUILD  0001       /   WORKBENCH'),(36.07,5,'wake up, 07'),(37.36,4,'optics       ..........  online'),(38.22,4,'voice        ..........  online'),(39.08,4,'memory       ..........  online'),(40.36,3,'heart        .........  pending')])
    elif t<48.94:
        g.mid(-6,'07   /   COUNT THE ROOM',2)
        for i,(item,n,label) in enumerate([('WINDOW','01','朝南'),('TABLE','01','木头的'),('CHAIR','02','一把矮些'),('HUMAN','01','博士'),('CUP','02','一只缺了口')]):
            start=42.08+1.1*i
            col=5 if n=='02' else 4
            d=min(g.w//4,32)
            g.type(x-d,-4+i*2,item,start,3)
            if t>start+.41:
                g.at(x-3,-4+i*2,n,col)
                g.type(x+d-10,-4+i*2,label,start+.45,2,9)
        g.mid(6,'[ '+str(min(5,int((t-42.08)/1.1)+1))+' / 5 ]',2)
    elif t<55.79:
        g.say(-6,'博士，只有您一位。',49,4)
        g.big('02' if t<50.65 or t>=53.22 else '01',4 if t<53.22 else 5)
        if t<52.36:g.mid(6,'15:59:57    07    CUPS = 1',4)
        else:g.say(6,'07，再数一次。',52.36,5)
    elif t<62.65:
        g.notes(('DR.S',['02:17 AM','还差一点。']),('07',['02:18 AM','灯还亮着。']),56)
        g.logs([(55.79,2,'/ system / modules'),(56.4,4,'load  kokoro.sys'),(57.72,3,'[.................]   0%'),(59.43,6,'UNDEFINED    /    companionship'),(61.15,5,'save  --unfinished')])
    elif t<76.36:
        n=round(span(t,62.65,75.45)**2*312)
        g.mid(-6,'SCHEDULE   /   16:00     +'+str(n).zfill(3)+' Y',3)
        g.cups((False,True),(False,t<68 or int(t*1.4)%3==1),False,True)
        g.mid(6,'LAST SIGN-IN     '+str(365*n).zfill(6)+' DAYS AGO' if t<69.5 else 'BOIL    >    WAIT    >    COOL    >    REPEAT',2)
        if g.w>=84:
            for j in range(7):
                s='16:00' if j%2 else f'{max(n-6+j,0):03} y'
                g.at(3,j-3,s,7 if j==g.tick%7 else 9)
                g.at(g.w-11,j-3,'NO REPLY',2 if j==g.tick%7 else 9)
    elif t<83.22:
        g.notes(('15:59:58',['DR.S','改为两只']),('15:59:57',['07','改回一只']),76.8)
        g.mid(-6,'history   /   kitchen.cfg',2)
        for i in range(8):
            d=max(0,min(30,int((t-76.36)*6))+i-7)
            if d>0:
                dim=t>=81.36 and i<6
                g.at(x-21,i-4,f'APR {1+(d-1)//2:02}    15:59:{58-d%2}',9 if dim else 2)
                g.at(x+2,i-4,'07     CUPS = 1' if d%2 else 'DR.S   CUPS = 2',
                     (7 if d%2 else 8) if dim else (4 if d%2 else 5))
        g.mid(6,'READING PREVIOUS REVISIONS'+' .'*(g.tick%4) if t<81.36 else '00:00:01',3)
    else:
        g.mid(-6,'DIFF   /   L.07',2)
        g.type(x-14,-2,'-  CUPS = HUMAN',83.22,4,12)
        g.type(x-14,1,'+  CUPS = HUMAN + 1',84.94,5,10)
        if t>87.08:g.at(x+4,2,'^' if g.blink else '+',5)
        g.type(x-11,5,'# 07，再数一次。',87.46,13,7)

def awaken(g):
    t,x=g.t,g.x
    if t<95.22:
        if t<93.52:g.type(x-10,0,'> load  kokoro.sys',90.35,4,8)
        else:
            n=int(32*span(t,93.52,95.01))
            g.mid(0,'[ '+'#'*n+'.'*(32-n)+' ]',5)
    elif t<101.22:
        g.big('01+01',progress=(t-95.22)*4,grain=True,mask=[5,5,3,4,4])
        g.mid(-6,'KOKORO.SYS    /    ONLINE',4)
        g.mid(6,'DR. S      +      07',3)
    elif t<108.08:
        g.notes(('KETTLE',['21.0 C','未加热']),('SENSOR',['LEFT','检测到水']),102.98)
        g.mid(-6,'TEMP   /   KETTLE',2)
        g.big('21.0',4)
        g.mid(6,'HEATER   OFF     /     '+str(round(100*span(t,102.9,106.9)))+'%  MOISTURE',2)
    elif t<114.94:
        g.mid(-6,'LEAK DETECTED',6)
        g.logs([(108.08,4,'inspect  kettle'),(109.15,3,'kettle    ..........  dry'),(110.22,3,'cup       ..........  dry'),(111.5,4,'trace    --source'),(112.8,5,'07   /   left eye')])
        g.type(x-11,6,'> cancel  repair',113.79,4)
    elif t<123.51:
        g.mid(-6,'07    /    OPTICAL SENSOR',2)
        if t<118.36:
            g.big('ERROR',6,(t-114.94)*2.5)
        else:
            g.big('TEARS',5,(t-118.36)*1.5)
        g.mid(6,'lookup    /    '+('unknown' if t<118.36 else 'found in kokoro.sys'),2)
    elif t<136.36:
        first=t<129.51
        g.mid(-6,'SAMPLE    /    '+('01' if first else '02'),2)
        u=span(t,123.51,129.51) if first else span(t,129.51,136.36)
        if u<.45:
            g.put(x,g.row(-4)+round((g.row(3)-g.row(-4))*(u/.45)**2),'o',4)
        else:
            for i in range(3):
                r=int((g.w-10)*.83*(u-.45-i*.13))
                if r>0:g.mid(3-i,'('+' '*r+'.'+' '*r+')',7 if i else 4)
            if u>.65:g.mid(-2,'15:59:58    /    '+('VOICE' if first else 'DR. S'),5)
        g.mid(4,'-'*(g.w-8),9)
        g.mid(6,'H2O      Na+      Cl-      '+('?' if first else 'MEMORY'),2)
    elif t<163.79:
        i=min(3,int((t-136.36)/(48/7)))
        u=t-136.36-i*48/7
        g.mid(-6,'MEMORY   /   0001      15:59:58',2)
        if i<2:
            if i==0:g.notes(('DOOR',['咔哒。','钥匙转动']),('VOICE',['DR. S','00:02']),136.85)
            else:g.notes(('DOOR',['咔哒。','门没有开']),('VOICE',['DR. S','00:02','REPEAT']),143.7)
            g.big(['JOY','LOSS'][i],5 if not i else 4,u*1.6)
            g.say(6,'07，我回来了。',137.6 if i==0 else 144.46,5,5)
        elif i==2:
            for j in range(9):
                if u>j*.32:
                    d=int(g.w*.28)
                    g.at(x-d,j-4,'15:59:58    JOY',5 if j==g.tick%9 else 8)
                    g.at(x+d-16,j-4,'LOSS    15:59:58',4 if j==g.tick%9 else 7)
            g.mid(6,'CONFLICT   /   KEEP BOTH?',3)
        else:
            g.big('BOTH',3,grain=True,mask=[5,5,4,4])
            if t<161.22:g.type(x-10,6,'> keep  --both',157.8,3,8)
            else:g.mid(6,'HEART    /    100%    /    OVERLOAD',6)
    elif t<177.51:
        g.mid(-6,'DR. S     /     readme.txt',5)
        for j,(st,line) in enumerate([(164.37,'07，'),(166.85,'今天把你的椅子又锯矮了一点。'),(170.48,'上回看你坐着，两只脚都悬着。'),(174,'这回试试看？')]):
            g.say(-3+j*2,line,st,13,6)
        g.type(x-14,6,'# 15:59:58   /   01 of 02',175.2,8,23)
    elif t<184.36:
        g.mid(-6,'15:59:58    /    PLAYBACK',5)
        g.cups((True,True),(True,False),t>=180.94)
        g.mid(6,'SEAT  A'+' '*(2*(g.w//5)-7)+'SEAT  B',2)
    else:
        g.say(-2,'我知道你不用喝茶。',184.36,13,6)
        g.say(0,'我就是想让你坐下来，',186.28,13,6)
        g.say(2,'陪我一会儿。',188.57,5,4)

def reply(g):
    t,x=g.t,g.x
    if t<198.94:
        g.mid(-6,'07     /     NEW MESSAGE',2)
        g.say(-2,'陪我一会儿。',188.57,5,4)
        g.say(2,'收到。正在执行。',192.08,4,8,194.08)
        if 194.86<=t<195.5:g.mid(2,'_',4)
        g.say(2,'博士，今天我陪您。',195.5,4,5)
    elif t<205.79:
        g.logs([(198.94,4,'to       dr.s@lab'),(199.79,2,'status   offline  /  312 y'),(201.51,6,'delivery failed'),(202.37,4,'save     --local'),(203.5,5,'kitchen.cfg')])
    elif t<233.22:
        # One letter across four phrases. The upper track is always an archive.
        i=min(3,int((t-205.79)/(48/7)))
        start=205.79+i*48/7
        old,now=[
            ('07，再数一次。','连我，两位。'),
            ('缺了口的那只给我吧。','我把缺口转过去了。'),
            ('07，我回来了。','这一句，我听了三百一十二年。'),
            ('这回试试看？','嗯。两只脚都挨着地了。')
        ][i]
        g.mid(-6,'DR. S    /    旧档    %02d'% (i+1),8)
        g.say(-3,old,start,5,6)
        # The same second, separated by centuries.
        d=min(28,g.w//3)
        g.at(x-d,0,'15:59:58',8)
        g.at(x+d-8,0,'15:59:58',7)
        n=d-15
        g.at(x-n-5,0,'-'*n,12)
        g.at(x+5,0,'-'*n,11)
        if t>=start+1.7:g.mid(0,'312 Y',2)
        if t>=start+2.58:
            g.say(3,now,start+2.58,4,6)
            g.mid(6,'07    /    回信    %02d'% (i+1),7)
    elif t<246.08:
        g.mid(-6,'kitchen.cfg      /      L.07      /      '+('WRITE' if t<239.65 else 'SAVED'),2)
        g.type(x-14,-2,'-  CUPS = HUMAN',233.22,7,15)
        g.type(x-14,1,'+  CUPS = 2',234.93,4,10)
        g.type(x-11,3,'# 博士  +  我',237.08,4,6)
        if t>=239.65:
            g.mid(-4,'15:59:58    /    07',4)
            g.say(6,'博士，明天也一起喝茶吧。',239.65,3,5)
    else:
        after(g)

def after(g):
    t,x=g.t,g.x
    if t<256.36:
        g.mid(-6,'UNIT 07    /    OVERLOAD',6 if t<247.79 else 2)
        for j,(name,end) in enumerate([('OPTICS',247.79),('VOICE',252.94),('MEMORY',255.51),('HEART',DURATION+1)]):
            g.at(x-13,-3+2*j,name,2)
            g.at(x+6,-3+2*j,'ONLINE' if t<end else 'OFFLINE',5 if j==3 else 4 if t<end else 9)
        # The voice cuts out on the pluck. No cursor after that.
        g.say(6,'博士，茶好',249.51,4 if t<252.94 else 7,1.65)
    elif t<266.65:
        g.mid(-6,'16:00:00' if t<263.22 else '16:00:00     /     次日',2)
        g.cups((True,True),(t<259.79,t<259.79),True)
        if t<259.79:g.say(6,'水温，八十五度。',256.36,5,5)
        elif t<263.22:
            g.mid(6,str(85-round(64*span(t,259.79,262.95)))+' C',2)
        else:g.say(6,'水温，二十一度。',263.22,2,5)
    elif t<277.4:
        g.mid(-5,'16:00     /     EVERY DAY',9)
        g.at(x-12,-2,'CUPS',2)
        g.at(x+6,-2,'02',3)
        if t>=268.36:
            g.at(x-12,0,'HUMAN',2)
            g.at(x+6,0,'00',3)
        if t>=270.08:
            g.at(x-12,2,'UNIT 07',2)
            g.at(x+6,2,'OFFLINE',9)
        if t>=271.88:
            g.at(x-12,4,'HEART',5)
            g.at(x+6,4,'ONLINE',5 if (t-271.88)%1.72<.43 else 8)
    elif t<281.9:
        g.mid(-2,'第 二 只 杯 子',5)
        g.mid(0,'K O K O R O',3)
        g.mid(3,'ココロ    /    トラボルタP feat. 鏡音リン',2)

def draw(t,w=108,h=32):
    t=max(0,min(t,DURATION))
    g=Frame(t,w,h)
    if t<246.08 and not 184.36<=t<192.08:g.header()
    if t<90.08:opening(g)
    elif t<192.08:awaken(g)
    else:reply(g)
    g.rails()
    g.ambient()
    g.spectrum()
    for start,end,caption in CAPTIONS:
        if start<=t<end:
            g.put((w-width(caption))//2,h-3,caption,3)
            break
    return g

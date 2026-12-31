"""Local Windows console player, using the actual WAV playhead."""
import ctypes, sys, os, msvcrt, time, argparse
from film import ROOT, CHAPTERS, DURATION, width, Frame
from motion import draw, PAL

def mci(command):
    buf=ctypes.create_unicode_buffer(512)
    code=ctypes.windll.winmm.mciSendStringW(command,buf,512,None)
    if code:
        ctypes.windll.winmm.mciGetErrorStringW(code,buf,512)
        raise RuntimeError(buf.value)
    return buf.value

def color(n):
    r,g,b=bytes.fromhex(PAL[n])
    return f'\033[38;2;{r};{g};{b}m'
COLORS=list(map(color,range(len(PAL))))
BG='\033[48;2;8;19;23m'
def display(g,w,h,cache=None):
    # Avoid clearing the full screen at 20 Hz. Repaint only changed rows.
    rows=[[] for _ in range(g.h)]
    for x,y,s,c in g.items:
        rows[y].append((x,s,c))
    out=[BG]
    for y,row in enumerate(rows):
        if cache is not None and row==cache.get(y):continue
        if cache is not None:cache[y]=row
        out.append(f'\033[{y+1};1H\033[2K')
        for x,s,c in row:
            out.append(f'\033[{x+1}G{COLORS[c]}{s}')
    return ''.join(out)

def show(t,w,h,mode,cache=None):
    if w<64 or h<23:
        return '\033[H\033[2J'+COLORS[5]+'Resize to 64 x 23   /   Q quit'[:w-1]
    cols,rows=w-1,h-1
    if mode in ('ready','end'):
        g=Frame(t,cols,rows)
        g.header()
        g.rails()
        g.big('KOKORO',4,mask=[5,5,5,4,4,4])
        g.mid(-6,'第 二 只 杯 子',5)
        g.mid(5,'ココロ  /  トラボルタP feat. 鏡音リン',3)
        g.mid(7,'[ SPACE ]  播放' if mode=='ready' else '[ R ]  重看    [ Q ]  退出',4)
    else:
        g=draw(t,cols,rows)
    label='SPACE 播放 / 暂停    左右 5s    1-8 分章    R 重看    Q 退出'
    if mode=='play' and (t>=246.08 or 184.36<=t<192.08):label=''
    if mode=='pause':label='已暂停   /   SPACE 继续     R 重看     Q 退出'
    bar=f'\033[{h};1H\033[2K'+COLORS[2]+' '*((w-width(label))//2)+label
    if cache is not None:
        if cache.get(-1)==bar:bar=''
        else:cache[-1]=bar
    return display(g,w,h,cache)+bar

def run(start,auto,limit):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError('请在 Windows Terminal 里运行 play.cmd')
    kernel=ctypes.windll.kernel32
    handle=msvcrt.get_osfhandle(sys.stdout.fileno())
    old=ctypes.c_ulong()
    if not kernel.GetConsoleMode(handle,ctypes.byref(old)):
        raise RuntimeError('Console unavailable')
    sys.stdout.reconfigure(encoding='utf-8')
    mci(f'open "{ROOT / "tea.wav"}" type waveaudio alias tea wait')
    mode='ready'
    small=False
    size=None
    def seek(pos,play):
        nonlocal mode
        ms=round(max(0,min(pos,DURATION))*1000)
        mci(f'seek tea to {ms} wait')
        if ms>=round(DURATION*1000):mode='end'
        elif play:
            mode='play'
            if not small:mci('play tea')
        else:mode='pause'
    try:
        mci('set tea time format milliseconds')
        kernel.SetConsoleMode(handle,old.value|4)
        sys.stdout.write('\033[?1049h\033[?25l'+BG+'\033[2J')
        if start or auto:seek(start,auto)
        then=time.perf_counter()
        previous=None
        cache={}
        while True:
            before=time.perf_counter()
            t=int(mci('status tea position'))/1000
            if limit and before-then>=limit:break
            w,h=os.get_terminal_size()
            if size!=(w,h):
                size=(w,h)
                cache.clear()
                sys.stdout.write(BG+'\033[2J')
                now=w<64 or h<23
                if small!=now and mode=='play':
                    mci('pause tea wait' if now else 'play tea')
                small=now
            if mode=='play' and not small and t>=DURATION-.06 and mci('status tea mode')=='stopped':
                mode='end'
            if previous!=(size,t,mode):
                sys.stdout.write(show(t,w,h,mode,cache))
                sys.stdout.flush()
                previous=(size,t,mode)
            while msvcrt.kbhit():
                key=msvcrt.getwch().lower()
                if key in ('q','\x1b','\x03'):return
                if key in ('\0','\xe0'):
                    direction=msvcrt.getwch()
                    if direction in ('K','M'):
                        seek(int(mci('status tea position'))/1000+(5 if direction=='M' else -5),mode!='pause')
                elif key in '12345678':seek(CHAPTERS[int(key)-1][0],True)
                elif key=='r':seek(0,True)
                elif key in (' ','\r') and not small:
                    if mode=='play':
                        mci('pause tea wait')
                        mode='pause'
                    elif mode=='end':seek(0,True)
                    else:
                        mci('play tea')
                        mode='play'
            time.sleep(max(.001,.05-time.perf_counter()+before))
    finally:
        try:mci('close tea wait')
        finally:
            sys.stdout.write('\033[0m\033[?25h\033[?1049l')
            sys.stdout.flush()
            kernel.SetConsoleMode(handle,old.value)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--autoplay',action='store_true')
    parser.add_argument('--start',type=float,default=0)
    parser.add_argument('--limit',type=float)
    args=parser.parse_args()
    try:run(args.start,args.autoplay,args.limit)
    except KeyboardInterrupt:pass

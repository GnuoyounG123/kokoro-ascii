import time
import film, motion
def check(w,h,step):
    count=0
    frames=0
    t0=time.monotonic()
    for i in range(0,round(20*film.DURATION),step):
        t=i/20
        g=motion.draw(t,w,h)
        ref=film.draw(t,w,h)
        assert g.lines==ref.lines and g.items[:len(ref.items)]==ref.items,(w,h,t)
        if 184.36<=t<192.08 or t>=277.4:assert g.items==ref.items
        rows=[bytearray(w) for j in range(h)]
        for j,(x,y,s,c) in enumerate(g.items):
            z=x+film.width(s)
            assert 0<=x<z<=w and 0<=y<h and 0<=c<len(motion.PAL),(t,x,y,s,c)
            if j>=len(ref.items):
                assert not any(rows[y][x:z]),(w,h,t,x,y,s,c)
                # The optical sensor's centre is drawn with a lower-case o.
                assert all(not ch.isalnum() or (ch=='o' and 112.8<=t<114.94) for ch in s),(t,x,y,s)
                count+=1
            rows[y][x:z]=b'\1'*(z-x)
        frames+=1
    print(w,h,frames,'frames;',count,'runs verified',round(time.monotonic()-t0,2),'s',flush=True)
if __name__=='__main__':
    check(108,32,1)
    for wh in [(63,22),(72,22),(79,23),(83,24),(93,26),(94,27),(120,36),(148,41),(168,50),(200,58),(240,65),(300,83),(96,66),(77,70),(310,25),(64,90)]:
        check(*wh,13)

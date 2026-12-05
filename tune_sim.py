"""Offline port of web/index.html physics; Kev modelled as 'flap iff offset > 0'. Grid-search LOOK/SHIFT."""
import random, itertools, sys
W,H,G,FLAP,MAXF,BX,R,PW,GH=420,640,1900,-520,920,118,15,68,86
speed=lambda s:min(150+s*3.2,265); gapf=lambda s:max(178-s*1.6,132); spc=lambda s:max(238-s*1.1,195)
def crect(cx,cy,r,rx,ry,rw,rh):
    nx=max(rx,min(cx,rx+rw)); ny=max(ry,min(cy,ry+rh)); return (cx-nx)**2+(cy-ny)**2<r*r
def play(look,shift,run_frames,seed,cap=60*120):
    rnd=random.Random(seed); y,v,score=H*.42,0.,0; pipes=[]
    def spawn(x):
        g=gapf(score); pipes.append([x,90+rnd.random()*(H-GH-180-g),g,False])
    spawn(W+120); v=FLAP; f=0
    while f<cap:
        if f%run_frames==0:
            p=next(q for q in pipes if q[0]+PW>BX-R)
            off=y+v*look+.5*G*look*look-(p[1]+p[2]/2)-shift
            if off>0: v=FLAP
        dt=1/60; f+=1; v=min(v+G*dt,MAXF); y+=v*dt
        if y<R: y,v=R,0
        for p in pipes: p[0]-=speed(score)*dt
        if pipes[-1][0]<W-spc(score): spawn(W)
        pipes=[p for p in pipes if p[0]>-PW-10]
        for p in pipes:
            if not p[3] and BX>p[0]+PW/2: p[3]=True; score+=1
            if crect(BX,y,R,p[0],0,PW,p[1]) or crect(BX,y,R,p[0],p[1]+p[2],PW,H-GH-p[1]-p[2]): return score
        if y+R>=H-GH: return score
    return score
if __name__=="__main__":
    res=[]
    for run in (2,3,5):
      for look in (0.02,0.05,0.08,0.12):
        for shift in (-10,0,10,20,30,40):
            sc=[play(look,shift,run,s) for s in range(12)]
            res.append((sum(sc)/len(sc),run,look,shift))
    for r in sorted(res,reverse=True)[:8]: print("mean %.1f run_frames %d look %.2f shift %d"%r)

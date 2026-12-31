"""Pre-renders the Game Boy Color world: textured ground, horizon and props, tilted with the jet's bank.
Every (theme, bank angle) is a 16-phase loop. The console streams one phase per frame, so a frame may only
use 188 distinct tiles; tiles are merged by how alike they look over the whole loop."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools'))
from artkit import *
W,H=160,168; HOR=72; FOC=150.; CAM=40.; PH=16; MAXT=188   # 84 blocks in VBlank + 104 in the HBlanks left over by the jet's own 24
ANG=[0,6,12,18,24]; ROLL=[54,90,126,162]          # fine bank steps, then barrel-roll steps
KINDS=['sea','desert','forest','city','ice','lava','cloud','base']
@njit(cache=True)
def shade(out,ca,sa,cy,camz,tex,skyg,rid,ridm,haze,pim,pa,px,pz,ph,pk,ss):
    h,w=out.shape[0],out.shape[1]; n=tex.shape[0]; np_=len(px)
    for y in range(h):
        for x in range(w):
            r=g=b=0.
            for j in range(ss):
                for i in range(ss):
                    X=x+(i+.5)/ss-w/2; Y=y+(j+.5)/ss-cy
                    xr=ca*X+sa*Y; yr=-sa*X+ca*Y
                    if yr<=0:
                        u=int(-yr); q=skyg[min(u,len(skyg)-1)]; c0,c1,c2=q[0],q[1],q[2]
                        if u<rid.shape[0]:
                            t=int(xr*1.1+400)%256
                            if ridm[u,t]>0: m=ridm[u,t]; c0=c0*(1-m)+rid[u,t,0]*m; c1=c1*(1-m)+rid[u,t,1]*m; c2=c2*(1-m)+rid[u,t,2]*m
                    else:
                        z=CAM*FOC/max(yr,.4); wx=xr*z/FOC; wz=z+camz
                        q=tex[int(wz)%n,int(wx+64)%n]; f=min(.92,max(0.,(z-150)/900)); c0,c1,c2=q[0]*(1-f)+haze[0]*f,q[1]*(1-f)+haze[1]*f,q[2]*(1-f)+haze[2]*f
                    for k in range(np_):                       # far to near
                        sc=FOC/pz[k]; ps=pim.shape[1]; hh=ph[k]*sc; if_=hh/ps
                        bx=(xr-px[k]*sc)/if_+ps/2; by=(yr-CAM*sc)/if_+ps
                        if bx>=0 and bx<ps and by>=0 and by<ps:
                            if pa[pk[k],int(by),int(bx)]>.5:
                                q=pim[pk[k],int(by),int(bx)]; f=min(.85,max(0.,(pz[k]-200)/900)); c0,c1,c2=q[0]*(1-f)+haze[0]*f,q[1]*(1-f)+haze[1]*f,q[2]*(1-f)+haze[2]*f
                    r+=c0;g+=c1;b+=c2
            out[y,x,0]=r/ss/ss;out[y,x,1]=g/ss/ss;out[y,x,2]=b/ss/ss
HT=dict(sea=(26,30,14),desert=(62,30,56),forest=(48,36,18),city=(84,56,70),ice=(66,40,34),lava=(64,36,50),cloud=(26,24,22),base=(80,44,66))
def setup(k):
    T=THEMES[k]; t,p=ground(k); tex=np.array(p)[t]
    # push contrast: only four colours per tile survive, and motion has to read at 60 Hz
    m=tex.mean((0,1)); tex=np.clip(m+(tex-m)*1.25,0,255)
    r,mk=skyband(k,256,34); G=np.array(ramp(T['sky'],100))[::-1].copy()
    ims,al=[],[]
    for (me,) in props(k):
        V=np.array(me.v); ht=V[:,1].max(); wd=np.abs(V[:,0]).max()*2; s=60/max(ht,wd); f,a=render(me,64,64,s,cam_pitch=4,cy=30,ss=4,amb=.5); f[a<=0]=0; ims.append(f); al.append(a)
    rs=np.random.RandomState(12); P=[]
    for i in range(5):
        side=-1 if i%2 else 1; kd=[0,1,2,1,0][i]; P.append((side*(62+rs.randint(0,95)),i*25.6,HT[k][kd]*1.0,kd))
    return dict(tex=tex,sky=G,rid=r[::-1].copy(),ridm=mk[::-1].copy(),haze=np.array(T['sky'][3],float),pim=np.array(ims),pa=np.array(al),P=P)
def frame(S,ang,phase,ss=2):
    camz=phase*128./PH; L=[]
    for x,z0,h,kd in S['P']:
        for rep in range(9):
            z=z0+rep*128-camz
            if z<34: z+=9*128
            L.append((z,x,h,kd))
    L.sort(reverse=True); L=np.array(L); a=np.radians(-ang); out=np.zeros((H,W,3))
    shade(out,np.cos(a),np.sin(a),float(HOR if ang<=24 else 68),camz,S['tex'],S['sky'],S['rid'],S['ridm'],S['haze'],S['pim'],S['pa'],L[:,1].copy(),L[:,0].copy(),L[:,2].copy(),L[:,3].astype(np.int64),ss)
    return out
WT=np.sqrt(np.array([.3,.55,.2]))
def cells(im): return im.reshape(H//8,8,W//8,8,3).transpose(0,2,1,3,4).reshape(-1,64,3)
def cells2(im): h,w=im.shape[:2]; return im.reshape(h//8,8,w//8,8,3).transpose(0,2,1,3,4).reshape(-1,64,3)
def palettes(tiles,n=7,it=9,seed=2):
    """split tiles over n 4-colour palettes"""
    rs=np.random.RandomState(seed); X=tiles*WT; f=np.concatenate([X.mean(1),X.std(1)*.7],1); C=f[rs.choice(len(f),n,False)]
    for _ in range(12):
        a=((f[:,None]-C)**2).sum(-1).argmin(1); C=np.array([f[a==j].mean(0) if (a==j).any() else f[rs.randint(len(f))] for j in range(n)])
    for _ in range(it):
        P=np.array([kmeans(X[a==j] if (a==j).any() else X[rs.choice(len(X),4)],4,8) for j in range(n)])
        e=np.stack([((X[:,:,None]-P[j])**2).sum(-1).min(-1).sum(-1) for j in range(n)],1); a=e.argmin(1)
    return P/WT
@njit(cache=True)
def _merge(D,n,target,w):
    alive=np.ones(n,np.bool_); par=np.arange(n); left=n
    while left>target:
        bi=bj=-1; bd=1e30
        for i in range(n):
            if not alive[i]: continue
            for j in range(i+1,n):
                if alive[j]:
                    d=D[i,j]*w[i]*w[j]/(w[i]+w[j])
                    if d<bd: bd=d;bi=i;bj=j
        for k in range(n):       # average linkage
            if alive[k]: v=(D[bi,k]*w[bi]+D[bj,k]*w[bj])/(w[bi]+w[bj]); D[bi,k]=v; D[k,bi]=v
        w[bi]+=w[bj]; alive[bj]=False
        for k in range(n):
            if par[k]==bj: par[k]=bi
        left-=1
    return par
B4=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.47); DITH=np.tile(B4,(2,2)).reshape(64)[:,None]
def encode(frames,P):
    """frames (n,H,W,3) -> map idx, attr(pal|xflip<<5), tile bytes per phase"""
    C=np.stack([cells(f) for f in frames],1); n,ph=C.shape[:2]; Q=C*WT; PW=P*WT      # cell, phase, 64, 3
    e=np.stack([((Q[:,:,:,None]-PW[j])**2).sum(-1).min(-1).sum((1,2)) for j in range(len(P))],1); pal=e.argmin(1)
    lo=C.reshape(n,ph,4,2,4,2,3).mean((3,5)).reshape(n,-1)*np.tile(WT,ph*16); hi=C.reshape(n,-1)*np.tile(WT,ph*64)
    s=(hi**2).sum(1); D=np.maximum(0,s[:,None]+s[None]-2*hi@hi.T); D+= (pal[:,None]!=pal[None])*1e7*ph
    wt=np.ones(n); row=np.arange(n)//20; wt[row>=20]=.35; wt[row<2]=.5
    par=_merge(D.copy(),n,MAXT,wt.copy()); reps=np.unique(par); idx=np.searchsorted(reps,par); out=[]
    m=np.stack([np.average(C[par==r],axis=0,weights=wt[par==r]) if (par==r).sum()>1 else C[r] for r in reps])
    # a merged average turns to mush when members differ, so keep the member closest to it
    for q,r in enumerate(reps):
        mem=np.where(par==r)[0]
        if len(mem)>1: m[q]=C[mem[((C[mem]-m[q])**2).sum((1,2,3)).argmin()]]
    pr=pal[reps]
    for p in range(ph):
        x=(m[:,p]+DITH*13)*WT; t=np.stack([((x[i][:,None]-PW[pr[i]])**2).sum(-1).argmin(-1) for i in range(len(reps))]); out.append(t.astype(np.uint8))
    return idx.astype(np.uint8),pal.astype(np.uint8),out
def build(k):
    S=setup(k); smp=np.concatenate([cells(frame(S,a,p,1)) for a,p in((0,0),(0,5),(0,11),(12,3),(24,9),(72,2))]); P=palettes(smp)
    # colour 0 of palette list is irrelevant for BG; sort dark->light for tidy fades
    P=np.array([q[np.argsort(q.sum(1))] for q in P]); R=[]
    for a in ANG: R.append((a,)+encode(np.array([frame(S,a,p) for p in range(PH)]),P))
    for a in ROLL: R.append((a,)+encode(np.array([frame(S,a,p) for p in(0,4,8,12)]),P))
    return P,R
# the light changes with every wave: (multiplier, added colour) at the end of the sector, plus an optional halfway key
LIGHT=dict(sea=(((1.08,.98,.80),(18,6,-8)),((1.05,.62,.56),(34,4,10))),desert=(((1.05,.92,.80),(10,0,-6)),((.92,.52,.50),(26,0,14))),
 forest=(((.62,.70,.80),(0,4,10)),((1.06,1.04,.86),(14,10,0))),city=(((1.12,.95,1.15),(8,0,16)),((.90,1.02,1.20),(0,10,30))),
 ice=(((.72,.82,1.0),(0,0,8)),((.48,.78,.76),(4,18,22))),lava=(((1.12,.92,.86),(12,0,0)),((1.25,1.02,.80),(26,6,0))),
 cloud=(((.82,.70,.95),(0,0,10)),((.46,.46,.80),(0,0,18))),base=(((1.1,.82,.82),(14,0,0)),((.80,.86,1.12),(0,4,20))))
def light(k,P):
    """8 steps of the sector's palettes and a lightning step"""
    K=[((1,1,1),(0,0,0))]+list(LIGHT[k]); o=[]
    for i in range(8):
        t=i/7*2; a=min(int(t),1); f=t-a; m=np.array(K[a][0])*(1-f)+np.array(K[a+1][0])*f; d=np.array(K[a][1])*(1-f)+np.array(K[a+1][1])*f; o.append(np.clip(P*m+d,0,255))
    return o+[np.clip(P*.55+np.array([120,128,140]),0,255)]
def decode(P,r,p):
    a,idx,pal,T=r; im=np.zeros((H,W,3)); t=T[p]
    for c in range(len(idx)):
        y,x=c//20*8,c%20*8; im[y:y+8,x:x+8]=P[pal[c]][t[idx[c]]].reshape(8,8,3)
    return im
if __name__=='__main__':
    import time; t0=time.time(); rows=[]
    for k in sys.argv[2:]:
        P,R=build(k); rows.append(np.hstack([decode(P,R[0],0),decode(P,R[0],2),decode(P,R[2],4),decode(P,R[4],8),decode(P,R[6],1),frame(setup(k),0,0)])); print(k,time.time()-t0)
    Image.fromarray(np.vstack(rows).clip(0,255).astype('uint8')).save(sys.argv[1])

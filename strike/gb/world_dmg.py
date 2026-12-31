"""Original Game Boy world data: a perspective floor driven per scanline, plus tilting horizon strips.
Floor: 32 stored lines hold two bit patterns in perspective. Each screen line picks a stored line (SCY), slides it
(SCX) and recolours it (BGP) for its depth, so the whole textured plane moves every frame without touching VRAM."""
from artkit import *
KINDS=['sea','desert','forest','city','ice','lava','cloud','base']
D0,ND=16,88; K=32; TILT=[0,4,8]; PH=16
per=lambda d:d*.667
def lineof(d): return int(round((d-D0)*(K-1)/(ND-1)))
# (bit A, bit B) pattern across one cell, f in 0..1 ; q = second hash per stored line
def bitsAB(k,f,ln):
    a=f<.5
    if k=='sea': return a,(abs(f-.22)<.13)|(abs(f-.8)<.06)
    if k=='desert': return (f<.6),(abs(f-.62)<.10)
    if k=='forest': return a,(abs(f-.25)<.12)|(abs(f-.72)<.10)
    if k=='city': return a,(f<.09)|(abs(f-.5)<.045)
    if k=='ice': return (f<.42),(abs(f-.45)<.05)|(abs(f-.9)<.04)
    if k=='lava': return a,(abs(f-.5)<.09)
    if k=='cloud': return (f<.5),(abs(f-.5)<.14)|(f<.12)|(f>.88)
    return a,(f<.05)|(f>.95)
# rows of the world repeating with depth: each is shade for index 0..3 (A + 2B)   0 white .. 3 black
ROWS={'sea':[(2,1,2,0),(2,2,1,2),(1,2,1,1),(2,2,0,2),(2,1,2,2),(2,2,1,0),(1,2,2,1),(2,2,1,1)],
 'desert':[(1,0,2,1),(1,0,2,2),(0,1,2,1),(0,1,1,2),(1,0,3,1),(0,0,2,1),(0,1,2,2),(1,1,2,0)],
 'forest':[(2,1,3,3),(2,1,2,3),(1,2,3,2),(1,2,3,3),(2,1,3,1),(2,2,3,3),(1,2,0,2),(1,1,3,2)],
 'city':[(3,2,1,1),(3,2,1,0),(3,2,1,1),(1,1,0,0),(2,3,1,1),(2,3,0,1),(2,3,1,1),(1,1,0,0)],
 'ice':[(0,1,2,2),(0,1,0,2),(0,0,2,1),(1,0,1,2),(1,0,2,1),(0,1,1,3),(0,0,2,2),(1,0,0,2)],
 'lava':[(3,3,1,0),(3,2,0,1),(3,3,1,1),(2,3,0,0),(3,3,1,1),(3,2,0,0),(2,3,1,0),(3,3,0,1)],
 'cloud':[(1,0,1,0),(1,0,0,1),(0,0,1,0),(0,1,0,0),(1,1,0,1),(0,1,1,0),(0,1,0,0),(1,0,0,1)],
 'base':[(2,3,1,1),(2,3,1,1),(2,3,1,1),(0,0,0,0),(3,2,1,1),(3,2,1,1),(3,2,1,1),(1,1,1,1)]}
SKY={'sea':0,'desert':0,'forest':0,'city':3,'ice':0,'lava':2,'cloud':1,'base':3}
FAR={'sea':1,'desert':0,'forest':1,'city':2,'ice':0,'lava':3,'cloud':0,'base':2}
def ridge(k):
    r,m=skyband(k,256,30); l=r@np.array([.33,.5,.17]); o=np.full(l.shape,-1); v=l[m>.5]; t=np.percentile(v,(30,70))
    if k in('sea','cloud'): q=np.where(l<t[0],1,0); q=np.where((m>.5)&~np.roll(m>.5,1,0),2 if k=='sea' else 3,q)
    elif k in('city','base'): q=np.where(l>150,0,2)
    elif k=='lava': q=np.where(l>150,0,3)
    else: q=np.where(l<t[0],2,np.where(l<t[1],1,0)); q=np.where((m>.5)&~np.roll(m>.5,1,0),3,q)
    o[m>.5]=q[m>.5]; return o[::-1]
B4=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16
def strip(k,ang):
    """48 lines (d = -32..15) x 160"""
    R=ridge(k); o=np.zeros((48,160),int); a=np.radians(ang); s=SKY[k]
    for y in range(48):
        for x in range(160):
            X,Y=x-79.5,y-32+.5; yr=np.sin(a)*X+np.cos(a)*Y; xr=np.cos(a)*X-np.sin(a)*Y
            if yr<0:
                u=int(-yr); v=s-(1 if s and (u<14 and B4[y%4,x%4]>u/14) else 0)
                if u<30:
                    q=R[u,int(xr+300)%256]
                    if q>=0: v=q
            else: v=FAR[k] if yr>1.2 else (3 if s<2 else 0)
            o[y,x]=v
    return o
# ---- barrel roll: 11 full pictures on the way round. The first and last must fit beside the level view, so they get
# 42 tiles; the rest get 84. Tile data, then the 20x17 map twice (for the two places the tiles can live).
RN,RFULL,RHY=11,84,52
RANG=[(i+.5)*360/RN for i in range(RN)]
def rolled(k,ang,ph):
    R=ridge(k); s=SKY[k]; a=np.radians(ang); Y,X=np.mgrid[:136,:160]; X=X-79.5; Y=Y-RHY+.5; yr=np.sin(a)*X+np.cos(a)*Y; xr=np.cos(a)*X-np.sin(a)*Y
    o=np.full((136,160),s); rows=ROWS[k]
    for y in range(136):
        for x in range(160):
            v=yr[y,x]
            if v<0:
                u=int(-v)
                if s and u<14 and B4[y%4,x%4]>u/14: o[y,x]=s-1
                if u<30:
                    q=R[u,int(xr[y,x]+300)%256]
                    if q>=0: o[y,x]=q
            elif v<=1.2: o[y,x]=3 if s<2 else 0
            elif v<D0+2: o[y,x]=FAR[k]
            else:
                f=(xr[y,x]/per(v)+.5)%1; A,B=bitsAB(k,f,0); o[y,x]=rows[int((6000/v+ph*8)/16)%8][int(bool(A))+2*int(bool(B))]
    return o
def roll_pic(a):
    k,n=a; t,ix=merge(cells(rolled(k,RANG[n],n*6)),42 if n in(0,RN-1) else RFULL); return t,ix
def merge(t,target):
    """greedy merge of 8x8 index tiles; returns unique list and index per tile"""
    u,ix=np.unique(t.reshape(len(t),-1),axis=0,return_inverse=True); ix=ix.reshape(-1); n=np.bincount(ix).astype(float); u=u.astype(float); al=list(range(len(u))); mp=np.arange(len(u))
    D=((u[:,None]-u[None])**2).sum(-1); np.fill_diagonal(D,1e9)
    while len(al)>target:
        sub=D[np.ix_(al,al)]*np.minimum.outer(n[al],n[al]); np.fill_diagonal(sub,1e9); i,j=np.unravel_index(sub.argmin(),sub.shape); i,j=al[i],al[j]
        if n[i]<n[j]: i,j=j,i
        n[i]+=n[j]; mp[mp==j]=i; al.remove(j)
    pos={v:i for i,v in enumerate(al)}; return u[al].astype(int).reshape(-1,8,8),np.array([pos[mp[i]] for i in ix])
def cells(im): h,w=im.shape; return im.reshape(h//8,8,w//8,8).transpose(0,2,1,3).reshape(-1,8,8)
NSTRIP=42; NFLOOR=112
def floor(k):
    im=np.zeros((K,256),int)
    for i in range(K):
        d=D0+i*(ND-1)/(K-1); p=per(d)
        for x in range(256): f=((x+.5-128)/p)%1; a,b=bitsAB(k,f,i); im[i,x]=int(bool(a))+2*int(bool(b))
    return im
def bgp(k):
    T=np.zeros((PH,128),np.uint8); R=ROWS[k]
    for ph in range(PH):
        for i in range(ND):
            z=6000/(i+D0); r=R[int((z+ph*8)/16)%8]; T[ph,i]=r[0]|r[1]<<2|r[2]<<4|r[3]<<6 if i>3 else FAR[k]*0x55 if i<2 else r[0]|r[1]<<2|r[0]<<4|r[1]<<6
    return T
def preview(k,ang=0,ph=0,lat=0):
    o=np.zeros((136,160),int); hy=52; S=strip(k,ang); F=floor(k); T=bgp(k); o[:hy-32]=SKY[k]; o[hy-32:hy+16]=S
    for y in range(hy+16,136):
        i=y-hy-16; d=i+D0; sc=48+int(round((((lat+ang*.85)/32+.5)%1-.5)*per(d))); v=T[ph,i]; o[y]=(v>>(2*F[lineof(d)][sc:sc+160]))&3
    return o
def picture(im):
    l=(im@np.array([.33,.5,.17])); B=np.tile(B4,(36,40))-.47; q=3-np.clip(np.round((np.clip(l,0,255)/255)**.72*3+B*.85),0,3).astype(int); return q
def export(put,arr,H,bits,pictures):
    H.append(f'#define FL_LINES {ND}\n#define FL_D0 {D0}\n#define NSTRIP {NSTRIP}\n#define NFLOOR {NFLOOR}')
    for n,im in zip(('TITLE','ENDING','DECK'),pictures()):
        t,ix=merge(cells(picture(im)),250); put(n+'_T',b''.join(bits(x) for x in t)); put(n+'_M',bytes(((int(i)+128)&255) for i in ix))
    arr('scyT',[lineof(d)+22*8-d for d in range(D0,D0+ND)])         # floor lives on map rows 22..25
    lt=[]
    for l in range(32): lt+=[48+int(round(((l/32+.5)%1-.5)*per(d))) for d in range(D0,D0+ND)]
    put('SCXT',bytes(int(v)&255 for v in lt)); sb=[];sa=[];sn=[];fb=[];fa=[];bb=[];ba=[];fmb=[];fma=[]
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex: RP=list(ex.map(roll_pic,[(k,n) for k in KINDS for n in range(RN)],chunksize=2))
    rb=[];ra=[]
    for m in(0,1):
        for i,(t,ix) in enumerate(RP):
            n=i%RN; small=n in(0,RN-1); N=42 if small else RFULL; I=ix.reshape(17,20)
            if m: t=t[:,:,::-1]; I=I[:,::-1]
            mp=b''.join(bytes((int(v)+b)&255 for v in I.reshape(-1)) for b in((STA,STB) if small else (0,STA)))
            a=put(None,b''.join(bits(x) for x in t).ljust(N*16,b'\0')+mp); rb.append(a[0]);ra.append(a[1])
    arr('ro_bank',rb);arr('ro_addr',ra,'uint16_t')
    arr('ro_c',[int(round(64*np.cos(np.radians(a)))) for a in RANG],'int8_t');arr('ro_s',[int(round(64*np.sin(np.radians(a)))) for a in RANG],'int8_t')
    put('SKYROWS',bytes([SKYT])*200)
    H.append(f'#define RN {RN}\n#define RFULL {RFULL}\n#define RHY {RHY}')
    for k in KINDS:
        t,ix=merge(cells(floor(k)),NFLOOR); a=put(None,b''.join(bits(x) for x in t).ljust(NFLOOR*16,b'\0')); fb.append(a[0]);fa.append(a[1])
        a=put(None,bytes((int(i)+FLB)&255 for i in ix)); fmb.append(a[0]);fma.append(a[1])
        a=put(None,bgp(k).tobytes()); bb.append(a[0]);ba.append(a[1])
        for m in(0,1):
            for ang in TILT:
                S=strip(k,-ang if m else ang); t,ix=merge(cells(S),NSTRIP); mp=[bytes((int(i)+b)&255 for i in ix) for b in(STA,STB)]
                a=put(None,b''.join(bits(x) for x in t).ljust(NSTRIP*16,b'\0')+mp[0]+mp[1]); sb.append(a[0]);sa.append(a[1])
    arr('st_bank',sb);arr('st_addr',sa,'uint16_t');arr('fl_bank',fb);arr('fl_addr',fa,'uint16_t');arr('fm_bank',fmb);arr('fm_addr',fma,'uint16_t');arr('bg_bank',bb);arr('bg_addr',ba,'uint16_t'); arr('sky_shade',[SKY[k] for k in KINDS])
    H.append(f'#define T_FLOOR {FLB}\n#define T_STA {STA}\n#define T_STB {STB}\n#define T_SKY {SKYT}\n#define HUDBASE {STB+NSTRIP}')
SKYT=NFLOOR; FLB=0; STA=128; STB=STA+NSTRIP     # signed tile addressing: nothing may straddle 127/128. tile numbers 0..127 = 9000, 128..255 = 8800
if __name__=='__main__':
    import sys; S=np.array([(224,248,208),(136,192,112),(52,104,86),(8,24,32)]); rows=[]
    for k in KINDS: rows.append(np.hstack([preview(k,0,0),preview(k,0,3),preview(k,4,5),preview(k,8,8),preview(k,-8,2)]))
    Image.fromarray(S[np.vstack(rows)].astype('uint8')).save(sys.argv[1]); print([len(np.unique(cells(floor(k)).reshape(-1,64),axis=0)) for k in KINDS],[len(np.unique(cells(strip(k,8)).reshape(-1,64),axis=0)) for k in KINDS])

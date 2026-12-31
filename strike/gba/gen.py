"""Builds every GBA graphic: affine-ready sprites, 8bpp ground/sky textures, palettes, title pictures."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools'))
from concurrent.futures import ProcessPoolExecutor
from artkit import *
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True)
def c15(c): r,g,b=[int(min(255,max(0,v))/255*31+.5) for v in c]; return r|g<<5|b<<10
def pal(cs,n=16): return np.array(([0]+[c15(c) for c in cs]+[0]*n)[:n],np.uint16)
def tiles4(ix):
    h,w=ix.shape; o=bytearray()
    for y in range(0,h,8):
        for x in range(0,w,8):
            t=ix[y:y+8,x:x+8]; o+=bytes((t[:,0::2]|t[:,1::2]<<4).astype(np.uint8).tobytes())
    return bytes(o)
def w(name,b): open(f'{OUT}/{name}.bin','wb').write(b if isinstance(b,(bytes,bytearray)) else b.tobytes())
INK=(18,20,30)
def fit(frames,k=14):
    px=np.concatenate([r[a>.6] for r,a in frames]); return [INK]+[tuple(c) for c in kmeans(px,k)]
def q(fr,p,o=True): 
    i=quant(fr[0],fr[1],p,.5); return outline(i,1) if o else i

# ---- player: bank -45..45 in 7.5 deg steps x pitch 3 x burner 2, then 24-step rolls x burner 2
def _pl(a):
    r,p,b=a; return render(M.f14(30 if not b else 58,b),64,64,3.05,pitch=13+p*10,roll=r,ss=5,cy=1,yaw=r*.10 if abs(r)<=45 else 0)
def player():
    A=[(b,p,brn) for brn in(0,1) for p in(-1,0,1) for b in np.arange(-6,7)*7.5]+[(i*15.,0,brn) for brn in(0,1) for i in range(24)]
    with ProcessPoolExecutor(4) as ex: fr=list(ex.map(_pl,A,chunksize=8))
    P=fit(fr[::5]); P[-1]=(255,246,200); w('player',b''.join(tiles4(q(f,P)) for f in fr)); return P
def enemy(fn,span):
    m=fn(1); s=61/span; F=[]
    for yaw,pt in((0,10),(180,-9)):
        for sc in(1,.5): F.append(render(m,int(64*sc),int(32*sc),s*sc,yaw=yaw,pitch=pt,ss=6,cy=2*sc,amb=.5))
    P=fit(F[::2]); w('en_'+fn.__name__,b''.join(tiles4(q(f,P)) for f in F)); return P
BL=(-.12,.85,-.5)      # light for sprites stored as a mirrored half
def halfof(f,W=128,H=64): return f[0][:,:W//2],f[1][:,:W//2]
def big(fn,span,pitch=19):
    """boss or tanker from behind: left half of a 128x64 picture"""
    f=halfof(render(fn(1),128,64,122/span,pitch=pitch,ss=6,cy=2,amb=.5,persp=200,light=BL)); P=fit([f]); w('big_'+fn.__name__,tiles4(q(f,P))); return P
def drog(P):
    f=render(M.drogue(),32,32,13,ss=6,amb=.6); return tiles4(q(f,P))
def wreckpile(k):
    m=Mesh(); r=np.random.RandomState(k); c=((58,50,48),(84,72,66),(40,36,38),(120,70,44))
    for i in range(13): x,z,h_=r.uniform(-3,3),r.uniform(-1.5,1.5),r.uniform(.6,2.6); m.box(x-.7,x+.7,0,h_*(1.2-abs(x)/4),z-.5,z+.5,c[i%4])
    for i in range(5): x=r.uniform(-2.4,2.4); m.box(x-.3,x+.3,.2,r.uniform(1,2.4),-1.9,-1.7,(255,150,50) if i%2 else (255,220,110),1)
    return m
GND=dict(desert=(M.tank,M.sam,M.radar,M.fuel),ice=(M.radar,M.fuel,M.sam,M.tank),base=(M.flak,M.silo,M.fuel,M.sam))
def ground_set(k):
    fr=[]
    for m in [f() for f in GND[k]]+[wreckpile(5)]:
        V=np.array(m.v); s=min(29/V[:,1].max(),29/(2*np.abs(V[:,0]).max())); fr.append(render(m,32,32,s,cam_pitch=-10,cy=14.5,ss=6,amb=.55,light=(-.3,.8,-.6)))
    P=fit(fr); w('gnd_'+k,b''.join(tiles4(q(f,P)) for f in fr)); return P
def deck():
    fr=render(M.carrier(),128,128,4.7,cam_pitch=-13,persp=110,cy=27,ss=5,amb=.6); P=fit([fr],15)[:15]; ix=q(fr,P,False)
    w('carrier',b''.join(tiles4(ix[y:y+64,x:x+64]) for y in(0,64) for x in(0,64))); return P
def shape(txt,m):
    r=[l for l in txt.strip('\n').split('\n')]; n=max(len(l) for l in r); return np.array([[m.get(c,0) for c in l.ljust(n)] for l in r],np.uint8)
def center(a,h,w_):
    o=np.zeros((h,w_),np.uint8); y,x=(h-a.shape[0])//2,(w_-a.shape[1])//2; o[y:y+a.shape[0],x:x+a.shape[1]]=a; return o
def misc():
    pals={}
    # explosion 32x32 x5
    w('boom',b''.join(tiles4(np.where((f:=fireball(32,k,6))>0,f,0).astype(np.uint8)) for k in(0,1,2,3,4)));
    pals['fire']=FIREPAL+[(150,150,160),(200,200,210),(236,236,244),(255,255,255)]
    # reticle: open hexagon brackets
    Y,X=np.mgrid[:32,:32]-15.5; a=np.abs; r=np.maximum(a(X)*.9+a(Y)*.45,a(Y)); ring=(r>10.4)&(r<12.6)&(a(Y)>3.2); tick=((a(X)>11)&(a(X)<15.5)&(a(Y)<1)); dot=(a(X)<1.1)&(a(Y)<1.1)
    R=np.where(ring|tick|dot,1,0).astype(np.uint8); w('reticle',tiles4(outline(R,3)))
    L=np.zeros((16,16),np.uint8); 
    for s in((0,0),(0,1),(1,0),(1,1)):
        for i in range(5):
            y0=0 if not s[0] else 15; x0=0 if not s[1] else 15; sy=1 if not s[0] else -1; sx=1 if not s[1] else -1
            L[y0,x0+sx*i]=2; L[y0+sy*i,x0]=2; L[y0+sy,x0+sx*max(1,i)]=3; L[y0+sy*max(1,i),x0+sx]=3
    w('lock',tiles4(L)); pals['hud']=[(120,255,190),(255,72,56),(14,20,34),(255,255,255),(150,196,230),(255,200,70),(255,120,40),(60,74,100),(255,240,170)]
    # missiles (rear and front)
    fr=[render(M.missile(),16,16,6.6,pitch=8,ss=6),render(M.missile((240,240,240),(255,70,50)),16,16,7.6,yaw=180,pitch=-4,ss=6,amb=.7)]; P=fit(fr,12)
    w('missile',tiles4(q(fr[0],P))+tiles4(q(fr[1],P))); pals['missile']=P
    # smoke puffs (fire palette tail) and a gun tracer
    S=[]
    for s in(3,9): 
        n=fbm(16,16,3,s,3); d=np.hypot(X[:16,:16]+8,Y[:16,:16]+8)/8; v=(1.05-d)*2+(n-.5)*1.1; S.append(np.where(v>.95,11,np.where(v>.55,10,np.where(v>.2,9,0))).astype(np.uint8))
    T=np.zeros((16,16),np.uint8); d=np.hypot(X[:16,:16]+8,Y[:16,:16]+8); T[d<3.6]=4; T[d<2.5]=6; T[d<1.4]=7
    w('smoke',b''.join(map(tiles4,S+[T])))
    # sun glow (top left quarter, mirrored by the sprite hardware), lens ghost ring, rain streak (added on top of the picture by the blender)
    r=np.hypot(*(np.mgrid[:32,:32]-31.5))/2; g=np.clip(8.2-r*.62,0,7); g=np.where(r<4.4,7,g); g=np.floor(g+np.tile(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16,(8,8))*.9); g[r>14.5]=0; g=np.minimum(g,7)
    rr=np.hypot(X[:16,:16]+8,Y[:16,:16]+8); ring=np.where((rr<7.5),1,0); ring=np.where((rr<7.4)&(rr>5.6),2,ring)
    st=np.zeros((16,16),np.uint8); st[1:15,7]=9; st[4:15,8]=8
    w('glow',tiles4(g.astype(np.uint8))+tiles4(ring.astype(np.uint8))+tiles4(st))
    # font: face, shade, shadow -> hud palette 4,5,3
    m=np.array([0,4,5,3],np.uint8); f=b''.join(tiles4(m[glyph(c)]) for c in CHARS)
    icons=['''
.33333..
3222223.
32666623
32666623
32222223
32222223
.322223.
..3333..''','''
.33333..
3888883.
38888883
38888883
38888883
38888883
.388883.
..3333..''','''
...33...
..3443..
..3443..
..3443..
..3443..
.344443.
.343343.
..3663..''','''
33333333
99999999
66666666
66666666
77777777
22222222
33333333
........''','''
33333333
88888888
88888888
88888888
88888888
88888888
33333333
........''']
    for i in icons: f+=tiles4(center(shape(i,{str(k):k for k in range(10)}),8,8))
    w('font',f); return pals
def mip(t,p):
    P=np.array(p); h=t.shape[0]//2; c=P[t].reshape(h,2,h,2,3).mean((1,3)); return ((c[:,:,None]-P)**2).sum(-1).argmin(-1).astype(np.uint8)
# how many world units one modelled metre covers (props are oversized so they tower over the jet)
WS=dict(sea=(7,8,7),desert=(7,7,8),forest=(8,6,7),city=(9,9,9),ice=(8,7,7),lava=(8,8,8),cloud=(12,9,10),base=(8,9,9))
def theme(k):
    T=THEMES[k]; t,p=ground(k); b=t.tobytes(); m=t
    for _ in range(3): m=mip(m,p); b+=m.tobytes()
    hz=np.array(T['sky'][3],float); P=[]
    for f in range(8): P+= [np.array(c)+(hz-np.array(c))*(f/7.6)**1.25 for c in p]
    # sky strip over its own gradient -> 96 colours; plain gradient above -> 32
    h=48; G=np.array(ramp(T['sky'],144))[::-1]     # index = rows above the horizon
    r,mk=skyband(k,256,h); base=G[h-1::-1][:,None]*np.ones((1,256,1)); im=base*(1-mk[...,None])+r*mk[...,None]
    dith=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.5; im+=np.tile(dith,(h//4,64))[...,None]*3
    S=kmeans(im,90,18); si=((im[:,:,None]-S)**2).sum(-1).argmin(-1)+128
    P+= [tuple(c) for c in S]+[(0,0,0)]*6
    P+= [tuple(G[h+i*3]) for i in range(32)]
    P=[c15(c) for c in P]; P[0]=P[0] or 1
    b+=si[::-1].astype(np.uint8).tobytes()          # row 0 touches the horizon
    # props
    pr=props(k); fr=[]; cfg=[]
    wide=k in('sea','cloud','city') and k!='city'
    for i,(m,) in enumerate(pr):
        V=np.array(m.v); ht=V[:,1].max(); wd=np.abs(V[:,0]).max()*2
        W,H=((64,32) if wide else (32,64)) if i==0 else (32,32); s=min((W-3)/wd,(H-3)/ht)
        fr.append(render(m,W,H,s,cam_pitch=5,cy=ht*s/2,ss=5,amb=.5)); cfg+= [int(s*256/WS[k][i]),W<<8|H]
    PP=fit(fr); b+=b''.join(tiles4(quant(f[0],f[1],PP,.5)) for f in fr)
    fog=[pal([np.array(c)+(hz-np.array(c))*a for c in PP]) for a in(0,.4,.72)]
    return b+np.array(P,np.uint16).tobytes()+b''.join(x.tobytes() for x in fog)+np.array(cfg+[0,0],np.uint16).tobytes()
def picture(im,n,name):
    P=kmeans(im,n,16); P=np.array(P); d=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.5; q_=im+np.tile(d,(40,60))[...,None]*10
    ix=np.stack([((q_[y][:,None]-P)**2).sum(-1).argmin(-1) for y in range(160)]).astype(np.uint8); w(name,ix.tobytes()+pal(P,256).tobytes() if False else ix.tobytes()+np.array([c15(c) for c in P]+[0]*(256-n),np.uint16).tobytes())
def logo(im,cx,y,s=1.):
    a=lettering('REDLINE',4.6*s,5.4*s); b=lettering('STRIKE',5.6*s,6.6*s); 
    for m,yy,c0,c1,dx in((a,y,(255,255,255),(140,200,255),-10*s),(b,y+30*s,(255,244,150),(255,84,40),8*s)):
        h,w_=m.shape; x=int(cx-w_/2+dx); yy=int(yy); paste(im,grow(m,3),(16,8,40),x+1,yy+2); paste(im,grow(m,1),(255,255,255) if m is b else (30,60,140),x,yy)
        g=np.array([lerp(c0,c1,t/(h-1)) for t in range(h)])[:,None]*np.ones((1,w_,1)); half=(np.arange(h)==h//2)|(np.arange(h)==h//2+1); g[half]=g[half]*.55; paste(im,m,g,x,yy)
def titles():
    im=title(240,160,.72); f,a=render(M.f14(24,1.),240,160,8.6,yaw=-18,pitch=20,roll=-24,ss=4,cy=26,persp=40,amb=.38); paste(im,a,f,0,0); logo(im,120,4); picture(im,240,'title')
    im=title(240,160,.62); f,a=render(M.f14(24,0.),240,160,5.4,yaw=205,pitch=-4,roll=14,ss=4,cy=6,cx=-30,persp=40); paste(im,a,f,0,0); f,a=render(M.f14(24,0.),240,160,2.6,yaw=205,pitch=-4,roll=14,ss=4,cy=-26,cx=60,persp=60); paste(im,a,f,0,0); picture(im,240,'ending')
    picture(deckpic(240,160),240,'deck')
if __name__=='__main__':
    FT=((M.mig21,7.6),(M.mig29,11.6),(M.su27,14.2),(M.su47,16.2),(M.mig23,14.2),(M.mig31,14.2),(M.su25,15.2),(M.su57,14.4),(M.an26,29.6),(M.tu22m,33))
    P=[player()]; P+=[enemy(f,s) for f,s in FT]; ms=misc()
    B=[big(f,s,a) for f,s,a in((M.lun,42,19),(M.il76,51,8),(M.tu95,51,17),(M.tu160,51,19))]; tk=big(M.kc135,41,15)[:12]+[(255,150,60),(250,120,40),(250,250,250)]; f=halfof(render(M.kc135(1),128,64,122/41,pitch=15,ss=6,cy=2,amb=.5,persp=200,light=BL)); w('big_kc135',tiles4(q(f,tk))+drog(tk)+tiles4(np.pad(np.array([[0,1,1,0],[1,3,3,1],[1,3,3,1],[0,1,1,0]],np.uint8),2)))
    G=[ground_set(k) for k in GND]; dk=deck()
    w('objpal',np.concatenate([pal(P[0]),pal(ms['fire']),pal(ms['hud']),pal(ms['missile'])]+[pal(p) for p in P[1:]+B+[tk]+G+[dk]]))
    with ProcessPoolExecutor(4) as ex: T=list(ex.map(theme,THEMES))
    for t in T: assert len(t)==len(T[0])
    print('theme bytes',len(T[0])); w('themes',b''.join(T)); titles()
    s=np.round(np.sin(np.arange(1024)*2*np.pi/1024)*16384).astype(np.int16); w('sin',s)

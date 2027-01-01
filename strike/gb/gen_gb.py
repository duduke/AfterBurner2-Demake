"""Sprites, flight paths, score and packed data banks for the two Game Boy builds.  gen_gb.py cgb|dmg outdir"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools')); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ProcessPoolExecutor
from artkit import *
import songs
MODE=sys.argv[1]; OUT=sys.argv[2]; CGB=MODE=='cgb'; os.makedirs(OUT,exist_ok=True)
PACK0=8; pack=bytearray(); H=[]; C=[]; C0=[]
def c15(c): r,g,b=[int(min(255,max(0,v))/255*31+.5) for v in c]; return r|g<<5|b<<10
def put(name,b,align=16,keep=None):
    """place a blob in the packed banks (never crossing a bank) and publish NAME_B / NAME_A"""
    global pack
    n=len(b); assert n<=16384,(name,n)
    while len(pack)%16384%align: pack.append(0)
    if len(pack)%16384+n>16384: pack+=bytes(16384-len(pack)%16384)
    o=len(pack); pack+=b; bank,ad=PACK0+o//16384,0x4000+o%16384
    if name: H.append(f'#define {name}_B {bank}\n#define {name}_A 0x{ad:04x}u\n#define {name}_N {n}u')
    return bank,ad
def bits(t):
    """64 indices 0..3 -> 16 bytes"""
    t=np.asarray(t).reshape(8,8); o=bytearray()
    for r in t:
        a=b=0
        for v in r: a=a<<1|int(v)&1; b=b<<1|int(v)>>1&1
        o+=bytes((a,b))
    return bytes(o)
def arr(name,v,t='uint8_t'): v=list(map(int,v)); H.append(f'extern const {t} {name}[{len(v)}];'); C.append(f'const {t} {name}[{len(v)}]={{'+','.join(map(str,v))+'};')

# ---- object sprites -------------------------------------------------------------------------------
INK=(16,18,28); BASE=[]
def objpal(frames,extra=None):
    px=np.concatenate([r[a>.6] for r,a in frames]); c=kmeans(px,2,16); return [INK]+[tuple(x) for x in c]
def quant_dmg(rgb,a,lo=None):
    l=rgb@np.array([.3,.55,.15]); m=l[a>.5]
    if not len(m): return (a>.5).astype(np.uint8)
    t0,t1=np.percentile(m,18),np.percentile(m,56); q=np.where(l<t0,1,np.where(l<t1,2,3)); return outline(np.where(a>.45,q,0).astype(np.uint8),1)
def q(fr,P): return quant_dmg(*fr) if not CGB else outline(quant(fr[0],fr[1],P,.45),1)
tiles=[]                       # list of 8x16 objects (each 32 bytes)
def add(ix,cols):
    """append listed 8px columns of an index image, 16px rows, top row first; returns first id"""
    i=len(tiles)
    for y in range(0,ix.shape[0],16):
        for x in cols: tiles.append(bits(ix[y:y+8,x*8:x*8+8])+bits(ix[y+8:y+16,x*8:x*8+8]))
    return i
def half(ix):                  # force left/right symmetry so only half is stored
    n=ix.shape[1]//2; o=ix.copy(); o[:,n:]=o[:,:n][:,::-1]; return o
SZ=[(8,16,9),(16,16,15),(24,16,23),(32,16,31),(40,32,40)]
def enemy(fn,span,name):
    m=fn(1); F={}
    for v,(yaw,pt) in enumerate(((0,11),(180,-10))):
        for s,(w,h,sp) in enumerate(SZ): F[v,s,0]=render(m,w,h,sp/span,yaw=yaw,pitch=pt,ss=8 if w<24 else 6,amb=.55,cy=1)
        if CGB:
            for s in(2,3): F[v,s,1]=render(m,SZ[s][0],16,SZ[s][2]/span*.94,yaw=yaw,pitch=pt,roll=17 if not v else -17,ss=6,amb=.55,cy=1)
    P=objpal([F[v,s,0] for v in(0,1) for s in(3,4)]) if CGB else None; ids=[]
    for v in(0,1):
        for s in range(5): i=half(q(F[v,s,0],P)); ids.append(add(i,range((SZ[s][0]//8+1)//2)))
        for s in(2,3): ids.append(add(q(F[v,s,1],P),range(SZ[s][0]//8)) if CGB else 0)
    return ids,P
BSZ=[(16,16,15),(32,16,31),(48,32,47),(64,32,63)]
BL=(-.12,.85,-.5)
def big(fn,span,pitch):
    """large aircraft from behind, four sizes, left halves only"""
    m=fn(1); F=[render(m,w,h,sp/span,pitch=pitch,ss=8 if w<40 else 6,amb=.55,cy=1,persp=200,light=BL) for w,h,sp in BSZ]; P=objpal(F[2:]) if CGB else None
    for f,(w,h,_) in zip(F,BSZ): add(half(q(f,P)),range(w//16))
    if fn is M.kc135:
        if CGB: P=[INK,(150,160,176),(236,240,244)]
        add(half(q(render(M.drogue(),16,16,6.6,ss=6,amb=.6),P)),(0,)); d=np.zeros((16,8),np.uint8); d[6:9,3:6]=1; d[7,4]=3; add(d,(0,))
    return P
CSZ=[(16,16),(32,32),(48,48),(64,48)]
def carrier():
    m=M.carrier(1); F=[render(m,w,h,(w-1)/20.6*(1 if w<64 else .98),cam_pitch=-13,persp=110,cy=h*.24,ss=6,amb=.6,light=BL) for w,h in CSZ]; I=[render(M.island(),8,h,s,cam_pitch=-6,cy=h/2-1,ss=8,amb=.6) for h,s in((16,1.05),(32,2.1))]
    P=[(40,48,60),(120,130,146),(250,240,190)] if CGB else None
    for f,(w,h) in zip(F,CSZ): add(half(outline(quant(f[0],f[1],P,.45) if CGB else dk(f),1)),range(w//16))
    for f in I: add(q(f,P),(0,))
    d=np.zeros((16,8),np.uint8); d[6:9]=1; d[7]=3; add(d,(0,))      # datum line of the approach light
    return P
def dk(f):
    l=f[0]@np.array([.3,.55,.15]); return np.where(f[1]>.45,np.where(l<60,1,np.where(l<170,2,3)),0).astype(np.uint8)
GND=dict(desert=(M.tank,M.sam),ice=(M.radar,M.fuel),base=(M.flak,M.silo))
def ground_set(k,flyer):
    """same layout as a fighter: view 0 is a ground target; view 1 is a second target on the Color, a head-on fighter on the original"""
    F={}; fl=None if CGB else flyer(1)
    for v,fn in enumerate(GND[k]):
        m=fn(); V=np.array(m.v); wd=2*np.abs(V[:,0]).max(); ht=V[:,1].max()
        for s,(w,h,sp) in enumerate(SZ):
            if v and fl: F[v,s]=render(fl,w,h,sp/15,yaw=180,pitch=-10,ss=8 if w<24 else 6,amb=.55,cy=1)
            else: F[v,s]=render(m,w,h,min((min(w,32)-1)/wd,(h-1)/ht),cam_pitch=-9,cy=h/2-1.2,ss=8,amb=.6,light=(-.12,.8,-.6))
    P=objpal([F[v,4] for v in(0,1)]) if CGB else None; ids=[]
    for v in(0,1):
        for s in range(5): ids.append(add(half(q(F[v,s],P)),range((SZ[s][0]//8+1)//2)))
        for s in(2,3) if CGB else(): i=q(F[v,s],P); add(i,range(SZ[s][0]//8))      # the slots a fighter uses for its banked pictures
    return P
def _pl(a): b,p,brn=a; return render(M.f14(28 if not brn else 50,brn),48,32,2.32,pitch=14+p*9,roll=b,ss=6,persp=60,amb=.5,cy=0)
def player():
    # pitch 3 x bank -40..40 (7) x burner 2, then 16 roll steps
    A=[(b,p,brn) for brn in(0,1) for p in(-1,0,1) for b in(-39,-26,-13,0,13,26,39)]+[(i*22.5,0,0) for i in range(16)]
    with ProcessPoolExecutor(4) as ex: fr=list(ex.map(_pl,A,chunksize=6))
    blob=[]; pals=[]; atr=[]
    if CGB:
        px=np.concatenate([r[a>.6] for r,a in fr[::3]]); lum=px@np.array([.3,.55,.15]); sat=px.max(1)-px.min(1); g=px[(sat<40)]
        g0,g1=np.percentile(g@np.array([.3,.55,.15]),(30,80)); PP=[[INK,(104,114,136),(206,214,226)],[INK,(16,140,160),(196,204,218)],[INK,(255,120,24),(255,238,150)]]; pals=PP
    for r,a in fr:
        if not CGB: ix=quant_dmg(r,a); blob.append(b''.join(bits(ix[y:y+8,x:x+8])+bits(ix[y+8:y+16,x:x+8]) for y in(0,16) for x in range(0,48,8))); continue
        cand=[outline(quant(r,a,p,.45),1) for p in PP]; o=b''; at=[]
        for y in(0,16):
            for x in range(0,48,8):
                best=min(range(3),key=lambda j:sum((((r[yy,xx]-np.array(PP[j][max(1,cand[j][yy,xx])-1]))**2)*np.array([.35,.5,.25])).sum() for yy in range(y,y+16) for xx in range(x,x+8) if a[yy,xx]>.5)+(j>0)*2500)
                at.append(best); i=cand[best]; o+=bits(i[y:y+8,x:x+8])+bits(i[y+8:y+16,x:x+8])
        blob.append(o); atr+=at
    return blob,pals,atr
def disc(sz,k,n,seed):
    f=fireball(sz,k,n,seed); o=np.zeros_like(f); o[f>=1]=1; o[f>=3]=2; o[f>=5]=3
    return half(o)
def burst(sz,g=1):
    """four-shade blast: ragged star, white core, no interior holes (they read as a face once mirrored)"""
    Y,X=np.mgrid[:sz,:sz]-(sz-1)/2; r=np.hypot(X,Y)/(sz/2)/g; a=np.arctan2(Y,np.abs(X)); n=8 if sz>16 else 5
    sp=np.abs(((a/np.pi+.5)*n+.25)%1*2-1); R=.6+.4*sp*(.75+.25*np.cos(a*5+1)); o=np.zeros((sz,sz),np.uint8)
    o[r<R]=1; o[r<R-2.6/sz]=2; o[r<R*.62]=3; o[(r<R*.62)&(r>R*.5)&((X+Y).astype(int)%2==0)]=2; return half(o)
def breakup():
    """last blast picture: the ball tears into separate burning lumps"""
    Y,X=np.mgrid[:32,:32]-15.5; X=np.abs(X); o=np.zeros((32,32),np.uint8)
    for x,y,r in((0,-7,4.2),(7,-3,4.6),(3,4,4.4),(9,8,3.2),(12,-9,2.6),(5,-13,2),(14,2,1.7),(2,12,2.4),(13,13,1.4)):
        d=np.hypot(X-x,Y-y); o=np.maximum(o,np.where(d<r,1,0)); o=np.where(d<r-1.1,np.maximum(o,2),o); o=np.where(np.hypot(X-x*.8,Y-y*.8)<r-2.6,3,o)
    return half(o.astype(np.uint8))
def small():
    ids={}; m=M.missile((250,250,250),(255,60,40)); mm=M.missile()
    P=[INK,(214,70,50),(240,240,244)]
    for nme,yaw,szs in(('EMIS',180,((8,16,7),(16,16,12),(32,32,26))),('PMIS',0,((8,16,7),(16,16,12)) if CGB else ((8,16,9),))):
        for j,(w,h,s) in enumerate(szs):
            fr=render(m,w,h,s/1.5,yaw=yaw,pitch=6 if not yaw else -3,ss=6,amb=.75); ids[f'{nme}{j}']=add(half(q(fr,P)),range((w//8+1)//2))
    n=3 if CGB else 1
    for j in range(2 if CGB else 1): ids[f'BOOMS{j}']=add(burst(16,.75 if CGB and not j else 1),(0,))
    for j in range(n): ids[f'BOOML{j}']=add(breakup() if j==2 else burst(32,.72 if CGB and not j else 1),(0,1))
    Y,X=np.mgrid[:16,:16]-7.5; a=np.abs; r=np.maximum(a(X)*.9+a(Y)*.45,a(Y)); ring=(r>5.6)&(r<7.2)&(a(Y)>2.2); R=np.where(ring|((a(X)>5.6)&(a(Y)<1)),2,0); R[7:9,7:9]=3; ids['RET']=add(half(outline(R.astype(np.uint8),1)),(0,))
    L=np.zeros((16,16),np.uint8); L[2,1:6]=3; L[2:7,1]=3; L[13,1:6]=3; L[9:14,1]=3; L[3,2:6]=1; L[3:7,2]=1; L[12,2:6]=1; L[9:13,2]=1; ids['LOCK']=add(half(L),(0,))
    d=np.hypot(X[:,4:12],Y[:,4:12]); s=np.where(d<3.6,3,0)+0; s=np.where((d<3.6)&(Y[:,4:12]>.6),2,s); ids['SMK0']=add(s.astype(np.uint8),(0,))
    if CGB: s=np.where((d<4)&((X[:,4:12].astype(int)+Y[:,4:12].astype(int))%2==0),3,0); ids['SMK1']=add(s.astype(np.uint8),(0,))
    s=np.where(d<2.6,2,0); s=np.where(d<1.6,3,s); ids['TRC']=add(s.astype(np.uint8),(0,)); return ids,P

# ---- flight paths: 2 bytes position, 1 size|view|bank, per frame ------------------------------------
def path(f,n,span=15.,name=''):
    """f(t)->(x,y,z,view) in metres; exports screen offsets from the horizon centre"""
    o=[]; prev=None; pts=[f(t) for t in np.arange(0,n,1.)]
    for i,(x,y,z,v) in enumerate(pts):
        s=150/z; sx,sy=x*s,-y*s; w=span*1.9*s; nx=pts[min(i+1,len(pts)-1)][0]; b=(nx-x)*2
        k=0 if w<12 else 1 if w<20 else 2 if w<28 else 3 if w<38 else 4
        bk=0 if abs(b)<.55 else (1 if (b>0)!=(v==1) else 2)
        if abs(sx)>110 or abs(sy)>90 or z<18: o+=[128,0,0]
        else: o+=[int(round(sx))&255,int(round(sy))&255,k|(v<<3)|(bk<<4)|(64 if 95<z<620 else 0)|(128 if z<150 else 0)]
    while len(o)>3 and o[-3]==128 and o[-6]==128: o=o[:-3]
    return o+[127,0,0]
S,CO=np.sin,np.cos
def paths():
    P=[]
    P.append(path(lambda t:(S(t*.03)*22,14+S(t*.05)*8,900-t*5.4,1),166))                       # 0 head on
    P.append(path(lambda t:(28*(1-min(t,70)/90)+S(t*.045)*34,22-min(t,60)*.2+S(t*.06)*12,(24+min(t,76)*3.0 if t<76 else 252+S(t*.05)*40 if t<250 else 252+(t-250)**1.5*.9),0),330))  # 1 overtake, weave
    P.append(path(lambda t:(-190+t*2.7,18+S(t*.05)*16,250-t*.3,0),142))                          # 2 crossing
    P.append(path(lambda t:(14+max(0,t-84)**1.7*.05,12+max(0,t-84)**1.6*.03,880-t*5.6,1),156))   # 3 split
    P.append(path(lambda t:(CO(t*.05)*min(t,60)*.95,16+S(t*.05)*min(t,60)*.5,(24+min(t,70)*3.0 if t<250 else 234+(t-250)**1.5),0),320)) # 4 corkscrew
    P.append(path(lambda t:(40-t*.3+S(t*.05)*10,120*np.exp(-t*.04)+6,560-t*2.2-max(0,t-60)*2.6,1),170)) # 5 dive
    P.append(path(lambda t:(S(t*2*np.pi/256)*58+S(t*6*np.pi/256)*10*min(1,t/20),14+S(t*4*np.pi/256+.6)*20,150+CO(t*2*np.pi/256)*40,0),512)) # 6 ace (loops)
    P.append(path(lambda t:(S(t*.03)*24,26-min(t,60)*.12+S(t*.04)*6,(30+min(t,80)*2.6 if t<80 else 238+S(t*.04)*30 if t<300 else 238+(t-300)**1.5*.8),0),370,30)) # 7 bombers and transports
    # 8: something on the ground, one step per 8 m of travel: x scale for lane 64, y from a camera 40 m up, size
    g=[]
    for z in range(1000,74,-8): w=17*285/z; k=0 if w<12 else 1 if w<20 else 2 if w<28 else 3 if w<38 else 4; g+=[min(64,int(round(4800/z))),int(round(6000/z)),k|(64 if 110<z<850 else 0)]
    P.append(g+[127,0,0])
    return P
# ---- score: one row per 16th: lead, second voice, bass, drum -----------------------------------------------
def score():
    """must be the last thing packed: the music converter rewrites everything from here to the end"""
    off=[]; pack.extend(bytes(-len(pack)%16384)); pool=(PACK0*16384)+len(pack)
    for n in songs.SONGS:
        o=songs.flatten(n); N=o['bars']*16; R=np.zeros((N,4),np.uint8)
        for k,c in(('lead',0),('harm',1),('bass',2)):
            for s,l,m in o[k]:
                R[s,c]=m-23
                if s+l<N and not R[s+l,c]: R[s+l,c]=1
        hm=np.zeros(N,bool)
        for s,l,m in o['harm']: hm[s:s+l]=1
        for s,l,m,mode,th in o['rhy']:       # power chords become fast arpeggios: +96 marks chug/open
            if s<N and not hm[s]: R[s,1]=(m-23+12)|(128 if mode!=1 else 192)
        pr={'h':1,'o':2,'t':3,'k':4,'s':5,'c':6}
        for s,k in o['drum']: R[s,3]=max(R[s,3],pr[k]) if k!='k' or R[s,3]!=5 else 5
        b,a=put(f'SONG{len(off)}',R.tobytes()); off.append((b,a,N,int(round(o['step']*59.7275*256)),0,o['once']))
    # music directory: converter/core.js finds it by its tag, so keep the two in step (layout in converter/README.md)
    H.append('typedef struct{uint16_t bank,addr,rows,step,loop;uint8_t flags,blocks; uint16_t lbank;}Song;\ntypedef struct{char tag[8];uint8_t kind,slots;uint16_t size;uint32_t pool,spare;Song s[13];}MusicDir; extern const MusicDir music_dir;')
    tag=','.join(f"'{c}'" for c in songs.DIR_TAG); C.append(f'const MusicDir music_dir={{{{{tag}}},{1 if CGB else 2},13,14,{pool}ul,0,{{'+','.join('{%d,%d,%d,%d,%d,%d,0,0}'%off[i] for i in songs.SLOTS)+'}};')
    C0.append(len(C)); arr('freqs',[0,0]+[max(0,min(2047,int(round(2048-131072/(440*2**((n+23-69)/12)))))) for n in range(2,96)],'uint16_t'); C0[0]=C.pop()

# ---- HUD font (BG tiles): 2 = face, 3 = shade ---------------------------------------------------------------
HCH="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ!. "
def font():
    o=[]
    for c in HCH:
        g=glyph(c,False) if c!=' ' else np.zeros((8,8),np.uint8); m=np.array([0,3,2]) if CGB else np.array([3,0,0]); o.append(bits(m[g]))
    def ic(s): return np.array([[int(x) for x in r] for r in s.split()])
    for s in('00333300 03222230 32222223 32222223 32222223 32222223 03222230 00333300','00333300 03111130 31111113 31111113 31111113 31111113 03111130 00333300','00022000 00033000 00033000 00033000 00333300 03033030 00033000 00000000',
             '00000000 33333333 22222222 22222222 22222222 22222222 33333333 00000000','00000000 11111111 00000000 00000000 00000000 00000000 11111111 00000000'):
        g=ic(s); 
        if not CGB: g=np.array([3,2,0,0])[g] if '1111113' not in s else np.array([3,2,2,1])[g]
        o.append(bits(g))
    return o
def cells_pal(im,n=8):
    """still picture -> tiles, palettes, map/attr (each cell unique-ish)"""
    import world_cgb as Wd; c=Wd.cells2(im); P=Wd.palettes(c,n); P=np.array([p[np.argsort(p.sum(1))] for p in P]); e=np.stack([((c[:,:,None]*Wd.WT-P[j]*Wd.WT)**2).sum(-1).min(-1).sum(-1) for j in range(n)],1); a=e.argmin(1)
    t=[bits((((c[i]+Wd.DITH*16)[:,None]-P[a[i]])**2*Wd.WT**2).sum(-1).argmin(-1)) for i in range(len(c))]; return t,P,a
def logo(im,cx,y,s):
    a=lettering('REDLINE',4.6*s,5.4*s,pad=4); b=lettering('STRIKE',5.6*s,6.6*s,pad=4)
    for m,yy,c0,c1,dx in((a,y,(255,255,255),(130,190,255),-8*s),(b,y+30*s,(255,244,150),(255,84,40),6*s)):
        h,w_=m.shape; x=int(cx-w_/2+dx); yy=int(yy); paste(im,grow(m,2),(16,8,40),x+1,yy+1); g=np.array([lerp(c0,c1,t/(h-1)) for t in range(h)])[:,None]*np.ones((1,w_,1)); paste(im,m,g,x,yy)
def pictures():
    im=title(160,144,.74); f,a=render(M.f14(24,1.),160,144,6.0,yaw=-18,pitch=20,roll=-24,ss=5,cy=24,persp=40,amb=.38); paste(im,a,f,0,0); logo(im,80,4,.80); im[115:144]*=.22; o=[im]
    im=title(160,144,.62); f,a=render(M.f14(24,0.),160,144,4.0,yaw=205,pitch=-4,roll=14,ss=5,cy=6,cx=-14,persp=40); paste(im,a,f,0,0); im[115:144]*=.3; o.append(im); o.append(deckpic(160,144)); return o

def main():
    A,P=[],[]
    en=[(M.mig21,7.6),(M.mig29,11.6),(M.su27,14.2),(M.su47,16.2),(M.mig23,14.2),(M.mig31,14.2),(M.su25,15.2),(M.su57,14.4),(M.an26,29.6),(M.tu22m,33)]
    pl,pp,pat=player()
    for i,f in enumerate(pl): b,a=put('PLAYER' if i==0 else None,f,384)
    H.append('#define PLAYER_PER_BANK %d'%(16384//384)); assert all(len(f)==384 for f in pl)
    if CGB: arr('player_attr',pat); PA0=C.pop()
    else: PA0=''
    # enemies: every type packed separately, loaded per stage into slot A/B
    eb=[]; ep=[]; global tiles
    for f,s in en:
        tiles=[]; ids,p=enemy(f,s,f.__name__); eb.append(put(None,b''.join(tiles))); ne=len(tiles); ep.append(p)
    for f,s,a in((M.lun,42,19),(M.il76,51,10),(M.tu95,51,17),(M.tu160,51,19),(M.kc135,41,14)): tiles=[]; ep.append(big(f,s,a)); assert len(tiles)<=ne; eb.append(put(None,b''.join(tiles).ljust(ne*32,b'\0')))
    for k in GND: tiles=[]; ep.append(ground_set(k,M.su25 if k=='desert' else M.mig31 if k=='ice' else M.su57)); eb.append(put(None,b''.join(tiles).ljust(ne*32,b'\0')))
    tiles=[]; ep.append(carrier()); print(MODE,'carrier objects',len(tiles)); eb.append(put(None,b''.join(tiles).ljust(ne*32,b'\0'))); H.append(f'#define CARRIER_OBJS {len(tiles)}')
    H.append(f'#define EN_OBJS {ne}'); arr('en_bank',[x[0] for x in eb]); arr('en_addr',[x[1] for x in eb],'uint16_t'); arr('en_ids',ids)
    tiles=[]; ids,mp=small(); put('SMALL',b''.join(tiles)); ns=len(tiles)
    slots=2 if CGB else 1; first=24+0; base=24; H.append(f'#define ID_EN {base}\n#define ID_SMALL {base+ne*slots}')
    tot=base+ne*slots+ns; print(MODE,'objects',tot); assert tot<=(128 if CGB else 64),tot
    for k,v in ids.items(): H.append(f'#define ID_{k} {base+ne*slots+v}')
    pt=paths(); put('PATHS',bytes(sum(pt,[]))); o_=[0]
    for p in pt: o_.append(o_[-1]+len(p))
    arr('path_off',o_[:-1],'uint16_t'); H.append(f'#define PATH_BYTES {o_[-1]}')
    F=font(); put('FONT',b''.join(F)); H.append(f'#define FONT_TILES {len(F)}')
    arr('sint',[int(round(64*np.sin(i*np.pi/128))) for i in range(256)],'int8_t')
    an=np.radians([0,6,12,18,24,54,90,126,162] if CGB else [0,0,4,4,8,8,8,8,8]); H.append('extern const int8_t rot_c[9],rot_s[9];'); C.append('const int8_t rot_c[9]={'+','.join(str(int(round(v*64))) for v in np.cos(an))+'},rot_s[9]={'+','.join(str(int(round(v*64))) for v in np.sin(an))+'};')
    if CGB:
        rgb=pp+[ep[0],ep[1],[(90,30,24),(250,120,30),(255,240,150)],[INK,(60,255,150),(255,70,60)],mp]
        arr('obj_pal',[c15(c) for p in rgb for c in [(0,0,0)]+list(p)],'uint16_t'); arr('en_pal',[c15(c) for p in ep for c in [(0,0,0)]+list(p)],'uint16_t')
        import world_cgb as Wd
        for nme,im in zip(('TITLE','ENDING','DECK'),pictures()):
            t,p,a=cells_pal(im); put(nme+'_T0',b''.join(t[:180])); put(nme+'_T1',b''.join(t[180:])); put(nme+'_AT',bytes(int(x) for x in a)); put(nme+'_PAL',np.array([c15(c) for q_ in p for c in q_],np.uint16).tobytes())
        with ProcessPoolExecutor(4) as ex: R=list(ex.map(Wd.build,Wd.KINDS))
        wb=[];wa=[];wn=[];mb=[];ma=[]; bp=[]
        put('LIGHT',np.array([c15(c) for (Pw,_),k in zip(R,Wd.KINDS) for st in Wd.light(k,np.array(Pw)) for c in st.reshape(-1,3)],np.uint16).tobytes())
        for Pw,rs in R:
            hud=[(10,14,34),(196,60,50),(120,190,230),(255,255,255)]; bp+=[c15(c) for p in list(Pw)+[hud] for c in p]
            for r in rs:
                _,idx,pal,T=r; assert max(idx)<Wd.MAXT
                first=None
                for t in T:
                    b=b''.join(bits(x) for x in t); b=b+bytes(Wd.MAXT*16-len(b)); q_=put(None,b,16); wb.append(q_[0]); wa.append(q_[1])
                wn.append(len(T[0]))
                g=(idx.reshape(21,20).astype(int)+0x90)&255; at=pal.reshape(21,20).astype(int)
                for mir in(0,1):
                    G,A_=(g[:,::-1],at[:,::-1]|32) if mir else (g,at); pad=lambda z:np.pad(z,((0,0),(0,12))).astype(np.uint8).tobytes()
                    q_=put(None,pad(G)+pad(A_)+pad(A_|8)); mb.append(q_[0]); ma.append(q_[1])
        put('WTAB',b''.join(bytes(wb[i*96:i*96+96])+np.array(wa[i*96:i*96+96],np.uint16).tobytes() for i in range(8)))      # where each ground picture lives, by sector
        for n_,v,t in(('w_n',wn,'uint8_t'),('m_bank',mb,'uint8_t'),('m_addr',ma,'uint16_t'),('bg_pal',bp,'uint16_t')): arr(n_,v,t)
    else:
        import world_dmg as Wd; Wd.export(put,arr,H,bits,pictures)
    score()
    print('pack banks',PACK0,'..',PACK0+len(pack)//16384); assert PACK0+len(pack)/16384<=256
    open(f'{OUT}/assets0.c','w').write('#include "assets.h"\n'+C0[0]+'\n'+PA0+'\n')
    open(f'{OUT}/pack.bin','wb').write(pack); open(f'{OUT}/assets.h','w').write('#pragma once\n#include <stdint.h>\n'+'\n'.join(H)+'\n'); open(f'{OUT}/assets.c','w').write('#pragma bank 1\n#include "assets.h"\n'+'\n'.join(C)+'\n')
if __name__=='__main__': main()

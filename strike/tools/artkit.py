"""Shared original artwork: font, logo lettering, ground textures, skies, scenery and explosions."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from r3d import *
import models as M

# 5x7 techno font drawn for this game; rows top->bottom, 5 bits each
_F={'A':'0E1119F9999'}
_G="""
A 01110 11011 10001 11111 10001 10001 10001
B 11110 10001 10001 11110 10001 10001 11110
C 01111 11000 10000 10000 10000 11000 01111
D 11110 10011 10001 10001 10001 10011 11110
E 11111 10000 10000 11110 10000 10000 11111
F 11111 10000 10000 11110 10000 10000 10000
G 01111 11000 10000 10111 10001 11001 01111
H 10001 10001 10001 11111 10001 10001 10001
I 01110 00100 00100 00100 00100 00100 01110
J 00111 00001 00001 00001 00001 10011 01110
K 10001 10011 10110 11100 10110 10011 10001
L 10000 10000 10000 10000 10000 10000 11111
M 10001 11011 11111 10101 10001 10001 10001
N 10001 11001 11101 10111 10011 10001 10001
O 01110 11011 10001 10001 10001 11011 01110
P 11110 10001 10001 11110 10000 10000 10000
Q 01110 11011 10001 10001 10101 11011 01111
R 11110 10001 10001 11110 10110 10011 10001
S 01111 11000 11000 01110 00011 00011 11110
T 11111 00100 00100 00100 00100 00100 00100
U 10001 10001 10001 10001 10001 11011 01110
V 10001 10001 10001 10001 11011 01110 00100
W 10001 10001 10001 10101 11111 11011 10001
X 10001 11011 01110 00100 01110 11011 10001
Y 10001 11011 01110 00100 00100 00100 00100
Z 11111 00011 00110 00100 01100 11000 11111
0 01110 11011 10001 10101 10001 11011 01110
1 00110 01110 00110 00110 00110 00110 01111
2 11110 00011 00011 01110 11000 10000 11111
3 11110 00011 00011 01110 00011 00011 11110
4 10010 10010 10010 11111 00010 00010 00010
5 11111 10000 11110 00011 00001 00011 11110
6 01111 11000 10000 11110 10001 11001 01110
7 11111 00011 00110 00100 01100 01000 01000
8 01110 10001 10001 01110 10001 10001 01110
9 01110 10011 10001 01111 00001 00011 11110
- 00000 00000 00000 11111 00000 00000 00000
. 00000 00000 00000 00000 00000 01100 01100
! 01100 01100 01100 01100 00000 01100 01100
: 00000 01100 01100 00000 01100 01100 00000
/ 00001 00011 00110 00100 01100 11000 10000
+ 00000 00100 00100 11111 00100 00100 00000
"""
FONT={l[0]:np.array([[int(c) for c in r] for r in l[2:].split()]) for l in _G.strip().splitlines()}
CHARS="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-.!:/+"
def glyph(c,shadow=True):
    """8x8: 1=face, 2=shade under lower half, 3=drop shadow"""
    g=np.zeros((8,8),np.uint8); f=FONT[c]
    for y in range(7):
        for x in range(5):
            if f[y,x]: g[y,x+1]=1 if y<4 else 2
    if shadow:
        s=np.zeros_like(g); s[1:,1:]=g[:-1,:-1]; g=np.where((g==0)&(s>0),3,g)
    return g

# ---- logo lettering: strokes on a 4x6 grid, drawn thick and sheared -----------------------------
_S={'R':[(0,6,0,0,3,0,4,1,4,2,3,3,0,3),(2,3,4,6)],'E':[(4,0,0,0,0,6,4,6),(0,3,3,3)],'D':[(0,0,0,6,2.6,6,4,4.6,4,1.4,2.6,0,0,0)],
'L':[(0,0,0,6,4,6)],'I':[(.4,0,.4,6)],'N':[(0,6,0,0,4,6,4,0)],'S':[(4,0,1,0,0,1,0,2,1,3,3,3,4,4,4,5,3,6,0,6)],'T':[(0,0,4.4,0),(2.2,0,2.2,6)],
'K':[(0,0,0,6),(4,0,0,3.4),(1.4,2.4,4,6)]}
_W={'I':.8}
def lettering(word,cell,thick,shear=.28,ss=4,pad=6):
    """returns antialiased mask (0..1)"""
    w=int((sum(_W.get(c,4)+1.7 for c in word))*cell+6*cell*shear+pad*2); h=int(6*cell+pad*2+thick)
    im=Image.new('L',(w*ss,h*ss),0); d=ImageDraw.Draw(im); x=pad+thick/2+6*cell*shear
    for c in word:
        for st in _S[c]:
            p=[((x+st[i]*cell-(st[i+1])*cell*shear)*ss,(pad+thick/2+st[i+1]*cell)*ss) for i in range(0,len(st),2)]
            d.line(p,fill=255,width=int(thick*ss),joint='curve')
            for q in p[1:-1]: r=thick*ss/2; d.ellipse((q[0]-r,q[1]-r,q[0]+r,q[1]+r),fill=255)
        x+=(_W.get(c,4)+1.7)*cell
    return np.asarray(im.resize((w,h),Image.BOX),float)/255

def paste(dst,mask,rgb,x,y):
    h,w=mask.shape; H,W=dst.shape[:2]
    x0,y0=max(0,x),max(0,y); x1,y1=min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0: return
    m=mask[y0-y:y1-y,x0-x:x1-x,None]; c=np.broadcast_to(np.asarray(rgb,float),(h,w,3))[y0-y:y1-y,x0-x:x1-x]
    dst[y0:y1,x0:x1]=dst[y0:y1,x0:x1]*(1-m)+c*m

def grow(m,r):
    im=Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.MaxFilter(2*r+1)); return np.asarray(im,float)/255

# ---- periodic noise / ground textures ---------------------------------------------------------------
def pnoise(w,h,fx,fy,seed):
    r=np.random.RandomState(seed).rand(fy,fx); y=np.arange(h)*fy/h; x=np.arange(w)*fx/w
    y0,x0=y.astype(int),x.astype(int); a=(y-y0); b=(x-x0); a=(a*a*(3-2*a))[:,None]; b=(b*b*(3-2*b))[None]
    R=lambda i,j:r[(y0+i)%fy][:,(x0+j)%fx]
    return (R(0,0)*(1-b)+R(0,1)*b)*(1-a)+(R(1,0)*(1-b)+R(1,1)*b)*a
def fbm(w,h,f,seed,o=4,fy=None):
    fy=fy or f; s=sum(pnoise(w,h,f<<i,fy<<i,seed+i)/2**i for i in range(o)); s-=s.min(); return s/s.max()

def lerp(a,b,t): return tuple(a[i]+(b[i]-a[i])*t for i in range(3))
def ramp(cols,n):
    out=[]
    for i in range(n):
        t=i/(n-1)*(len(cols)-1); k=min(int(t),len(cols)-2); out.append(lerp(cols[k],cols[k+1],t-k))
    return out

def ground(kind,n=128,seed=5):
    """index texture 0..15 (n x n) + 16-colour palette. Strong low-frequency shapes keep motion readable at speed."""
    N=fbm(n,n,3,seed); D=fbm(n,n,16,seed+9,2); Y,X=np.mgrid[:n,:n]; u=X*128//n; v=Y*128//n
    if kind=='sea':
        W=fbm(n,n,3,seed,3,10); t=np.clip(W*9+D*3,0,11); cr=fbm(n,n,5,seed+40,3,24)
        t=np.where(cr>.76,13,t); t=np.where(cr>.84,15,t); p=ramp([(8,40,104),(12,74,150),(24,116,190),(60,164,214)],12)+[(120,206,232),(150,222,240),(200,240,250),(250,255,255)]
    elif kind=='desert':
        dune=.5+.5*np.sin((v/128*4+N*1.4)*2*np.pi); t=np.clip(dune*8+D*3.4,0,11); t=np.where(D*N>.62,13,t)
        t=np.where((fbm(n,n,6,seed+3)>.78),12,t); p=ramp([(150,80,44),(196,122,60),(232,170,90),(252,214,140)],12)+[(110,60,44),(126,74,50),(255,232,180),(255,244,210)]
    elif kind=='forest':
        t=np.clip(N*7+D*5,0,10); fld=((u//32+v//32*3)%5==0); t=np.where(fld,11+((v//3)%2),t)
        r=np.abs(((u-40-14*np.sin(v/128*2*np.pi))+64)%128-64); t=np.where(r<9,13+(D>.55),t); t=np.where((r>=9)&(r<11),15,t)
        p=ramp([(14,56,32),(24,92,40),(52,128,50),(104,168,64)],11)+[(196,186,84),(164,158,70),(40,110,180),(90,170,220),(214,206,150)]
    elif kind=='city':
        t=np.full((n,n),1)+(D>.5); bx,by=u%32,v%32; bl=(bx>=6)&(by>=6); rs=np.random.RandomState(seed).randint(0,5,(4,4))[v//32,u//32]
        t=np.where(bl,3+rs,t); win=((bx%4==1)&(by%4<2)&bl)&(np.random.RandomState(9).rand(n,n)>.45); t=np.where(win,9+(rs%3),t)
        t=np.where(~bl&((bx==2)|(by==2)),13,t); av=(u//32==1)&(bx<6)|((v//32==2)&(by<6)); t=np.where(av,12,t); t=np.where(av&((v%16<8)&(bx==3)|(u%16<8)&(by==3)),15,t)
        p=[(6,8,24),(14,16,44),(22,24,58),(26,30,72),(34,36,86),(44,40,98),(30,46,92),(52,52,116),(60,60,120),(255,220,120),(120,230,255),(255,120,190),(70,50,110),(240,150,60),(200,200,255),(255,240,190)]
    elif kind=='ice':
        t=np.clip(N*8+D*3,0,11); cr=np.abs(fbm(n,n,4,seed+21)-.5); t=np.where(cr<.035,13,t); t=np.where(cr<.016,12,t); t=np.where(D>.86,15,t)
        p=ramp([(120,160,206),(166,200,230),(206,228,244),(240,248,255)],12)+[(24,70,130),(60,120,176),(90,150,200),(255,255,255)]
    elif kind=='lava':
        t=np.clip(N*6+D*4,0,8); cr=np.abs(fbm(n,n,3,seed+33)-.5); 
        for th,c in ((.075,9),(.055,11),(.038,13),(.02,15)): t=np.where(cr<th,c,t)
        p=ramp([(22,14,22),(48,30,38),(84,52,54)],9)+[(110,28,18),(150,34,16),(200,54,14),(232,90,16),(250,130,24),(255,180,60),(255,236,130)]
    elif kind=='cloud':
        c=fbm(n,n,3,seed+2,4,5); t=np.clip(c*17-1,0,15); p=ramp([(92,52,110),(158,84,128),(222,130,130),(250,190,150),(255,240,214)],16)
    else: # base: armoured plates with light strips
        bx,by=u%32,v%32; rs=np.random.RandomState(seed).randint(0,4,(4,4))[v//32,u//32]; t=2+rs+(D>.6); e=(bx==0)|(by==0); t=np.where(e,0,t); t=np.where((bx==1)|(by==1),7,t)
        run=(u>=52)&(u<76); t=np.where(run,8,t); t=np.where((u==52)|(u==75),12,t); t=np.where(run&(np.abs(u-63.5)<2)&(v%32<18),14,t); t=np.where((bx>12)&(bx<17)&(by>12)&(by<17)&(rs==1),10,t)
        p=[(20,16,24),(34,28,40),(56,46,60),(66,54,68),(78,64,78),(90,74,86),(102,84,94),(124,104,110),(40,38,48),(60,56,66),(255,70,50),(255,140,60),(255,170,60),(200,80,60),(255,236,190),(255,255,255)]
    return t.astype(np.uint8),[tuple(map(float,c)) for c in p]

THEMES={ # ground, sky top -> horizon, haze, ridge style, ridge colour
 'sea':dict(sky=[(18,66,158),(52,126,214),(130,196,240),(226,240,246)],ridge='cloud',rc=(250,252,255),rs=(168,204,236)),
 'desert':dict(sky=[(38,84,170),(98,150,214),(214,204,190),(255,226,170)],ridge='mesa',rc=(196,118,76),rs=(140,74,62)),
 'forest':dict(sky=[(30,96,190),(94,168,232),(176,222,246),(234,246,240)],ridge='mount',rc=(92,132,160),rs=(60,96,130)),
 'city':dict(sky=[(4,4,22),(18,12,58),(74,24,102),(206,66,120)],ridge='city',rc=(22,16,54),rs=(255,214,120)),
 'ice':dict(sky=[(60,104,170),(120,164,214),(190,214,238),(236,244,252)],ridge='mount',rc=(214,230,246),rs=(126,160,206)),
 'lava':dict(sky=[(18,8,18),(60,14,22),(150,40,24),(250,132,44)],ridge='volcano',rc=(54,24,32),rs=(255,120,40)),
 'cloud':dict(sky=[(36,20,84),(120,50,126),(236,110,96),(255,214,130)],ridge='cloud',rc=(255,206,170),rs=(214,112,128)),
 'base':dict(sky=[(10,6,20),(44,14,40),(130,30,44),(240,96,60)],ridge='city',rc=(30,16,30),rs=(255,80,50)),
}
def skyband(kind,w=256,h=40,seed=3):
    """rgb strip that sits on the horizon (row h-1 touches the ground), wraps in x; returns rgb,mask"""
    T=THEMES[kind]; rgb=np.zeros((h,w,3)); m=np.zeros((h,w)); rc,rs=np.array(T['rc'],float),np.array(T['rs'],float)
    Y,X=np.mgrid[:h,:w]; up=h-1-Y
    def prof(f,s,o=4): 
        q=fbm(w,8,f,s,o)[0]; q=q-q.min(); return q/q.max()
    k=T['ridge']
    if k=='cloud':
        for s,base,amp,al in ((seed,16,22,.55),(seed+5,2,15,1.)):
            p=prof(4,s,5); hh=(p**1.4)*amp; ins=(up<base+hh*1.0)&(up>=base-3+3*np.sin(X/9))&(hh>3) if base>5 else up<hh+3
            t=np.clip((up-base)/np.maximum(hh,1),0,1); c=rs+(rc-rs)*t[...,None]; rgb[ins]=c[ins]; m[ins]=np.maximum(m[ins],al)
    elif k in('mount','volcano','mesa'):
        for s,amp,f,dim in ((seed,34,4,.45),(seed+7,22,6,0.)):
            p=prof(f,s,5)
            if k=='mesa': p=np.clip((p-.45)*5,0,1)*(.7+.3*prof(5,s+1,1))
            if k=='volcano' and dim: 
                x=np.arange(w); p=np.maximum(p*.4,np.clip(1.05-np.abs(((x-90+128)%256)-128)/52,0,.86)); 
            hh=p*amp+2; ins=up<hh; g=np.gradient(hh); lit=np.clip(.5-g*.6,0,1)[None]*np.ones((h,1))
            c=rs+(rc-rs)*lit[...,None]
            if k=='volcano': c=rc*(.7+.6*lit[...,None])
            hz=np.array(T['sky'][3],float); c=c+(hz-c)*(dim+.25*(1-up/h))[...,None]; rgb[ins]=c[ins]; m[ins]=1
            if k=='volcano' and dim:
                gl=ins&(np.abs(((X-90+128)%256)-128)<5+ (hh.max()-up)*.05*np.abs(np.sin(up)))&(up>hh.max()*.35); rgb[gl]=(255,150,50)
    else:
        r=np.random.RandomState(seed+(k=='x'))
        for layer,amp,dim in ((0,34,.5),(1,22,0)):
            x=0
            while x<w:
                bw=r.randint(5,15); bh=int(r.rand()**1.8*amp)+5; c=rc+(np.array(T['sky'][2])-rc)*dim
                rgb[h-bh:,x:x+bw]=c; m[h-bh:,x:x+bw]=1
                if layer:
                    for yy in range(h-bh+2,h-1,3):
                        for xx in range(x+1,min(x+bw-1,w),2):
                            if r.rand()<.42: rgb[yy,xx]=rs
                if r.rand()<.25: rgb[max(0,h-bh-4):h-bh,x+bw//2:x+bw//2+1]=c; m[max(0,h-bh-4):h-bh,x+bw//2:x+bw//2+1]=1
                x+=bw
    return rgb,m

# ---- scenery props -----------------------------------------------------------------------------------
def _tree(c1,c2,trunk,snow=0):
    m=Mesh(); m.loft([(-.5,0,0,.5,.5),(.5,0,0,.5,.5)],trunk)
    m=Mesh(); m.box(-.4,.4,0,3,-.4,.4,trunk)
    for y,r in ((2,3.0),(4.3,2.4),(6.4,1.7)):
        for i in range(9):
            a,b=2*np.pi*i/9,2*np.pi*(i+1)/9; P=lambda t,R,yy:(R*np.cos(t),yy,R*np.sin(t))
            m.tri((0,y+3.4,0),P(a,r,y),P(b,r,y),c1 if i%2 else c2)
            if snow: m.tri((0,y+3.5,0),P(a,r*.55,y+1.65),P(b,r*.55,y+1.65),(244,250,255))
    return m
def _rock(c,seed,h=9,w=5,top=None,taper=.45):
    r=np.random.RandomState(seed); m=Mesh(); n=9; rings=[]
    for k,f in enumerate((0,.35,.7,1)):
        R=w*(1-(1-taper)*f); rings.append([(R*np.cos(2*np.pi*i/n)*(.8+.4*r.rand()),h*f*(1 if k<3 else .9+.2*r.rand()),R*np.sin(2*np.pi*i/n)) for i in range(n)])
    for k in range(3):
        for i in range(n):
            j=(i+1)%n; cc=np.array(c)*(.85+.3*r.rand()); m.quad(rings[k][i],rings[k][j],rings[k+1][j],rings[k+1][i],tuple(cc) if k<2 or not top else top)
    for i in range(n): m.tri((0,h,0),rings[3][i],rings[3][(i+1)%n],top or c)
    return m
def _tower(c,win,h=12,w=2.6,seed=1,ant=1):
    r=np.random.RandomState(seed); m=Mesh(); m.box(-w,w,0,h,-w,w,c,top=tuple(min(255,q+40) for q in c))
    for y in np.arange(1,h-1,1.25):
        for x in np.arange(-w+.5,w-.7,1.0):
            if r.rand()<.6: m.box(x,x+.6,y,y+.7,-w-.05,-w-.02,win,1)
    if ant: m.box(-.18,.18,h,h+3,-.2,.2,c); m.box(-.3,.3,h+2.8,h+3.4,-.3,.3,(255,60,50),1)
    return m
def _ship(c):
    m=Mesh(); m.loft([(-1,0,1,7,.9,4),(1,0,1,7,.9,4)],c,n=12); m.box(-2.6,2,1.6,3.6,-.8,.8,(190,196,206)); m.box(-1.4,.6,3.6,5.2,-.6,.6,(214,220,228)); m.box(-.6,-.2,5.2,8,-.2,.2,(90,98,110)); m.box(3.4,5,1.6,2.6,-.5,.5,(120,130,144)); m.box(-6,-4,1.6,2.4,-.5,.5,(120,130,144)); m.box(-7.6,7.6,0,.35,-1,-1.1,(236,248,255),1)
    return m
def _puff(cols,seed):
    m=Mesh(); r=np.random.RandomState(seed)
    for i in range(7):
        x,y,s=(i-3)*1.5,2+r.rand()*1.5+(1.4-abs(i-3)*.4),1.5+r.rand()*1.1; m.loft([(-s*np.cos(t),x,y,s*np.sin(t)+.01,s*np.sin(t)+.01) for t in np.linspace(0,np.pi,8)],cols,n=10,cap=False)
    return m
def props(kind):
    """(big 32x64 or 64x32, small 32x32, small 32x32) as (mesh, metres tall)"""
    return {
    'sea':[(_ship((110,124,146)),),(_rock((120,104,90),3,6,4,(92,140,70)),),(_puff((236,250,255),4),)],
    'desert':[(_rock((190,108,70),5,13,5,(232,160,104),.75),),(_rock((170,96,66),8,5,4),),(_rock((206,130,84),2,9,2.2),)],
    'forest':[(_tree((40,120,56),(26,90,44),(92,62,40)),),(_tree((74,146,58),(48,112,46),(92,62,40)),),(_rock((130,130,124),4,4,4),)],
    'city':[(_tower((52,48,104),(255,220,120),14,3,1),),(_tower((74,44,108),(120,230,255),9,3.4,2,0),),(_tower((38,58,112),(255,150,200),11,2.4,3),)],
    'ice':[(_rock((150,196,236),5,13,3.6,(250,252,255),.2),),(_tree((58,104,96),(40,80,84),(80,64,60),1),),(_rock((180,214,240),9,6,4,(255,255,255)),)],
    'lava':[(_rock((70,44,50),5,13,4,(120,60,50),.3),),(_rock((90,50,48),6,6,4.4,(255,130,40)),),(_rock((60,38,46),7,9,2.6),)],
    'cloud':[(_puff((255,226,200),2),),(_puff((250,190,180),5),),(_puff((255,240,224),8),)],
    'base':[(_tower((70,54,66),(255,90,60),14,2.4,4),),(_tower((88,70,78),(255,190,90),6,4,5,0),),(_tower((60,46,60),(255,90,60),10,1.6,6),)],
    }[kind]

def fireball(size,k,n,seed=2):
    """frame k of n; returns level 0..7 (0 clear, 7 hottest)"""
    Y,X=np.mgrid[:size,:size]; c=(size-1)/2; r=np.hypot(X-c,Y-c)/c; a=np.arctan2(Y-c,X-c); t=k/(n-1)
    nz=fbm(size,size,4,seed+k,3); R=.42+.52*t**.6; f=(R-r)*3+(nz-.5)*1.9
    lv=np.clip(f*6*(1.25-t*.6)+1.2-t*1.2,0,7); lv=np.where(r>.98,0,lv)
    if t>.35: hole=(nz>.62-.25*(t-.35)); lv=np.where(hole&(r<R),lv*(1-t),lv)
    return np.round(lv).astype(np.uint8)
FIREPAL=[(60,44,52),(120,56,44),(196,70,28),(244,128,30),(255,190,60),(255,236,140),(255,255,240)]

def title(w,h,hor=.66,logo=1.0,jet=None,hud=False):
    """original title picture: dusk, sea glitter, F-14 climbing across the sun"""
    sk=ramp([(16,10,52),(74,24,96),(196,52,92),(255,132,64),(255,214,120)],64); im=np.zeros((h,w,3)); hy=int(h*hor)
    for y in range(h):
        if y<hy: im[y]=sk[int(y/hy*63)]
    Y,X=np.mgrid[:h,:w]; sr=h*.27; sx,sy=w*.5,hy-sr*.35; sun=(np.hypot(X-sx,Y-sy)<sr)&(Y<hy); 
    stripe=((Y-sy+sr)/(2*sr)); im[sun]=np.array([lerp((255,250,190),(255,120,70),min(1,max(0,q))) for q in stripe[sun]])
    cut=sun&(Y>sy)&(((Y-int(sy))%7)<((Y-sy)/sr*4)); im[cut]=np.array([sk[int(min(y,hy-1)/hy*63)] for y in Y[cut]])
    b,m=skyband('cloud',256,40,11); xs=(np.arange(w)*256//w); hb=min(40,hy); bb=b[-hb:][:,xs]*.55+np.array((120,30,80))*.45; mm=m[-hb:][:,xs]*.6
    im[hy-hb:hy]=im[hy-hb:hy]*(1-mm[...,None])+bb*mm[...,None]
    for y in range(hy,h):
        d=(y-hy+1)/(h-hy); c=np.array(lerp((150,40,86),(16,12,48),d**.6)); im[y]=c
        g=np.random.RandomState(y).rand(w); wd=sr*(.55+.5*d); hit=(np.abs(np.arange(w)-sx)<wd)&(pnoise(w,1,max(4,int(40/(1+3*d))),1,y)[0]>.56); im[y][hit]=lerp((255,196,110),(236,90,90),d)
    return im

def deckpic(w,h):
    """after the landing: the jet parked on the flight deck at dusk"""
    im=title(w,h,.42); k=w/240.
    m=Mesh(); m.quad((-60,0,-30),(60,0,-30),(60,0,140),(-60,0,140),(54,50,76))
    for x in(-9,8.4): m.quad((x,.05,-30),(x+.7,.05,-30),(x+.7,.05,140),(x,.05,140),(226,214,214))
    for z in range(-30,140,12): m.quad((-.4,.05,z),(.4,.05,z),(.4,.05,z+6),(-.4,.05,z+6),(250,190,80))
    for z in(6,14,22): m.quad((-26,.06,z),(26,.06,z),(26,.06,z+.5),(-26,.06,z+.5),(26,24,40))
    f,a=render(m,w,h,5.2*k,cam_pitch=-9,cy=26*k,persp=46,ss=3,amb=.8); paste(im,a,f,0,0)
    i=Mesh(); i.box(21,31,0,15,16,38,(74,68,96)); i.box(22,30,15,21,18,32,(92,82,108)); i.box(21.9,30.1,17,19,17.9,18,(255,214,130),1); i.box(25,26,21,36,24,25,(60,54,80)); i.box(22.5,28.5,29,30.5,23.6,24,(112,98,120))
    for y in(3,7,11): 
        for x in(22.5,25,27.5): i.box(x,x+.9,y,y+.9,15.9,16,(255,214,130),1)
    f,a=render(i,w,h,5.2*k,cam_pitch=-9,cy=26*k,persp=46,ss=3,amb=.5); paste(im,a,f,0,0)
    f,a=render(M.f14(20,0.),w,h,7.4*k,yaw=208,pitch=-7,ss=4,cy=22*k,cx=-14*k,persp=60,amb=.85); f=np.clip(f*1.35+18,0,255)
    sh=np.roll(a,int(9*k),0); im*=1-.45*(sh*(np.arange(h)[:,None]>h*.5))[...,None]; paste(im,a,f,0,0); return im

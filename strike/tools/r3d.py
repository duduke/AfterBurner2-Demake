"""Tiny z-buffered software renderer + mesh kit used to pre-render every sprite.
Axes: x right, y up, z forward (away from the viewer). Units are metres."""
import numpy as np
from numba import njit

class Mesh:
    def __init__(s): s.v=[]; s.f=[]; s.c=[]; s.e=[]   # verts, tris, colour, emissive
    def tri(s,a,b,c,col,em=0):
        i=len(s.v); s.v+= [a,b,c]; s.f.append((i,i+1,i+2)); s.c.append(col); s.e.append(em)
    def quad(s,a,b,c,d,col,em=0): s.tri(a,b,c,col,em); s.tri(a,c,d,col,em)
    def add(s,o):
        n=len(s.v); s.v+=o.v; s.f+=[(a+n,b+n,c+n) for a,b,c in o.f]; s.c+=o.c; s.e+=o.e; return s
    def mirror(s):
        m=Mesh(); m.v=[(-x,y,z) for x,y,z in s.v]; m.f=[(a,c,b) for a,b,c in s.f]; m.c=list(s.c); m.e=list(s.e); return m
    def sym(s): return s.add(s.mirror())
    def loft(s,secs,col,n=14,p=2.0,cap=True,em=0,colfn=None):
        """secs: (z, cx, cy, halfw, halfh[, power])"""
        rings=[]
        for q in secs:
            z,cx,cy,w,h=q[:5]; pw=q[5] if len(q)>5 else p; r=[]
            for i in range(n):
                t=2*np.pi*(i+.5)/n; c,sn=np.cos(t),np.sin(t)
                r.append((cx+w*np.sign(c)*abs(c)**(2/pw), cy+h*np.sign(sn)*abs(sn)**(2/pw), z))
            rings.append(r)
        for k in range(len(rings)-1):
            for i in range(n):
                j=(i+1)%n; a,b,c,d=rings[k][i],rings[k][j],rings[k+1][j],rings[k+1][i]
                cc=colfn((a[0]+c[0])/2,(a[1]+c[1])/2,(a[2]+c[2])/2) if colfn else col
                s.quad(a,b,c,d,cc or col,em)
        if cap:
            for r,k in ((rings[0],0),(rings[-1],-1)):
                m=(secs[k][1],secs[k][2],secs[k][0])
                for i in range(n): s.tri(m,r[i],r[(i+1)%n],col,em)
        return s
    def plate(s,pts,th,col,edge=None,up=(0,1,0)):
        """flat polygon (convex, list of xyz) extruded by thickness th along up"""
        u=np.array(up,float); u/=np.linalg.norm(u); P=[np.array(p,float) for p in pts]
        a=[tuple(p+u*th/2) for p in P]; b=[tuple(p-u*th/2) for p in P]
        for i in range(1,len(P)-1): s.tri(a[0],a[i],a[i+1],col); s.tri(b[0],b[i+1],b[i],col)
        for i in range(len(P)):
            j=(i+1)%len(P); s.quad(a[i],a[j],b[j],b[i],edge or col)
        return s
    def disc(s,cx,cy,z,r,col,em=0,n=14,r0=0):
        for i in range(n):
            t,u=2*np.pi*i/n,2*np.pi*(i+1)/n
            A=lambda R,a:(cx+R*np.cos(a),cy+R*np.sin(a),z)
            s.quad(A(r0,t),A(r,t),A(r,u),A(r0,u),col,em)
        return s
    def box(s,x0,x1,y0,y1,z0,z1,col,em=0,top=None):
        p=lambda x,y,z:(x,y,z)
        s.quad(p(x0,y0,z0),p(x1,y0,z0),p(x1,y1,z0),p(x0,y1,z0),col,em)
        s.quad(p(x0,y0,z1),p(x1,y0,z1),p(x1,y1,z1),p(x0,y1,z1),col,em)
        s.quad(p(x0,y0,z0),p(x0,y1,z0),p(x0,y1,z1),p(x0,y0,z1),col,em)
        s.quad(p(x1,y0,z0),p(x1,y1,z0),p(x1,y1,z1),p(x1,y0,z1),col,em)
        s.quad(p(x0,y1,z0),p(x1,y1,z0),p(x1,y1,z1),p(x0,y1,z1),top or col,em)
        s.quad(p(x0,y0,z0),p(x1,y0,z0),p(x1,y0,z1),p(x0,y0,z1),col,em)
        return s
    def arrays(s): return np.array(s.v,float),np.array(s.f,np.int64),np.array(s.c,float),np.array(s.e,float)

@njit(cache=True)
def _rast(P,F,C,img,zb,ids):
    H,W=zb.shape
    for k in range(len(F)):
        a,b,c=P[F[k,0]],P[F[k,1]],P[F[k,2]]
        ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(ar)<1e-9: continue
        x0=max(0,int(min(a[0],b[0],c[0]))); x1=min(W-1,int(max(a[0],b[0],c[0]))+1)
        y0=max(0,int(min(a[1],b[1],c[1]))); y1=min(H-1,int(max(a[1],b[1],c[1]))+1)
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px,py=x+.5,y+.5
                w0=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/ar
                w1=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/ar
                w2=1-w0-w1
                if w0>=0 and w1>=0 and w2>=0:
                    z=w0*a[2]+w1*b[2]+w2*c[2]
                    if z<zb[y,x]:
                        zb[y,x]=z; img[y,x,0]=C[k,0]; img[y,x,1]=C[k,1]; img[y,x,2]=C[k,2]; ids[y,x]=k

def rot(yaw=0,pitch=0,roll=0):
    """roll>0 = right wing down as seen from behind; pitch>0 = nose up; yaw>0 = nose right"""
    y,p,r=np.radians([yaw,pitch,roll])
    R=np.array([[np.cos(r),np.sin(r),0],[-np.sin(r),np.cos(r),0],[0,0,1]])
    X=np.array([[1,0,0],[0,np.cos(p),np.sin(p)],[0,-np.sin(p),np.cos(p)]])
    Y=np.array([[np.cos(y),0,np.sin(y)],[0,1,0],[-np.sin(y),0,np.cos(y)]])
    return R@X@Y      # yaw first, then pitch, then roll about the view axis

def render(mesh,w,h,ppm,yaw=0,pitch=0,roll=0,ss=4,light=(-.45,.8,-.45),amb=.42,persp=60.,cam_pitch=0,cx=0,cy=0,cut=.5):
    """returns float rgb (h,w,3) and coverage alpha (h,w). ppm = pixels per metre at the origin."""
    V,F,C,E=mesh.arrays()
    M=rot(0,-cam_pitch,0)@rot(yaw,pitch,roll)
    V=V@M.T
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    n[n[:,2]>0]*=-1                      # face the viewer (two-sided)
    L=np.array(light,float); L/=np.linalg.norm(L); hv=L+np.array([0,0,-1]); hv/=np.linalg.norm(hv)
    d=np.clip(n@L,0,1); sp=np.clip(n@hv,0,1)**18
    sh=(amb+(1.12-amb)*d)[:,None]*C+70*sp[:,None]
    sh=np.where(E[:,None]>0,C,sh)
    k=persp/(persp+V[:,2:3])
    S=np.empty_like(V); s=ppm*ss
    S[:,0]=(w/2+cx)*ss+V[:,0]*k[:,0]*s; S[:,1]=(h/2+cy)*ss-V[:,1]*k[:,0]*s; S[:,2]=V[:,2]
    img=np.zeros((h*ss,w*ss,3)); zb=np.full((h*ss,w*ss),1e9); ids=np.full((h*ss,w*ss),-1)
    _rast(S,F,np.clip(sh,0,255),img,zb,ids)
    a=(zb<1e8).astype(float)
    def down(q): return q.reshape(h,ss,w,ss,-1).mean((1,3))
    A=down(a)[...,0]; rgb=down(img*a[...,None])/np.maximum(A,1e-6)[...,None]
    return np.clip(rgb,0,255),A

def quant(rgb,alpha,pal,cut=.45,dither=0.):
    """map to palette (list of rgb) -> index+1, 0 transparent"""
    P=np.array(pal,float); q=rgb.copy()
    if dither:
        B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.47
        h,w=alpha.shape; q=q+dither*np.tile(B,(h//4+1,w//4+1))[:h,:w,None]
    wts=np.array([.35,.5,.25])
    d=(((q[:,:,None]-P[None,None])**2)*wts).sum(-1)
    return np.where(alpha>=cut,d.argmin(-1)+1,0).astype(np.uint8)

def outline(ix,col):
    """fill transparent pixels that touch the shape from the outside with palette index col"""
    m=ix>0; e=np.zeros_like(m); e[1:]|=m[:-1]; e[:-1]|=m[1:]; e[:,1:]|=m[:,:-1]; e[:,:-1]|=m[:,1:]
    o=ix.copy(); o[e&~m]=col; return o

def kmeans(rgb,k,it=14,seed=1):
    rs=np.random.RandomState(seed); X=rgb.reshape(-1,3).astype(float)
    if len(X)>20000: X=X[rs.choice(len(X),20000,False)]
    C=[X[rs.randint(len(X))]]
    for _ in range(k-1):
        d=np.min([((X-c)**2).sum(1) for c in C],0); C.append(X[rs.choice(len(X),p=d/d.sum())] if d.sum()>0 else X[0])
    C=np.array(C)
    for _ in range(it):
        a=((X[:,None]-C[None])**2).sum(-1).argmin(1)
        for j in range(k):
            if (a==j).any(): C[j]=X[a==j].mean(0)
    return C[np.argsort(C.sum(1))]

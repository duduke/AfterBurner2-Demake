"""Renders the score and all sound effects to 8-bit PCM for the GBA (31536 Hz music, 15768 Hz effects)."""
import numpy as np, sys, os, subprocess
from scipy.signal import butter,sosfilt,lfilter
from songs import *
SR=31536
rng=np.random.RandomState(4)
def hz(m): return 440*2**((m-69)/12)
def filt(x,f,kind='low',o=2,sr=SR): return sosfilt(butter(o,np.array(f)/(sr/2),kind,output='sos'),x)
def saw(f,n,ph=0,sr=SR):
    """polyBLEP saw; f scalar or array"""
    dt=np.broadcast_to(np.asarray(f,float)/sr,(n,)); p=(np.cumsum(dt)+ph)%1; y=2*p-1
    a=p<dt; t=p/dt; y=np.where(a,y-(2*t-t*t-1),y); b=p>1-dt; t=(p-1)/dt; return np.where(b,y-(t*t+2*t+1),y)
def env(n,a,d,s,r,sr=SR):
    t=np.arange(n)/sr; e=np.minimum(1,t/a)*(s+(1-s)*np.exp(-np.maximum(0,t-a)/d)); k=int(r*sr); k=min(k,n); e[n-k:]*=np.linspace(1,0,k); return e
def drum(k):
    t=np.arange(int(SR*.5))/SR; nz=rng.randn(len(t))
    if k=='k': return (np.sin(2*np.pi*(48*t+ 95*.045*(1-np.exp(-t/.045))*1.5))*np.exp(-t/.13)+.5*np.exp(-t/.003)*nz*.6)*1.25
    if k=='s': return np.tanh(1.6*(np.sin(2*np.pi*(185*t+4*(1-np.exp(-t/.02))))*np.exp(-t/.07)*.8+filt(nz,[900,9000],'band')*np.exp(-t/.11)*1.3))*.9
    if k=='h': return filt(nz,8000,'high')*np.exp(-t/.022)*.42
    if k=='o': return filt(nz,7000,'high')*np.exp(-t/.13)*.36
    if k=='t': return np.sin(2*np.pi*(95*t+5*(1-np.exp(-t/.06))))*np.exp(-t/.15)*1.1
    t=np.arange(int(SR*1.8))/SR; nz=rng.randn(len(t)); return (filt(nz,4500,'high')+.3*filt(nz,[2500,4500],'band'))*np.exp(-t/.45)*.42
def render(name):
    o=flatten(name); st=o['step']; L=int(round(o['bars']*16*st*SR/528))*528; tail=SR*2; N=L+tail
    P=lambda s:int(s*L/(o['bars']*16)); tr={k:np.zeros(N+SR*2) for k in('lead','harm','bass','gtr','pad','dr')}
    for part,g,det in(('lead',1,.006),('harm',.8,.004)):
        for s,l,m in o[part]:
            n=P(l)+int(.05*SR); t=np.arange(n)/SR; f=hz(m)*(1+.006*np.sin(2*np.pi*5.8*t)*np.clip((t-.14)*6,0,1))*(1-.03*np.exp(-t/.012))
            y=saw(f*(1+det),n)+saw(f*(1-det),n,.3)+.6*np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)); y*=env(n,.004,.25,.72,.04); a=P(s); tr[part][a:a+n]+=y*g*.3
    for s,l,m in o['bass']:
        n=P(l); t=np.arange(n)/SR; y=saw(hz(m),n)+.8*np.sin(2*np.pi*hz(m)*t); y=filt(y,1100)+.35*y*np.exp(-t/.03); a=P(s); tr['bass'][a:a+n]+=y*env(n,.003,.16,.6,.012)*.5
    for s,l,m,mode,th in o['rhy']:
        n=P(l); a=P(s)
        if mode==2 or name=='title':
            for d in(0,7,12,12+th,19):
                n2=n+int(.2*SR); y=saw(hz(m+d+12)*1.003,n2)+saw(hz(m+d+12)*.997,n2,.4); tr['pad'][a:a+n2]+=filt(y,1500)*env(n2,.12 if mode==2 else .01,.6,.8,.2)*.09
            if mode==2: continue
        y=sum(saw(hz(m+d)*(1+x),n,rng.rand())*g for d,x,g in((0,.001,1),(7,-.0012,.8),(12,.0015,.6),(0,-.002,.7)))
        y*=env(n,.002,.05,.12,.01) if mode==1 else env(n,.002,.5,.75,.015); tr['gtr'][a:a+n]+=y
    g=filt(tr['gtr'],110,'high'); g=np.tanh(g*3.2); g=filt(filt(g,3600,'low',3),180,'high'); g+=.45*filt(g,[1500,2800],'band')
    for v in('lead','harm'):
        x=np.tanh(tr[v]*2.4)*.55; x=filt(x,6000); d=int(3*st*SR); y=x.copy()
        for k,q in((1,.32),(2,.14)): y[d*k:]+=x[:-d*k]*q
        tr[v]=y
    bank={k:drum(k) for k in'kshotc'}
    kick=np.zeros(N+SR*2)
    for s,k in o['drum']:
        y=bank[k]*(1+.06*rng.randn()); a=P(s); tr['dr'][a:a+len(y)]+=y*(.75 if k in 'ho' else 1)
        if k=='k': e=np.exp(-np.arange(int(.14*SR))/SR/.05); kick[a:a+len(e)]=np.maximum(kick[a:a+len(e)],e)
    mix=(.62*tr['lead']+.36*tr['harm']+.62*filt(tr['bass'],55,'high')*1.15+.36*g+.85*tr['pad'])*(1-.35*kick)+.62*tr['dr']
    mix=filt(mix,60,'high'); mix=mix[:N]
    if not o['once']: mix[:tail]+=mix[L:L+tail]; mix=mix[:L]
    # glue: envelope follower compressor, then soft clip
    e=np.sqrt(lfilter([.0015],[1,-.9985],mix**2))+1e-3; mix=mix*np.minimum(1,(.23/e))**.45
    mix=mix/np.percentile(np.abs(mix),99.6); mix=np.tanh(mix*1.05)*.96+ .02*0
    mix=mix+.35*filt(mix,5500,'high')       # pre-emphasis for the small speaker
    return np.clip(mix,-1,1)
def to8(x):
    """noise-shaped 8-bit"""
    y=np.empty(len(x),np.int8); e1=e2=0.; r=rng.rand(len(x))-.5
    v=x*104
    for i in range(len(v)):
        w=v[i]-1.4*e1+.55*e2; q=int(np.floor(w+r[i]*.6+.5)); q=-127 if q<-127 else 127 if q>127 else q; e2=e1; e1=q-w; e1=max(-1.5,min(1.5,e1)); y[i]=q
    return y

S2=15768
def sfx():
    r=np.random.RandomState(8); T=lambda s:np.arange(int(S2*s))/S2; F=lambda x,f,k='low':filt(x,f,k,2,S2); out={}
    t=T(.085); out['gun']=np.tanh(3*(F(r.randn(len(t)),[500,6500],'band')*np.exp(-t/.016)+np.sin(2*np.pi*(140*t+3*(1-np.exp(-t/.01))))*np.exp(-t/.03)))
    t=T(1.1); n=F(r.randn(len(t)),1400)*3*np.exp(-t/.3)+F(r.randn(len(t)),[60,300],'band')*4*np.exp(-t/.45); out['boom']=np.tanh(n*2.2)
    t=T(1.9); n=F(r.randn(len(t)),2400)*3*np.exp(-t/.5)+F(r.randn(len(t)),[45,220],'band')*7*np.exp(-t/.8); out['bigboom']=np.tanh(n*2.4)
    t=T(.9); f=300+2600*np.exp(-t/.25); n=r.randn(len(t)); y=n*0; b=0
    out['fire']=np.tanh(2.2*(F(n,[700,4200],'band')*np.minimum(1,t/.03)*np.exp(-t/.32)*1.6+.4*np.sin(2*np.pi*np.cumsum(f)/S2)*np.exp(-t/.1)))
    t=T(.12); out['lock']=.7*np.sign(np.sin(2*np.pi*np.where(t<.05,1480,1975)*t))*np.minimum(1,(.12-t)/.02)
    t=T(.3); out['warn']=.75*np.sign(np.sin(2*np.pi*np.where((t*12).astype(int)%2,880,1244)*t))*np.minimum(1,(.3-t)/.02)
    t=T(.5); out['hit']=np.tanh(3*(F(r.randn(len(t)),[200,3000],'band')*np.exp(-t/.09)*2+np.sin(2*np.pi*(70*t+6*np.exp(-t/.05)))*np.exp(-t/.2)))
    t=T(.7); out['roll']=F(r.randn(len(t)),[400,2600],'band')*np.sin(np.pi*t/.7)**2*2.6
    t=T(.6); out['whoosh']=F(r.randn(len(t)),[250,1800],'band')*np.exp(-((t-.16)/.12)**2)*3.2
    t=T(.35); out['start']=.6*sum(np.sign(np.sin(2*np.pi*f*t))*(t>=a)*np.exp(-np.maximum(0,t-a)/.08) for f,a in((660,0),(990,.07),(1320,.14)))*.7
    # seamless engine loop: harmonics on the loop frequency + circular noise
    n=S2//2; t=np.arange(n)/S2; fz=np.fft.rfft(r.randn(n)); fr=np.fft.rfftfreq(n,1/S2); fz*=1/(1+(fr/420)**2)*(fr>50); nz=np.fft.irfft(fz,n); nz/=nz.std()
    out['engine']=np.tanh(.5*nz+.18*np.sin(2*np.pi*98*t)+.12*np.sin(2*np.pi*196*t+1))*.8
    for k,txt in(('v_lock','Missile, away!'),('v_break','Break! Break!'),('v_clear','Sector clear!'),('v_go','Red line, go!'),('v_boss','Ace, in bound!'),('v_down','I am hit!'),('v_ground','Ground targets, a head!'),('v_tank','Tanker, in sight.'),('v_contact','Contact! Hold it there.'),('v_full','Tanks full. Good luck!'),('v_ball','Call the ball.'),('v_high','Too high!'),('v_low','Too low! Power!'),('v_trap','Good trap! Welcome aboard.'),('v_bolter','Bolter! Bolter!'),('v_heavy','Heavy, dead a head!')):
        p='/tmp/_v.wav'; subprocess.run(['espeak-ng','-v','en-us+m3','-s','175','-p','38','-w',p,txt],check=True)
        import wave; w=wave.open(p); a=np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768; sr=w.getframerate(); m=int(len(a)*S2/sr); a=np.interp(np.arange(m)*sr/S2,np.arange(len(a)),a)
        nzr=np.where(np.abs(a)>.01)[0]; a=a[nzr[0]:nzr[-1]]; a=np.tanh(F(a,[350,3600],'band')*9)*.9+.03*r.randn(len(a)); out[k]=a
    return {k:(np.clip(v,-1,1)*(118 if k!='engine' else 60)).astype(np.int8) for k,v in out.items()}
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    d=sys.argv[1]; os.makedirs(d,exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        for k,x in zip(SONGS,ex.map(render,SONGS)): 
            y=to8(x); y.tofile(f'{d}/{k}.pcm'); print(k,len(y)/SR,'s')
    for k,v in sfx().items(): v.tofile(f'{d}/sfx_{k}.pcm')

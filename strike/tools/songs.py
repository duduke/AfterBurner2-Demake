"""Original score for REDLINE STRIKE. Everything here was composed for this game.
Times are in 16th notes. A song = bpm, list of sections; every section has chords (one per bar), a lead line,
a bass style, a rhythm style and a drum style. The same data drives the GBA synth and the Game Boy exporters."""
NOTE={n:i for i,n in enumerate(['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'])}
def midi(s): return NOTE[s[:-1]]+12*(int(s[-1])+1)
def line(txt):
    """'E5.4 r.2 G5.2' -> [(start,len,midi)]"""
    t=0; out=[]
    for tok in txt.replace('|',' ').split():
        n,l=tok.split('.'); l=int(l)
        if n!='r': out.append((t,l,midi(n)))
        t+=l
    return out,t
def sec(chords,lead,bass='drive',rhy='chug',drum='rock',harm=0):
    ch=chords.split(); l,t=line(lead) if lead else ([],len(ch)*16)
    assert t==len(ch)*16,(chords,t,len(ch)*16)
    return dict(ch=ch,lead=l,bass=bass,rhy=rhy,drum=drum,harm=harm)

INTRO=sec('E5 E5 G5 A5','r.16 r.16 r.8 B4.2 D5.2 E5.4 | G5.3 F#5.3 E5.2 D5.4 B4.4','drive','stab','build')
A1=sec('E5 C5 D5 B5','E5.3 B4.3 E5.2 F#5.2 G5.4 F#5.2 | E5.3 C5.3 E5.2 G5.6 r.2 | A5.3 F#5.3 D5.2 F#5.2 A5.4 B5.2 | F#5.6 D#5.2 F#5.2 B4.4 r.2')
A2=sec('E5 C5 A5 B5','E5.3 B4.3 E5.2 F#5.2 G5.4 A5.2 | B5.3 G5.3 E5.2 C6.6 B5.2 | A5.3 C6.3 E6.2 D6.2 C6.2 B5.2 A5.2 | B5.6 F#5.2 D#6.6 r.2')
B1=sec('C5 D5 G5 E5','G5.6 E5.2 C5.2 E5.2 G5.4 | F#5.6 D5.2 A5.8 | B5.4 A5.2 G5.2 D5.4 G5.4 | E5.2 F#5.2 G5.2 B5.2 E6.8','drive','open','rock2',1)
B2=sec('C5 D5 B5 B5','G5.6 E5.2 C6.8 | A5.4 B5.2 A5.2 F#5.4 D5.4 | D#5.2 F#5.2 B5.2 F#5.2 D#6.4 B5.4 | F#6.8 r.2 B5.2 A5.2 F#5.2','drive','open','fill',1)
SOLO=sec('A5 A5 E5 E5 C5 D5 B5 B5',
 'A5.1 C6.1 E6.2 A5.1 C6.1 E6.2 D6.2 C6.2 A5.2 G5.2 | E5.2 A5.2 C6.4 B5.2 A5.2 G5.2 E5.2 | B5.1 E6.1 G6.2 B5.1 E6.1 G6.2 F#6.2 E6.2 B5.2 G5.2 | E5.2 G5.2 B5.4 E6.8 |'
 'G6.3 E6.3 C6.2 G5.3 C6.3 E6.2 | F#6.3 D6.3 A5.2 F#5.3 A5.3 D6.2 | D#6.1 E6.1 F#6.2 D#6.2 B5.2 F#5.1 G5.1 A5.2 F#5.2 D#5.2 | B4.2 D#5.2 F#5.2 A5.2 B5.2 D#6.2 F#6.2 B6.2','gallop','chug','rock2')

N1=sec('D5 D5 F5 G5','D5.2 r.1 D5.1 F5.2 G5.2 A5.6 r.2 | C6.2 A5.2 G5.2 F5.2 D5.6 r.2 | F5.3 G5.3 A5.2 C6.6 A5.2 | B5.4 G5.4 D5.4 G5.4','gallop','chug','rock')
N2=sec('D5 A#4 C5 A4','D6.6 C6.2 A5.4 F5.4 | F5.3 G5.3 A#5.2 D6.6 r.2 | E6.4 D6.2 C6.2 G5.4 C6.4 | C#6.3 A5.3 E5.2 A5.6 r.2','drive','open','rock2',1)
N3=sec('G5 A5 A#5 C5','G5.2 A#5.2 D6.4 D6.2 C6.2 A#5.2 A5.2 | C#6.4 A5.4 E5.2 A5.2 C#6.4 | D6.3 A#5.3 F5.2 A#5.2 D6.2 F6.4 | E6.8 C6.4 G5.4','drive','open','rock2',1)
N0=sec('D5 D5','','gallop','chug','build')
N4=sec('A#4 C5 D5 D5','F6.4 D6.4 A#5.4 D6.4 | E6.4 C6.4 G5.4 C6.4 | D6.2 A5.2 F5.2 D5.2 F5.2 A5.2 D6.4 | r.8 A5.2 C6.2 D6.4','gallop','stab','fill')

X0=sec('F#4 F#4','','pulse','stab','build')
X1=sec('F#4 F#4 G4 F4','F#5.2 r.2 F#5.1 G5.1 F#5.2 C#5.4 F#5.4 | A5.2 G#5.2 F#5.2 C#5.2 E5.4 F#5.4 | G5.2 r.2 G5.1 A5.1 G5.2 D5.4 G5.4 | G#5.2 F5.2 C#5.2 F5.2 G#5.2 B5.2 C#6.4','gallop','chug','rock2')
X2=sec('D5 E5 F#5 F#5','A5.6 F#5.2 D6.8 | B5.6 G#5.2 E6.8 | F#6.3 E6.3 C#6.2 A5.3 C#6.3 E6.2 | F#6.8 C#6.2 A5.2 G#5.2 F#5.2','drive','open','rock2',1)
X3=sec('B4 C#5 D5 C#5','D6.2 B5.2 F#5.2 B5.2 D6.4 F#6.4 | F6.2 C#6.2 G#5.2 C#6.2 F6.4 G#6.4 | F#6.2 D6.2 A5.2 D6.2 F#6.4 A6.4 | G#6.6 F6.2 C#6.8','gallop','chug','fill',1)

T1=sec('A4 F5 G5 E5','A4.6 E5.2 A5.6 G5.2 | F5.6 C5.2 A5.8 | G5.6 D5.2 B5.6 A5.2 | G#5.6 E5.2 B5.8','pulse','pad','soft')
T2=sec('F5 G5 A5 E5','C6.6 A5.2 F5.4 A5.4 | D6.6 B5.2 G5.4 B5.4 | E6.4 C6.4 A5.4 C6.4 | B5.8 G#5.4 E5.4','pulse','open','rock',1)
T0=sec('A4 A4','','pulse','pad','none')

C1=sec('G5 A5 B5','G5.2 B5.2 D6.4 D6.2 E6.2 D6.4 | C#6.2 A5.2 E6.4 E6.2 F#6.2 E6.4 | D#6.2 F#6.2 B6.12','drive','open','rock2',1)
O1=sec('E5 C5 A4 E5','E5.8 D5.4 B4.4 | C5.8 B4.4 G4.4 | A4.8 C5.4 B4.4 | E4.16','pulse','pad','soft')
SONGS={
 'title':dict(bpm=132,sec=[T0,T1,T2,T1,T2]),
 'redline':dict(bpm=164,sec=[INTRO,A1,A2,A1,A2,B1,B2,SOLO,B1,B2]),
 'nightglass':dict(bpm=158,sec=[N0,N1,N1,N2,N3,N1,N4,N2,N3]),
 'berkut':dict(bpm=172,sec=[X0,X1,X1,X2,X3,X1,X2,X3]),
 'clear':dict(bpm=164,sec=[C1],once=1),
 'over':dict(bpm=110,sec=[O1],once=1),
}
# which of the songs above plays where: title, sectors 1 to 8, enemy ace, sector clear, game over, ending
SLOTS=[0, 1,2,1,2,1,2,1,2, 3,4,5,0]
DIR_TAG='RSMUSIC1'
MINOR={'E5','A5','B4','D5','G5','A4'}  # chords voiced minor when a third is needed (key context)
def third(root,name,key):
    """diatonic third of root inside key (set of pitch classes)"""
    for d in (3,4):
        if (root+d)%12 in key: return d
    return 4
KEYS={'title':'A B C D E F G','redline':'E F# G A B C D','nightglass':'D E F G A A# C','berkut':'F# G# A B C# D E','clear':'E F# G A B C D','over':'E F# G A B C D'}

DR={ # k kick, s snare, h hat, o open hat, c crash, t tom ; one bar of 16 steps, comma separated layers
 'rock':['k.....k.k.k.....','....s.......s...','h.h.h.h.h.h.h.o.'],
 'rock2':['k..k..k.k..k..k.','....s.......s..s','hhhhhhhhhhhhhho.'],
 'soft':['k.......k.......','............s...','h...h...h...h...'],
 'none':['................'], 'build':['k...k...k...k...','............s.ss','h.h.h.h.h.h.h.h.'],
 'fill':['k..k..k.k..k..k.','....s.......s..s','hhhhhhhhhhhhhho.'],
}
FILL=['k...k...k...k...','s..ss..stt.tttss','................']
def flatten(name):
    """-> dict(step_seconds, bars, lead, bass, rhythm(chord hits), drums, chords)"""
    S=SONGS[name]; key={NOTE[k] for k in KEYS[name].split()}; o=dict(lead=[],harm=[],bass=[],rhy=[],drum=[],ch=[],once=S.get('once',0)); bar=0
    for q in S['sec']:
        t0=bar*16
        for s,l,n in q['lead']:
            o['lead'].append((t0+s,l,n))
            if q['harm']:
                m=n-3
                while m%12 not in key: m-=1
                o['harm'].append((t0+s,l,m))
        n=len(q['ch'])
        for b,c in enumerate(q['ch']):
            T=t0+b*16; r=midi(c); r2=r-24 if r>=64 else r-12
            while r2>45: r2-=12
            th=third(r,c,key); o['ch'].append((T,r,th))
            st=q['bass']
            for i in range(16):
                if st=='drive' and i%2==0: o['bass'].append((T+i,2,r2+(12 if i in(6,14) else 0)))
                if st=='gallop' and i%4!=1: o['bass'].append((T+i,1 if i%4 else 2,r2+(12 if i in(7,15) else 0)))
                if st=='pulse' and i%4==0: o['bass'].append((T+i,3,r2+(7 if i==12 else 0)))
            rs=q['rhy']; rr=r
            while rr>52: rr-=12
            if rs=='chug':
                for i,l,m in ((0,3,0),(3,1,1),(4,1,1),(6,3,0),(9,1,1),(10,1,1),(12,2,0),(14,1,1),(15,1,1)): o['rhy'].append((T+i,l,rr,m,th))
            elif rs=='open': o['rhy']+= [(T,6,rr,0,th),(T+6,6,rr,0,th),(T+12,4,rr,0,th)]
            elif rs=='stab': o['rhy']+= [(T,2,rr,0,th),(T+3,2,rr,0,th),(T+6,2,rr,0,th),(T+10,1,rr,1,th),(T+12,2,rr,0,th)]
            elif rs=='pad': o['rhy'].append((T,16,rr,2,th))
            pat=FILL if (b==n-1 and q['drum'] in('fill','rock2','build')) else DR[q['drum']]
            for lay in pat:
                for i,x in enumerate(lay):
                    if x!='.': o['drum'].append((T+i,x))
            if b==0 and q['drum'] not in('none',): o['drum'].append((T,'c'))
        bar+=n
    o['bars']=bar; o['step']=60/S['bpm']/4
    return o

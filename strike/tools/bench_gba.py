"""Plays the finished ROM with the built-in autopilot and reports real frame pacing.
usage: bench_gba.py [first_sector] [frames] [bot]   (bot 3 = invulnerable, 1 = mortal)"""
import subprocess,sys,os
R=os.environ.get('MGBA_RUN','/opt/kit/mgba_run'); a=[int(x) for x in sys.argv[1:]]+[None]*3
sec=a[0] or 0; n=a[1] or 6000; bot=3 if a[2] is None else a[2]
sym=[l.split()[0] for l in subprocess.check_output(['arm-none-eabi-nm','build/redline_gba.elf'],text=True).splitlines() if l.endswith(' T')][0]
ev=[]; f=62
for _ in range(sec): ev+= [f'{f}:>',f'{f+3}:-']; f+=6
ev+=[f'130:S','134:-',f'150={int(sym,16)+84:x}={bot}']; pts=list(range(600,n,600))+[n-1]; ev+=[f'{p}?{sym}/84' for p in pts]
o=subprocess.check_output([R,'build/redline-strike.gba',str(n),'/tmp/b_',','.join(ev)],text=True)
K='vbl frames late busy busymax state stage kills score hull sprites objmax tdraw'.split(); prev=None
for l in o.splitlines():
    t=l.split(); b=bytes(int(x,16) for x in t[2:]); v=[int.from_bytes(b[i:i+4],'little') for i in range(0,84,4)]; d=dict(zip(K,v))
    fps=(d['frames']-prev['frames'])/(d['vbl']-prev['vbl'])*59.727 if prev else 0
    print(f"t={int(t[0])/59.7:6.1f}s sector {d['stage']+1} state {d['state']} fps {fps:5.1f} dropped {d['late']} worst {d['busymax']}/228 kills {d['kills']} score {d['score']} hull {d['hull']}"); prev=d
print('time per frame, buckets of 40 of 228 lines:',v[13:])

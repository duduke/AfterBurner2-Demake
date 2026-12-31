"""bench_gb.py cgb|dmg [first_sector] [frames] [bot]: autopilot run in an emulator (SameBoy by default), reports real frame pacing.
fps = finished game frames per second; ground = new ground pictures per second (Color); shown = different pictures that reached the screen per second (DMG,
where logic catches up after a long frame and the floor itself always moves at 59.7)."""
import sys,subprocess,os,re
m=sys.argv[1]; sec=int(sys.argv[2]) if len(sys.argv)>2 else 0; n=int(sys.argv[3]) if len(sys.argv)>3 else 6000; bot=sys.argv[4] if len(sys.argv)>4 else '3'
sym={}
for l in open(f'build/{m}/code.noi'):
    q=re.match(r'DEF _(\w+) 0x([0-9A-F]+)',l)
    if q: sym[q[1]]=int(q[2],16)&0xffff
ev=[];f=60
for _ in range(sec): ev+=[f'{f}:>',f'{f+3}:-']; f+=7
ev+=['130:S','134:-',f"140={sym['bot']:x}={bot}"]
S='t_frames/2 t_vbl/2 t_flips/2 late_frames/1 t_worst/1 stage/1 hull/1 lives/1 wave/1 score/7'.split()+(['tpl/6'] if m=='dmg' else []); pts=list(range(300,n,300))
for p in pts: ev+=[f'{p}?{sym[s.split("/")[0]]:x}/{s.split("/")[1]}' for s in S]
o=subprocess.run([os.environ.get('GB_RUN','/opt/kit/sb_run'),'build/redline-strike.'+('gbc' if m=='cgb' else 'gb'),str(n),'/tmp/bg_',','.join(ev)],capture_output=True,text=True,stdin=subprocess.DEVNULL)
o=[l for l in o.stdout.splitlines() if re.match(r'\d+ [0-9a-f]{8}:',l)]
prev=None
for i,p in enumerate(pts):
    d={}
    for s,l in zip(S,o[i*len(S):]):
        b=[int(x,16) for x in l.split()[2:]]; d[s.split('/')[0]]=''.join(map(str,b)) if 'score' in s else '.'.join(map(str,b)) if 'tpl' in s else sum(v<<8*k for k,v in enumerate(b))
    if prev and d['t_frames']>prev['t_frames'] and d['stage']==prev['stage']:
        dv=(d['t_vbl']-prev['t_vbl'])&65535; fr=(d['t_frames']-prev['t_frames']); print(f"t={p/59.7:5.0f}s sector {d['stage']+1} wave {d['wave']:3} fps {fr/dv*59.727:5.1f} {'ground' if m=='cgb' else 'shown'} {((d['t_flips']-prev['t_flips'])&65535)/dv*59.727:5.1f} late {(d['late_frames']-prev['late_frames'])&255:3} worst line {d['t_worst']} hull {d['hull']} lives {d['lives']} score {d['score']} {d.get('tpl','')}")
    prev=d

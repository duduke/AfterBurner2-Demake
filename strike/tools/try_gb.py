"""try_gb.py cgb|dmg frames events [peek symbols]: scripted run in an emulator (SameBoy by default) + contact sheet /tmp/t.png"""
import sys,subprocess,glob,os,re
m,n,ev=sys.argv[1:4]; rom='build/redline-strike.'+('gbc' if m=='cgb' else 'gb')
sym={}
for l in open(f'build/{m}/code.noi'):
    q=re.match(r'DEF _(\w+) 0x([0-9A-F]+)',l)
    if q: sym[q[1]]=int(q[2],16)&0xffff
ev=re.sub(r'\$(\w+)',lambda q:f'{sym[q[1]]:x}',ev)
S='t_frames/2 t_vbl/2 t_flips/2 late_frames/1 t_worst/1 stage/1 hull/1 lives/1 wave/1 score/7 cleared/1 over/1 alive/1 tp/6 tvb/1'.split()
ev+=','+','.join(f'{int(n)-1}?{sym[s.split("/")[0]]:x}/{s.split("/")[1]}' for s in S)
for f in glob.glob('/tmp/g_*'): os.remove(f)
o=subprocess.run([os.environ.get('GB_RUN','/opt/kit/sb_run'),rom,n,'/tmp/g_',ev],capture_output=True,text=True,stdin=subprocess.DEVNULL); L=[l for l in o.stdout.splitlines() if re.match(r'\d+ [0-9a-f]{8}:',l)]
for l in L[:-len(S)]: print(l)
d={}
for s,l in zip(S,L[-len(S):]):
    b=[int(x,16) for x in l.split()[2:]]; d[s.split('/')[0]]=' '.join(map(str,b)) if 'tp' in s else ''.join(map(str,b)) if 'score' in s else sum(v<<8*i for i,v in enumerate(b))
print(d,o.stderr[:300]); f=sorted(glob.glob('/tmp/g_*.ppm'))
if f: subprocess.run([sys.executable,'tools/shots.py','/tmp/t.png',sys.argv[4] if len(sys.argv)>4 else '6']+f)

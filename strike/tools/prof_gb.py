"""prof_gb.py cgb|dmg [sector] [frames]: flat profile (percent of all time) of the autopilot run, by function."""
import sys,subprocess,os,re,bisect
m=sys.argv[1]; sec=int(sys.argv[2]) if len(sys.argv)>2 else 0; n=int(sys.argv[3]) if len(sys.argv)>3 else 1500
sym={}
for l in open(f'build/{m}/code.noi'):
    q=re.match(r'DEF (\S+) 0x([0-9A-F]+)$',l)
    if q and not q[1].startswith(('l__','s__','.','A','_r')): sym.setdefault(int(q[2],16),q[1])
# static functions come from the listings
b={}
ev=[];f=60
for _ in range(sec): ev+=[f'{f}:>',f'{f+3}:-']; f+=7
bot=[a for a,s in sym.items() if s=='_bot'][0]&0xffff
ev+=['130:S','134:-',f'140={bot:x}=3']
out=f'/tmp/prof_{m}{sec}'
subprocess.run([os.environ.get('GB_RUN','/opt/kit/sb_run'),'build/redline-strike.'+('gbc' if m=='cgb' else 'gb'),str(n),'/tmp/pf_',','.join(ev)],env={**os.environ,'PROF':out,'FROM':'400'},stdin=subprocess.DEVNULL,capture_output=True)
A=sorted({(a&0xffff,s) for a,s in sym.items() if a<0x4000 or 0x10000<=a<0x18000}); K=[a for a,_ in A]
t={};tot=0
for l in open(out):
    a,c=l.split();a=int(a,16);c=int(c);tot+=c;i=bisect.bisect_right(K,a)-1;s=A[i][1] if a<0x8000 else 'RAM isr'; t[s]=t.get(s,0)+c
for s,c in sorted(t.items(),key=lambda x:-x[1])[:32]: print(f'{s:24}{100*c/tot:6.2f}%')

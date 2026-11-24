"""Repeatable guest-cycle profiling of flight, sustained combat and rolling.

Timing includes interrupt and video-access waits; it is not a hardware benchmark.
"""
from pathlib import Path
from collections import defaultdict
import json,statistics,argparse,hashlib
from pyboy import PyBoy
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--rom',type=Path,default=ROOT/'build/afterburner.gb')
parser.add_argument('--output',type=Path,default=ROOT/'build/performance-after.json')
parser.add_argument('--frames',type=int,default=1800)
parser.add_argument('--counts-only',action='store_true',help='Count render/update entries without dynamic return-address hooks')
parser.add_argument('--function-timings',action='store_true',help='Opt into dynamic return hooks; optimized tail calls may make these ambiguous')
parser.add_argument('--curved-waves',action='store_true',help='Use the game’s curved enemy paths in the sustained-combat fixtures')
args=parser.parse_args()
args.counts_only=args.counts_only or not args.function_timings
symbols={p[1]:int(p[2],16) for line in args.rom.with_suffix('.noi').read_text().splitlines() if len(p:=line.split())==3 and p[0]=='DEF'}
FPS=59.7275

def run(cgb,scenario):
 g=PyBoy(str(args.rom),window='null',sound_emulated=True,cgb=cgb);g.set_emulation_speed(0)
 samples=defaultdict(list);returns=defaultdict(list);registered=set();measuring=False;updates=[];render_entries=[];began=None
 def read(name):return g.memory[symbols['_'+name]&65535]
 def put(name,values):
  a=symbols['_'+name]&65535
  for i,v in enumerate(values):g.memory[a+i]=v&255
 def start(name):
  now=g._cycles();sp=g.register_file.SP;pc=g.memory[sp]|g.memory[sp+1]<<8
  bank=read('_current_bank') if 0x4000<=pc<0x8000 else 0;key=(bank,pc)
  if key not in registered:
   def done(_,key=key):
    if returns[key]:
     function,t=returns[key].pop()
     if measuring:samples[function].append(g._cycles()-t)
   g.hook_register(bank,pc,done,None);registered.add(key)
  returns[key].append((name,now))
 def update(_):
  nonlocal began
  if measuring:updates.append(g._cycles())
  began=g._cycles()
  if not args.counts_only:start('update')
  put('stage_id',[1]);put('stage_frames',[244,1]);put('stage_time',[244,1]);put('stage_due',[0]);put('invincible',[255]);put('health',[3])
  if scenario!='flight':
   put('px',[80]);put('py',[104]);put('bank_amount',[0]);put('bank_stage',[0]);put('spawn_timer',[200]);put('selected_targets',[3])
   lane,pattern=(24,1) if args.curved_waves else (32,0)
   put('enemies',[1,60,44,66,0,256-lane,1,pattern,0,0,1,60,116,86,0,lane,0,pattern,0,1])
   put('shots',[1,66,82,1,66,82,80,80,1,94,82,1,94,82,80,80])
   put('missile',[1,44,110,1,44,110,60,80]);put('missile2',[1,116,110,1,116,110,100,80]);put('missile_target',[0]);put('missile_target2',[1])
   put('incoming',[1,15,30,98,30,98,80,108,1,20,130,48,130,48,80,108])
 def render(_):
  if measuring:render_entries.append(g._cycles())
  if not args.counts_only:start('render')
 g.tick(300);g.button_press('start');g.tick(8);g.button_release('start');g.tick(40)
 g.hook_register(0,symbols['_update']&65535,update,None)
 g.hook_register(0,symbols['_render']&65535,render,None)
 for n in ('set_sprite_data','set_bkg_tiles','set_win_tiles','scenery_vblank','roll_project','roll_prepare','sprites_flush','sprites_commit','hUGE_dosound'):
  if args.counts_only:continue
  if '_'+n not in symbols:continue
  s=symbols['_'+n];bank=(s>>16) if s>=65536 else 0
  g.hook_register(bank,s&65535,lambda _,n=n:start(n),None)
 g.tick(90);measuring=True;start_cycles=g._cycles();held=False;release=False
 for frame in range(args.frames):
  if scenario=='roll':
   if not read('roll_active'):
    if held:
     g.button_release('select');g.button_release('left');held=False;release=True
    elif release:
     g.button_press('select');g.button_press('left');held=True;release=False
    else:
     g.button_press('select');g.button_press('left');held=True
  g.tick(1)
 elapsed=g._cycles()-start_cycles;measuring=False;seconds=args.frames/FPS;cycle_hz=elapsed/seconds
 result=dict(model='CGB' if cgb else 'DMG',scenario=scenario,seconds=seconds,cpu_mode='double' if cgb and g.memory[0xFF4D]&128 else 'normal',updates=len(updates),updates_per_second=len(updates)/seconds,renders_per_second=(len(render_entries) if args.counts_only else len(samples['render']))/seconds,functions={})
 for name,values in samples.items():
  if values:
   values=sorted(values);result['functions'][name]=dict(calls=len(values),mean_ms=round(statistics.mean(values)/(cycle_hz/1000),3),p95_ms=round(values[int((len(values)-1)*.95)]/(cycle_hz/1000),3),max_ms=round(max(values)/(cycle_hz/1000),3))
 g.stop(save=False);return result
results=[]
for cgb in (False,True):
 for scenario in ('flight','combat','roll'):
  r=run(cgb,scenario);results.append(r);print(json.dumps(r),flush=True)
args.output.write_text(json.dumps(dict(rom_sha256=hashlib.sha256(args.rom.read_bytes()).hexdigest(),frames_per_case=args.frames,combat_fixture='curved' if args.curved_waves else 'straight',method=('Emulated render/update entry counts over display frames; no return hooks or function timings.' if args.counts_only else 'Emulated guest cycles including IRQ and video waits; synthetic sustained combat; no extrapolated hardware FPS.'),results=results),indent=2)+'\n')

"""Hull art, pitch easing, extra CGB VRAM cache and complete carrier debrief."""
from pathlib import Path
import json,hashlib
from pyboy import PyBoy
from aircraft_reference import ROM,SYMBOLS,player,player_vram
from graphics_layout import font_text
ROOT=Path(__file__).resolve().parents[1];S={k:v&65535 for k,v in SYMBOLS.items()}
for model in (0,1):
 for frame in range(5):
  for pose in range(25):
   assert len({player(model,frame,pose,damage=d) for d in (0,1,2)})==3
  for step in range(16):assert len({player(model,frame,0,step,damage=d) for d in (0,1,2)})==3

def run(cgb):
 g=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb);g.set_emulation_speed(0)
 hull=3;bank=0;force=True;blits=0;forced_roll=False;step=0
 def read(n):return g.memory[S['_'+n]]
 def word(n):a=S['_'+n];return g.memory[a]|g.memory[a+1]<<8
 def put(n,v):
  for i,x in enumerate(v):g.memory[S['_'+n]+i]=x
 def fixture(_):
  if not force:return
  for n,v in dict(stage_id=1,stage_due=0,health=hull,invincible=0,px=80,py=88,bank_amount=(0,250,244,6,12)[bank],bank_stage=bank,spawn_timer=200,selected_targets=0).items():put(n,[v])
  put('stage_frames',[0,2]);put('stage_time',[0,2]);put('enemies',[0]*20);put('incoming',[0]*16)
 def render_fixture(_):
  if not force:return
  put('roll_active',[int(forced_roll)])
  if forced_roll:put('roll_step',[step])
 def blit(_):
  nonlocal blits
  blits+=1
 def wait(predicate,limit=300):
  for _ in range(limit):
   g.tick(1)
   if predicate():return
  raise AssertionError((cgb,read('state'),read('player_pose'),read('player_damage_stage')))
 try:
  g.tick(300);g.button_press('start');g.tick(8);g.button_release('start');g.tick(230)
  g.hook_register(0,S['_update'],fixture,None);g.hook_register(0,S['_render'],render_fixture,None);g.hook_register(0,S['_aircraft_blit'],blit,None);g.tick(60)
  for key,half,full in (('down',15,5),('up',20,10)):
   seen=set();g.button_press(key)
   for _ in range(60):g.tick(1);seen.add(read('player_pose'))
   assert {half,full}<=seen,(cgb,key,seen)
   g.button_release(key);g.tick(40);assert read('player_pose')==0
  for hull in (3,2,1):
   seen=set()
   for bank in (0,1,2,3,4):
    for _ in range(45):
     g.tick(1);pose=read('player_pose');frame=read('player_animation')
     if read('player_damage_stage')==3-hull and player_vram(g)==player(0 if cgb else 1,frame,pose,damage=3-hull):seen.add(frame)
    g.screen.image.resize((480,432),resample=0).save(ROOT/f'build/{"cgb" if cgb else "dmg"}-damage-{hull}-bank-{bank}.png')
   assert seen==set(range(5)),(cgb,hull,seen)
  hull=3;bank=0;g.tick(60);before=blits;g.tick(60)
  if cgb:
   assert blits==before,'A warmed CGB pose must upload no graphics'
   assert read('player_vram_bank')==1
   assert all(g.memory[0xFE03+i*4]&8 for i in range(12)),'Displayed F-14 must select CGB VRAM bank 1'
  else:assert blits>before
  forced_roll=True
  for hull in (2,1):
   for step in (0,3,6,9,12,15):
    g.tick(24)
    wait(lambda:read('player_pose')==32+step and read('player_damage_stage')==3-hull and player_vram(g)==player(0 if cgb else 1,read('player_animation'),0,step,damage=3-hull))
  forced_roll=False
  # Finish the real mission state machine and observe all ending phases.
  force=False;put('stage_id',[22]);put('stage_due',[1]);put('health',[2]);put('ammo',[12]);put('score',[210,4])
  wait(lambda:read('state')==4);frozen=word('stage_frames')
  wait(lambda:word('ending_frames')>=100);g.screen.image.resize((480,432),resample=0).save(ROOT/f'build/{"cgb" if cgb else "dmg"}-ending-taxi.png')
  wait(lambda:word('ending_frames')>=230)
  assert not g.memory[0xFF40]&0x20 and not g.memory[0xFF40]&2
  g.screen.image.resize((480,432),resample=0).save(ROOT/f'build/{"cgb" if cgb else "dmg"}-ending-homecoming.png')
  wait(lambda:word('ending_frames')>=480)
  tiles=lambda x,y,n:font_text([g.memory[0,0x9800+y*32+x+i] for i in range(n)])
  assert tiles(0,14,20)=='    SCORE 01234     ' and tiles(0,15,20)=='    RANK ACE        '
  assert word('stage_frames')==frozen and word('score')==1234
  g.screen.image.resize((480,432),resample=0).save(ROOT/f'build/{"cgb" if cgb else "dmg"}-ending-debrief.png')
  g.button_press('start');g.tick(8);g.button_release('start');wait(lambda:read('state')==1 and read('stage_id')==0 and not read('stage_loading'))
  assert read('health')==3 and word('score')==0 and g.memory[0xFF40]&2
  print(f'{"CGB" if cgb else "DMG"}: 25 pitch poses/three hull states, eased controls, banked VRAM caching and carrier taxi/homecoming/debrief/replay passed')
 finally:g.stop(save=False)
run(False);run(True)
(ROOT/'build/enhancements-validation.json').write_text(json.dumps(dict(rom_sha256=hashlib.sha256(ROM).hexdigest(),models=['DMG','CGB'],hull_states=3,player_poses=25,ending=True,cgb_pose_cache=True),indent=2)+'\n')

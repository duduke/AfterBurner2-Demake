"""Exercise the compiled ROM on DMG and CGB through PyBoy.

Symbol addresses come from the build, so tests also survive RAM layout changes.
Controlled encounters test collision paths independently of spawn timing.
"""
from pathlib import Path
from pyboy import PyBoy
from PIL import Image
import re
from aircraft_reference import player_vram,player as player_frame,enemy as enemy_frame
from graphics_layout import font_text

ROOT = Path(__file__).resolve().parents[1]
symbols = {}
asset_source=(ROOT/'src/assets.c').read_text()
pose_bytes=bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]{2})',asset_source.split('const uint8_t player_poses')[1].split('};')[0]))
assert len({pose_bytes[i*192:(i+1)*192] for i in range(15)})==15, 'All player poses must be distinct'
enemy_bytes=bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]{2})',asset_source.split('const uint8_t enemy_poses')[1].split('};')[0]))
dmg_pose_bytes=bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]{2})',asset_source.split('const uint8_t dmg_player_poses')[1].split('};')[0]))
dmg_enemy_bytes=bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]{2})',asset_source.split('const uint8_t dmg_enemy_poses')[1].split('};')[0]))
for scale,tiles in enumerate((6,4,1)):
    for bank in range(3):
        rear=(scale*3+bank)*96; front=(9+scale*3+bank)*96
        # Compare occupied-pixel silhouettes as well as shading, including on DMG.
        def mask(data): return bytes(data[i]|data[i+1] for i in range(0,len(data),2))
        a=mask(enemy_bytes[rear:rear+tiles*16]); b=mask(enemy_bytes[front:front+tiles*16])
        assert sum((x^y).bit_count() for x,y in zip(a,b))>=8, 'Front/rear silhouettes too similar'
for line in (ROOT/'build/afterburner.noi').read_text().splitlines():
    parts = line.split()
    if len(parts)==3 and parts[0]=='DEF':
        symbols[parts[1]] = int(parts[2],16)

def run(cgb):
    mode = 'cgb' if cgb else 'dmg'
    player_art=pose_bytes if cgb else dmg_pose_bytes
    enemy_art=enemy_bytes if cgb else dmg_enemy_bytes
    gb = PyBoy(str(ROOT/'build/afterburner.gb'), window='null', sound_emulated=False, cgb=cgb)
    gb.set_emulation_speed(0)
    pending={}
    observed_banks=[]
    completed={}
    forced_bank_amount=None
    def put(address,value): pending[address]=value
    def apply_pending(_):
        for name in ('px','py','reticle_x','reticle_y'):
            completed[name]=gb.memory[symbols['_'+name]]
        # Inject complete fixtures before game logic reads them, never mid-update.
        for address,value in pending.items(): gb.memory[address]=value
        pending.clear()
        if forced_bank_amount is not None:gb.memory[symbols['_bank_amount']]=forced_bank_amount&255
        observed_banks.append(gb.memory[symbols['_bank_stage']])
    gb.hook_register(1 if symbols['_update']>=0x4000 else 0,symbols['_update'],apply_pending,None)
    def read(name):
        address=symbols['_'+name]
        return pending.get(address,gb.memory[address])
    def write(name, value): put(symbols['_'+name],value)
    def tap(key):
        expected=(2 if read('state')==1 else 1) if key=='start' else None
        gb.button_press(key); gb.tick(8); gb.button_release(key); gb.tick(40)
        if expected is not None:
            for _ in range(180):
                if read('state')==expected: break
                gb.tick(1)
            if read('state')!=expected:
                print('INPUT DEBUG', {n:read(n) for n in ('state','buttons_down','buttons_pressed','previous','health','music_ready','music_ticks')}, hex(gb.register_file.PC), hex(gb.memory[0xff40]), 'bank',gb.memory[symbols['__current_bank']])
    def encounter(age=100, lane=0, direction=0, pattern=0):
        base=symbols['_enemies']
        for i,v in enumerate([1,age,80,62,0,lane&255,direction,pattern,0,0]+[0]*10): put(base+i,v)
        write('spawn_timer',200)
    def launch_threat(direction):
        # Exercise actual enemy attack logic rather than injecting a projectile.
        encounter(31 if direction else 11,0,direction)
        for _ in range(40):
            gb.tick(1)
            if gb.memory[symbols['_incoming']]: break
        assert gb.memory[symbols['_incoming']]==1, 'Enemy did not launch a missile'
        # Remove the aircraft after launch to isolate this missile's hit/dodge.
        put(symbols['_enemies'],0)
    def clear_threats():
        for offset in (0,10): put(symbols['_enemies']+offset,0)
        for offset in (0,8): put(symbols['_incoming']+offset,0)
        write('spawn_timer',200)
        write('selected_targets',0);write('lock',2)
        write('missile',0);write('missile2',0)
        # Controlled encounters must not cross the independent stage deadline.
        put(symbols['_stage_frames'],44);put(symbols['_stage_frames']+1,1);write('stage_due',0)
    def screenshot(name): gb.screen.image.save(ROOT/f'build/{mode}-{name}.png')
    def horizon_edge(x):
        # Inspect tile color IDs so white clouds don't masquerade as ground.
        for y in range(128):
            sy=(y+gb.memory[0xFF42])&255
            tile=gb.memory[0x9800+(sy//8)*32+x//8]
            addr=0x9000+(tile if tile<128 else tile-256)*16+(sy&7)*2
            bank=1 if cgb and gb.memory[1,0x9800+(sy//8)*32+x//8]&8 else 0
            lo,hi=(gb.memory[bank,addr],gb.memory[bank,addr+1]) if cgb else (gb.memory[addr],gb.memory[addr+1])
            color=((lo>>(7-(x&7)))&1)|(((hi>>(7-(x&7)))&1)<<1)
            if color>=(2 if cgb else 1):return y
        raise AssertionError('No ground found')
    try:
        gb.tick(240)
        assert read('state')==0, 'Title screen failed'
        level_label=lambda:font_text(gb.memory[0,0x99E0:0x99F4]).strip()
        assert read('difficulty')==1 and level_label()=='UP DOWN - NORMAL'
        for key,level,name in (('up',0,'EASY'),('up',2,'HARD'),('down',0,'EASY'),('down',1,'NORMAL')):
            tap(key)
            assert read('difficulty')==level and level_label()==f'UP DOWN - {name}'
        screenshot('title')
        tap('start')
        assert read('state')==1 and read('health')==3
        gb.tick(200)  # Finish the scripted carrier catapult/climb before steering QA.
        for level,grace in enumerate((90,60,42)):
            for direction,ages in ((1,(32,56,80)),(0,(12,41,70))):
                for age,fires in zip(ages,(True,level==2,level!=0)):
                    clear_threats()
                    write('difficulty',level)
                    encounter(age-1,0,direction)
                    gb.tick(8)
                    assert bool(read('incoming'))==fires,(mode,level,direction,age)
            clear_threats()
            write('health',3);write('invincible',0);write('px',80);write('py',88)
            for i,v in enumerate((1,43,80,92,80,92,80,92)):put(symbols['_incoming']+i,v)
            for _ in range(12):
                gb.tick(1)
                if read('health')==2:break
            assert read('health')==2 and read('invincible')==grace,(mode,level)
        clear_threats()
        write('difficulty',1);write('health',3);write('invincible',0)
        gb.tick(8)
        start_x=read('px')
        gb.button_press('left'); gb.tick(12); gb.button_release('left')
        assert read('px')<start_x, 'Steering failed'
        tap('start'); assert read('state')==2
        frozen=read('frame'); gb.tick(20); assert read('frame')==frozen
        tap('start'); assert read('state')==1
        # Check all fifteen input poses and the actual tiles uploaded to VRAM.
        clear_threats()
        for pitch,vertical in enumerate((None,'down','up')):
            for bank,(horizontal,frames) in enumerate(((None,8),('left',8),('left',48),('right',8),('right',48))):
                forced_bank_amount=(0,-6,-12,6,12)[bank]
                clear_threats(); write('bank_amount',0); write('bank_stage',0)
                write('px',80); write('py',88)
                keys=[k for k in (vertical,horizontal) if k]
                for key in keys: gb.button_press(key)
                gb.tick(max(frames,24))  # Intermediate pitch poses ease over several logic ticks.
                pose=pitch*5+bank
                assert read('player_pose')==pose, f'Incorrect player pose {pose}'
                assert player_vram(gb)==player_frame(0 if cgb else 1,read('player_animation'),pose), 'Animated pose VRAM upload failed'
                for _ in range(30):
                    if (vertical!='down' or completed['reticle_y']<64) and (vertical!='up' or completed['reticle_y']>64):break
                    gb.tick(1)
                assert completed['py']-completed['reticle_y']==24, 'Reticle must track at a fixed distance ahead'
                assert abs(completed['reticle_x']-completed['px'])<=10, 'Reticle must remain near player horizontally'
                if vertical=='down': assert completed['reticle_y']<64
                if vertical=='up': assert completed['reticle_y']>64
                if mode=='cgb': screenshot(f'pose-{pose}')
                for key in keys: gb.button_release(key)
                gb.tick(4)
        forced_bank_amount=None
        clear_threats(); write('px',80); write('py',88); encounter()
        gb.tick(12)
        for _ in range(20):
            if read('lock')==0: break
            gb.tick(1)
        assert read('lock')==0 and read('reticle_y')==64, 'Lock must not move the aiming reticle'
        assert read('py')-read('reticle_y')==24, 'Reticle must sit close to player'
        shot=symbols['_shots']
        clear_threats(); write('px',120); write('py',108); write('cooldown',0)
        for offset in (0,8): put(shot+offset,0)
        tap('a')
        assert [gb.memory[shot+6],gb.memory[shot+7]]==[110,84], 'Gun must aim at off-center reticle'
        for _ in range(100):
            if gb.memory[shot+3]>=12: break
            gb.tick(1)
        assert [gb.memory[shot+1],gb.memory[shot+2]]==[110,84], 'Gun must reach reticle exactly'
        write('px',80); write('py',88); encounter()
        for i,v in enumerate([1,80,68,0,80,68,80,62]): put(shot+i,v)
        gb.tick(12)
        assert read('score')==10, f"Gun collision failed {read('score')}, enemy {[gb.memory[symbols['_enemies']+i] for i in range(9)]}, shot {[gb.memory[shot+i] for i in range(8)]}, state {read('state')}"
        encounter(); tap('b')
        assert read('ammo')==11, 'Missile launch failed'
        gb.tick(20)
        assert read('score')==20, 'Missile homing failed'
        encounter(); write('px',80)
        gb.tick(8); screenshot('flight')
        # Rear-view player spans four tiles horizontally and three vertically.
        assert gb.memory[0xFE01+4*3]-gb.memory[0xFE01]==24
        assert gb.memory[0xFE00+4*8]-gb.memory[0xFE00]==16
        clear_threats(); write('bank_amount',0); write('bank_stage',0); gb.tick(8)
        observed_banks.clear()
        gb.button_press('left'); gb.tick(60); screenshot('bank-left')
        assert read('world_bank')==2, 'World must reach full left bank'
        sequence=list(dict.fromkeys(observed_banks))
        assert sequence==[0,1,2], f'Bank must build through midpoint: {sequence}'
        assert horizon_edge(110)-horizon_edge(50)>=85, 'World must counter-bank left steeply'
        gb.button_release('left')
        observed_banks.clear()
        gb.tick(40)
        assert list(dict.fromkeys(observed_banks))==[2,1,0], 'Release must ease through mid bank to level'
        gb.button_press('left'); gb.tick(60); gb.button_release('left')
        observed_banks.clear()
        gb.button_press('right'); gb.tick(80); screenshot('bank-right')
        assert read('world_bank')==4, 'World must reach full right bank'
        assert list(dict.fromkeys(observed_banks))==[2,1,0,3,4], 'Reversal must pass through level and both midpoints'
        assert horizon_edge(50)-horizon_edge(110)>=85, 'World must counter-bank right steeply'
        gb.button_release('right'); gb.tick(8)
        # Passing enemies must never damage the player.
        clear_threats(); encounter(131); write('invincible',0)
        gb.tick(8)
        assert read('health')==3, 'Escaping enemy incorrectly caused damage'
        # A nearby rear-view jet overtakes, gets smaller, and recedes toward center.
        clear_threats(); encounter(0,24); write('px',80); write('invincible',255); gb.tick(12)
        enemy=symbols['_enemies']; near_x=gb.memory[enemy+2]; near_y=gb.memory[enemy+3]
        assert read('enemy_visual')//3==0, 'Passing jet must start large'
        screenshot('overtaking-near')
        for _ in range(200):
            if gb.memory[enemy+1]>=50:break
            gb.tick(1)
        assert gb.memory[enemy+3]<near_y-20, f'Passing jet must move toward horizon: y={gb.memory[enemy+3]} near={near_y} age={gb.memory[enemy+1]} stage={read("stage_id")} time={gb.memory[symbols["_stage_frames"]]|gb.memory[symbols["_stage_frames"]+1]<<8}'
        assert abs(gb.memory[enemy+2]-80)<abs(near_x-80), 'Passing jet must recede toward center'
        assert read('enemy_visual')//3==1, 'Passing jet must shrink to medium size'
        for _ in range(400):
            if gb.memory[enemy+1]>=100: break
            gb.tick(1)
        gb.tick(8)
        assert read('enemy_visual')//3==2, 'Passing jet must shrink to distant size'
        screenshot('overtaking-far')
        firing_seen=False
        for _ in range(200):
            write('invincible',255)
            gb.tick(1)
            firing_seen |= bool(gb.memory[symbols['_incoming']] or gb.memory[symbols['_incoming']+8])
        assert firing_seen, 'Overtaking waves must fire missiles'
        # Direction comes from the aircraft's path, including crossing reversals.
        for lane,direction,pattern,age,expected_bank in [(24,0,0,60,1),(-24,0,0,60,2),(24,1,1,0,2),(24,1,1,40,1)]:
            clear_threats(); encounter(age,lane,direction,pattern); gb.tick(12)
            assert gb.memory[enemy+9]==expected_bank, 'MiG must bank along its path'
            assert read('enemy_visual')%3==expected_bank, 'MiG banking art was not selected'
            visual=read('enemy_visual'); scale=(visual%9)//3; length=(6,4,1)[scale]*16
            assert bytes(gb.memory[0x8000+read('enemy_tiles')*16:0x8000+read('enemy_tiles')*16+length])==enemy_frame(0 if cgb else 1,read('enemy_design'),read('enemy_animation'),visual)[:length], 'Wrong front/rear animated art uploaded to VRAM'
        # Actual wave scheduler must produce pairs from both directions and patterns.
        clear_threats(); write('wave',0); write('wave_index',0); write('spawn_timer',0)
        write('stage_waves_completed',0);write('wave_in_progress',0)
        put(symbols['_stage_frames'],200);put(symbols['_stage_frames']+1,0);write('stage_due',0)
        gb.tick(12)
        seen=[]; front_scales=set()
        for _ in range(2400):
            write('invincible',255)  # Inspect full wave/art cycle without dying.
            gb.tick(1)
            current=gb.memory[symbols['_wave']]
            if current>len(seen):
                seen.append((gb.memory[enemy+6],gb.memory[enemy+7]))
                assert gb.memory[enemy]==1 and gb.memory[enemy+10]==1, f'Wave must spawn two aircraft: wave={current}, seen={seen}, enemies={list(gb.memory[enemy:enemy+20])}, stage={read("stage_id")}, state={read("state")}'
            visual=read('enemy_visual')
            if current==1 and 9<=visual<18:
                front_scales.add((visual%9)//3)
                if (visual%9)//3==0: screenshot('front-wave')
            if current==2 and gb.memory[enemy+1] in range(15,25): screenshot('rear-wave')
            if current>=4: break
        assert seen==[(1,0),(0,0),(1,1),(0,1)], f'Incorrect wave sequence: {seen}'
        write('stage_waves_completed',0);write('wave_in_progress',0)
        assert front_scales=={0,1,2}, f'Incoming MiGs must grow through all scales: {front_scales}, stage={read("stage_id")}'
        assert read('health')==3, 'Waves must not cause contact damage'
        # Both real attack directions must be dodgeable.
        for direction in (0,1):
            clear_threats(); write('px',80); write('py',88); write('invincible',0)
            launch_threat(direction)
            gb.button_press('right'); gb.tick(160); gb.button_release('right')
            assert read('health')==3, 'Dodging an enemy missile failed'
        # Remaining in the target area takes damage. Repeat to test game over.
        for direction,expected_health in ((1,2),(0,1),(1,0)):
            clear_threats(); write('px',80); write('py',88); write('invincible',0)
            launch_threat(direction); gb.tick(160)
            assert read('health')==expected_health, f"Incoming missile damage failed {read('health')} expected {expected_health}, incoming {[gb.memory[symbols['_incoming']+i] for i in range(16)]}"
        for _ in range(200):
            if read('state')==3:break
            gb.tick(1)
        assert read('state')==3, 'Explosion must finish at the Continue/Restart menu'
        screenshot('game-over')
        tap('down')
        tap('start')
        assert read('state')==1 and read('health')==3 and read('score')==0, f"Restart failed state {read('state')} health {read('health')} score {read('score')}"
        # No fixtures: normal waves must shoot and defeat a stationary player.
        gb.tick(1800)
        for _ in range(200):
            if read('state')!=5:break
            gb.tick(1)
        assert read('state')==3 and read('health')==0, 'Normal waves stopped attacking'
        tap('down')
        tap('start')
        assert read('state')==1 and read('health')==3
        gb.tick(200)  # Finish the scripted carrier departure before steering.
        gb.button_press('a'); gb.button_press('right'); gb.tick(90)
        gb.button_release('right'); gb.button_release('a')
        assert read('px')==120, 'Right movement bound failed'
        clear_threats()
        for key,name,bound in [('left','px',40),('down','py',64),('up','py',108)]:
            gb.button_press(key)
            for _ in range(180):
                gb.tick(1)
                if read(name)==bound:break
            gb.button_release(key)
            assert read(name)==bound, f'{key} movement bound failed'
            clear_threats()
        # Real OAM visibility must stay inside the scanline sprite limit.
        for y in range(128):
            count=sum(1 for i in range(40) if 0<gb.memory[0xFE00+4*i]<160
                      and gb.memory[0xFE00+4*i]-16<=y<gb.memory[0xFE00+4*i]-8)
            assert count<=10, f'OAM overflow on line {y}'
        print(f'{mode.upper()}: boot, movement, counter-bank, gun/reticle convergence, front/rear waves, sprite scales, missiles, restart, OAM passed')
    finally:
        gb.stop(save=False)

rom=(ROOT/'build/afterburner.gb').read_bytes()
assert len(rom)==4194304 and rom[0x143]==0x80 and rom[0x147]==0x19, 'Expected 4MB dual-mode MBC5 ROM'
assert (sum(rom[0x134:0x14D])+25+rom[0x14D])&255==0, 'Header checksum failed'
for color in (False,True): run(color)
images=[Image.open(ROOT/f'build/{mode}-flight.png').resize((480,432),Image.Resampling.NEAREST) for mode in ('dmg','cgb')]
preview=Image.new('RGB',(960,432))
for i,img in enumerate(images): preview.paste(img,(480*i,0))
preview.save(ROOT/'build/preview.png')
banking=Image.new('RGB',(960,432))
for i,(mode,pose) in enumerate([('dmg','bank-left'),('cgb','bank-right')]):
    img=Image.open(ROOT/f'build/{mode}-{pose}.png').resize((480,432),Image.Resampling.NEAREST)
    banking.paste(img,(480*i,0))
banking.save(ROOT/'build/banking-preview.png')

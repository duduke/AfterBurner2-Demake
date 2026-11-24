"""Run all 23 stages and all bank angles on DMG/CGB; verify VRAM and clocks."""
from pathlib import Path
import json
from PIL import Image, ImageDraw
from pyboy import PyBoy
from graphics_layout import FONT_BASE,FONT_CHARS,MAP_OFFSET,CGB_MAP_OFFSET,CGB_ATTR_OFFSET,CGB_TILES_OFFSET,font_text
from scenery_motion_reference import cruise_frame

ROOT=Path(__file__).resolve().parents[1]
rom=(ROOT/'build/afterburner.gb').read_bytes()
symbols={p[1]:int(p[2],16) for l in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=l.split())==3 and p[0]=='DEF'}
manifest=json.loads((ROOT/'assets/stages.json').read_text())
assert len(manifest)==125 and all(v['tiles']<=FONT_BASE and v['cgb_tiles']<=FONT_BASE+256 for v in manifest)
assert manifest[0]['animation_frames']==4, 'Launch must preserve all four motion phases'
for view in range(25):
    banks=[rom[(3+view*5+a)*16384:(3+view*5+a)*16384+MAP_OFFSET] for a in range(5)]
    assert len(set(banks))==1, 'All angles must share resident tiles and palettes'

def run(cgb):
    mode='cgb' if cgb else 'dmg'
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb)
    gb.set_emulation_speed(0); pending={}; forced_bank=0; forced_time=None
    def read(name):return gb.memory[symbols['_'+name]]
    def word(name):
        a=symbols['_'+name];return gb.memory[a]|gb.memory[a+1]<<8
    def write(name,value):pending[symbols['_'+name]]=value&255
    def putword(name,value):
        pending[symbols['_'+name]]=value&255;pending[symbols['_'+name]+1]=value>>8
    def put_actor(name,index,size,values):
        base=symbols['_'+name]+index*size
        pending.update((base+i,value) for i,value in enumerate(values))
    def fixture(_):
        for a,v in pending.items():gb.memory[a]=v
        pending.clear();gb.memory[symbols['_invincible']]=255
        gb.memory[symbols['_bank_amount']]=forced_bank&255
        gb.memory[symbols['_tick']]=0
        if forced_time is not None:
            gb.memory[symbols['_stage_frames']]=forced_time&255
            gb.memory[symbols['_stage_frames']+1]=forced_time>>8
    gb.hook_register(0,symbols['_update'],fixture,None)
    blankings=[]
    gb.hook_register(0,symbols['_video_off'],lambda _:blankings.append(read('world_view')),None)
    def wait_for(predicate,limit=200):
        for _ in range(limit):
            gb.tick(1)
            if predicate():return
        raise AssertionError(f'{mode}: timeout state={read("state")} stage={read("stage_id")} view={read("world_view")}')
    def tap_start(expected):
        gb.button_press('start');gb.tick(8);gb.button_release('start')
        wait_for(lambda:read('state')==expected)
        gb.tick(10)
    def stable(stage,angle):
        wait_for(lambda:read('stage_id')==stage and read('world_view')==stage and read('world_bank')==angle and not read('stage_loading'))
        gb.tick(8)
    def verify_view(stage,angle):
        wait_for(lambda:not read('map_pending') and not (read('banner_active') and word('stage_frames')>=120))
        bank=3+stage*5+angle;base=bank*16384;count=rom[base]
        assert count==manifest[stage*5+angle]['tiles']
        phase=read('cached_phase')
        cruise=read('motion_active')
        if cruise:
            expected_map, expected_attrs, patterns=cruise_frame(stage,angle,phase,cgb)
        else:
            start=base+(CGB_MAP_OFFSET if cgb else MAP_OFFSET)+phase*360
            expected_map=rom[start:start+360]
            start=base+CGB_ATTR_OFFSET+phase*360
            expected_attrs=rom[start:start+360]
        for tile in range(count):
            address=0x9000+(tile if tile<128 else tile-256)*16
            expected=rom[base+10+tile*16:base+26+tile*16]
            if not cgb:
                mapped=bytearray()
                for lo,hi in zip(expected[::2],expected[1::2]):
                    mapped.extend((lo&hi,(~lo)&255) if rom[base+1]==0x27 else (hi&~lo,hi&lo))
                expected=bytes(mapped)
                assert all(not (lo&hi) for lo,hi in zip(expected[::2],expected[1::2])), 'DMG scenery must leave black for gameplay outlines'
                if cruise and tile>=FONT_BASE-6:
                    start=(tile-(FONT_BASE-6))*16
                    if start>=len(patterns):continue
                    expected=patterns[start:start+16]
            assert bytes(gb.memory[0,address:address+16])==expected,f'{mode} stage {stage+1} angle {angle}: tile mismatch {tile}'
        if cgb:
            for tile in range(256):
                address=0x9000+(tile if tile<128 else tile-256)*16
                expected=rom[base+CGB_TILES_OFFSET+tile*16:base+CGB_TILES_OFFSET+(tile+1)*16]
                if cruise and tile>=244:
                    start=(tile-244)*16
                    if start>=len(patterns):continue
                    expected=patterns[start:start+16]
                assert bytes(gb.memory[1,address:address+16])==expected, 'Secondary atlas mismatch'
        actual=bytes(gb.memory[0,0x9800+y*32+x] for y in range(18) for x in range(20))
        if cgb:
            attrs=bytes(gb.memory[1,0x9800+y*32+x] for y in range(18) for x in range(20))
            assert attrs==expected_attrs, 'CGB tile bank attributes must match the angle and phase'
        assert actual==expected_map,f'{mode} stage {stage+1} angle {angle}: map mismatch phase={phase} time={word("stage_frames")} PC={gb.register_file.PC:x}'
    try:
        gb.tick(300)
        assert read('state')==0 and read('world_view')==24
        assert not gb.memory[0xFF40]&0x20, 'Intro must not show the gameplay HUD'
        assert word('stage_frames')==0
        gb.screen.image.save(ROOT/f'build/{mode}-intro.png')
        tap_start(1)
        assert read('stage_id')==0
        deck_centers=[];climb=[]
        for phase,time in enumerate((30,75,120,165)):
            forced_time=time;gb.tick(20)
            assert read('world_view')==0 and read('world_phase')==phase
            pixels=[]
            for y in range(30,128):
                sy=(y+gb.memory[0xFF42])&255
                for x in range(8,152):
                    tile=gb.memory[0x9800+(sy//8)*32+x//8]
                    address=0x9000+(tile if tile<128 else tile-256)*16+(sy&7)*2
                    bit=7-(x&7)
                    bank=1 if cgb and gb.memory[1,0x9800+(sy//8)*32+x//8]&8 else 0
                    lo,hi=(gb.memory[bank,address],gb.memory[bank,address+1]) if cgb else (gb.memory[address],gb.memory[address+1])
                    color=((lo>>bit)&1)|(((hi>>bit)&1)<<1)
                    if color==(3 if cgb else 2):pixels.append(y)
            if phase<3:
                assert pixels, 'Carrier disappeared before launch finished'
                deck_centers.append(sum(pixels)/len(pixels))
            else:assert not pixels, 'Carrier must exit behind the player at the bottom'
            climb.append(read('py'))
            assert read('player_pose')==5, 'Launch should use pitch-up jet art'
            gb.screen.image.save(ROOT/f'build/{mode}-launch-{phase}.png')
            if phase==1:gb.screen.image.save(ROOT/f'build/{mode}-carrier-launch.png')
        assert deck_centers==sorted(deck_centers) and deck_centers[-1]>deck_centers[0]+15
        assert climb==sorted(climb,reverse=True) and climb[0]>climb[-1]
        forced_time=135
        for angle,amount in ((0,0),(1,-6),(2,-12),(3,6),(4,12)):
            before=len(blankings)
            forced_bank=amount;stable(0,angle);verify_view(0,angle)
            assert len(blankings)==before and gb.memory[0xFF40]&0x80, 'Banking must keep the LCD running'
        forced_time=None;forced_bank=0
        # Pause must stop the independent VBlank stage clock.
        tap_start(2);frozen=word('stage_frames');gb.tick(120)
        assert word('stage_frames')==frozen
        tap_start(1)
        # Run every wave of the launch stage without shooting or skipping time.
        putword('stage_frames',0);gb.tick(8)
        goal=read('stage_wave_goal')
        assert goal in (4,5)
        quotas={goal}
        largest=0
        for _ in range(3000):
            gb.tick(1)
            if read('stage_id')!=0:break
            largest=max(largest,word('stage_frames'))
        assert read('stage_id')==1 and largest>1792 and read('wave')==goal
        assert read('stage_waves_completed')==0 and not read('wave_in_progress')
        # Capture launch as stage 1; subsequent stages use their actual transitions.
        pictures=[ROOT/f'build/{mode}-carrier-launch.png']
        for stage in range(1,23):
            if stage>1:
                if stage in (2,22):
                    write('ammo',2);write('px',114);write('py',70)
                goal=read('stage_wave_goal')
                putword('stage_frames',895 if stage-1 in (2,10,18) else 1791)
                if goal:
                    write('stage_waves_completed',goal-1);write('wave_in_progress',1)
                    put_actor('enemies',0,10,[1,100,44,64,0,0,1,0,12,0])
                    put_actor('enemies',1,10,[1,100,116,64,12,0,1,0,0,0])
                    put_actor('incoming',0,8,[0]*8);put_actor('incoming',1,8,[0]*8)
                    gb.tick(18)
                    assert read('stage_id')==stage-1 and read('stage_waves_completed')==goal-1
                    # One fighter still has to finish its explosion after the
                    # other leaves, and the last hostile missile can still hit.
                    put_actor('enemies',0,10,[0]*10)
                    gb.tick(9)
                    assert read('stage_id')==stage-1 and read('stage_waves_completed')==goal-1
                    put_actor('incoming',0,8,[1,40,0,0,0,0,0,0])
                    gb.tick(15)
                    assert read('stage_id')==stage-1 and read('incoming')
                    assert not read('enemies') and not gb.memory[symbols['_enemies']+10]
                wait_for(lambda:read('stage_id')==stage)
            goal=read('stage_wave_goal')
            if stage in (2,7,10,15,18,22):assert goal==0
            else:
                assert goal in (4,5)
                quotas.add(goal)
            if stage in (2,22):
                assert read('ammo')==2 and read('landing_ammo')==2, 'Landing must not refill ammunition on entry'
                descended=[]
                for time,state,ammo in ((130,0,2),(300,0,2),(490,0,2),(503,1,2),(563,2,3),(623,2,7),(743,3,12),(800,4 if stage==2 else 3,12),(865,4 if stage==2 else 3,12)):
                    forced_time=time;forced_bank=0;gb.tick(20);stable(stage,0);verify_view(stage,0)
                    assert read('landing_state')==state and read('ammo')==ammo, f'{mode} landing stage {stage+1} t={time}: state/ammo incorrect'
                    win=0x9C00 if gb.memory[0xFF40]&0x40 else 0x9800
                    label=lambda x,n:font_text(gb.memory[win+32+x:win+32+x+n])
                    assert label(4,2)==f'{ammo:02d}' and label(15,4)==('APPR','LAND','LOAD','RDY ','LIFT')[state], 'Landing HUD must show actual rearm progress'
                    if time in (130,300,490,503):descended.append(read('py'))
                    if time==300:
                        gb.button_press('left');gb.button_press('up');gb.button_press('a');gb.button_press('b');gb.tick(20)
                        assert read('px')==80 and 87<=read('py')<=88 and read('bank_stage')==0
                        assert read('ammo')==2 and not read('missile') and not read('missile2') and not read('selected_targets') and not read('shots')
                        for key in ('left','up','a','b'):gb.button_release(key)
                    if time==490:assert read('player_pose')==5, 'F-14 must flare before touchdown'
                    if 1<=state<=3:
                        assert read('py')==102 and read('player_pose')==0
                        assert all(gb.memory[0xFE00+i*4] for i in range(32,36)), 'Landed jet needs visible wheels and ground shadow'
                    elif state==4:
                        assert read('py')<102 and read('player_pose')==5
                        assert all(not gb.memory[0xFE00+i*4] for i in range(32,36)), 'Retract gear on departure'
                    for y in range(128):
                        assert sum(1 for i in range(40) if 0<gb.memory[0xFE00+i*4]<160 and gb.memory[0xFE00+i*4]-16<=y<gb.memory[0xFE00+i*4]-8)<=10
                    gb.screen.image.save(ROOT/f'build/{mode}-landing-{stage+1:02d}-{time}.png')
                    if time==623:
                        forced_time=None;tap_start(2);frozen=word('stage_frames');rounds=read('ammo');gb.tick(120)
                        assert word('stage_frames')==frozen and read('ammo')==rounds, 'Paused ground service must not reload'
                        tap_start(1)
                assert descended==sorted(descended) and descended[-1]==102
                image=ROOT/f'build/{mode}-landing-{stage+1:02d}-623.png';pictures.append(image)
                assert not read('enemies') and not gb.memory[symbols['_enemies']+10]
                assert not read('incoming') and not gb.memory[symbols['_incoming']+8]
                forced_time=None
                continue
            putword('stage_frames',450 if stage in (10,18) else 300)
            forced_bank=0;stable(stage,0);verify_view(stage,0)
            image=ROOT/f'build/{mode}-stage-{stage+1:02d}.png';gb.screen.image.save(image);pictures.append(image)
            if stage in (10,18):
                assert read('ammo')==12
                assert not read('enemies') and not gb.memory[symbols['_enemies']+10]
                assert not read('incoming') and not gb.memory[symbols['_incoming']+8]
                for phase,time in enumerate((135,245,470,695)):
                    forced_time=time
                    gb.tick(20)
                    assert read('stage_id')==stage and read('world_phase')==phase
                    verify_view(stage,0)
                forced_time=None
            for angle,amount in ((1,-6),(2,-12),(3,6),(4,12)):
                before=len(blankings)
                forced_bank=amount;stable(stage,angle);verify_view(stage,angle)
                assert len(blankings)==before and gb.memory[0xFF40]&0x80, 'Banking must keep the LCD running'
                if stage==1:gb.screen.image.save(ROOT/f'build/{mode}-shared-bank-{angle}.png')
            forced_bank=0;stable(stage,0)
        putword('stage_frames',895);wait_for(lambda:read('state')==4)
        assert quotas=={4,5}, 'Stage selection must produce both wave quotas'
        assert read('stage_id')==22
        assert read('ammo')==12 and gb.memory[0xFE00]>0, 'Mission should finish with the rearmed jet parked on deck'
        frozen=word('stage_frames');gb.tick(100);assert word('stage_frames')==frozen
        gb.screen.image.save(ROOT/f'build/{mode}-mission-complete.png')
        tap_start(1);assert read('stage_id')==0 and word('stage_frames')<60
        sheet=Image.new('RGB',(1200,5*234),(12,20,30));draw=ImageDraw.Draw(sheet)
        for i,path in enumerate(pictures):
            x=(i%5)*240;y=(i//5)*234
            img=Image.open(path).resize((240,216),Image.Resampling.NEAREST)
            sheet.paste(img,(x,y+18));draw.text((x+5,y+3),f'{i+1:02d} {manifest[i*5]["name"]}',fill='white')
        sheet.save(ROOT/f'build/{mode}-stages-overview.png')
        print(f'{mode.upper()}: randomized wave quotas, complete waves, timed services and canyons, all 23 stages, pause and replay passed')
    finally:gb.stop(save=False)

run(False);run(True)

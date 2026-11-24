"""Real missile death, eight-frame blast, continue/restart and cannon burst QA."""
from pathlib import Path
import re
import subprocess
import wave
import numpy as np
from PIL import Image,ImageDraw
from pyboy import PyBoy

ROOT=Path(__file__).resolve().parents[1]
symbols={p[1]:int(p[2],16)&0xFFFF for line in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}
source=(ROOT/'src/assets.c').read_text()
explosion=bytes(int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',source.split('const uint8_t player_explosion')[1].split('};')[0]))
assert len(explosion)==2048 and len({explosion[i*256:(i+1)*256] for i in range(8)})==8

def run(cgb):
    mode='cgb' if cgb else 'dmg';pending={}
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=True,cgb=cgb)
    gb.set_emulation_speed(0)
    def read(name):return gb.memory[symbols['_'+name]]
    def word(name):return read(name)|(gb.memory[symbols['_'+name]+1]<<8)
    def put(name,value):
        values=value if isinstance(value,list) else [value]
        for i,v in enumerate(values):pending[symbols['_'+name]+i]=v&255
    def putword(name,value):put(name,[value&255,value>>8])
    def fixture(_):
        for address,value in pending.items():gb.memory[address]=value
        pending.clear()
    def wait(predicate,limit=300):
        for _ in range(limit):
            gb.tick(1)
            if predicate():return
        raise AssertionError(f'{mode}: timed out state={read("state")} death={read("death_frames")}')
    def tap(key):
        gb.button_press(key);gb.tick(8);gb.button_release(key);gb.tick(8)
    def fatal(score=1234,time=720):
        if read('world_view')!=3:
            put('stage_id',3);putword('stage_frames',time);putword('stage_time',time)
            put('health',3);put('invincible',255);put('incoming',[0]*16);put('enemies',[0]*20)
            wait(lambda:read('world_view')==3 and not read('stage_loading'))
            gb.tick(8)
        for name,value in dict(stage_id=3,health=1,ammo=2,px=93,py=94,invincible=0,
                               stage_due=0,selected_targets=3,bank_stage=0,bank_amount=0,
                               stage_wave_goal=5,stage_waves_completed=1,wave_in_progress=1,
                               wave=2,wave_index=3).items():put(name,value)
        put('enemies',[1,80,44,64,0,232,1,1,0,0]+[0]*10)
        putword('stage_frames',time);putword('stage_time',time);putword('score',score)
        put('incoming',[1,43,93,98,93,98,93,98, 0,0,0,0,0,0,0,0])
        put('missile',[1,40,60,0,0,0,0,0]);put('missile2',[1,120,60,0,0,0,0,0])
        wait(lambda:read('state')==5)
        assert read('health')==0 and read('selected_targets')==0
        assert not read('missile') and not read('missile2') and not read('enemies')
        assert read('noise_sfx_kind')==3 and read('noise_sfx_frames')>60
    def finish_blast(capture):
        frozen=word('stage_frames');seen=set();early_start=False
        for _ in range(180):
            if read('state')==3:break
            pose=read('death_pose')
            if pose<8 and pose not in seen and read('death_frames')//12==pose and read('death_frames')%12>=4:
                assert bytes(gb.memory[0x82A0:0x83A0])==explosion[pose*256:(pose+1)*256]
                if capture:gb.screen.image.save(ROOT/f'build/{mode}-player-explosion-{pose}.png')
                seen.add(pose)
                if pose==1 and not early_start:
                    gb.button_press('start');gb.tick(2);gb.button_release('start');early_start=True
                    assert read('state')==5, 'Start must not bypass the explosion'
            assert word('stage_frames')==frozen, 'Death must freeze the stage clock'
            for y in range(128):
                assert sum(0<gb.memory[0xFE00+i*4]<160 and gb.memory[0xFE00+i*4]-16<=y<gb.memory[0xFE00+i*4]-8 for i in range(40))<=10
            gb.tick(1)
        wait(lambda:read('state')==3 and gb.memory[0xFF40]&0x80 and all(not gb.memory[0xFE00+i*4] for i in range(40)))
        assert seen==set(range(8)), f'Missing explosion frames: {seen}'
        assert read('menu_choice')==0 and word('stage_frames')==frozen
        assert all(not gb.memory[0xFE00+i*4] for i in range(40)), 'Menu must remove the explosion OAM'
        gb.tick(30);assert word('stage_frames')==frozen
        if capture:gb.screen.image.save(ROOT/f'build/{mode}-continue-menu.png')
        return frozen
    try:
        gb.tick(300);tap('down');assert read('difficulty')==2
        tap('start');wait(lambda:read('state')==1)
        gb.hook_register(0,symbols['_update'],fixture,None)
        fatal();frozen=finish_blast(True);restarts=word('music_restarts')
        tap('a');wait(lambda:read('state')==1 and not read('stage_loading'))
        assert read('stage_id')==3 and word('score')==1234
        assert read('difficulty')==2
        assert read('health')==3 and read('ammo')==12 and read('invincible')>0
        assert frozen<=word('stage_frames')<frozen+90, 'Continue must preserve stage progress'
        assert word('music_restarts')==restarts, 'Continue must preserve music position'
        assert not read('selected_targets') and not read('missile') and not read('missile2')
        assert read('stage_waves_completed')==1 and read('stage_wave_goal')==5
        wait(lambda:read('wave_in_progress'))
        assert read('wave')==2 and read('wave_index')==3 and read('stage_waves_completed')==1
        fatal(score=5678,time=900);finish_blast(False)
        tap('down');assert read('menu_choice')==1
        tap('up');assert read('menu_choice')==0
        tap('down');assert read('menu_choice')==1
        gb.screen.image.save(ROOT/f'build/{mode}-restart-menu.png')
        tap('start');wait(lambda:read('state')==1 and not read('stage_loading'))
        assert read('stage_id')==0 and word('score')==0 and read('health')==3 and read('ammo')==12
        assert read('difficulty')==2
        assert word('stage_frames')<100 and word('music_restarts')==restarts+1
        gb.tick(200);gb.button_press('a');buffers=[];phases=set();noise=set();music=word('music_ticks')
        for _ in range(120):
            gb.tick(1,False,True);buffers.append(gb.sound.ndarray.copy())
            if read('pulse_sfx_frames'):
                phases.add(read('gun_phase'))
                if not read('noise_sfx_frames'):
                    noise.add(gb.memory[0xFF22]);assert gb.memory[symbols['_hUGE_mute_mask']]&10==10
        gb.button_release('a');gb.tick(30)
        assert len(phases)>=6 and {0x2D,0x3D}<=noise, 'Cannon needs a modulated pulse/noise burst'
        assert not read('pulse_sfx_frames') and word('music_ticks')>music
        if not cgb:
            samples=np.concatenate(buffers).astype(np.int16)
            raw=ROOT/'build/afterburner-gun-raw.wav'
            with wave.open(str(raw),'wb') as output:
                output.setnchannels(2);output.setsampwidth(2);output.setframerate(gb.sound.sample_rate)
                output.writeframes((samples*256).tobytes())
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw),'-af',
                            'highpass=f=20,volume=2,alimiter=limit=0.95',str(ROOT/'build/afterburner-gun-preview.wav')],check=True)
        print(f'{mode.upper()}: fatal missile, eight-frame explosion, frozen stage clock, continue, restart, cannon modulation and SFX release passed')
    finally:gb.stop(save=False)

run(False);run(True)
frames=[Image.open(ROOT/f'build/cgb-player-explosion-{i}.png').resize((480,432),Image.Resampling.NEAREST) for i in range(8)]
frames.append(Image.open(ROOT/'build/cgb-continue-menu.png').resize((480,432),Image.Resampling.NEAREST))
frames[0].save(ROOT/'build/player-explosion-preview.gif',save_all=True,append_images=frames[1:],duration=[200]*8+[1500],loop=0)

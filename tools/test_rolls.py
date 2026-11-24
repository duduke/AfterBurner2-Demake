"""Check full left/right barrel rolls, camera transforms, pause and recovery."""
from pathlib import Path
import math
import re
from PIL import Image,ImageDraw
from pyboy import PyBoy
from graphics_layout import CGB_ROLL_BANK,CGB_TILES_OFFSET
import json
from aircraft_reference import player_vram,player as player_frame,player_colors as pose_colors

ROOT=Path(__file__).resolve().parents[1];rom=(ROOT/'build/afterburner.gb').read_bytes()
symbols={p[1]:int(p[2],16)&0xFFFF for line in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}
source=(ROOT/'src/assets.c').read_text()
def art(name):return bytes(int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',source.split('const uint8_t '+name)[1].split('};')[0]))
color_source=(ROOT/'src/aircraft_colors.h').read_text().split('rolled_player_colors')[1].split(' = ')[1].split(';')[0]
roll_colors=json.loads(color_source.replace('{','[').replace('}',']'))
cosine=(256,237,181,98,0,-98,-181,-237,-256,-237,-181,-98,0,98,181,237)

def run(cgb):
    mode='cgb' if cgb else 'dmg';stage=1;forced=None;objects=True;show_boom=False;pending={};held=set()
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb)
    gb.set_emulation_speed(0);blankings=[];dma_checks=[];dma_pending=[];dma_returns=set()
    def dma_done(_):
        if dma_pending:
            start=dma_pending.pop();dma_checks.append((start,gb.memory[0xFF44]))
    def dma_begin(_):
        sp=gb.register_file.SP;pc=gb.memory[sp]|gb.memory[sp+1]<<8
        if pc not in dma_returns:
            gb.hook_register(0,pc,dma_done,None);dma_returns.add(pc)
        dma_pending.append(gb.memory[0xFF44])
    if cgb:gb.hook_register(202,symbols['_scenery_commit_cgb'],dma_begin,None)
    def read(name):return gb.memory[symbols['_'+name]]
    def direct(name,data):
        for i,v in enumerate(data):gb.memory[symbols['_'+name]+i]=v&255
    def fixture(_):
        for name,value in dict(px=80,py=88,stage_id=stage,stage_due=0,health=3,invincible=0,
                               bank_amount=0,bank_stage=0,tick=0,cooldown=200,spawn_timer=200).items():direct(name,[value])
        direct('stage_time',[244,1]);direct('stage_frames',[244,1])
        if forced is not None:
            direct('roll_phase',[forced]);direct('roll_phase_started',[0]);direct('roll_frames',[2])
        if objects:
            direct('enemies',[1,30,68,61,0,240,1,0,0,0, 1,30,92,61,0,16,1,0,0,0])
            if show_boom:gb.memory[symbols['_enemies']+4]=17
            direct('shots',[1,60,90,1,60,90,80,64, 1,100,90,1,100,90,80,64])
            direct('missile',[1,110,100,1,110,100,68,61]);direct('missile_target',[0])
            direct('missile2',[1,50,100,1,50,100,92,61]);direct('missile_target2',[1])
            direct('incoming',[1,15,36,80,36,80,80,88, 1,20,124,80,124,80,80,88])
        for address,value in pending.items():gb.memory[address]=value
        pending.clear()
    def buttons(keys):
        nonlocal held
        keys=set(keys)
        for key in held-keys:gb.button_release(key)
        for key in keys-held:gb.button_press(key)
        held=keys
    def wait(predicate,limit=240):
        for _ in range(limit):
            gb.tick(1)
            if predicate():return
        raise AssertionError(f'{mode}: timeout state={read("state")} roll={read("roll_active")} step={read("roll_step")} frame={read("roll_frames")}')
    def stable():return read('roll_active') and read('world_roll')==read('roll_step')==read('roll_loaded') and gb.memory[0xFF42]==0
    def check_frame():
        step=read('roll_step');base=((CGB_ROLL_BANK if cgb else 130)+stage)*16384+step*360
        actual=bytes(gb.memory[0,0x9800+y*32+x] for y in range(18) for x in range(20))
        assert actual==rom[base:base+360], f'{mode}: incorrect full-roll map at step {step}'
        if cgb:
            attrs=bytes(gb.memory[1,0x9800+y*32+x] for y in range(18) for x in range(20))
            assert attrs==rom[base+5760:base+6120], 'CGB roll attributes mismatch'
        scene=(3+stage*5)*16384
        if cgb:
            atlas=scene+CGB_TILES_OFFSET+244*16
            assert bytes(gb.memory[1,0x8F40:0x9000])==rom[atlas:atlas+192], 'Restore the CGB atlas at cruise-to-roll'
        else:
            atlas=scene+10+212*16
            raw=rom[atlas:atlas+96]
            expected=bytes(v for lo,hi in zip(raw[::2],raw[1::2]) for v in (hi & ~lo,hi & lo))
            assert bytes(gb.memory[0,0x8D40:0x8DA0])==expected, 'Restore the DMG atlas at cruise-to-roll'
        offset=(155+step)*16384+(0 if cgb else 2144)
        assert player_vram(gb)==player_frame(0 if cgb else 1,read('player_animation'),0,step)
        effects=offset+192+1728
        for first,count in ((0,3),(6,2))+(() if cgb else ((10,4),)):
            address=0x8180+first*16
            assert bytes(gb.memory[address:address+count*16])==rom[effects+first*16:effects+(first+count)*16]
        assert gb.memory[0xFF40]&0x80 and gb.memory[0xFF40]&0x20, 'LCD and status window must stay enabled'
        for y in range(128):
            assert sum(0<gb.memory[0xFE00+i*4]<160 and gb.memory[0xFE00+i*4]-16<=y<gb.memory[0xFE00+i*4]-8 for i in range(40))<=10
    try:
        gb.tick(300);buttons(('start',));gb.tick(8);buttons(());gb.tick(40)
        gb.hook_register(0,symbols['_update'],fixture,None)
        gb.hook_register(0,symbols['_video_off'],lambda _:blankings.append(read('world_view')),None)
        wait(lambda:read('world_view')==1 and not read('stage_loading'));gb.tick(12)
        buttons(('select',));gb.tick(16);assert not read('roll_active')
        buttons(('left',));gb.tick(16);assert not read('roll_active') and read('bank_stage')==1
        buttons(());gb.tick(12)
        # Both directions must expose all sixteen orientations without blanking.
        for direction,sequence in (('left',list(range(16))),('right',[0]+list(range(15,0,-1)))):
            buttons(('select',direction));started=False;seen=[];before=len(blankings)
            for _ in range(200):
                gb.tick(1)
                if read('roll_active'):
                    started=True
                    if stable() and read('roll_step') not in seen:
                        check_frame();seen.append(read('roll_step'))
                elif started:break
            assert seen==sequence,f'{mode} {direction}: missing/reordered roll frames {seen}'
            assert not read('roll_active') and 128<=read('roll_frames')<=200
            assert len(blankings)==before,'A barrel roll must never switch the LCD off'
            gb.tick(150);assert not read('roll_active'), 'Holding the chord must not repeat the maneuver'
            buttons(());gb.tick(16)
        # Pause freezes the in-progress roll; resume restores that rotated map.
        buttons(('select','left'));wait(lambda:stable() and read('roll_step')>=3)
        gb.button_press('start');gb.tick(8);gb.button_release('start');wait(lambda:read('state')==2)
        frozen=read('roll_frames');gb.tick(120);assert read('roll_frames')==frozen
        gb.button_press('start');gb.tick(8);gb.button_release('start');wait(lambda:read('state')==1 and not read('music_paused'))
        wait(lambda:not read('roll_active'));buttons(());gb.tick(16)
        # Hold each angle long enough to inspect the whole world and sprite art.
        forced=0;buttons(('select','left'));wait(stable)
        before=len(blankings)
        for phase in range(16):
            forced=phase;wait(lambda:stable() and read('roll_step')==phase);gb.tick(8);check_frame()
            if cgb:
                assert [gb.memory[0xFE03+i*4]&7 for i in range(12)]==pose_colors(read('player_animation'),0,phase), 'F-14 material colors must rotate with its animation'
            if phase in (0,4,8,12):gb.screen.image.save(ROOT/f'build/{mode}-barrel-{phase:02d}.png')
            gb.screen.image.save(ROOT/f'build/{mode}-barrel-frame-{phase:02d}.png')
            if phase==4:
                # Player (80,88) rotates about (80,64) to (56,64).
                assert (gb.memory[0xFE01],gb.memory[0xFE00])==(48,68)
            if phase==6:
                show_boom=True;gb.tick(8)
                effects=(155+phase)*16384+(0 if cgb else 2144)+192+1728
                assert bytes(gb.memory[0x81B0:0x81E0])==rom[effects+48:effects+96], 'Deferred explosion art must load when an enemy is destroyed during a roll'
                show_boom=False;gb.tick(8)
        assert len(blankings)==before
        # Releasing a fatal roll returns safely to the normal renderer on Continue.
        forced=None;objects=False
        for name,value in dict(health=1,invincible=0).items():pending[symbols['_'+name]]=value
        for i,value in enumerate([1,43,80,92,80,92,80,92]+[0]*8):pending[symbols['_incoming']+i]=value
        wait(lambda:read('state')==5);assert not read('roll_active')
        wait(lambda:read('state')==3 and gb.memory[0xFF40]&0x80)
        buttons(());gb.tick(12);buttons(('start',));gb.tick(8);buttons(())
        wait(lambda:read('state')==1 and read('roll_loaded')==255 and read('world_roll')==255)
        effects=art('effect_tiles' if cgb else 'dmg_effect_tiles')
        assert bytes(gb.memory[0x8180:0x8180+len(effects)])==effects, 'Normal weapon art must return after a cancelled roll'
        # Landing autopilot refuses the chord.
        stage=2;buttons(('select','left'));gb.tick(40);assert not read('roll_active')
        if cgb:
            assert dma_checks and all(144<=a<=b<=153 for a,b in dma_checks), f'CGB map DMA must finish within VBlank: {dma_checks}'
        print(f'{mode.upper()}: both 360-degree directions, sixteen maps/art frames, transforms, no LCD blanking, hold/release, pause, death/continue and landing restriction passed'+(' (DMA stayed within VBlank)' if cgb else ''))
    finally:gb.stop(save=False)

run(False);run(True)
frames=[Image.open(ROOT/f'build/cgb-barrel-frame-{i:02d}.png').resize((480,432),Image.Resampling.NEAREST) for i in range(16)]
frames[0].save(ROOT/'build/barrel-roll-preview.gif',save_all=True,append_images=frames[1:],duration=134,loop=0)
sheet=Image.new('RGB',(960,240),(12,20,30));draw=ImageDraw.Draw(sheet)
for i,phase in enumerate((0,4,8,12)):
    draw.text((i*240+8,3),f'{phase*22.5:.0f} degrees',fill='white')
    sheet.paste(Image.open(ROOT/f'build/cgb-barrel-{phase:02d}.png').resize((240,216),Image.Resampling.NEAREST),(i*240,20))
sheet.save(ROOT/'build/barrel-roll-quarter-turns.png')

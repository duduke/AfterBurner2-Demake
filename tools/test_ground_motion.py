"""Measure presented ground pixels, direction, cadence and pause on both CPUs."""
from pathlib import Path
from PIL import Image
from pyboy import PyBoy

ROOT=Path(__file__).resolve().parents[1]
symbols={p[1]:int(p[2],16)&65535 for line in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}

def run(cgb):
    mode='cgb' if cgb else 'dmg'
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb)
    gb.set_emulation_speed(0)
    def read(name):return gb.memory[symbols['_'+name]]
    def put(name,values):
        for i,value in enumerate(values):gb.memory[symbols['_'+name]+i]=value
    def fixture(_):
        for name,value in dict(stage_id=0,stage_due=0,invincible=255,health=3,px=80,py=88,
                               bank_amount=0,bank_stage=0,spawn_timer=200).items():put(name,[value])
        put('stage_frames',[244,1]);put('stage_time',[244,1])
        put('enemies',[0]*20);put('incoming',[0]*16)
    def stripe():
        result=[]
        for y in range(96,112):
            cell=0x9800+(y//8)*32+130//8
            tile=gb.memory[cell];bank=1 if cgb and gb.memory[1,cell]&8 else 0
            address=0x9000+(tile if tile<128 else tile-256)*16+(y&7)*2
            lo,hi=(gb.memory[bank,address],gb.memory[bank,address+1]) if cgb else (gb.memory[address],gb.memory[address+1])
            result.append(((lo>>5)&1)|(((hi>>5)&1)<<1))
        return result
    try:
        gb.tick(300);gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(40)
        gb.hook_register(0,symbols['_update'],fixture,None)
        gb.tick(80)
        assert read('world_view')==23 and read('state')==1 and read('motion_active')
        while read('map_pending'):gb.tick(1)
        visible_map=bytes(gb.memory[0x9800:0x9A40])
        previous=stripe();changes=0;frames=[]
        previous_phase=read('cached_phase')
        for _ in range(240):
            gb.tick(1)
            if read('map_pending') or read('cached_phase')!=read('world_phase'):continue
            assert bytes(gb.memory[0x9800:0x9A40])==visible_map,'Cruise must retain the same map between phases'
            phase=read('cached_phase')
            current=stripe()
            if phase!=previous_phase:
                shift=((previous_phase-phase)&7)*2
                assert current==previous[-shift:]+previous[:-shift], f'{mode}: terrain must move DOWN two pixels per phase'
                previous=current;changes+=1
                previous_phase=phase
                if len(frames)<12:frames.append(gb.screen.image.copy().resize((480,432),Image.Resampling.NEAREST))
        assert 72<=changes<=81,f'{mode}: expected about twenty presented ground phases/sec, saw {changes} in four seconds'
        gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(20)
        assert read('state')==2
        frozen=stripe();gb.tick(120)
        assert stripe()==frozen,'Paused terrain must not animate'
        frames[0].save(ROOT/f'build/{mode}-ground-speed-preview.gif',save_all=True,append_images=frames[1:],duration=50,loop=0)
        print(f'{mode.upper()}: terrain travels down two pixels/phase, {changes} changes in 240 VBlanks, pause freezes ground')
    finally:gb.stop(save=False)

run(False);run(True)

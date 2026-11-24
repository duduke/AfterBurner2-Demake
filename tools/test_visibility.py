"""Verify DMG contrast/priority and the approved CGB art baseline in the ROM."""
from pathlib import Path
import hashlib
import json
import re
from PIL import Image,ImageDraw
from pyboy import PyBoy

ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'src/assets.c').read_text()
def art(name):
    return bytes(int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',source.split('const uint8_t '+name)[1].split('};')[0]))
for name,digest in json.loads((ROOT/'assets/cgb-art-baseline.json').read_text()).items():
    assert hashlib.sha256(art(name)).hexdigest()==digest, f'CGB {name} changed'
for name,size in (('player_poses',192),('enemy_poses',96)):
    original=art(name);bold=art('dmg_'+name)
    assert len(bold)==len(original)
    for offset in range(0,len(bold),size):
        a=original[offset:offset+size];b=bold[offset:offset+size]
        assert sum((lo|hi).bit_count() for lo,hi in zip(b[::2],b[1::2]))>=sum((lo|hi).bit_count() for lo,hi in zip(a[::2],a[1::2]))
        assert any(lo&~hi for lo,hi in zip(b[::2],b[1::2])), 'Aircraft needs a white interior'
        assert any(lo&hi for lo,hi in zip(b[::2],b[1::2])), 'Aircraft needs black outline/detail'
effects=art('dmg_effect_tiles')
assert len(effects)==224
assert sum((lo|hi).bit_count() for lo,hi in zip(effects[:16:2],effects[1:16:2]))>16, 'Tracers must be bolder'
symbols={p[1]:int(p[2],16)&0xFFFF for line in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}

def run(cgb):
    mode='cgb' if cgb else 'dmg'
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb)
    gb.set_emulation_speed(0);stage=1;invincible=0
    def byte(name):return gb.memory[symbols['_'+name]]
    def put(name,data):
        address=symbols['_'+name]
        for i,value in enumerate(data):gb.memory[address+i]=value
    def fixture(_):
        # Repeated projectile fixtures must not kill the jet during a visual
        # check; actual damage/death is exercised by the recovery tests.
        for name,value in dict(stage_id=stage,stage_time=500,stage_frames=500,health=3,px=80,py=104,
                               bank_stage=0,bank_amount=0,reticle_x=80,reticle_y=64,
                               invincible=invincible,lock=2,selected_targets=0,tick=0).items():
            put(name,[value&255,value>>8] if name in ('stage_time','stage_frames') else [value])
        put('enemies',[1,100,44,48,0,0,1,0,0,0, 1,60,120,86,0,0,0,0,0,1])
        put('incoming',[1,20,42,92,42,92,80,104, 1,45,126,46,126,46,80,104])
        put('shots',[1,66,82,1,66,82,80,64, 1,80,88,1,80,88,80,64])
        put('missile',[1,108,104,1,108,104,120,86])
        put('missile2',[1,94,82,1,94,82,120,86])
    def visible(i):return 0<gb.memory[0xFE00+i*4]<160
    try:
        gb.tick(300);gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(40)
        gb.hook_register(0,symbols['_render'],fixture,None)
        for stage,name in ((1,'day'),(13,'night')):
            gb.tick(40)
            assert byte('world_view')==stage and gb.memory[0xFF40]&0x80
            selected='effect_tiles' if cgb else 'dmg_effect_tiles'
            data=art(selected);assert bytes(gb.memory[0x8180:0x8180+len(data)])==data
            assert all(visible(i) for i in (24,25,26,27,28,29,30)), 'Weapons and threats must remain visible'
            if cgb:
                assert all(not visible(i) for i in (36,37,38)), 'CGB must keep its original single-tile reticle'
            else:
                assert gb.memory[0xFF48]==0xC0 and gb.memory[0xFF49]==0xC0
                assert all(visible(i) for i in (36,37,38)), 'DMG needs all four reticle corners'
                assert [gb.memory[0xFE00+i*4+2] for i in (28,36,37,38)]==[34,35,36,37]
                assert gb.memory[0xFE00+24*4+3]&0x10, 'DMG weapons must select the contrast palette'
            for y in range(128):
                assert sum(visible(i) and gb.memory[0xFE00+i*4]-16<=y<gb.memory[0xFE00+i*4]-8 for i in range(40))<=10
            gb.screen.image.save(ROOT/f'build/{mode}-visibility-{name}.png')
        invincible=1;gb.tick(20)
        assert all(visible(i)==(not cgb) for i in range(12)), 'Only DMG should keep the player visible during recovery'
        print(f'{mode.upper()}: correct artwork, projectiles, reticle, day/night contrast, recovery visibility and sprite limit passed')
    finally:gb.stop(save=False)

run(False);run(True)
sheet=Image.new('RGB',(960,456),(12,20,30));draw=ImageDraw.Draw(sheet)
for column,(mode,title) in enumerate((('dmg','DMG contrast'),('cgb','CGB color'))):
    for row,name in enumerate(('day','night')):
        x=column*480;y=row*228
        draw.text((x+8,y+4),f'{title} / {name}',fill='white')
        sheet.paste(Image.open(ROOT/f'build/{mode}-visibility-{name}.png').resize((240,216),Image.Resampling.NEAREST),(x+120,y+12))
sheet.save(ROOT/'build/visibility-comparison.png')

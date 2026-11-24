"""CGB material/aircraft palettes and byte-identical monochrome scenery."""
from pathlib import Path
import hashlib,json,re
from PIL import Image,ImageDraw
from pyboy import PyBoy
from graphics_layout import MAP_OFFSET,CGB_ATTR_OFFSET,CGB_COLORS_OFFSET
from generate_stages import STAGES,world
from aircraft_reference import player_colors as animation_colors

ROOT=Path(__file__).resolve().parents[1];rom=(ROOT/'build/afterburner.gb').read_bytes()
baseline=json.loads((ROOT/'assets/dmg-art-baseline.json').read_text())
for key,digest in baseline.items():
    if key.startswith('stage_'):
        _,view,angle=key.split('_');start=(3+int(view)*5+int(angle))*16384;length=MAP_OFFSET+1440+144
    elif key.startswith('roll_art_'):
        start=(155+int(key.split('_')[-1]))*16384+2144;length=2144
    else:start=(130+int(key.split('_')[-1]))*16384;length=6336
    assert hashlib.sha256(rom[start:start+length]).hexdigest()==digest,f'Monochrome geometry changed: {key}'
for index in range(25):
    for phase in range(4):
        original=world(index,phase);tagged=world(index,phase,materials=True)
        assert original==[[v&3 for v in row] for row in tagged], 'Material tags must preserve pixel geometry'
    base=(3+index*5)*16384
    colors=[int.from_bytes(rom[base+CGB_COLORS_OFFSET+i:base+CGB_COLORS_OFFSET+i+2],'little') for i in range(0,56,2)]
    assert len({colors[i] for i in range(0,28,4)})==1,'Every material must share its sky color at edges'

def palette_array(name):
    source=(ROOT/'src/aircraft_colors.h').read_text().split(name)[1].split(' = ')[1].split(';')[0]
    return json.loads(source.replace('{','[').replace('}',']'))
player_colors=palette_array('player_colors')
symbols={p[1]:int(p[2],16)&65535 for line in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}
gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=True)
gb.set_emulation_speed(0);bank=0
def read(name):return gb.memory[symbols['_'+name]]
def put(name,data):
    for i,v in enumerate(data):gb.memory[symbols['_'+name]+i]=v
def fixture(_):
    for name,value in dict(stage_id=1,stage_due=0,health=3,invincible=0,px=80,py=100,
                           bank_stage=bank,bank_amount=(0,250,244,6,12)[bank],selected_targets=0,
                           reticle_x=80,reticle_y=72,spawn_timer=200).items():put(name,[value])
    put('stage_frames',[244,1]);put('stage_time',[244,1])
    put('enemies',[1,100,44,56,0,0,1,0,0,0,1,32,116,72,0,0,0,0,0,0])
    put('incoming',[0]*16);put('shots',[0]*16);put('missile',[0]*8);put('missile2',[0]*8)
def palette_ram(index_register,data_register):
    values=[];saved=gb.memory[index_register]
    for i in range(64):gb.memory[index_register]=i;values.append(gb.memory[data_register])
    gb.memory[index_register]=saved
    return [int.from_bytes(values[i:i+2],'little') for i in range(0,64,2)]
try:
    gb.tick(300)
    title_palette=palette_ram(0xFF68,0xFF69)[28:32]
    hud_before=[r|(g<<5)|(b<<10) for r,g,b in ((25,29,30),(20,24,26),(10,15,20),(1,3,8))]
    assert title_palette!=hud_before, 'Title may use palette 7 while the HUD is hidden'
    gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(40)
    assert palette_ram(0xFF68,0xFF69)[28:32]==hud_before, 'Starting play must restore the HUD palette after title art'
    gb.hook_register(0,symbols['_render'],fixture,None)
    for pitch,key in enumerate((None,'down','up')):
        if key:gb.button_press(key)
        for bank in range(5):
            pose=pitch*5+bank
            for _ in range(36):
                gb.tick(1)
                if read('player_pose')==pose and [gb.memory[0xFE03+i*4]&7 for i in range(12)]==animation_colors(read('player_animation'),pose):
                    break
            else:raise AssertionError(f'Player pitch {pitch} and bank {bank} must settle to pose {pose}')
            assert all(gb.memory[0xFE00+i*4] for i in range(12))
            assert [gb.memory[0xFE03+i*4]&7 for i in range(12)]==animation_colors(read('player_animation'),pose), 'F-14 colors must follow its animated bank/pitch pose'
            assert read('sprite_count')<=40
            if bank==0 and pitch==0:gb.screen.image.save(ROOT/'build/cgb-aircraft-colors.png')
        if key:gb.button_release(key)
    sprite=palette_ram(0xFF6A,0xFF6B)
    def rgb(value):return value&31,(value>>5)&31,(value>>10)&31
    assert rgb(sprite[4*4+1])[2]>rgb(sprite[4*4+1])[0], 'Canopy accent must be blue'
    assert rgb(sprite[5*4+1])[0]>rgb(sprite[5*4+1])[2], 'Engine accent must stay warm'
    assert sprite[6*4+2]!=sprite[7*4+2], 'Nose-on and rear MiGs must have distinct finishes'
    background=palette_ram(0xFF68,0xFF69)
    assert background[28:32]==hud_before,'Scenery palette loading must preserve HUD palette 7'
    attrs=bytes(gb.memory[1,0x9800+y*32+x] for y in range(18) for x in range(20))
    assert {1,2,3}<={v&7 for v in attrs}, 'Coastal scenery needs separate sky, water and vegetation palettes'
    expected=rom[(3+5)*16384+CGB_COLORS_OFFSET:(3+5)*16384+CGB_COLORS_OFFSET+56]
    assert background[:28]==[int.from_bytes(expected[i:i+2],'little') for i in range(0,56,2)],'All seven scenery palettes must be loaded'
    print('CGB: seven scenery/eight sprite palettes, all fifteen aircraft poses, warm exhaust, blue canopy and HUD isolation passed')
finally:gb.stop(save=False)
print('All monochrome stage maps, atlases and rolled artwork remain byte-identical; all material worlds preserve source geometry')

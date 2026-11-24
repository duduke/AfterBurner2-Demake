"""Bank original aircraft variants, animation patches and CGB material tables."""
from pathlib import Path
import json,re
from aircraft_art import FAMILIES,enemy_pixels,player_pixels
from generate_assets import (rotated,split,flattened,decode,monochrome_keyline,
                             player_materials,enemy_materials,sprite_colors,color_array)

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'src/aircraft';OUT.mkdir(exist_ok=True)
source=(ROOT/'src/assets.c').read_text()
def raw(name):return bytes(int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',source.split('const uint8_t '+name)[1].split('};')[0]))
def flat(p):return bytes(flattened(split(p)))
def turn(data,w,h,angle):return flat(rotated(decode(data,w,h),angle))
def array(name,data):return 'const uint8_t '+name+'['+str(len(data))+'] = {\n'+''.join(','.join(str(v) for v in data[i:i+32])+',\n' for i in range(0,len(data),32))+'};\n'
def emit(path,bank,body):path.write_text(f'/* Generated original aircraft art. */\n#pragma bank {bank}\n#include "../aircraft.h"\n'+body)
def monochrome(data,w,h):
    p=decode(data,w,h)
    return flat([[1 if v in (1,2) else v for v in row] for row in p]) if w==8 else bytes(monochrome_keyline(p))
def masks(a,b):return sum(1<<i for i in range(len(a)//16) if a[i*16:(i+1)*16]!=b[i*16:(i+1)*16])

# family / model / animation / visual. Every family shares the same 6/4/1
# hardware-sprite layouts, so targets and collision dimensions stay stable.
normal=[];materials=[]
for family in range(11):
    frames=[];tags=[]
    for frame in range(2):
        art=[];labels=[]
        for front in (False,True):
            for width in (24,16,8):
                for bank in (0,-30,30):
                    pixels=enemy_pixels(family,width,front,frame)
                    art.append(flat(rotated(pixels,bank)))
                    labels.append(rotated(enemy_materials(pixels,front),bank))
        frames.append(art);tags.append(labels)
    model0=[[p+bytes(96-len(p)) for p in frame] for frame in frames]
    model1=[]
    for frame in frames:
        parts=[]
        for visual,p in enumerate(frame):
            w,h=((24,16),(16,16),(8,8))[(visual%9)//3]
            q=monochrome(p,w,h);parts.append(q+bytes(96-len(q)))
        model1.append(parts)
    normal.append([model0,model1]);materials.append(tags)
    print(FAMILIES[family]+': front/rear, three sizes, three banks, two animation frames',flush=True)
assert b''.join(normal[0][0][0])==raw('enemy_poses')
assert b''.join(normal[0][1][0])==raw('dmg_enemy_poses')
for group in range(6):
    families=normal[group*2:group*2+2]
    data=b''.join(p for family in families for model in family for frame in model for p in frame)
    emit(OUT/f'normal_{group}.c',235+group,array(f'aircraft_normal_{group}',data))

players=[];player_labels=[]
for frame in range(3):
    poses=[];labels=[]
    for pitch in range(3):
        for bank in (0,-18,-35,18,35):
            p=player_pixels(pitch,frame);poses.append(flat(rotated(p,bank)))
            labels.append(rotated(player_materials(p),bank))
    players.append([poses,[bytes(monochrome_keyline(decode(p,32,24))) for p in poses]])
    player_labels.append(labels)
assert b''.join(players[0][0])==raw('player_poses')
assert b''.join(players[0][1])==raw('dmg_player_poses')
emit(OUT/'player_normal.c',241,array('aircraft_player_frames',b''.join(p for frame in players[1:] for model in frame for p in model)))
player_roll=[[[turn(model[0],32,24,-step*22.5) for step in range(16)] for model in frame] for frame in players]
emit(OUT/'player_roll.c',242,array('aircraft_player_roll',b''.join(p for frame in player_roll[1:] for model in frame for p in model)))
player_masks=[[[masks(players[0][model][pose],players[frame][model][pose]) for pose in range(15)] for frame in range(3)] for model in range(2)]
roll_masks=[[[masks(player_roll[0][model][step],player_roll[frame][model][step]) for step in range(16)] for frame in range(3)] for model in range(2)]
extra_player_colors=[[sprite_colors(p) for p in poses] for poses in player_labels[1:]]
extra_roll_colors=[[sprite_colors(rotated(poses[0],-step*22.5)) for step in range(16)] for poses in player_labels[1:]]
(ROOT/'src/aircraft_animation_colors.h').write_text('/* Generated CGB player animation materials. */\n'+color_array('animated_player_colors',extra_player_colors)+color_array('animated_roll_colors',extra_roll_colors))

family_materials=[];roll_report=[]
for family in range(11):
    frames=[]
    for frame in range(2):
        orientations=[]
        for angle in [None]+[step*22.5 for step in range(16)]:
            parts=[]
            for labels in materials[family][frame]:
                p=labels if angle is None else rotated(labels,angle)
                palette=sprite_colors(p,1);parts.extend(palette+[1]*(6-len(palette)))
            orientations.extend(parts)
        frames.append(bytes(orientations))
    family_materials.append(b''.join(frames))
for group,(start,count,bank) in enumerate(((0,3,201),(3,4,244),(7,4,245))):
    emit(OUT/f'materials_{group}.c',bank,array(f'aircraft_materials_{group}',b''.join(family_materials[start:start+count])))

overflow_pools=[]
for step in range(16):
    rolled=[]
    for family in range(11):
        models=[]
        for model in range(2):
            frames=[]
            for frame in range(2):
                parts=[]
                for visual,p in enumerate(normal[family][model][frame]):
                    w,h=((24,16),(16,16),(8,8))[(visual%9)//3]
                    q=turn(p,w,h,step*22.5);parts.append(q+bytes(96-len(q)))
                frames.append(parts)
            models.append(frames)
        rolled.append(models)
    # Keep the original RollArt prefix intact. Its spare bytes hold three more
    # families and a far-pointer table for all compact frame-1 patch records.
    old_path=ROOT/f'src/rolls/roll_art_{step:02d}.c'
    original=old_path.read_text().split('/* Aircraft variants */')[0]
    extension=array(f'aircraft_roll_extra_{step}',b''.join(p for family in rolled[1:4] for model in family for p in model[0]))
    pools=[bytearray(),bytearray()];descriptors=[];used_overflow=set();patch_total=0
    for family in range(11):
        for model in range(2):
            for visual in range(18):
                a,b=rolled[family][model][0][visual],rolled[family][model][1][visual]
                mask=masks(a,b);record=bytes([mask])+b''.join(b[i*16:(i+1)*16] for i in range(6) if mask&(1<<i))
                patch_total+=len(record)
                if len(pools[0])+len(record)<=2560:pool=0
                elif len(pools[1])+len(record)<=6016:pool=1
                else:pool=2
                if pool<2:
                    offset=len(pools[pool]);pools[pool].extend(record)
                    label=f'aircraft_delta_{step}_{pool}';bank=203+step*2+pool
                else:
                    if not overflow_pools or len(overflow_pools[-1])+len(record)>16384:overflow_pools.append(bytearray())
                    extra=len(overflow_pools)-1;assert extra<10
                    offset=len(overflow_pools[extra]);overflow_pools[extra].extend(record)
                    used_overflow.add(extra);label=f'aircraft_delta_overflow_{extra}';bank=246+extra
                descriptors.append('{'+str(bank)+','+label+'+'+str(offset)+'}')
    declarations='\n/* Aircraft variants */\n#include "../aircraft.h"\n'+''.join(f'extern const uint8_t aircraft_delta_{step}_{pool}[];\n' for pool in range(2))
    declarations+=''.join(f'extern const uint8_t aircraft_delta_overflow_{extra}[];\n' for extra in sorted(used_overflow))
    table='const AircraftSource aircraft_delta_sources_'+str(step)+'[396] = {\n'+',\n'.join(descriptors)+'\n};\n'
    old_path.write_text(original+declarations+extension+table)
    for pool,(start,count) in enumerate(((4,4),(8,3))):
        data=b''.join(p for family in rolled[start:start+count] for model in family for p in model[0])
        body=array(f'aircraft_roll_group_{step}_{pool}',data)+array(f'aircraft_delta_{step}_{pool}',pools[pool])
        assert len(data)+len(pools[pool])<=16384
        emit(OUT/f'roll_{step:02d}_{pool}.c',203+step*2+pool,body)
    roll_report.append(dict(step=step,patch_bytes=patch_total,records=len(descriptors)))

for extra,data in enumerate(overflow_pools):emit(OUT/f'delta_overflow_{extra}.c',246+extra,array(f'aircraft_delta_overflow_{extra}',data))
for path in OUT.glob('delta_overflow_*.c'):
    if int(path.stem.split('_')[-1])>=len(overflow_pools):path.unlink()

def words(name,data):return color_array(name,data).replace('uint8_t','uint16_t')
enemy_masks=[[[masks(normal[family][model][0][visual],normal[family][model][1][visual]) for visual in range(18)] for model in range(2)] for family in range(11)]
header='/* Generated layout and sparse animation masks, stored with controller. */\n'+words('player_masks',player_masks)+words('player_roll_masks',roll_masks)+color_array('enemy_masks',enemy_masks)
for group in range(6):header+=f'extern const uint8_t aircraft_normal_{group}[];\n'
header+='extern const uint8_t aircraft_player_frames[],aircraft_player_roll[];\n'
for group in range(3):header+=f'extern const uint8_t aircraft_materials_{group}[];\n'
header+='static const AircraftSource normal_sources[11] = {'+','.join('{'+str(235+family//2)+',aircraft_normal_'+str(family//2)+'+'+str((family%2)*6912)+'}' for family in range(11))+'};\n'
header+='static const AircraftSource material_sources[11] = {'+','.join('{'+str(201 if family<3 else 244 if family<7 else 245)+',aircraft_materials_'+str(0 if family<3 else 1 if family<7 else 2)+'+'+str((family if family<3 else family-3 if family<7 else family-7)*3672)+'}' for family in range(11))+'};\n'
(ROOT/'src/aircraft_layout.h').write_text(header)
music_banks=set(json.loads((ROOT/'assets/music/library.json').read_text())['pattern_banks']) if (ROOT/'assets/music/library.json').exists() else set()
assert not music_banks.intersection(range(246,246+len(overflow_pools))), 'Aircraft deltas overlap music library banks'
reserved_banks=music_banks|({254,255} if (ROOT/'src/pillar_art.c').exists() else set())|({252} if (ROOT/'src/enhancement_art.c').exists() else set())
enhancements_path=ROOT/'assets/enhancements.json'
enhancements=json.loads(enhancements_path.read_text()) if enhancements_path.exists() else {}
motion_bank=enhancements.get('aircraft_motion_bank')
if motion_bank is not None:reserved_banks.add(motion_bank)
empty_banks=[b for b in range(246+len(overflow_pools),256) if b not in reserved_banks]
manifest=dict(families=[dict(id=i,name=name,stages=[i*2+1,i*2+2]) for i,name in enumerate(FAMILIES)],player_frames=enhancements.get('player_animation_frames',3),enemy_frames=enhancements.get('enemy_animation_frames',2),normal_banks=list(range(235,241)),player_banks=[241,242],controller_bank=243,material_banks=[201,244,245],roll_patches=roll_report,empty_rom_banks=empty_banks)
(ROOT/'assets/aircraft.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(f'Generated eleven enemy families, three F-14 frames and sparse rolled patches; {len(empty_banks)*16} KiB of complete ROM banks remains',flush=True)

"""Intermediate pitch art, sparse hull damage and varied rock formations.

Data records occupy existing stage-bank tails, leaving executable bank 0 alone.
"""
from pathlib import Path
import json
from itertools import combinations
from math import atan,degrees
from aircraft_art import FAMILIES,enemy_pixels,player_pixels
from generate_assets import (rotated,split,flattened,decode,monochrome_keyline,
                             player_materials,enemy_materials,sprite_colors,color_array)
from generate_pillars import frame as pillar_frame
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'src/enhancements';OUT.mkdir(exist_ok=True)
parts=[bytearray()];records=[]
# Available tails after the normal, DMG roll and CGB roll scenery records.
fragment_banks=list(range(3,128))+list(range(130,155))+list(range(176,201))
fragment_limits=[3500]*125+[10048]*25+[3712]*25
def pack(data):
 limit=fragment_limits[len(parts)-1]
 if len(parts[-1])+len(data)>limit:parts.append(bytearray())
 bank=fragment_banks[len(parts)-1]
 offset=len(parts[-1]);parts[-1].extend(data)
 return '{'+str(bank)+',enhance_data_'+str(bank)+'+'+str(offset)+'}'
def array(name,data):return f'const uint8_t {name}[{len(data)}]={{\n'+''.join(','.join(map(str,data[i:i+32]))+',\n' for i in range(0,len(data),32))+'};\n'
def pixels(pitch,frame,damage=0):
 p=player_pixels(pitch,frame)
 if damage:
  wing=(12,10,14,11,13)[pitch]
  for x,y in ((7,wing+3),(8,wing+3),(9,wing+2),(13,15),(14,16),(20,14)):
   if p[y][x]:p[y][x]=3
 if damage==2:
  for y in range(17,23):
   for x in range(10,13):
    if p[y][x]:p[y][x]=3
  for x,y in ((23,16),(24,17),(15,12),(16,13)):
   if p[y][x]:p[y][x]=3
  p[22][10]=3;p[23][9]=3 if frame!=1 else 2
 return p
def art(model,frame,orientation,damage=0):
 if orientation<25:
  pose=orientation;pitch=(0,1,2,3,4)[pose//5];angle=(0,-18,-35,18,35)[pose%5]
 else:pitch=0;angle=-(orientation-25)*22.5
 raw=pixels(pitch,frame,damage)
 if model and orientation>=25:
  normal=monochrome_keyline(raw)
  return bytes(flattened(split(rotated(decode(normal,32,24),angle))))
 p=rotated(raw,angle)
 data=bytes(flattened(split(p)))
 return bytes(monochrome_keyline(decode(data,32,24))) if model else data
extra=b''.join(art(model,frame,pose) for frame in range(3) for model in range(2) for pose in range(15,25))
labels=[[sprite_colors(rotated(player_materials(player_pixels(pitch,frame)),angle)) for pitch in (3,4) for angle in (0,-18,-35,18,35)] for frame in range(3)]
(ROOT/'src/aircraft_extra_colors.h').write_text('/* Generated intermediate pitch material IDs. */\n'+color_array('extra_player_colors',labels))
for damage in (1,2):
 for model in range(2):
  for frame in range(3):
   for pose in range(41):
    a,b=art(model,frame,pose),art(model,frame,pose,damage)
    mask=sum(1<<tile for tile in range(12) if a[tile*16:(tile+1)*16]!=b[tile*16:(tile+1)*16])
    assert mask
    records.append(pack(mask.to_bytes(2,'little')+b''.join(b[t*16:(t+1)*16] for t in range(12) if mask&(1<<t))))
styles=[]
for style in (1,2):
 for model in (0,1):
  for orientation in range(21):
   angle=-degrees(atan((0,-1,-3,1,3)[orientation]/2)) if orientation<5 else (orientation-5)*22.5
   styles.append(pack(bytes(pillar_frame(model,angle,style))))

enhancement_banks=len(parts)
player_motion=[pack(art(model,frame,pose,damage))
               for damage in range(3) for model in range(2)
               for frame in (3,4) for pose in range(41)]
def tile_mask(a,b):
 return sum(1<<(i//16) for i in range(0,len(a),16) if a[i:i+16]!=b[i:i+16])

player_tile_deltas=bytearray()
for damage in range(3):
 for pose in range(41):
  frames=[art(1,frame,pose,damage) for frame in range(5)]
  for a,b in combinations(frames,2):
   player_tile_deltas.extend(tile_mask(a,b).to_bytes(2,'little'))
motion_colors=[]
for frame in (3,4):
 colors=[]
 for pitch in range(5):
  for angle in (0,-18,-35,18,35):
   colors.extend(sprite_colors(rotated(player_materials(player_pixels(pitch,frame)),angle)))
 for step in range(16):
  colors.extend(sprite_colors(rotated(player_materials(player_pixels(0,frame)),-step*22.5)))
 motion_colors.extend(colors)

enemy_motion=[]
def enemy_tiles(pixels,width,step):
 height=8 if width==8 else 16
 # Rotation returns digit strings. The monochrome outline needs numeric pixels.
 pixels=[[int(v) for v in row] for row in pixels]
 mono=([[1 if v in (1,2) else v for v in row] for row in pixels]
       if width==8 else decode(monochrome_keyline(pixels),width,height))
 if step is not None:
  pixels=rotated(pixels,step*22.5)
  mono=rotated(mono,step*22.5)
 return tuple(bytes(flattened(split(p))) for p in (pixels,mono))

for step in (None,*range(16)):
 for family in range(len(FAMILIES)):
  color_art=bytearray();mono_art=bytearray();colors=bytearray();deltas=bytearray()
  for front in (False,True):
   for width in (24,16,8):
    for bank in (0,-30,30):
     pixels=enemy_pixels(family,width,front,2)
     labels=rotated(enemy_materials(pixels,front),bank)
     poses=[enemy_tiles(rotated(enemy_pixels(family,width,front,frame),bank),width,step) for frame in (0,1)]
     poses.append(enemy_tiles(rotated(pixels,bank),width,step))
     color_art.extend(poses[2][0]);mono_art.extend(poses[2][1])
     for model in range(2):
      deltas.extend(tile_mask(a,b) for a,b in combinations((p[model] for p in poses),2))
     if step is not None:labels=rotated(labels,step*22.5)
     palettes=sprite_colors(labels,1)
     colors.extend(palettes+[1]*(6-len(palettes)))
  assert len(color_art)==len(mono_art)==1056 and len(colors)==108
  assert len(deltas)==108
  enemy_motion.append(pack(color_art+mono_art+colors+deltas))

for path in OUT.glob('*.c'):path.unlink()
for i,data in enumerate(parts):
 bank=fragment_banks[i];(OUT/f'data_{bank:03d}.c').write_text(f'#pragma bank {bank}\n#include <stdint.h>\n'+array(f'enhance_data_{bank}',data))
declarations=''.join(f'extern const uint8_t enhance_data_{bank}[];\n' for bank in fragment_banks[:len(parts)])
body='#pragma bank 252\n#include "aircraft.h"\n'+''.join(declarations.splitlines(keepends=True)[:enhancement_banks])+array('intermediate_player_art',extra)
body+='const AircraftSource player_damage_sources[492]={\n'+',\n'.join(records)+'\n};\n'
body+='const AircraftSource pillar_variant_sources[84]={\n'+',\n'.join(styles)+'\n};\n'
(ROOT/'src/enhancement_art.c').write_text(body)
(OUT/'aircraft_motion.c').write_text('#pragma bank 253\n#include "../aircraft.h"\n'+declarations
    +'const AircraftSource player_motion_sources[492]={\n'+',\n'.join(player_motion)+'\n};\n'
    +'const AircraftSource enemy_motion_sources[187]={\n'+',\n'.join(enemy_motion)+'\n};\n'
    +array('player_motion_colors',motion_colors)+array('player_tile_deltas',player_tile_deltas))
(ROOT/'src/enhancements.h').write_text('''#ifndef ENHANCEMENTS_H
#define ENHANCEMENTS_H
#include "aircraft.h"
extern const uint8_t intermediate_player_art[];
extern const AircraftSource player_damage_sources[492],pillar_variant_sources[84];
extern const AircraftSource player_motion_sources[492],enemy_motion_sources[187];
extern const uint8_t player_motion_colors[],player_tile_deltas[];
#endif
''')
(ROOT/'assets/enhancements.json').write_text(json.dumps(dict(player_poses=25,damage_levels=3,damage_records=len(records),pillar_styles=3,fragment_banks=fragment_banks[:len(parts)],fragment_bytes=sum(map(len,parts)),intermediate_art_bank=252,intermediate_art_bytes=len(extra),aircraft_motion_bank=253,player_animation_frames=5,enemy_animation_frames=3),indent=2)+'\n')
print(f'Generated five player frames, three enemy frames and three pillar styles; {sum(map(len,parts))} bytes across {len(parts)} bank tails')

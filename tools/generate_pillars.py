"""Five native pillar scales, pre-rotated for normal banks and complete rolls."""
from pathlib import Path
from math import atan,degrees
from generate_assets import polygon,rotated,split,flattened,monochrome_keyline,decode
ROOT=Path(__file__).resolve().parents[1]
SIZES=((8,8),(16,16),(16,24),(24,24),(24,32))

def picture(w,h,style=0):
 p=[[0]*w for _ in range(h)];cx=w//2
 if style==1:
  polygon(p,[(2,2),(w-3,2),(w-2,h-2),(1,h-2)],2)
  polygon(p,[(3,3),(cx,3),(cx-2,h-3),(2,h-3)],1)
  for y in range(6,h-2,7):
   for x in range(2,w-2):
    if p[y][x]:p[y][x]=3
  return p
 if style==2:
  polygon(p,[(2,h-2),(cx-3,1),(cx-1,0),(cx+1,h//3),(cx+3,3),(w-2,h-2)],2)
  polygon(p,[(3,h-3),(cx-2,4),(cx-1,h-4)],1)
  return p
 polygon(p,[(cx-2,0),(cx+1,1),(cx+3,h//5),(w-3,h-2),(2,h-2),(cx-3,h//5)],2)
 polygon(p,[(cx-2,2),(cx,3),(cx-1,h-4),(4,h-3)],1)
 for y in range(5,h-3,7):
  for x in range(w):
   if p[y][x]==2:p[y][x]=3
 return p

def frame(model,angle,style=0):
 result=[]
 for w,h in reversed(SIZES):
  pixels=rotated(picture(w,h,style),angle)
  result+=monochrome_keyline(decode(flattened(split(pixels)),w,h)) if model else flattened(split(pixels))
 assert len(result)==512
 return result

def array(name,data):return f'const uint8_t {name}[{len(data)}] = {{\n'+''.join(','.join(map(str,data[i:i+32]))+',\n' for i in range(0,len(data),32))+'};\n'
normal=[v for model in (0,1) for bank in (0,-1,-3,1,3) for v in frame(model,-degrees(atan(bank/2)))]
roll=[v for model in (0,1) for step in range(16) for v in frame(model,step*22.5)]
(ROOT/'src/pillar_art.c').write_text('#pragma bank 254\n#include <stdint.h>\n'+array('pillar_art',normal))
(ROOT/'src/pillar_roll_art.c').write_text('#pragma bank 255\n#include <stdint.h>\n'+array('pillar_roll_art',roll))
print(f'Pillars: {len(normal)} normal bytes + {len(roll)} rolled bytes, 32 shared VRAM tiles, no per-frame uploads')

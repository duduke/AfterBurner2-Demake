"""Native-pixel carrier-deck homecoming illustration; font stays resident."""
from pathlib import Path
import re
from generate_stages import polygon,rect,ellipse,encode
ROOT=Path(__file__).resolve().parents[1];p=[[0]*160 for _ in range(144)]
# An evening sea and carrier deck leave upper/lower bands free for debrief text.
for y in range(48,113):rect(p,0,y,160,y+1,1 if y<65 else 2)
ellipse(p,132,56,11,8,3)
for y in (68,75,83,108):rect(p,0,y,160,y+1,1)
polygon(p,[(2,85),(145,79),(159,108),(15,113)],3)
polygon(p,[(6,86),(142,82),(153,106),(18,109)],2)
rect(p,13,93,146,94,3);rect(p,20,103,151,104,3)
rect(p,119,65,141,84,3);rect(p,124,59,138,67,2);rect(p,132,48,134,60,3);rect(p,125,49,142,51,3)
# A parked Tomcat uses the same recognizable rear silhouette as gameplay.
text=(ROOT/'src/assets.c').read_text();data=bytes(int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',text.split('const uint8_t player_poses')[1].split('};')[0]))[:192]
for y in range(24):
 for x in range(32):
  at=((y//8)*4+x//8)*16+(y&7)*2;v=((data[at]>>(7-x%8))&1)|(((data[at+1]>>(7-x%8))&1)<<1)
  if v:rect(p,48+x*2,63+y*2,50+x*2,65+y*2,3 if v==3 else 1 if v==1 else 2)
for x in (27,39,120,132):
 ellipse(p,x,93,1,1,3);rect(p,x-1,95,x+2,100,1);rect(p,x-2,97,x+3,98,3);rect(p,x-1,100,x,103,3);rect(p,x+1,100,x+2,103,3)
pool=[];lookup={};maps=[]
for by in range(18):
 for bx in range(20):
  t=encode([row[bx*8:bx*8+8] for row in p[by*8:by*8+8]])
  if t not in lookup:lookup[t]=len(pool);pool.append(t)
  maps.append(lookup[t])
assert len(pool)<218
def array(name,values):return 'const uint8_t '+name+'[]={\n'+''.join(','.join(map(str,values[i:i+32]))+',\n' for i in range(0,len(values),32))+'};\n'
(ROOT/'src/ending_art.c').write_text('#pragma bank 175\n#include <stdint.h>\n'+array('ending_tiles',[v for t in pool for v in t])+array('ending_map',maps)+f'const uint8_t ending_tile_count={len(pool)};\n')
print('Ending illustration:',len(pool),'tiles')

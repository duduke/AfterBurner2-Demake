"""Original console-style title art, drawn directly in native Game Boy pixels."""
from pathlib import Path
from collections import Counter
try:
 from PIL import Image
except ImportError:
 Image=None
import ast
from generate_stages import polygon,rect,ellipse,encode
ROOT=Path(__file__).resolve().parents[1]
# Read the static font without executing the full aircraft asset generator.
font_tree=ast.parse((ROOT/'tools/generate_assets.py').read_text())
FONT=ast.literal_eval(next(n.value for n in font_tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FONT' for t in n.targets)))
p=[[0]*160 for _ in range(144)]
def ink(c,m):return c|(m<<2)
def box(x0,y0,x1,y1,c,m):rect(p,x0,y0,x1,y1,ink(c,m))
def poly(points,c,m):polygon(p,points,ink(c,m))
# Sunset sky, speed streaks and a low ocean horizon leave the logo legible.
for y in range(49,120):
 for x in range(160):p[y][x]=ink(1 if y<64 else 2,1 if y<64 else 2)
ellipse(p,24,56,12,7,ink(2,6))
for y in (55,59):box(10,y,39,y+1,1,1)
for y,x,w in ((70,0,65),(76,5,36),(83,4,48),(90,118,40),(101,12,28),(108,85,66)):
 box(x,y,x+w,y+1,1,2)
# Aircraft carrier: long deck, island, mast, parked deck aircraft and a wake.
poly([(1,94),(75,94),(67,106),(14,107),(4,102)],3,5)
poly([(0,91),(73,91),(78,94),(3,96)],2,5)
box(46,81,58,91,2,5);box(49,76,57,83,2,5);box(53,68,55,77,3,5);box(48,69,61,71,2,5)
box(49,79,56,81,1,5);box(6,110,76,111,1,2)
for x in (17,30,64):box(x,89,x+7,90,1,5);box(x+3,87,x+4,92,1,5)
# Unambiguous rear-view F-14: broad swept wings, two canted vertical fins,
# separate engine nacelles and two large circular afterburner nozzles.
def pair(points,color,material=4):
 poly(points,color,material);poly([(192-x,y) for x,y in points],color,material)
pair([(87,78),(73,80),(44,93),(40,98),(64,95),(80,89),(90,86)],3)
pair([(85,80),(73,82),(49,93),(65,92),(81,87)],2)
pair([(82,98),(62,104),(58,108),(72,108),(87,103)],3)
pair([(80,100),(65,105),(73,106),(84,103)],2)
poly([(96,57),(100,62),(106,76),(115,96),(112,103),(102,107),(90,107),(80,103),(77,96),(86,76),(92,62)],3,4)
poly([(96,60),(99,64),(104,78),(110,95),(109,101),(101,104),(91,104),(83,101),(82,95),(88,78),(93,64)],2,4)
poly([(94,65),(98,65),(101,76),(99,81),(93,81),(91,76)],3,4)
poly([(94,67),(97,67),(99,75),(97,78),(94,77),(93,73)],1,4)
box(94,67,96,70,2,4);box(95,83,97,97,3,4)
pair([(80,82),(90,81),(92,98),(90,105),(78,104),(76,96)],3)
pair([(80,84),(87,83),(89,97),(87,101),(80,100),(79,94)],2)
# Tall separated fins have clear daylight between their tips and the spine.
pair([(73,60),(77,61),(86,88),(83,93),(78,88)],3)
pair([(75,64),(77,66),(83,86),(81,88),(78,80)],2)
for cx in (84,108):
 ellipse(p,cx,102,7,6,ink(3,4));ellipse(p,cx,102,5,4,ink(1,4))
 ellipse(p,cx,103,3,3,ink(2,6));box(cx-1,102,cx+1,108,1,6)
 poly([(cx-3,107),(cx+3,107),(cx+1,111),(cx-1,111)],2,6)
for x,y in ((55,94),(59,93),(130,93),(134,94),(70,86),(121,86)):
 box(x,y,x+2,y+1,1,4)
# Native italic block logo with a warm vertical gradient and offset shadow.
def word(text,x,y,scale=3):
 for i,ch in enumerate(text):
  for yy,row in enumerate(FONT[ch]):
   for xx,v in enumerate(row):
    if v=='1':
     sx=x+i*6*scale+xx*scale+(6-yy)//2
     box(sx+2,y+yy*scale+2,sx+scale+2,y+(yy+1)*scale+2,1,0)
 for i,ch in enumerate(text):
  for yy,row in enumerate(FONT[ch]):
   for xx,v in enumerate(row):
    if v=='1':
     sx=x+i*6*scale+xx*scale+(6-yy)//2
     box(sx,y+yy*scale,sx+scale,y+(yy+1)*scale,1 if yy<2 else 2 if yy<5 else 3,6)
word('AFTER',28,3);word('BURNER',6,27);word('II',121,27)
box(10,51,144,52,2,6);box(17,53,138,54,3,6)
# Palette-aware CGB edge tiles remap atmosphere/water into the aircraft
# palette's background color. Separate DMG patterns preserve global shades.
dmg_pixels=[[v&3 for v in row] for row in p]
cgb_pixels=[[v&3 for v in row] for row in p];attrs=[]
for by in range(18):
 for bx in range(20):
  pixels=[row[bx*8:bx*8+8] for row in p[by*8:by*8+8]]
  votes=Counter(v>>2 for row in pixels for v in row if v&3)
  if votes[4]:material=3 if by<8 else 4
  elif votes[5]:material=5
  elif votes[6] and by>=9:material=7
  elif votes[6] and by>=6:material=1
  else:material=votes.most_common(1)[0][0] if votes else 0
  attrs.append(material)
  if material in (3,4,5,7):
   for yy,row in enumerate(pixels):
    for xx,v in enumerate(row):
     if v>>2 in (1,2):
      cgb_pixels[by*8+yy][bx*8+xx]=2 if material in (3,4) and v>>2==2 and v&3==1 else 1 if v>>2==2 and v&3==1 else 0

def tiles(pixels):
 pool=[];lookup={};maps=[]
 for by in range(18):
  for bx in range(20):
   t=encode([row[bx*8:bx*8+8] for row in pixels[by*8:by*8+8]])
   if t not in lookup:lookup[t]=len(pool);pool.append(t)
   maps.append(lookup[t])
 assert len(pool)<=218,f'Title needs {len(pool)} tiles; leave the compact font resident'
 return pool,maps
pool,maps=tiles(cgb_pixels);dmg_pool,dmg_map=tiles(dmg_pixels)
colors=[[(1,2,6),(12,6,10),(23,13,7),(31,31,27)],[(1,2,6),(12,8,16),(31,22,3),(28,6,2)],
        [(1,2,6),(23,26,28),(3,10,19),(1,5,12)],[(12,8,16),(5,12,21),(22,26,30),(2,5,10)],
        [(3,10,19),(5,12,21),(22,26,30),(2,5,10)],[(3,10,19),(27,29,26),(16,20,23),(5,9,13)],
        [(1,2,6),(31,31,26),(31,22,3),(28,6,2)],
        [(3,10,19),(31,31,26),(31,22,3),(28,6,2)]]
def array(name,data):return 'const uint8_t '+name+'[] = {\n'+''.join(','.join(str(x) for x in data[i:i+32])+',\n' for i in range(0,len(data),32))+'};\n'
text='#pragma bank 202\n#include <gb/cgb.h>\n'+array('intro_tiles',[v for t in pool for v in t])+array('intro_map',maps)+array('intro_attrs',attrs)+array('intro_dmg_tiles',[v for t in dmg_pool for v in t])+array('intro_dmg_map',dmg_map)
text+=f'const uint8_t intro_tile_count={len(pool)},intro_dmg_tile_count={len(dmg_pool)};\nconst palette_color_t intro_palettes[32]={{'+','.join(str(r|(g<<5)|(b<<10)) for pal in colors for r,g,b in pal)+'};\n'
(ROOT/'src/intro_art.c').write_text(text)
# Preview the actual per-tile material choice, including palette constraints.
for mode in (('cgb','dmg') if Image else ()):
 image=Image.new('RGB',(160,144))
 for y,row in enumerate(p):
  for x,v in enumerate(row):
   c=cgb_pixels[y][x] if mode=='cgb' else v&3;rgb=tuple(round(a*255/31) for a in colors[attrs[(y//8)*20+x//8]][c]) if mode=='cgb' else [(16,24,16),(70,86,66),(155,173,136),(226,239,208)][c]
   image.putpixel((x,y),rgb)
 (ROOT/'build').mkdir(exist_ok=True);image.resize((640,576),Image.Resampling.NEAREST).save(ROOT/f'build/{mode}-intro-art.png')
print(f'Original title art: {len(pool)} CGB / {len(dmg_pool)} DMG resident background tiles; no OAM sprites')

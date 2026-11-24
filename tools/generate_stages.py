"""Generate 23 bankable Game Boy environments, post-launch ocean and intro.

All angles share resident atlases: 218 DMG tiles, plus 256 CGB bank-1 tiles.
No external art, floating point at runtime, or framebuffers are needed by the ROM.
"""
from pathlib import Path
from collections import Counter
import json
from math import cos,sin,pi
from graphics_layout import FONT_BASE,CGB_ROLL_BANK
from scenery_colors import palettes,material_vote
from canyon_geometry import section,blocked

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'src/stages'
STAGES=[
 ('CARRIER LAUNCH','carrier',((22,29,31),(31,31,31),(2,13,25),(7,10,14))),
 ('PALM COAST','coast',((20,29,31),(31,31,29),(3,16,26),(3,15,5))),
 ('COASTAL LANDING','runway',((22,29,31),(31,31,29),(9,23,7),(6,8,10))),
 ('DENSE FOREST','forest',((18,27,29),(29,31,25),(3,13,5),(1,6,3))),
 ('GOLDEN SUNRISE','sunrise',((31,28,6),(31,31,22),(17,10,16),(9,5,12))),
 ('DESERT BADLANDS','desert',((30,26,17),(31,30,23),(25,17,7),(14,7,3))),
 ('DRY PLAINS','plains',((16,26,31),(31,31,29),(22,19,9),(12,12,5))),
 ('CANYON RUN','canyon',((17,26,31),(30,23,13),(21,13,6),(11,5,3))),
 ('VOLCANIC FIELDS','volcano',((22,12,11),(31,24,4),(25,3,2),(6,3,4))),
 ('EVENING PEAKS','mountains',((31,17,5),(31,28,17),(16,10,16),(8,6,12))),
 ('TWILIGHT REFUEL','refuel',((16,10,25),(29,23,31),(8,7,18),(2,3,9))),
 ('GOLDEN HORIZON','cloudsea',((19,25,31),(31,30,18),(22,18,10),(13,12,17))),
 ('STORM FRONT','storm',((18,19,21),(12,14,17),(7,9,13),(3,4,7))),
 ('MIDNIGHT FLIGHT','night',((1,2,9),(19,22,31),(4,6,15),(10,12,22))),
 ('RED DAWN','dawn',((31,3,5),(31,27,13),(16,5,11),(5,3,9))),
 ('ROCK PILLARS','pillars',((21,25,28),(31,25,15),(22,14,7),(11,6,4))),
 ('ARCTIC TUNDRA','snow',((22,27,30),(31,31,31),(15,23,28),(8,14,20))),
 ('ARCTIC PEAKS','icepeaks',((19,22,25),(31,31,31),(14,19,24),(7,11,17))),
 ('DAWN REFUEL','refuel',((28,22,27),(31,30,24),(14,18,25),(4,7,14))),
 ('BLUE SKY PEAKS','mountains',((12,25,31),(31,31,31),(14,21,23),(5,10,16))),
 ('SUNSET FLIGHT','sunset',((31,13,3),(31,29,13),(18,8,13),(7,4,10))),
 ('FINAL STRONGHOLD','stronghold',((3,3,12),(22,23,29),(9,9,19),(1,2,5))),
 ('CARRIER LANDING','carrier',((23,26,30),(31,30,27),(3,12,22),(7,9,12))),
 ('OPEN OCEAN','ocean',((22,29,31),(31,31,31),(2,13,25),(7,10,14))),
 ('CARRIER OPERATIONS','intro',((22,29,31),(31,31,31),(2,13,25),(7,10,14))),
]
W,H=256,288

def polygon(p,points,color):
 for y in range(max(0,min(y for x,y in points)),min(H,max(y for x,y in points)+1)):
  hits=[]
  for (x0,y0),(x1,y1) in zip(points,points[1:]+points[:1]):
   if min(y0,y1)<=y<max(y0,y1):hits.append(x0+(y-y0)*(x1-x0)/(y1-y0))
  hits.sort()
  for l,r in zip(hits[::2],hits[1::2]):
   for x in range(max(0,int(l)),min(W,int(r)+1)):p[y][x]=color

def rect(p,x0,y0,x1,y1,color):
 for y in range(max(0,y0),min(H,y1)):
  for x in range(max(0,x0),min(W,x1)):p[y][x]=color

def ellipse(p,cx,cy,rx,ry,color):
 for y in range(max(0,cy-ry),min(H,cy+ry+1)):
  for x in range(max(0,cx-rx),min(W,cx+rx+1)):
   if (x-cx)**2*ry*ry+(y-cy)**2*rx*rx<=rx*rx*ry*ry:p[y][x]=color

def world(index,phase,detail=True,materials=False,*,texture_offset=None):
 name,kind,palette=STAGES[index]
 offset=phase*4 if texture_offset is None else texture_offset
 ink=lambda color,material: color|(material<<2) if materials else color
 p=[[ink(0,1)]*W for _ in range(H)]
 for y in range(60,H):
  for x in range(W):
   d=y-62;u=x%16;v=(y+offset)%16
   c=1 if y<62 else 2
   if kind in ('carrier','intro','ocean','coast','cloudsea','refuel','night','sunset','sunrise','dawn'):
    if v==0 and u<8:c=1
   elif kind in ('forest','plains'):
    if ((x//4+(y+offset)//4)&3)==0:c=3
   elif kind in ('snow','icepeaks'):
    c=1 if v>1 else 2
    if v==0 and u<4:c=3
   elif kind=='volcano':
    if (u+v//2)%16==0:c=1
    elif v==0 and u>8:c=3
   elif kind in ('desert','canyon','pillars'):
    if v==0 and u<8:c=3
    elif v==8 and u>12:c=1
   elif v==0 and u<8:c=3
   material=6 if kind in ('volcano','snow','icepeaks') else 2 if kind in ('carrier','intro','ocean','coast','cloudsea','refuel','night','sunset','sunrise','dawn') else 3
   p[y][x]=ink(c if detail or y<62 else (1 if kind in ('snow','icepeaks') else 2),material)
 # Clouds are world-space objects, so they pitch and counter-roll with the scene.
 for cx,cy,rx in ((32,20,18),(118,32,22),(215,13,24)):
  ellipse(p,cx,cy,rx,3,ink(1,1));ellipse(p,cx-6,cy-3,rx//2,5,ink(1,1));ellipse(p,cx+5,cy-4,rx//3,6,ink(1,1))
 if kind in ('storm','cloudsea','stronghold'):
  for cx in range(0,W,32):ellipse(p,cx,45+(cx//32%2)*5,25,8,ink(1,1))
 if kind in ('night','stronghold') or index==10:
  for x,y in ((10,7),(56,11),(84,3),(148,15),(175,6),(239,28),(64,37)):
   rect(p,x,y,x+1,y+1,ink(1,1))
 if kind in ('sunrise','sunset','dawn'):
  ellipse(p,152,40,13,13,ink(1,6))
 # Low distant ridges and island chains add depth without introducing another
 # moving layer or any runtime drawing. They rotate with the resident maps.
 if detail and kind in ('ocean','coast','plains','forest','snow','cloudsea'):
  for x,width,top in ((14,38,57),(106,51,54),(204,35,58)):
   polygon(p,[(x,64),(x+width//3,top),(x+width//2,top+3),(x+width,64)],ink(3,4 if kind not in ('forest','coast') else 3))
 # Horizon silhouettes.
 if kind in ('mountains','icepeaks','sunrise','sunset','dawn','desert','plains'):
  for x in range(-32,W,48):
   top=31 if kind in ('mountains','icepeaks') else 45 if kind=='desert' else 52
   if kind=='desert':polygon(p,[(x,68),(x+8,55),(x+8,top),(x+29,top),(x+29,55),(x+48,68)],ink(3,4))
   else:polygon(p,[(x,68),(x+21,top),(x+30,top+9),(x+48,68)],ink(3,4))
   if kind=='icepeaks':polygon(p,[(x+12,top+15),(x+21,top),(x+30,top+9),(x+25,top+12),(x+22,top+8)],ink(1,4))
 if kind in ('coast','forest'):
  rect(p,0,64,W,71,ink(3,3))
  for x in range(8,W,24):
   if kind=='coast':
    rect(p,x,53,x+2,68,ink(3,3))
    polygon(p,[(x-9,55),(x,49),(x+10,54),(x+1,52),(x+7,58),(x+1,54),(x-6,59)],ink(3,3))
   else:
    polygon(p,[(x-10,66),(x,44),(x+10,66)],ink(3,3))
    polygon(p,[(x-7,59),(x,46),(x+7,59)],ink(2,3))
 if kind=='runway':
  polygon(p,[(76,62),(84,62),(158,255),(2,255)],ink(3,5))
  for y in range(63,H):
   half=max(1,(y-62)//20)
   if (y+phase*4)%16<8:rect(p,80-half,y,81+half,y+1,ink(1,5))
   if (y+phase*4)%32<2:
    edge=4+(y-62)*76//193
    rect(p,80-edge,y,82-edge,y+1,ink(1,5));rect(p,79+edge,y,81+edge,y+1,ink(1,5))
 if kind in ('canyon','pillars'):
  # Open sky above a finite cliff rim. Art and gameplay share these exact
  # world-space spans, including the second run's isolated rock columns.
  for y in range(48,H):
   left,right,a,b=section(index,y)
   for x in range(W):
    if blocked(index,x,y):
     edge=x in (left-1,right+1,a,b)
     # Reciprocal depth makes rock bands accelerate toward the camera.
     flow=(3072//max(12,y-44)-offset)&15
     color=1 if edge else 2 if detail and flow<3 else 3
     if detail and x%29==0 and flow<10:color=1
     p[y][x]=ink(color,4)
 if kind=='volcano':
  for x in range(4,W,56):
   polygon(p,[(x-16,70),(x,44),(x+7,44),(x+26,70)],ink(3,6))
   polygon(p,[(x,44),(x+6,44),(x+10,53),(x+5,52),(x+3,61),(x,56)],ink(1,6))
 if kind=='stronghold':
  for x,h in ((55,14),(69,23),(82,31),(96,21),(108,14)):
   rect(p,x,73-h,x+10,76,ink(3,5))
   for y in range(76-h,70,5):rect(p,x+3,y,x+5,y+2,ink(1,5))
  rect(p,42,73,130,79,ink(3,5))
 if kind=='carrier' and index==0:
  # Forward launch: the bow/centerline move BELOW the jet and exit the bottom.
  # Never shrink a carrier toward the horizon; that reads as flying away from it.
  top=64+phase*32
  polygon(p,[(51,top+4),(107,top+4),(147,top+24),(160,top+184),(-2,top+184),(12,top+28)],ink(1,5))
  polygon(p,[(56,top),(104,top),(142,top+22),(155,top+172),(4,top+172),(18,top+30)],ink(3,5))
  # Angled launch tracks, deck edge lines and a starboard island / radar mast.
  for y in range(top+7,min(H,top+171)):
   if (y-top)%16<8:rect(p,79,y,82,y+1,ink(1,5))
   rect(p,62,y,63,y+1,ink(1,5))
   if y<top+95:rect(p,88,y,89,y+1,ink(1,5))
  island=top+30
  rect(p,112,island-9,135,island+26,ink(3,5))
  rect(p,117,island-17,132,island-5,ink(3,5))
  rect(p,124,island-32,126,island-17,ink(3,5))
  rect(p,118,island-31,133,island-29,ink(3,5))
  rect(p,119,island-13,130,island-10,ink(1,5))
  rect(p,115,island+2,132,island+4,ink(1,5))
  # Parked aircraft along the port edge make the naval flight deck recognizable.
  for x,y in ((35,top+46),(30,top+74)):
   rect(p,x,y-3,x+2,y+4,ink(1,5));rect(p,x-5,y,x+7,y+2,ink(1,5))
 elif kind=='carrier':
  # Final approach remains a carrier ahead, growing toward the player.
  step=3-phase
  bottom=(184,132,101,80)[step];half=(94,66,40,21)[step]
  polygon(p,[(75,62),(85,62),(80+half,bottom),(80-half,bottom)],ink(3,5))
  for y in range(65,bottom):
   centerwidth=max(1,(y-62)//40)
   if y%12<6:rect(p,80-centerwidth,y,81+centerwidth,y+1,ink(1,5))
   if y%24<2:
    width=5+(half-5)*(y-62)//max(1,bottom-62)
    rect(p,81-width,y,83-width,y+1,ink(1,5));rect(p,78+width,y,80+width,y+1,ink(1,5))
  island_y=70+(bottom-70)//3
  rect(p,87,island_y-9,92,island_y+4,ink(3,5));rect(p,88,island_y-13,90,island_y-9,ink(3,5))
 if kind=='intro':
  # Side-profile carrier: flat flight deck, angled bow, island and radar mast.
  polygon(p,[(12,83),(146,83),(136,101),(32,105),(18,97)],ink(3,5))
  rect(p,10,80,150,84,ink(3,5));rect(p,15,81,145,82,ink(1,5))
  rect(p,121,66,139,80,ink(3,5));rect(p,126,60,137,69,ink(3,5))
  rect(p,133,50,135,61,ink(3,5));rect(p,126,51,143,53,ink(3,5))
  rect(p,124,69,136,71,ink(1,5));rect(p,128,63,134,65,ink(1,5))
  for x in (61,79,97):
   rect(p,x,77,x+7,79,ink(1,5));rect(p,x+3,75,x+4,80,ink(1,5))
  rect(p,24,107,143,109,ink(1,5));rect(p,38,112,123,113,ink(1,5))
 if kind=='refuel':
  cy=30+phase*3;half=10+phase*2
  polygon(p,[(80,cy-3),(83,cy),(80+half,cy+3),(80+half,cy+5),(82,cy+3),(81,cy+8),(79,cy+8),(78,cy+3),(80-half,cy+5),(80-half,cy+3),(77,cy)],ink(3,5))
  rect(p,79,cy-5,81,cy+8,ink(3,5))
  if phase>=1:
   rect(p,80,cy+8,81,cy+24,ink(3,5))
   polygon(p,[(78,cy+24),(82,cy+24),(80,cy+27)],ink(3,5))
 if detail:
  # Material-specific horizon details keep the main flight corridor uncluttered.
  if kind in ('mountains','icepeaks','sunrise','sunset','dawn'):
   for x in range(-32,W,48):
    top=31 if kind in ('mountains','icepeaks') else 52
    polygon(p,[(x+21,top+2),(x+22,top+11),(x+35,top+24),(x+27,top+17)],ink(2,4))
    if kind in ('mountains','icepeaks'):
     polygon(p,[(x+17,top+6),(x+21,top),(x+26,top+6),(x+22,top+5),(x+20,top+8)],ink(1,4))
  if kind=='coast':
   for x in range(0,W,24):
    polygon(p,[(x,70),(x+9,68),(x+24,71),(x+24,73),(x+8,71)],ink(1,3))
   for x in range(8,W,24):rect(p,x,57,x+1,66,ink(2,3))
  if kind=='forest':
   for x in range(8,W,24):
    polygon(p,[(x-5,61),(x-1,52),(x,61)],ink(1,3))
    rect(p,x,65,x+2,70,ink(2,3))
  if kind=='desert':
   for x in range(-32,W,48):
    rect(p,x+12,49,x+26,50,ink(1,4));rect(p,x+10,55,x+35,56,ink(2,4))
  if kind=='stronghold':
   for x,h in ((55,14),(69,23),(82,31),(96,21),(108,14)):
    rect(p,x+4,68-h,x+5,73-h,ink(1,5))
    rect(p,x+1,74-h,x+9,75-h,ink(2,5))
  if kind=='volcano':
   for x in range(4,W,56):
    ellipse(p,x+4,39,4,3,ink(3,4));ellipse(p,x+1,34,5,3,ink(3,4))
  if kind in ('carrier','runway'):
   # Deck/runway lights and arrestor cross-lines follow the scripted approach.
   if kind=='carrier' and index==0:
    top=64+phase*32
    for y in range(top+37,min(H,top+166),32):
     rect(p,24,y,55,y+1,ink(1,5));rect(p,100,y,138,y+1,ink(1,5))
 if detail:
  # Distinct landmarks use existing material palettes and resident tile slots.
  if kind=='coast':
   rect(p,135,44,141,68,ink(1,5));rect(p,134,43,142,46,ink(3,5))
   rect(p,136,38,140,43,ink(1,5));polygon(p,[(133,38),(138,34),(143,38)],ink(3,5))
   rect(p,135,52,141,55,ink(3,5));rect(p,136,40,140,42,ink(1,6))
  if kind=='forest':
   polygon(p,[(78,68),(83,68),(101,112),(95,112),(86,88)],ink(2,2))
   polygon(p,[(79,69),(81,69),(96,110),(95,110)],ink(1,2))
  if kind in ('desert','plains'):
   if kind=='desert':
    polygon(p,[(111,66),(115,48),(119,43),(134,43),(139,48),(143,66)],ink(3,4))
    polygon(p,[(120,66),(121,51),(125,48),(130,50),(133,66)],ink(0,1))
    rect(p,119,45,133,47,ink(1,4))
   else:
    rect(p,126,41,128,67,ink(3,5));rect(p,116,44,139,46,ink(3,5))
    polygon(p,[(117,40),(127,36),(137,40),(127,44)],ink(1,5))
  if kind in ('ocean','sunset','night'):
   polygon(p,[(113,60),(144,60),(139,65),(119,65)],ink(3,5))
   rect(p,129,55,137,60,ink(3,5));rect(p,132,49,133,56,ink(3,5))
   rect(p,130,57,135,58,ink(1,5))
  if kind in ('snow','icepeaks'):
   rect(p,113,57,139,66,ink(3,5));polygon(p,[(110,57),(119,49),(135,49),(142,57)],ink(1,6))
   for xx in (117,124,131):rect(p,xx,60,xx+3,63,ink(1,5))
   rect(p,145,45,146,66,ink(3,5));ellipse(p,145,45,4,2,ink(1,5))
  if kind=='runway':
   rect(p,118,43,120,68,ink(3,5));rect(p,120,44,134,48,ink(1,6))
   rect(p,125,44,128,48,ink(3,6))
  if kind=='stronghold':
   rect(p,30,54,32,75,ink(3,5));ellipse(p,31,52,8,3,ink(1,5))
   rect(p,112,64,139,66,ink(1,5))
  if kind in ('refuel','cloudsea'):
   for xx in (24,132):
    polygon(p,[(xx,37),(xx+2,41),(xx+9,43),(xx+2,44),(xx,47),(xx-2,44),(xx-9,43),(xx-2,41)],ink(3,5))
  if kind=='storm':
   polygon(p,[(128,26),(122,40),(126,40),(119,53),(131,36),(127,36),(133,26)],ink(1,1))
 return p

def encode(pixels):
 result=[]
 for row in pixels:
  result += [sum((v&1)<<(7-x) for x,v in enumerate(row)),sum(((v>>1)&1)<<(7-x) for x,v in enumerate(row))]
 return tuple(result)

def build_maps(worlds,bank,frames,materials=False):
 pool=[];lookup={};maps=[];material_maps=[]
 for phase in range(8 if frames==8 else 4):
  tilemap=[];tags=[];p=worlds[phase if frames>=4 else (phase//2)*2 if frames==2 else 0]
  for by in range(18):
   for bx in range(20):
    pixels=[]
    for yy in range(8):
     row=[]
     for xx in range(8):
      x,y=bx*8+xx,by*8+yy;v=y+bank*(x-80)//2;u=(x-bank*(y-64)//2)%W
      row.append(p[v][u] if 0<=v<H else 0)
     pixels.append(row)
    if materials:tags.append(material_vote(pixels))
    data=encode(pixels)
    if data not in lookup:lookup[data]=len(pool);pool.append(data)
    tilemap.append(lookup[data])
  maps.append(tilemap);material_maps.append(tags)
 return (pool,maps,material_maps) if materials else (pool,maps)

def map_spans(maps):
 return [[(min(changed),max(changed)-min(changed)+1) if (changed:=[x for x in range(20) if m[y*20+x]!=maps[(i-1)%len(maps)][y*20+x]]) else (0,0) for y in range(18)] for i,m in enumerate(maps)]

def build_roll_maps(p,materials=False):
 pool=[];lookup={};maps=[];material_maps=[]
 for step in range(16):
  c=cos(step*pi/8);s=sin(step*pi/8);tilemap=[];tags=[]
  for by in range(18):
   for bx in range(20):
    pixels=[]
    for yy in range(8):
     row=[]
     for xx in range(8):
      x=bx*8+xx-80;y=by*8+yy-64
      u=round(80+c*x+s*y)%W;v=round(64-s*x+c*y)
      row.append(p[v][u] if 0<=v<H else 0)
     pixels.append(row)
    if materials:tags.append(material_vote(pixels))
    t=encode(pixels)
    if t not in lookup:lookup[t]=len(pool);pool.append(t)
    tilemap.append(lookup[t])
  maps.append(tilemap);material_maps.append(tags)
 return (pool,maps,material_maps) if materials else (pool,maps)

def select_atlas(seed,frequency,limit):
 atlas=list(seed);remaining=[t for t in frequency if t not in atlas]
 planes=lambda t:(int.from_bytes(bytes(t[::2]),'little'),int.from_bytes(bytes(t[1::2]),'little'))
 bits={t:planes(t) for t in set(frequency)|set(atlas)}
 def distance(a,b):return (a[0]^b[0]).bit_count()+2*(a[1]^b[1]).bit_count()
 nearest={t:min(distance(bits[t],bits[a]) for a in atlas) for t in remaining}
 while remaining and len(atlas)<limit:
  chosen=max(remaining,key=lambda t:nearest[t]*(frequency[t]**0.5))
  atlas.append(chosen);remaining.remove(chosen)
  for t in remaining:nearest[t]=min(nearest[t],distance(bits[t],bits[chosen]))
 lookup={t:i for i,t in enumerate(atlas)}
 for t in remaining:lookup[t]=min(range(len(atlas)),key=lambda i:distance(bits[t],bits[atlas[i]]))
 return atlas,lookup

def remap(pool,maps,lookup):
 return [[lookup[pool[i]] for i in m] for m in maps]

def cgb_maps(maps,materials):
 return ([[i if i<FONT_BASE else i-FONT_BASE for i in m] for m in maps],
         [[tag|(0 if i<FONT_BASE else 8) for i,tag in zip(m,tags)] for m,tags in zip(maps,materials)])

def emit_maps(maps):
 return '{\n'+''.join('{'+','.join(map(str,m))+'},\n' for m in maps)+'}'

def emit_spans(maps):
 return '{\n'+''.join('{'+','.join('{'+str(x)+','+str(w)+'}' for x,w in s)+'},\n' for s in map_spans(maps))+'}'

def emit_tiles(pool,capacity):
 return '{\n'+''.join(','.join(f'0x{v:02x}' for v in t)+',\n' for t in pool)+('0,\n'*(16*(capacity-len(pool))))+'}'

def generate():
 OUT.mkdir(parents=True,exist_ok=True);manifest=[];roll_out=ROOT/'src/rolls';roll_out.mkdir(exist_ok=True)
 for index,(name,kind,palette) in enumerate(STAGES):
  rich_worlds=[world(index,phase) for phase in range(4)]
  material_worlds=[world(index,phase,materials=True) for phase in range(4)]
  views=[];rich_views=[];material_views=[]
  for angle,bank in enumerate((0,-1,-3,1,3)):
   rich_pool,rich_maps,tags=build_maps(material_worlds,bank,4,materials=True)
   rich_views.append((rich_pool,rich_maps));material_views.append(tags)
   worlds=rich_worlds
   for detail in (True,False):
    if not detail: worlds=[world(index,phase,False) for phase in range(4)]
    for frames in (4,2,1):
     pool,maps=build_maps(worlds,bank,frames)
     if len(pool)<=FONT_BASE:break
    if len(pool)<=FONT_BASE:break
   assert len(pool)<=FONT_BASE,(index+1,name,angle,len(pool))
   views.append((pool,maps,frames,detail))
  seed_dmg=views[0][0]
  if kind in ('canyon','pillars'):
   # Keep motion in all four phases even at steep DMG banking angles.
   views=[(pool,maps,4,True) for pool,maps in rich_views]
  frequency=Counter(pool[i] for pool,maps,_,_ in views for m in maps for i in m)
  atlas,lookup=select_atlas(seed_dmg,frequency,FONT_BASE)
  # Preserve detailed neutral views exactly, then spend the second bank on
  # normal banking AND full-roll edges; all are resident for the entire stage.
  roll_pool,roll_maps,roll_materials=build_roll_maps(material_worlds[0],materials=True)
  rich_frequency=Counter(pool[i] for pool,maps in rich_views+[(roll_pool,roll_maps)] for m in maps for i in m)
  seed=atlas+[t for t in rich_views[0][0] if t not in atlas]
  assert len(seed)<=FONT_BASE+256,(name,len(seed))
  rich_atlas,rich_lookup=select_atlas(seed,rich_frequency,FONT_BASE+256)
  # Padding the primary atlas keeps bank-1 indices independent of its size.
  assert len(atlas)==FONT_BASE
  roll_ids,roll_attrs=cgb_maps(remap(roll_pool,roll_maps,rich_lookup),roll_materials)
  body=f'/* CGB dual-bank camera roll: {name}. */\n#pragma bank {CGB_ROLL_BANK+index}\n#include "../roll.h"\nconst CgbRollScene cgb_roll_scene_{index} = {{\n'
  body+=','.join((emit_maps(roll_ids),emit_maps(roll_attrs),emit_spans(roll_ids),emit_spans(roll_attrs)))+'\n};\n'
  (roll_out/f'cgb_roll_scene_{index:02d}.c').write_text(body)
  for angle,bank in enumerate((0,-1,-3,1,3)):
   original,maps,frames,detail=views[angle]
   maps=remap(original,maps,lookup)
   ids,attrs=cgb_maps(remap(*rich_views[angle],rich_lookup),material_views[angle])
   rombank=3+index*5+angle
   colors=[r|(g<<5)|(b<<10) for r,g,b in palette]
   dmg=0x27 if index in (10,13,21) else 0xE4
   header=f'/* Generated: {name}, roll {bank}/2, ROM bank {rombank}. */\n#pragma bank {rombank}\n#include "../scenery.h"\nconst SceneData stage_view_{index}_{angle} = {{\n{len(atlas)},{dmg},{{'+','.join(map(str,colors))+'},\n'
   body=header+','.join((emit_tiles(atlas,FONT_BASE),emit_maps(maps),emit_spans(maps),emit_maps(ids),emit_maps(attrs),emit_spans(ids),emit_spans(attrs),emit_tiles(rich_atlas[FONT_BASE:],256),'{'+','.join(str(r|(g<<5)|(b<<10)) for pal in palettes(index,kind,palette) for r,g,b in pal)+'}'))+'\n};\n'
   (OUT/f'stage_{index:02d}_{angle}.c').write_text(body)
   manifest.append(dict(stage=index+1,name=name,kind=kind,angle=angle,bank=rombank,tiles=len(atlas),palette=palette,animation_frames=frames,detail=detail,shared_roll_atlas=True,approximated_tiles=sum(t not in atlas for t in original),cgb_tiles=len(rich_atlas),cgb_animation_frames=4,cgb_detail=True,cgb_roll_bank=CGB_ROLL_BANK+index,cgb_palettes=7))
  print(f'{index+1:02d} {name}: DMG {len(atlas)}, CGB {len(rich_atlas)} resident tiles',flush=True)
 (ROOT/'assets/stages.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':generate()

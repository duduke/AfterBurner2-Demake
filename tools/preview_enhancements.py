"""Inspect native ROM hull states and the five pitch silhouettes."""
from pathlib import Path
import re
from PIL import Image,ImageDraw
from aircraft_reference import player,player_colors
ROOT=Path(__file__).resolve().parents[1]
text=(ROOT/'src/sprites.c').read_text().split('aircraft_palettes')[1].split('};')[0]
colors=[tuple(round(int(v)*255/31) for v in rgb) for rgb in re.findall(r'RGB\((\d+),(\d+),(\d+)\)',text)]
palettes=[colors[i:i+4] for i in range(0,32,4)]
for model,mode in ((0,'cgb'),(1,'dmg')):
 sheet=Image.new('RGB',(528,700),(13,22,34));draw=ImageDraw.Draw(sheet)
 for damage,title in enumerate(('CLEAN - HULL 3','SCORCHED - HULL 2','CRITICAL - HULL 1')):
  draw.text((damage*176+8,12),title,fill='white')
  for row,(pose,label) in enumerate(((0,'LEVEL'),(15,'GENTLE CLIMB'),(5,'CLIMB'),(20,'GENTLE DIVE'),(10,'DIVE'))):
   draw.text((damage*176+8,42+row*132),label,fill='white')
   data=player(model,0,pose,damage=damage);ids=player_colors(0,pose)
   picture=Image.new('RGB',(32,24),(153,207,223) if not model else (167,186,142))
   for y in range(24):
    for x in range(32):
     tile=(y//8)*4+x//8;at=tile*16+(y&7)*2;bit=7-x%8
     value=((data[at]>>bit)&1)|(((data[at+1]>>bit)&1)<<1)
     if value:picture.putpixel((x,y),palettes[ids[tile]][value] if not model else (21,32,22) if value==3 else (235,243,207))
   sheet.paste(picture.resize((128,96),Image.Resampling.NEAREST),(damage*176+24,64+row*132))
 sheet.save(ROOT/f'build/{mode}-aircraft-condition-preview.png')

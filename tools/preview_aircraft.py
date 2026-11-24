"""Preview real ROM aircraft frames, scales and CGB material assignments."""
from pathlib import Path
import json,re
from PIL import Image,ImageDraw
from aircraft_reference import enemy,player,enemy_colors,player_colors

ROOT=Path(__file__).resolve().parents[1]
families=json.loads((ROOT/'assets/aircraft.json').read_text())['families']
body=(ROOT/'src/sprites.c').read_text().split('aircraft_palettes')[1].split('};')[0]
rgb=[tuple(round(int(v)*255/31) for v in values) for values in re.findall(r'RGB\((\d+),(\d+),(\d+)\)',body)]
palettes=[rgb[i:i+4] for i in range(0,32,4)]
def picture(data,w,h,colors,model):
    out=Image.new('RGB',(w,h),(175,207,218) if not model else (185,200,160))
    for y in range(h):
        for x in range(w):
            tile=(y//8)*(w//8)+x//8;offset=tile*16+(y&7)*2;bit=7-x%8
            value=((data[offset]>>bit)&1)|(((data[offset+1]>>bit)&1)<<1)
            if value:out.putpixel((x,y),((235,243,207) if value!=3 else (21,32,22)) if model else palettes[colors[tile]][value])
    return out.resize((w*4,h*4),Image.Resampling.NEAREST)
for model,mode in ((0,'cgb'),(1,'dmg')):
    frames=[]
    for frame in (0,2,1,2):
        sheet=Image.new('RGB',(1280,660),(13,22,34));draw=ImageDraw.Draw(sheet)
        for family in families:
            f=family['id'];x=(f%4)*320;y=(f//4)*220
            draw.text((x+8,y+6),f'{family["stages"][0]:02d}-{family["stages"][1]:02d} {family["name"]}',fill='white')
            for front in (0,1):
                draw.text((x+8,y+24+front*94),'FRONT' if front else 'REAR',fill=(140,180,200))
                xx=x+8
                for scale,(w,h) in enumerate(((24,16),(16,16),(8,8))):
                    visual=front*9+scale*3
                    image=picture(enemy(model,f,frame,visual),w,h,enemy_colors(f,frame,visual),model)
                    sheet.paste(image,(xx,y+40+front*94+(64-h*4)//2));xx+=w*4+16
        frames.append(sheet)
    frames[0].save(ROOT/f'build/{mode}-enemy-designs.png')
    frames[0].save(ROOT/f'build/{mode}-enemy-animation-preview.gif',save_all=True,append_images=frames[1:],duration=100,loop=0)
    frames=[]
    for frame in (0,3,1,4,2,4,1,3):
        sheet=Image.new('RGB',(1200,420),(13,22,34));draw=ImageDraw.Draw(sheet)
        for pose in range(15):
            x=(pose%5)*240;y=(pose//5)*140
            draw.text((x+8,y+8),('LEVEL','CLIMB','DIVE')[pose//5]+' / '+('STRAIGHT','MID LEFT','FULL LEFT','MID RIGHT','FULL RIGHT')[pose%5],fill='white')
            sheet.paste(picture(player(model,frame,pose),32,24,player_colors(frame,pose),model),(x+56,y+32))
        frames.append(sheet)
    frames[0].save(ROOT/f'build/{mode}-player-animation-preview.gif',save_all=True,append_images=frames[1:],duration=50,loop=0)

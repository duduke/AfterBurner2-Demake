"""Render generated ROM poses at integer zoom for visual inspection."""
from pathlib import Path
import re
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'src/assets.c').read_text()
palette=[(200,231,242),(255,193,57),(130,154,172),(13,27,47)]

def data(name):
    body=source.split('const uint8_t '+name)[1].split('};')[0]
    return bytes(int(x,16) for x in re.findall(r'0x([0-9a-f]{2})',body))

def sprite(raw,w,h):
    img=Image.new('RGB',(w,h),palette[0])
    for ty in range(h//8):
        for tx in range(w//8):
            base=(ty*(w//8)+tx)*16
            for y in range(8):
                for x in range(8):
                    v=((raw[base+y*2]>>(7-x))&1)|(((raw[base+y*2+1]>>(7-x))&1)<<1)
                    img.putpixel((tx*8+x,ty*8+y),palette[v])
    return img

players=data('player_poses')
out=Image.new('RGB',(1200,420),palette[0]); draw=ImageDraw.Draw(out)
for pitch,pitch_name in enumerate(('Level','Pitch up','Pitch down')):
    for bank,bank_name in enumerate(('straight','mid left','full left','mid right','full right')):
        pose=pitch*5+bank; x=bank*240; y=pitch*140
        draw.text((x+12,y+8),f'F-14: {pitch_name} / {bank_name}',fill=palette[3])
        img=sprite(players[pose*192:(pose+1)*192],32,24).resize((128,96),Image.Resampling.NEAREST)
        out.paste(img,(x+56,y+32))
out.save(ROOT/'build/aircraft-preview.png')

# Inspect the actual high-contrast DMG poses as well as the color originals.
palette=[(196,207,161),(235,242,208),(111,126,87),(30,45,28)]
players=data('dmg_player_poses')
out=Image.new('RGB',(1200,420),palette[0]);draw=ImageDraw.Draw(out)
for pitch,pitch_name in enumerate(('Level','Pitch up','Pitch down')):
    for bank,bank_name in enumerate(('straight','mid left','full left','mid right','full right')):
        pose=pitch*5+bank;x=bank*240;y=pitch*140
        draw.text((x+12,y+8),f'DMG F-14: {pitch_name} / {bank_name}',fill=palette[3])
        img=sprite(players[pose*192:(pose+1)*192],32,24).resize((128,96),Image.Resampling.NEAREST)
        out.paste(img,(x+56,y+32))
out.save(ROOT/'build/aircraft-dmg-preview.png')
palette=[(200,231,242),(255,193,57),(130,154,172),(13,27,47)]

enemies=data('enemy_poses')
out=Image.new('RGB',(720,280),palette[0]); draw=ImageDraw.Draw(out)
for front in range(2):
    for bank,name in enumerate(('straight','bank left','bank right')):
        x=bank*240; y=front*140
        draw.text((x+12,y+8),f'MiG-21 {"front" if front else "rear"}: {name}',fill=palette[3])
        offset=8
        for scale,(w,h) in enumerate(((24,16),(16,16),(8,8))):
            pose=front*9+scale*3+bank
            img=sprite(enemies[pose*96:(pose+1)*96],w,h).resize((w*4,h*4),Image.Resampling.NEAREST)
            out.paste(img,(x+offset,y+44+(64-h*4)//2)); offset+=w*4+8
out.save(ROOT/'build/enemy-preview.png')

"""Precompute full camera-roll maps against each stage's resident tile atlas."""
from pathlib import Path
from math import sin,cos,pi
import json
import re
from generate_stages import world,encode,STAGES,W,H,map_spans
from generate_assets import rotated,decode,split,flattened

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'src/rolls'
OUT.mkdir(parents=True,exist_ok=True)
manifest=json.loads((ROOT/'assets/stages.json').read_text());report=[]
def raw(text,name):return bytes(int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',text.split('const uint8_t '+name)[1].split('};')[0]))
def plane_bits(t):return int.from_bytes(bytes(t[::2]),'little'),int.from_bytes(bytes(t[1::2]),'little')
for view,(name,kind,palette) in enumerate(STAGES):
    entry=manifest[view*5];p=world(view,0,entry['detail'])
    text=(ROOT/f'src/stages/stage_{view:02d}_0.c').read_text()
    atlas_bytes=[int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',text)]
    atlas=[tuple(atlas_bytes[i*16:(i+1)*16]) for i in range(entry['tiles'])]
    bits=[plane_bits(t) for t in atlas];lookup={t:i for i,t in enumerate(atlas)}
    maps=[];errors=[]
    for step in range(16):
        c=cos(step*pi/8);s=sin(step*pi/8);tilemap=[]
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
                t=encode(pixels)
                if t not in lookup:
                    a,b=plane_bits(t)
                    index=min(range(len(bits)),key=lambda i:(a^bits[i][0]).bit_count()+2*(b^bits[i][1]).bit_count())
                    lookup[t]=index
                tilemap.append(lookup[t])
        maps.append(tilemap)
    body=f'/* Full camera roll: {name}. */\n#pragma bank {130+view}\n#include "../roll.h"\nconst RollScene roll_scene_{view} = {{ {{\n'
    body+=''.join('{'+','.join(map(str,m))+'},\n' for m in maps)+'}, {\n'+''.join('{'+','.join('{'+str(x)+','+str(w)+'}' for x,w in s)+'},\n' for s in map_spans(maps))+'} };\n'
    (OUT/f'roll_scene_{view:02d}.c').write_text(body)
    report.append(dict(view=view,name=name,bank=130+view,steps=16,tiles=entry['tiles'],shared_atlas=True))
    print(f'{name}: 16 full-roll maps, resident atlas unchanged')

text=(ROOT/'src/assets.c').read_text()
def turn(data,w,h,angle):
    if not any(data):return [0]*((w//8)*(h//8)*16)
    return flattened(split(rotated(decode(data,w,h),angle)))
for step in range(16):
    angle=step*22.5;models=[]
    for prefix in ('','dmg_'):
        player=raw(text,prefix+'player_poses')[:192]
        enemies=raw(text,prefix+'enemy_poses');effects=raw(text,prefix+'effect_tiles')
        player=turn(player,32,24,-angle)
        enemy_frames=[]
        for visual in range(18):
            w,h=((24,16),(16,16),(8,8))[(visual%9)//3]
            frame=turn(enemies[visual*96:(visual+1)*96],w,h,angle)
            enemy_frames.append(frame+[0]*(96-len(frame)))
        effect_data=[]
        for i in range(10):effect_data+=turn(effects[i*16:(i+1)*16],8,8,angle)
        effect_data+=turn(effects[160:224],16,16,angle) if prefix else [0]*64
        def nums(data):return ','.join(f'0x{v:02x}' for v in data)
        models.append('{\n{'+nums(player)+'},\n{'+''.join('{'+nums(e)+'},' for e in enemy_frames)+'},\n{'+nums(effect_data)+'}\n}')
    body=f'/* Camera-roll sprite art, step {step}. */\n#pragma bank {155+step}\n#include "../roll.h"\nconst RollArt roll_art_{step}[2] = {{\n'+',\n'.join(models)+'\n};\n'
    (OUT/f'roll_art_{step:02d}.c').write_text(body)
(ROOT/'assets/rolls.json').write_text(json.dumps(report,indent=2)+'\n')

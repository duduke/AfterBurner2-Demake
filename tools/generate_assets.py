"""Generate original 2bpp art; no external ROM or art files are used."""
from pathlib import Path
from math import cos, sin, radians
from graphics_layout import FONT_CHARS
from aircraft_details import player_detail,enemy_detail

FONT = {
'A':['01110','10001','10001','11111','10001','10001','10001'],
'B':['11110','10001','10001','11110','10001','10001','11110'],
'C':['01111','10000','10000','10000','10000','10000','01111'],
'D':['11110','10001','10001','10001','10001','10001','11110'],
'E':['11111','10000','10000','11110','10000','10000','11111'],
'F':['11111','10000','10000','11110','10000','10000','10000'],
'G':['01111','10000','10000','10111','10001','10001','01110'],
'H':['10001','10001','10001','11111','10001','10001','10001'],
'I':['111','010','010','010','010','010','111'],
'J':['00111','00010','00010','00010','10010','10010','01100'],
'K':['10001','10010','10100','11000','10100','10010','10001'],
'L':['10000','10000','10000','10000','10000','10000','11111'],
'M':['10001','11011','10101','10101','10001','10001','10001'],
'N':['10001','11001','10101','10011','10001','10001','10001'],
'O':['01110','10001','10001','10001','10001','10001','01110'],
'P':['11110','10001','10001','11110','10000','10000','10000'],
'Q':['01110','10001','10001','10001','10101','10010','01101'],
'R':['11110','10001','10001','11110','10100','10010','10001'],
'S':['01111','10000','10000','01110','00001','00001','11110'],
'T':['11111','00100','00100','00100','00100','00100','00100'],
'U':['10001','10001','10001','10001','10001','10001','01110'],
'V':['10001','10001','10001','10001','10001','01010','00100'],
'W':['10001','10001','10001','10101','10101','10101','01010'],
'X':['10001','10001','01010','00100','01010','10001','10001'],
'Y':['10001','10001','01010','00100','00100','00100','00100'],
'Z':['11111','00001','00010','00100','01000','10000','11111'],
'0':['01110','10001','10011','10101','11001','10001','01110'],
'1':['010','110','010','010','010','010','111'],
'2':['01110','10001','00001','00010','00100','01000','11111'],
'3':['11110','00001','00001','01110','00001','00001','11110'],
'4':['00010','00110','01010','10010','11111','00010','00010'],
'5':['11111','10000','10000','11110','00001','00001','11110'],
'6':['01110','10000','10000','11110','10001','10001','01110'],
'7':['11111','00001','00010','00100','01000','01000','01000'],
'8':['01110','10001','10001','01110','10001','10001','01110'],
'9':['01110','10001','10001','01111','00001','00001','01110'],
'-':['00000','00000','00000','11111','00000','00000','00000'],
}

def encode(p):
    out=[]
    for row in p:
        out += [sum((v&1) << (7-x) for x,v in enumerate(row)),
                sum(((v>>1)&1) << (7-x) for x,v in enumerate(row))]
    return out

def tile(rows):
    return [[int(c) for c in row.ljust(8,'0')] for row in rows]

def split(rows):
    width, height = len(rows[0]), len(rows)
    return [encode([[int(c) for c in row[x:x+8]] for row in rows[y:y+8]])
            for y in range(0,height,8) for x in range(0,width,8)]

def polygon(p, points, color=2):
    # Scan-line fill with a dark outline, for readable silhouettes at native size.
    for y in range(len(p)):
        intersections=[]
        for (x0,y0),(x1,y1) in zip(points,points[1:]+points[:1]):
            if min(y0,y1)<=y<max(y0,y1):
                intersections.append(x0+(y-y0)*(x1-x0)/(y1-y0))
        intersections.sort()
        for left,right in zip(intersections[::2],intersections[1::2]):
            for x in range(max(0,round(left)),min(len(p[0]),round(right)+1)): p[y][x]=color
    for (x0,y0),(x1,y1) in zip(points,points[1:]+points[:1]):
        steps=max(abs(x1-x0),abs(y1-y0),1)
        for n in range(steps+1):
            x,y=round(x0+(x1-x0)*n/steps),round(y0+(y1-y0)*n/steps)
            if 0<=y<len(p) and 0<=x<len(p[0]): p[y][x]=3

def rear_jet(pitch=0):
    """Rear-view Tomcat, keeping all fifteen poses within twelve 8x8 sprites.

    Layer wings, tailplanes, engine nacelles and fins in depth order. Separate
    exhaust rings and a narrow center tunnel distinguish the twin-engine F-14.
    Pitch changes the amount of visible upper fuselage, not just its rotation.
    """
    p=[[0]*32 for _ in range(24)]
    def pair(points):
        polygon(p,points)
        polygon(p,[(31-x,y) for x,y in points])
    nose=(8,5,12,6,10)[pitch]
    wing=(12,10,14,11,13)[pitch]
    # Broad shoulders, tapered swept wings and distinct trailing-edge steps.
    pair([(14,wing-2),(10,wing),(2,wing+3),(0,wing+6),
          (5,wing+5),(10,wing+5),(14,wing+2)])
    pair([(11,17),(13,18),(12,20),(4,21),(7,18)])
    polygon(p,[(15,nose),(16,nose),(19,nose+4),(22,17),
               (19,19),(12,19),(9,17),(12,nose+4)])
    # Parallel engine fairings end at two individual dark-rimmed nozzles.
    pair([(10,12),(13,12),(14,16),(14,19),(9,19),(9,16)])
    for y in range(nose+2,17):
        p[y][15]=p[y][16]=2
    for y in (16,17,18):p[y][15]=p[y][16]=3
    # Splayed fins sit ahead of the exhausts; inner strokes retain separation.
    tip=(3,6,2,4,3)[pitch]
    pair([(8,tip),(10,tip+2),(12,14),(10,15),(9,10)])
    for y in range(tip+3,12):
        x=9 if y<8 else 10
        p[y][x]=p[y][31-x]=2
    # Wing panel breaks make the sweep legible without adding tiny noise.
    for x,y in ((4,wing+4),(5,wing+4),(6,wing+3),(7,wing+3)):
        p[y][x]=p[y][31-x]=3
    for cx in (11,20):
        for dy in range(-2,3):
            for dx in range(-2,3):
                if abs(dx)+abs(dy)<=3:p[18+dy][cx+dx]=3
        for dy in (-1,0,1):
            for dx in (-1,0,1):p[18+dy][cx+dx]=1
        p[21][cx]=p[22][cx]=1
    # Small canopy highlight remains above the engine tunnel.
    p[nose+1][15]=p[nose+1][16]=1
    return player_detail(p,pitch)

def mig21(width, front=False):
    """Distinct nose-on intake/canopy and tail-on fin/nozzle silhouettes."""
    p=[[0]*width for _ in range(16)]
    c=(width-1)/2
    if front:
        # Head-on: compact tail behind a visible canopy, wings high on the body,
        # and a broad, dark circular nose intake with a centered shock cone.
        wing=[(round(c),5),(0,10),(round(c-4),9),(round(c),11)]
        polygon(p,wing); polygon(p,[(width-1-x,y) for x,y in wing])
        polygon(p,[(round(c),2),(round(c+1),4),(round(c+1),6),(round(c-1),6)])
        polygon(p,[(round(c-1),4),(round(c+1),4),(round(c+3),9),(round(c-3),9)])
        p[5][round(c)]=p[6][round(c)]=1  # canopy glint, not an exhaust
        cx=round(c)
        for dy in range(-3,4):
            for dx in range(-3,4):
                if dx*dx+dy*dy<=10:
                    p[10+dy][cx+dx]=2 if dx*dx+dy*dy>=6 else 3
        p[10][cx]=p[11][cx]=2  # solid nose cone inside the dark intake
        p[13][cx]=3
    else:
        # Tail-on: tall single fin, lower swept delta wings, tailplanes and a
        # single large glowing nozzle with a trailing afterburner plume.
        wing=[(round(c),7),(0,12),(round(c-4),11),(round(c),13)]
        polygon(p,wing); polygon(p,[(width-1-x,y) for x,y in wing])
        polygon(p,[(round(c-2),7),(round(c+2),7),(round(c+3),12),(round(c-3),12)])
        polygon(p,[(round(c),0),(round(c+1),2),(round(c+1),9),(round(c-1),9)])
        tail=[(round(c-1),10),(round(c-6),14),(round(c-2),13)]
        polygon(p,tail); polygon(p,[(width-1-x,y) for x,y in tail])
        cx=round(c)
        for dy in range(-2,3):
            for dx in range(-2,3):
                if dx*dx+dy*dy<=5: p[11+dy][cx+dx]=3
        for y in (10,11,12):
            for x in range(cx-1,cx+2): p[y][x]=1
        p[13][cx]=p[14][cx]=1
    return [''.join(map(str,row)) for row in enemy_detail(p,front)]

def rotated(rows,angle):
    h,w=len(rows),len(rows[0])
    c,s=cos(radians(angle)),sin(radians(angle))
    cx,cy=(w-1)/2,(h-1)/2
    # Fit the occupied silhouette, preserving wing tips at steeper roll angles.
    scale,offset_x,offset_y=1,0,0
    if angle:
        occupied=[(c*(x-cx)-s*(y-cy),s*(x-cx)+c*(y-cy))
                  for y in range(h) for x in range(w) if int(rows[y][x])]
        xmin,xmax=min(x for x,y in occupied),max(x for x,y in occupied)
        ymin,ymax=min(y for x,y in occupied),max(y for x,y in occupied)
        scale=min(1,(w-1)/(xmax-xmin+1),(h-1)/(ymax-ymin+1))
        offset_x,offset_y=(xmin+xmax)/2,(ymin+ymax)/2
    out=[]
    for y in range(h):
        row=[]
        for x in range(w):
            dx=(x-cx)/scale+offset_x; dy=(y-cy)/scale+offset_y
            sx=round(c*dx+s*dy+cx)
            sy=round(-s*dx+c*dy+cy)
            row.append(str(rows[sy][sx]) if 0<=sx<w and 0<=sy<h else '0')
        out.append(''.join(row))
    return out

def flattened(tiles): return [b for t in tiles for b in t]

# Fixed VRAM slots are updated only when a pose changes. All art lives in ROM.
player_poses=[]
player_material_poses=[]
def player_materials(pixels):
    return [[0 if not v else 5 if y>=16 and 9<=x<=22 else 4 if 9<=x<=22 else 1
             for x,v in enumerate(row)] for y,row in enumerate(pixels)]
def enemy_materials(rows,front):
    width=len(rows[0]);center=(width-1)/2
    return [[0 if not int(v) else (6 if front else 7) if abs(x-center)<=max(2,width//5) else 1
             for x,v in enumerate(row)] for row in rows]
for pitch in range(3):
    for bank in (0,-18,-35,18,35):
        player_poses.append(flattened(split(rotated(rear_jet(pitch),bank))))
        player_material_poses.append(rotated(player_materials(rear_jet(pitch)),bank))

enemy_poses=[]
enemy_material_poses=[]
for front in (False,True):
    for width in (24,16,8):
        if width==8:
            rows=(['00000000','00033000','00322300','33333333','03322330','00333300','00033000','00000000'] if front else
                  ['00030000','00030000','00333000','03323300','33333333','00311300','00011000','00010000'])
        else: rows=mig21(width,front)
        for bank in (0,-30,30):
            data=flattened(split(rotated(rows,bank)))
            enemy_poses.append(data+[0]*(96-len(data)))
            enemy_material_poses.append(rotated(enemy_materials(rows,front),bank))

def sprite_colors(rows,base=0):
    """Choose a palette per hardware tile, prioritizing canopy/nozzle accents."""
    result=[];height,width=len(rows),len(rows[0])
    for by in range(0,height,8):
        for bx in range(0,width,8):
            counts={i:0 for i in (1,4,5,6,7)}
            for row in rows[by:by+8]:
                for v in row[bx:bx+8]:
                    if int(v):counts[int(v)]+=1
            # An engine tile keeps its hot accent even where banking puts a
            # small part of a wing into the same eight-pixel hardware tile.
            material=5 if counts[5]>=3 else max(counts,key=counts.get)
            result.append(base if material==1 else material)
    return result

normal_player_colors=[sprite_colors(p) for p in player_material_poses]
normal_enemy_colors=[sprite_colors(p,1)+[1]*(6-len(sprite_colors(p))) for p in enemy_material_poses]
rolled_player_colors=[sprite_colors(rotated(player_material_poses[0],-step*22.5)) for step in range(16)]
rolled_enemy_colors=[[sprite_colors(rotated(p,step*22.5),1)+[1]*(6-len(sprite_colors(p))) for p in enemy_material_poses] for step in range(16)]
def color_array(name,data):
    shape=[];value=data
    while isinstance(value,list):shape.append(len(value));value=value[0]
    def values(v):return '{'+','.join(values(i) if isinstance(i,list) else str(i) for i in v)+'}'
    return 'static const uint8_t '+name+''.join('['+str(n)+']' for n in shape)+' = '+values(data)+';\n'
Path('src/aircraft_colors.h').write_text('/* Generated CGB palette assignments; geometry remains shared with DMG. */\n'+
    color_array('player_colors',normal_player_colors)+color_array('enemy_colors',normal_enemy_colors)+
    color_array('rolled_player_colors',rolled_player_colors)+color_array('rolled_enemy_colors',rolled_enemy_colors))

# Gun, missile, reticle, explosions, incoming missiles, landing gear and shadow.
effect_tiles=[encode(tile(['00300300','00300300','00300300','00300300','00000000','00000000','00000000','00000000'])),
              encode(tile(['00030000','00313000','00313000','00313000','03313300','00323000','00020000','00010000'])),
              encode(tile(['03300330','03000030','30000003','00000000','00000000','30000003','03000030','03300330']))]
for phase in range(3):
    effect_tiles.append(encode([[3 if (x-3)**2+(y-3)**2 < (phase+2)**2 and (x+y+phase)%3 else 0 for x in range(8)] for y in range(8)]))
effect_tiles += [encode(tile(['00000000','00033000','00311300','00311300','00033000','00000000','00000000','00000000'])),
                 encode(tile(['00033000','00311300','03122130','31211213','31211213','03122130','00311300','00033000']))]
effect_tiles += [encode(tile(['00013000','00013000','00013000','00013000','00333300','00322300','00333300','00000000'])),
                 encode(tile(['00000000','00000000','00333300','03333330','00333300','00000000','00000000','00000000']))]

def decode(data,w,h):
    p=[[0]*w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            i=((y//8)*(w//8)+x//8)*16+(y%8)*2;bit=7-x%8
            p[y][x]=((data[i]>>bit)&1)|(((data[i+1]>>bit)&1)<<1)
    return p

def monochrome_keyline(p):
    """White silhouette with a solid black outline; retain interior features."""
    h,w=len(p),len(p[0]);out=[[0]*w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            near=[p[yy][xx] for yy in range(max(0,y-1),min(h,y+2)) for xx in range(max(0,x-1),min(w,x+2))]
            if any(near):out[y][x]=3
            if p[y][x]:
                inside=0<x<w-1 and 0<y<h-1 and all(p[yy][xx] for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
                out[y][x]=3 if p[y][x]==3 and inside else 1
    return flattened(split(out))

dmg_player_poses=[monochrome_keyline(decode(p,32,24)) for p in player_poses]
dmg_enemy_poses=[]
for i,p in enumerate(enemy_poses):
    w,h=((24,16),(16,16),(8,8))[(i%9)//3]
    pixels=decode(p,w,h)
    # Preserve the distinct nose/tail silhouette at the eight-pixel scale;
    # dilating it would make the two tiny aircraft look alike.
    data=flattened(split([[1 if v in (1,2) else v for v in row] for row in pixels])) if w==8 else monochrome_keyline(pixels)
    dmg_enemy_poses.append(data+[0]*(96-len(data)))
dmg_effect_tiles=[monochrome_keyline(decode(t,8,8)) for t in effect_tiles]
dmg_effect_tiles[0]=monochrome_keyline(tile(['00000000','00100100','00100100','00100100','00100100','00100100','00000000','00000000']))
dmg_effect_tiles[6]=monochrome_keyline(tile(['00011000','00011000','00111100','00011000','00111100','00011000','00011000','00000000']))
dmg_effect_tiles[9]=effect_tiles[9]  # Ground shadow stays dark.
# A stable 16x16 reticle: substantial black corner brackets, white keyline,
# and an unobstructed center with a small aiming dot. No flashing is needed.
reticle=[[0]*16 for _ in range(16)]
for y in range(16):
    for x in range(16):
        u=min(x,15-x);v=min(y,15-y)
        if (u in (2,3) and 2<=v<=6) or (v in (2,3) and 2<=u<=6) or (x in (7,8) and y in (7,8)):reticle[y][x]=3
outlined=[[0]*16 for _ in range(16)]
for y in range(16):
    for x in range(16):
        if any(reticle[yy][xx] for yy in range(max(0,y-1),min(16,y+2)) for xx in range(max(0,x-1),min(16,x+2))):outlined[y][x]=1
        if reticle[y][x]:outlined[y][x]=3
dmg_effect_tiles+=split(outlined)

target_box_tiles=[]
for flip_y,flip_x in ((False,False),(False,True),(True,False),(True,True)):
    corner=[[0]*8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            u=7-x if flip_x else x;v=7-y if flip_y else y
            if (u in (1,2) and 1<=v<=6) or (v in (1,2) and 1<=u<=6):corner[y][x]=3
    p=[[0]*8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            if any(corner[yy][xx] for yy in range(max(0,y-1),min(8,y+2)) for xx in range(max(0,x-1),min(8,x+2))):p[y][x]=1
            if corner[y][x]:p[y][x]=3
    target_box_tiles.append(encode(p))

player_explosion=[]
for phase,radius in enumerate((3,6,9,12,15,15,13,11)):
    p=[[0]*32 for _ in range(32)]
    for y in range(32):
        for x in range(32):
            dx=x-15.5;dy=y-15.5;d=dx*dx+dy*dy
            jagged=radius-((x*3+y*5+phase)%7==0)*2
            if d>jagged*jagged:continue
            if phase>=5 and d<(radius-5)**2:continue
            if phase>=6 and (x*5+y*3+phase)%7<3:continue
            p[y][x]=3 if d>(radius-2)**2 else 1 if phase<5 and d<(radius-5)**2 else 2
    player_explosion.append(flattened(split(p)))

# Scene tiles are loaded per environment; only the compact font stays resident.
background=[]
for character in FONT_CHARS:
    p=[[0]*8 for _ in range(8)]
    for y,row in enumerate(FONT.get(character,[])):
        for x,c in enumerate(row): p[y][x+1]=3*int(c)
    background.append(encode(p))

def array(name, tiles):
    return 'const uint8_t '+name+'[] = {\n'+''.join('    '+','.join(f'0x{b:02x}' for b in t)+',\n' for t in tiles)+'};\n'

def poses(name,data):
    return 'const uint8_t '+name+'['+str(len(data))+']['+str(len(data[0]))+'] = {\n'+''.join('{'+','.join(f'0x{b:02x}' for b in row)+'},\n' for row in data)+'};\n'

from generate_stages import STAGES
names='const char stage_names[23][21] = {\n'+''.join('"'+f'{i+1:02d} {name}'[:20]+'",\n' for i,(name,kind,palette) in enumerate(STAGES[:23]))+'};\n'
services='const uint8_t stage_services[23] = {'+','.join('1' if i in (2,10,18,22) else '0' for i in range(23))+'};\n'
Path('src/assets.c').write_text('/* Generated by tools/generate_assets.py */\n#pragma bank 1\n#include <stdint.h>\n'+array('background_tiles',background)+array('effect_tiles',effect_tiles)+poses('player_poses',player_poses)+poses('enemy_poses',enemy_poses)+poses('dmg_player_poses',dmg_player_poses)+poses('dmg_enemy_poses',dmg_enemy_poses)+array('dmg_effect_tiles',dmg_effect_tiles)+array('target_box_tiles',target_box_tiles)+poses('player_explosion',player_explosion)+names+services)
Path('src/assets.h').write_text('/* Generated declarations; graphics live in ROM bank 1. */\n#include <stdint.h>\nextern const uint8_t background_tiles[608];\nextern const uint8_t effect_tiles[160];\nextern const uint8_t player_poses[15][192];\nextern const uint8_t enemy_poses[18][96];\nextern const uint8_t dmg_player_poses[15][192];\nextern const uint8_t dmg_enemy_poses[18][96];\nextern const uint8_t dmg_effect_tiles[224];\nextern const uint8_t target_box_tiles[64];\nextern const uint8_t player_explosion[8][256];\nextern const char stage_names[23][21];\nextern const uint8_t stage_services[23];\n')
print('Generated CGB/DMG F-14 and MiG-21 poses, effects, font and stage names')

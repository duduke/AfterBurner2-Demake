"""Independent ROM reader for banked aircraft art and sparse animation records."""
from pathlib import Path
import json
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
ROM=(ROOT/'build/afterburner.gb').read_bytes()
SYMBOLS={p[1]:int(p[2],16) for line in (ROOT/'build/afterburner.noi').read_text().splitlines() if len(p:=line.split())==3 and p[0]=='DEF'}
def offset(bank,address=0x4000):return bank*16384+address-0x4000
def symbol(name):
    value=SYMBOLS['_'+name];return offset(value>>16,value&65535)
def motion_source(name,index):
    at=symbol(name)+index*3
    return offset(ROM[at],int.from_bytes(ROM[at+1:at+3],'little'))
def player(model,frame,pose,step=None,damage=0):
    if frame>=3:
        orientation=pose if step is None else 25+step
        start=motion_source('player_motion_sources',(((damage*2+model)*2+frame-3)*41+orientation))
        return ROM[start:start+192]
    if step is None:
        if pose>=15:start=symbol('intermediate_player_art')+(frame*20+model*10+pose-15)*192
        else:start=symbol(('dmg_' if model else '')+'player_poses')+pose*192 if frame==0 else offset(241)+((frame-1)*2+model)*2880+pose*192
    else:start=offset(155+step)+(2144 if model else 0) if frame==0 else offset(242)+((frame-1)*2+model)*3072+step*192
    data=bytearray(ROM[start:start+192])
    if damage:
        orientation=pose if step is None else 25+step
        at=symbol('player_damage_sources')+(((damage-1)*2+model)*3+frame)*41*3+orientation*3
        bank=ROM[at];address=int.from_bytes(ROM[at+1:at+3],'little');at=offset(bank,address)
        mask=int.from_bytes(ROM[at:at+2],'little');at+=2
        assert mask < 1<<12, 'Damage patch must stay within the 12-tile player frame'
        for tile in range(12):
            if mask&(1<<tile):data[tile*16:(tile+1)*16]=ROM[at:at+16];at+=16
    return bytes(data)
def player_vram(gb):
    tile=gb.memory[SYMBOLS['_player_tile']&65535];bank=gb.memory[SYMBOLS['_player_vram_bank']&65535]
    start=0x8000+tile*16
    return bytes(gb.memory[bank,start:start+192])
def pillar(model,style,orientation):
    if not style:
        start=symbol('pillar_art')+(model*5+orientation)*512 if orientation<5 else symbol('pillar_roll_art')+(model*16+orientation-5)*512
    else:
        at=symbol('pillar_variant_sources')+((style-1)*42+model*21+orientation)*3
        start=offset(ROM[at],int.from_bytes(ROM[at+1:at+3],'little'))
    return ROM[start:start+512]
def enemy(model,family,frame,visual,step=None):
    if frame==2:
        orientation=0 if step is None else step+1
        start=motion_source('enemy_motion_sources',orientation*11+family)
        sizes=[96]*3+[64]*3+[16]*3
        sizes*=2
        start+=model*sum(sizes)+sum(sizes[:visual])
        return ROM[start:start+sizes[visual]].ljust(96,b'\0')
    if step is None:
        start=offset(235+family//2)+(family%2)*6912+model*3456+frame*1728+visual*96
        return ROM[start:start+96]
    if family==0:start=offset(155+step)+192+(2144 if model else 0)
    elif family<4:start=offset(155+step)+4288+(family-1)*3456+model*1728
    else:start=offset(203+step*2+(family>=8))+(family-(8 if family>=8 else 4))*3456+model*1728
    data=bytearray(ROM[start+visual*96:start+(visual+1)*96])
    if frame:
        descriptor=offset(155+step)+14656+((family*2+model)*18+visual)*3
        bank=ROM[descriptor];address=int.from_bytes(ROM[descriptor+1:descriptor+3],'little');patch=offset(bank,address)
        mask=ROM[patch];cursor=patch+1
        assert mask < 1<<(6,4,1)[(visual%9)//3], 'Roll patch must stay within the enemy frame'
        for tile in range(6):
            if mask&(1<<tile):data[tile*16:(tile+1)*16]=ROM[cursor:cursor+16];cursor+=16
    return bytes(data)
@lru_cache(maxsize=None)
def player_colors(frame,pose,step=None):
    if frame>=3:
        orientation=pose if step is None else 25+step
        at=symbol('player_motion_colors')+((frame-3)*41+orientation)*12
        return list(ROM[at:at+12])
    if step is None and pose>=15:
        body=(ROOT/'src/aircraft_extra_colors.h').read_text().split('extra_player_colors')[1].split(' = ')[1].split(';')[0]
        return json.loads(body.replace('{','[').replace('}',']'))[frame][pose-15]
    path='aircraft_animation_colors.h' if frame else 'aircraft_colors.h'
    name=('animated_roll_colors' if step is not None else 'animated_player_colors') if frame else ('rolled_player_colors' if step is not None else 'player_colors')
    body=(ROOT/'src'/path).read_text().split(name)[1].split(' = ')[1].split(';')[0]
    table=json.loads(body.replace('{','[').replace('}',']'))
    if frame:table=table[frame-1]
    return table[step if step is not None else pose]
def enemy_colors(family,frame,visual,step=None):
    if frame==2:
        orientation=0 if step is None else step+1
        at=motion_source('enemy_motion_sources',orientation*11+family)+2112+visual*6
        return list(ROM[at:at+6])
    group=0 if family<3 else 1 if family<7 else 2;index=family if family<3 else family-3 if family<7 else family-7
    start=symbol('aircraft_materials_'+str(group))+index*3672+frame*1836+(0 if step is None else step+1)*108+visual*6
    return list(ROM[start:start+6])

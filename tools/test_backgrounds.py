"""Compare every generated view against source art and check VRAM allocation."""
from pathlib import Path
import json
from generate_stages import STAGES,world,build_maps,build_roll_maps
from graphics_layout import FONT_BASE,FONT_CHARS,MAP_OFFSET,CGB_MAP_OFFSET,CGB_ATTR_OFFSET,CGB_TILES_OFFSET,CGB_ROLL_BANK

ROOT=Path(__file__).resolve().parents[1]
rom=(ROOT/'build/afterburner.gb').read_bytes()
manifest=json.loads((ROOT/'assets/stages.json').read_text())
assert len(FONT_CHARS)==len(set(FONT_CHARS))==38
assert FONT_BASE==218

def bits(t):return int.from_bytes(t[::2],'little'),int.from_bytes(t[1::2],'little')
def distance(a,b):return (a[0]^b[0]).bit_count()+2*(a[1]^b[1]).bit_count()
def maps(start,count):return [rom[start+i*360:start+(i+1)*360] for i in range(count)]

report=[]
for view,(name,_,_) in enumerate(STAGES):
    base=(3+view*5)*16384
    primary=rom[base+10:base+MAP_OFFSET]
    extra=rom[base+CGB_TILES_OFFSET:base+CGB_TILES_OFFSET+4096]
    atlas=[bits(primary[i:i+16]) for i in range(0,len(primary),16)]+[bits(extra[i:i+16]) for i in range(0,len(extra),16)]
    assert len(atlas)==474
    errors={'normal_dmg':0,'normal_cgb':0,'roll_dmg':0,'roll_cgb':0}
    def compare(pool,ideal,dmg,cgb,attrs,kind):
        for phase,source in enumerate(ideal):
            for i,t in enumerate(source):
                attr=attrs[phase][i];tile=cgb[phase][i]
                assert not attr&0xF0 and (attr&7)<7
                assert attr&8 or tile<FONT_BASE, 'Scenery must not reference compact font tiles'
                target=bits(bytes(pool[t]))
                ci=tile+FONT_BASE if attr&8 else tile
                de=distance(target,atlas[dmg[phase][i]])
                ce=distance(target,atlas[ci])
                assert ce<=de, f'{name}: richer atlas must never worsen a source tile'
                errors[kind+'_dmg']+=de;errors[kind+'_cgb']+=ce
    worlds=[world(view,phase) for phase in range(4)]
    for angle,bank in enumerate((0,-1,-3,1,3)):
        start=(3+view*5+angle)*16384
        assert rom[start+10:start+MAP_OFFSET]==primary
        assert rom[start+CGB_TILES_OFFSET:start+CGB_TILES_OFFSET+4096]==extra
        pool,ideal=build_maps(worlds,bank,4)
        compare(pool,ideal,maps(start+MAP_OFFSET,4),maps(start+CGB_MAP_OFFSET,4),maps(start+CGB_ATTR_OFFSET,4),'normal')
        if angle==0:
            # CGB keeps the complete detailed neutral source, including all
            # four animation phases, even where DMG needs simpler terrain.
            assert errors['normal_cgb']==0, f'{name}: neutral CGB art should be exact'
    pool,ideal=build_roll_maps(worlds[0])
    start=(CGB_ROLL_BANK+view)*16384
    compare(pool,ideal,maps((130+view)*16384,16),maps(start,16),maps(start+5760,16),'roll')
    assert errors['normal_cgb']<=errors['normal_dmg']
    assert errors['roll_cgb']<errors['roll_dmg']
    report.append(dict(view=view,name=name,**errors))
    print(f'{name}: detailed neutral art exact; CGB normal/roll error {errors["normal_cgb"]}/{errors["roll_cgb"]} vs DMG {errors["normal_dmg"]}/{errors["roll_dmg"]}',flush=True)
(ROOT/'build/background-quality.json').write_text(json.dumps(report,indent=2)+'\n')
print('All 25 resident atlases, 500 animation maps and 400 full-roll maps passed')

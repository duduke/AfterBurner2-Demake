"""Every stage pair and animation frame on both models, plus ROM bank bounds."""
from pathlib import Path
from itertools import combinations
from pyboy import PyBoy
from aircraft_reference import (player_vram,ROM,SYMBOLS,enemy,player,enemy_colors,
                                player_colors,motion_source,symbol)
ROOT=Path(__file__).resolve().parents[1]

assert all(size<=16384 for name,size in SYMBOLS.items() if name.startswith('l__CODE_'))

def tile_mask(a,b):
    return sum(1<<(i//16) for i in range(0,len(a),16) if a[i:i+16]!=b[i:i+16])

# Every front/rear view remains distinct, including at eight-pixel distance.
def mask(data):return bytes(a|b for a,b in zip(data[::2],data[1::2]))
for model in range(2):
    for scale in range(3):
        for front in (0,1):
            silhouettes=[mask(enemy(model,f,0,front*9+scale*3)) for f in range(11)]
            assert len(set(silhouettes))==11,f'Designs must differ at scale {scale}, model {model}, front {front}'
    for family in range(11):
        for visual in range(18):
            assert len({enemy(model,family,f,visual) for f in range(3)})==3
            for orientation,step in enumerate((None,*range(16))):
                frames=[enemy(model,family,f,visual,step) for f in range(3)]
                at=motion_source('enemy_motion_sources',orientation*11+family)+2220+visual*6+model*3
                assert ROM[at:at+3]==bytes(tile_mask(a,b) for a,b in combinations(frames,2)),(model,family,visual,step)
    for pose in range(25):assert len({player(model,f,pose) for f in range(5)})==5,(model,pose)
for damage in range(3):
    for orientation in range(41):
        pose,step=(orientation,None) if orientation<25 else (0,orientation-25)
        frames=[player(1,f,pose,step,damage) for f in range(5)]
        at=symbol('player_tile_deltas')+(damage*41+orientation)*20
        assert ROM[at:at+20]==b''.join(tile_mask(a,b).to_bytes(2,'little') for a,b in combinations(frames,2)),(damage,orientation)

def run(cgb):
    model=0 if cgb else 1;mode='cgb' if cgb else 'dmg';stage=0;age=100;front=1;rolling=False;step=0;forced_tick=0
    symbols={k:v&65535 for k,v in SYMBOLS.items()}
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb);gb.set_emulation_speed(0)
    def read(name):return gb.memory[symbols['_'+name]]
    def tiles(name,count,index=0):
        start=0x8000+gb.memory[symbols['_'+name]+index]*16
        return bytes(gb.memory[start:start+count])
    def put(name,data):
        for i,v in enumerate(data):gb.memory[symbols['_'+name]+i]=v
    def fixture(_):
        for name,value in dict(stage_id=stage,stage_due=0,health=3,invincible=0,px=80,py=100,
                               bank_stage=0,bank_amount=0,spawn_timer=200,selected_targets=0).items():put(name,[value])
        put('stage_frames',[244,1]);put('stage_time',[244,1])
        if stage not in (2,10,18,22):put('enemies',[1,age if front else 132-age,44,64,0,0,front,0,0,0]+[0]*10)
        put('incoming',[0]*16);put('shots',[0]*16);put('missile',[0]*8);put('missile2',[0]*8)
        if rolling:
            put('roll_active',[1]);put('roll_step',[step]);put('roll_phase',[step]);put('roll_frames',[2]);put('roll_phase_started',[0]);put('roll_direction',[1]);put('tick',[forced_tick])
    try:
        gb.tick(300);gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(40)
        gb.hook_register(0,symbols['_render'],fixture,None)
        for stage in range(23):
            gb.tick(40)
            if stage in (2,10,18,22):
                assert not read('enemies') and not read('incoming'),'Landing/refueling must stay clear';continue
            family=min(stage//2,10);assert read('enemy_design')==family
            seen_player=set();seen_enemy=set();seen_colors=set()
            for _ in range(100):
                gb.tick(1)
                pose=read('player_pose');pf=read('player_animation');ef=read('enemy_animation');visual=read('enemy_visual')
                if pose<15 and player_vram(gb)==player(model,pf,pose):
                    seen_player.add(pf)
                    if cgb and [gb.memory[0xFE03+i*4]&7 for i in range(12)]==player_colors(pf,pose):seen_colors.add(pf)
                if visual<18 and tiles('enemy_tiles',96)==enemy(model,family,ef,visual):seen_enemy.add(ef)
            assert seen_player==set(range(5)) and seen_enemy=={0,1,2},f'{mode} stage {stage+1}: missing animated frames {seen_player}/{seen_enemy}'
            if cgb:assert seen_colors==set(range(5)),'All five player frames need matching CGB material colors'
            gb.screen.image.save(ROOT/f'build/{mode}-enemy-stage-{stage+1:02d}.png')
        # Exercise every bank source and sparse delta during real rendering,
        # including restoring frame 0 after frame 1 at an unchanged angle.
        rolling=True
        for family in range(11):
            stage=family*2+1
            for step in range(16):
                for front in (0,1):
                    for age in ((20,60,100) if step in (1,5,9,13) else (100,)):
                        visual=front*9+(2 if age<38 else 1 if age<93 else 0)*3
                        count=(1 if age<38 else 4 if age<93 else 6)*16
                        for forced_tick in (0,2,4,6,8,6,4,2,0):
                            forced_frame=(0,2,1,2)[(forced_tick>>2)&3]
                            pf=(0,3,1,4,2,4,1,3)[(forced_tick>>1)&7]
                            expected=enemy(model,family,forced_frame,visual,step)[:count]
                            for _ in range(100):
                                gb.tick(1)
                                colors_ok=not cgb or ([gb.memory[0xFE03+i*4]&7 for i in range(12)]==player_colors(pf,0,step) and [gb.memory[0xFE03+(12+i)*4]&7 for i in range(count//16)]==enemy_colors(family,forced_frame,visual,step)[:count//16])
                                if read('enemy_design')==family and read('enemy_visual')==visual and read('enemy_animation')==forced_frame and read('roll_loaded')==step and tiles('enemy_tiles',count)==expected and player_vram(gb)==player(model,pf,0,step) and colors_ok:break
                            else:raise AssertionError(f'{mode}: rolled delta mismatch family={family} step={step} front={front} frame={forced_frame} scale={age}')
        print(f'{mode.upper()}: all stage-pair designs, five player/three enemy frames, landing/refuel suppression passed')
    finally:gb.stop(save=False)
run(False);run(True)
print('All eleven silhouettes remain distinct at every distance on DMG/CGB')

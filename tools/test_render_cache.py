"""Resident aircraft frames, four-phase DMA reuse and WRAM/stack separation."""
from pathlib import Path
from pyboy import PyBoy
from aircraft_reference import SYMBOLS,player,enemy,player_vram
ROOT=Path(__file__).resolve().parents[1]
S={k:v&65535 for k,v in SYMBOLS.items()}

def run(cgb):
    g=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=True,cgb=cgb)
    g.set_emulation_speed(0)
    forced_tick=0;uploads=0;low_stack=0xE000;stage=3;bank=1
    def read(n):return g.memory[S['_'+n]]
    def put(n,v):
        for i,x in enumerate(v):g.memory[S['_'+n]+i]=x
    def fixture(_):
        for n,v in dict(stage_id=stage,stage_due=0,health=3,invincible=0,px=80,py=100,bank_stage=bank,
                        bank_amount=0,spawn_timer=200,tick=forced_tick,selected_targets=0,player_pitch=0).items():put(n,[v])
        put('stage_frames',[244,1]);put('stage_time',[244,1])
        put('enemies',[1,100,44,64,0,0,1,0,0,0, 1,100,116,64,0,0,1,0,0,0])
        put('incoming',[0]*16);put('shots',[0]*16);put('missile',[0]*8);put('missile2',[0]*8)
    def blit(_):
        nonlocal uploads,low_stack
        uploads+=1;low_stack=min(low_stack,g.register_file.SP)
    def stack(_):
        nonlocal low_stack
        low_stack=min(low_stack,g.register_file.SP)
    def tiles(tile,count):return bytes(g.memory[0x8000+tile*16:0x8000+tile*16+count])
    try:
        g.tick(300);g.button_press('start');g.tick(8);g.button_release('start');g.tick(40)
        g.hook_register(0,S['_render'],fixture,None)
        g.hook_register(0,S['_aircraft_blit'],blit,None)
        for name in ('_scenery_vblank','_sprites_commit','_hUGE_dosound'):
            address=SYMBOLS[name];g.hook_register(address>>16,address&65535,stack,None)
        g.tick(24);stage=1;bank=0;uploads=0
        maps={};misses=[]
        def miss(_):
            a=S['_cgb_dma_maps'];ptr=g.memory[a]|g.memory[a+1]<<8
            misses.append((read('map_view'),read('map_angle'),read('map_phase'),read('map_roll'),hex(ptr)))
        g.hook_register(0,S['_scenery_expand_cgb'],miss,None)
        # Exercise all aircraft frames and ground phases. A held phase should
        # need no repeated uploads even on models streaming between slots.
        for cycle in range(3):
            for forced_tick in range(16):
                g.tick(24)
                settled=uploads;g.tick(8)
                assert uploads==settled,'Held aircraft frames must reuse their VRAM slots'
                for _ in range(16):
                    if g.memory[0xFE02]==read('player_tile'):break
                    g.tick(1)
                pf=(0,3,1,4,2,4,1,3)[forced_tick&7]
                assert player_vram(g)==player(0 if cgb else 1,pf,0)
                for i in range(2):
                    ef=(0,2,1,2)[((forced_tick>>1)+i*2)&3]
                    tile=g.memory[S['_enemy_tiles']+i]
                    assert tile in (12+i*6,82+i*6)
                    assert tiles(tile,96)==enemy(0 if cgb else 1,0,ef,9)
                assert g.memory[0xFE02]==read('player_tile'),(
                    f'Presented OAM must select the resident player frame: {cgb=} {forced_tick=} '
                    f'actual={g.memory[0xFE00:0xFE04]} shadow={g.memory[0xC000:0xC004]} '
                    f'next={g.memory[S["_next_oam"]:S["_next_oam"]+4]} slot={read("player_tile")} {cycle=}')
                player_tile=read('player_tile')
                player_slots=range(0,96,12) if cgb else (0,58,70)
                assert player_tile in player_slots
                if cgb:
                    phase=read('world_phase');a=S['_cgb_dma_maps'];ptr=g.memory[a]|g.memory[a+1]<<8
                    assert not ptr&15
                    maps[phase]=ptr
        # Linker globals include the DMA cache; keep ample measured stack margin.
        end=SYMBOLS['s__INITIALIZED']+SYMBOLS['l__INITIALIZED']
        assert low_stack-end>=512,f'Insufficient WRAM stack margin: {low_stack-end}'
        if cgb:
            assert len(maps)==8 and len(set(maps.values()))==1, (maps,misses)
            neutral=maps[0];geometry={}
            for bank in (1,2,3,0):
                g.tick(36)
                a=S['_cgb_dma_maps'];geometry[bank]=g.memory[a]|g.memory[a+1]<<8
            assert geometry[0]==neutral and len(set(geometry.values()))==4,(geometry,misses)
        print(f'{"CGB" if cgb else "DMG"}: held frames reuse slots, correct resident art/OAM, stack margin >= {low_stack-end} bytes; DMA cache checked={cgb}')
    finally:g.stop(save=False)
run(False);run(True)

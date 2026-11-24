"""Open-sky canyon art, exact shared hazards, wall damage and camera direction."""
from pathlib import Path
import json,hashlib
from pyboy import PyBoy
from canyon_geometry import section,blocked
from generate_stages import world
ROOT=Path(__file__).resolve().parents[1]
ROM=(ROOT/'build/afterburner.gb').read_bytes()
S={p[1]:int(p[2],16) for line in (ROOT/'build/afterburner.noi').read_text().splitlines() if len(p:=line.split())==3 and p[0]=='DEF'}
for stage in (7,15):
    for phase in range(4):
        pixels=world(stage,phase,materials=True)
        assert all(v>>2!=4 for row in pixels[:48] for v in row),'Canyon walls must not fill the sky'
        for y,row in enumerate(pixels):
            for x,v in enumerate(row):assert (v>>2==4 and bool(v&3))==blocked(stage,x,y),(stage,x,y)

def run(cgb):
    g=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb);g.set_emulation_speed(0)
    stage=7;x=80;y=88;bank=0;protected=True;force=True;clock=512;hits=0;fatal_health=None;probe=False
    def read(n):return g.memory[S['_'+n]&65535]
    def put(n,v):
        for i,a in enumerate(v):g.memory[(S['_'+n]&65535)+i]=a
    def fixture(_):
        if not force:return
        for n,v in dict(stage_id=stage,stage_due=0,stage_wave_goal=0,px=x,py=y,bank_stage=bank,bank_amount=(0,250,244,6,12)[bank],spawn_timer=0).items():put(n,[v])
        put('stage_time',[clock&255,clock>>8]);put('stage_frames',[clock&255,clock>>8])
        if protected:put('health',[3]);put('invincible',[255])
        if probe:put('health',[3]);put('invincible',[0])
        if fatal_health is not None:put('health',[fatal_health])
    def hit(_):
        nonlocal hits
        if not read('invincible') and read('px')==x and read('py')==y and read('bank_stage')==bank and read('stage_id')==stage:hits+=1
    def scroll():return g.memory[0xFF42]
    def wait(predicate,limit=240):
        for _ in range(limit):
            g.tick(1)
            if predicate():return
        raise AssertionError((cgb,read('state'),read('health'),read('invincible')))
    try:
        g.tick(300);g.button_press('start');g.tick(8);g.button_release('start');g.tick(50)
        g.hook_register(0,S['_update'],fixture,None)
        a=S['_player_hit'];g.hook_register(a>>16,a&65535,hit,None)
        # Actual SCY across the entire flight box. Source horizon is y=62.
        positions=[]
        for y in (64,76,88,100,108):
            wait(lambda:read('world_view')==stage and not read('stage_loading') and scroll()==(y-64)*3//8)
            g.tick(12);positions.append((y,scroll(),62-scroll()))
            assert scroll()==(y-64)*3//8
        assert [v[2] for v in positions]==sorted((v[2] for v in positions),reverse=True)
        assert positions[0][2]-positions[-1][2]==16,'Pitch must move the horizon more than the previous 11px range'
        y=88
        for stage in (7,15):
            x=80;bank=0;protected=True;g.tick(160)
            assert not read('enemies') and not g.memory[(S['_enemies']&65535)+10]
            assert not read('incoming') and not g.memory[(S['_incoming']&65535)+8]
            g.screen.image.resize((640,576),resample=0).save(ROOT/f'build/{"cgb" if cgb else "dmg"}-canyon-run-{stage+1}.png')
            protected=False;put('health',[3]);put('invincible',[0]);before=hits;g.tick(120)
            assert hits==before and read('health')==3,'Centered level flight must be safe'
            # Each wall costs one hull point; contact cooldown prevents per-frame damage.
            for x in (40,120):
                put('health',[3]);put('invincible',[0]);before=hits
                wait(lambda:hits>before);assert read('health')==2 and read('invincible')>0
                g.tick(20);assert read('health')==2
            # Entry grace leaves time to move back inside the canyon.
            clock=30;x=40;put('health',[3]);put('invincible',[0]);before=hits;g.tick(24)
            assert hits==before and read('health')==3
            clock=512;x=80
        # Turns require active steering, and every exposed tile column is valid.
        stage=7;bank=0;y=88;protected=True;x=80
        for clock,offset in ((512,0),(640,40),(768,0),(896,-40),(1024,0)):
            wait(lambda:g.memory[0xFF43]==(offset&255));g.tick(12)
            wait(lambda:not read('map_pending'))
            for row in range(4,18):
                for col in range(20,32):
                    edge=19 if col<26 else 0
                    assert g.memory[0x9800+row*32+col]==g.memory[0x9800+row*32+edge], 'Canyon overscan must repeat a valid edge tile'
                    if cgb:assert g.memory[1,0x9800+row*32+col]==g.memory[1,0x9800+row*32+edge]
        protected=False
        for clock,x,expected in ((640,80,True),(640,48,False),(896,80,True),(896,120,False)):
            put('health',[3]);put('invincible',[0]);before=hits;g.tick(24)
            assert (hits>before)==expected, 'The bend must threaten a stationary jet and permit steering clear'
        clock=512;x=80
        # Match actual damage to independent source geometry across the full
        # flight box and all five normal banking angles on both CPUs.
        protected=False;probe=True
        for stage in (7,15):
            probe=False;protected=True;x=80;y=88;bank=0
            wait(lambda:read('world_view')==stage and not read('stage_loading'));g.tick(24)
            protected=False;probe=True
            for y in (64,88,108):
                for bank in range(5):
                    b=(0,-1,-3,1,3)[bank]
                    for x in (40,60,80,100,120):
                        expected=False
                        for dx,dy in ((0,0),(-8,-4),(8,-4),(-8,4),(8,4)):
                            xx=x+dx;yy=y+dy+(y-64)*3//8
                            expected|=blocked(stage,(xx-b*(yy-64)//2)%256,yy+b*(xx-80)//2)
                        before=hits;g.tick(12)
                        assert (hits>before)==expected,(cgb,stage,x,y,bank,expected,hits-before,read('state'),read('stage_loading'))
        probe=False;y=88;bank=0
        # A late wall impact enters the same fatal explosion/menu as a missile.
        stage=7;x=40;fatal_health=1;put('invincible',[0]);wait(lambda:read('state')==5)
        fatal_health=None;force=False;assert read('health')==0
        wait(lambda:read('state')==3);g.button_press('start');g.tick(8);g.button_release('start')
        wait(lambda:read('state')==1 and not read('stage_loading'))
        assert read('health')==3 and read('stage_id')==7 and read('invincible')>0
        # Check the real inverted flight controls, not only injected positions.
        g.button_press('down');g.tick(48);g.button_release('down');g.tick(18)
        assert read('py')==64 and scroll()==0
        g.button_press('up');g.tick(78);g.button_release('up');g.tick(18)
        assert read('py')==108 and scroll()==16
        print(f'{"CGB" if cgb else "DMG"}: open sky, obstacle-only runs, both walls, entry/contact grace, fatal explosion/continue, 16px reversed horizon travel passed')
    finally:g.stop(save=False)
run(False);run(True)
(ROOT/'build/canyon-validation.json').write_text(json.dumps(dict(rom_sha256=hashlib.sha256(ROM).hexdigest(),stages=[8,16],models=['DMG','CGB'],open_sky=True,wall_damage=True,horizon_travel_pixels=16),indent=2)+'\n')

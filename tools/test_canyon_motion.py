"""Presented perspective wall flow, approaching pillar OAM, alpha hits and pause."""
from pathlib import Path
import json,hashlib
from pyboy import PyBoy
from PIL import Image
from generate_stages import world
from canyon_geometry import blocked
from aircraft_reference import pillar
ROOT=Path(__file__).resolve().parents[1]
S={p[1]:int(p[2],16) for line in (ROOT/'build/afterburner.noi').read_text().splitlines() if len(p:=line.split())==3 and p[0]=='DEF'}
for stage in (7,15):
    for target in (64,48):
        ys=[]
        for phase,q in zip((0,3,2,1),range(target,target-16,-4)):
            y=44+3072//q;ys.append(y)
            assert world(stage,phase,materials=True)[y][16]&3==2
        assert ys==sorted(ys) and len(set(ys))==4
    assert (44+3072//36)-(44+3072//48)>(44+3072//52)-(44+3072//64),'Foreground bands must move farther per step'

def run(cgb):
    g=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb);g.set_emulation_speed(0)
    clock=384;protected=True;x=80;capture=[];errors=[];bank_angle=0;forced_roll=False;step=0;force_fixture=True
    def read(n):return g.memory[S['_'+n]&65535]
    def put(n,v):
        for i,b in enumerate(v):g.memory[(S['_'+n]&65535)+i]=b
    def fixture(_):
        if not force_fixture:return
        for n,v in dict(stage_id=15,stage_due=0,stage_wave_goal=0,px=x,py=88,bank_amount=(0,250,244,6,12)[bank_angle],bank_stage=bank_angle,spawn_timer=200,selected_targets=0).items():put(n,[v])
        put('stage_frames',[clock&255,clock>>8]);put('stage_time',[clock&255,clock>>8]);put('enemies',[0]*20);put('incoming',[0]*16)
        put('shots',[0]*16);put('missile',[0]*8);put('missile2',[0]*8)
        if protected:put('health',[3]);put('invincible',[255])
    def render_fixture(_):
        if not force_fixture:return
        put('roll_active',[int(forced_roll)])
        if forced_roll:put('roll_step',[step])
    def queued(_):
        if read('stage_id')!=15:return
        a=S['_sprite_commands']&65535
        commands=[list(g.memory[a+i*5:a+i*5+5]) for i in range(read('sprite_count'))]
        capture[:]=commands
        if len(commands)>40:errors.append('OAM queue overflow')
    def wait(predicate,limit=300):
        for _ in range(limit):
            g.tick(1)
            if predicate():return
        raise AssertionError((cgb,read('state'),read('world_view')))
    try:
        g.tick(300);g.button_press('start');g.tick(8);g.button_release('start');g.tick(50)
        g.hook_register(0,S['_update'],fixture,None)
        g.hook_register(0,S['_render'],render_fixture,None)
        a=S['_sprites_batch'];g.hook_register(a>>16,a&65535,queued,None)
        wait(lambda:read('world_view')==15 and not read('stage_loading'));g.tick(30)
        bases=[];sizes=set();frames=[]
        for age in (132,152,176,200,224,248):
            clock=256+age;g.tick(24)
            commands=[c for c in capture if 12<=c[0]<24 and 94<=c[3]<=125]
            assert commands,'A near pillar must occupy the idle enemy sprite slots'
            first=next(c for c in commands if c[0]==12)
            height=24 if age<208 else 32
            bases.append(first[2]+height);sizes.add(2 if age<168 else 3 if age<208 else 4)
            frames.append(g.screen.image.copy().resize((480,432),Image.Resampling.NEAREST))
            for yy in range(128):
                assert sum(0<g.memory[0xFE00+i*4]<160 and g.memory[0xFE00+i*4]-16<=yy<g.memory[0xFE00+i*4]-8 for i in range(40))<=10
        assert bases==sorted(bases) and len(set(bases))==len(bases),(cgb,bases)
        assert len(sizes)==3,'Approaching pillars must grow through the larger scale levels'
        # Check the actual active scale in its selected CGB/DMG VRAM bank.
        def check_pillar_art(orientation):
            time=g.memory[S['_stage_time']&65535]|g.memory[(S['_stage_time']&65535)+1]<<8
            age=time&255;near=0 if age>=128 else 1
            for id,xx,yy,tile,prop in capture:
                if not (12<=id<24 or 32<=id<36):continue
                actor=near if id<24 else 1-near;age=(time+actor*128)&255
                size=0 if age<64 else 1 if age<128 else 2 if age<168 else 3 if age<208 else 4
                formation=((time+actor*128)>>8)%6;style=formation%3
                index=id-(12 if id<24 else 32);offset=((31,27,21,12,0)[size]+index)*16
                expected=pillar(0 if cgb else 1,style,orientation)[offset:offset+16]
                bank=1 if cgb and prop&8 else 0
                actual=bytes(g.memory[bank,0x8000+tile*16:0x8000+(tile+1)*16])
                assert actual==expected,(cgb,orientation,style,size,id,tile,bank)
        for bank_angle in range(5):
            g.tick(24);check_pillar_art(bank_angle)
        bank_angle=0;forced_roll=True
        for step in range(16):
            g.tick(24);check_pillar_art(5+step)
        forced_roll=False
        # Find an actual opaque pillar pixel at jet height, then fly into it.
        clock=446;x=80;g.tick(30);opaque=[]
        for id,xx,yy,tile,prop in capture:
            if not 12<=id<24 or not yy<=88<yy+8:continue
            at=0x8000+tile*16+(88-yy)*2;vb=1 if cgb and prop&8 else 0;lo,hi=g.memory[vb,at],g.memory[vb,at+1]
            for bit in range(8):
                if (lo|hi)&(128>>bit) and 40<=xx+bit<=120:opaque.append(xx+bit)
        assert opaque,'A foreground pillar must cross the player flight box'
        x=opaque[len(opaque)//2];protected=False;put('health',[3]);put('invincible',[0])
        wait(lambda:read('health')<3);assert read('health')==2
        protected=True;g.tick(24)
        occupied=set()
        for id,xx,yy,tile,prop in capture:
            if not 12<=id<24:continue
            vb=1 if cgb and prop&8 else 0
            for dy in range(8):
                at=0x8000+tile*16+dy*2;mask=g.memory[vb,at]|g.memory[vb,at+1]
                for dx in range(8):
                    if mask&(128>>dx):occupied.add((xx+dx,yy+dy))
        drift=g.memory[0xFF43];drift=drift if drift<128 else drift-256;scroll=g.memory[0xFF42]
        safe=[]
        for candidate in range(40,121):
            samples=[(candidate+dx,88+dy) for dx,dy in ((0,0),(-10,-6),(10,-6),(-10,6),(10,6))]
            if all(not blocked(15,(xx+drift)%256,yy+scroll) and not any((xx+dx,yy+dy) in occupied for dx in (-1,0,1) for dy in (-1,0,1)) for xx,yy in samples):safe.append(candidate)
        assert safe,'Every formation must leave a usable escape lane'
        x=max(safe,key=lambda value:abs(value-x));g.tick(24);protected=False;put('health',[3]);put('invincible',[0]);g.tick(24)
        assert read('health')==3,'Steering away from the visible pillar must avoid damage'
        protected=True
        g.button_press('start');g.tick(8);g.button_release('start');g.tick(20);assert read('state')==2
        stamp=g.screen.image.copy().tobytes();g.tick(90);assert g.screen.image.tobytes()==stamp,'Pause must freeze canyon motion'
        assert not errors,errors
        g.button_press('start');g.tick(8);g.button_release('start');g.tick(20)
        assert read('state')==1
        # A real-time four-second loop, sampled every four display frames.
        frames=[]
        for i in range(64):
            clock=256+i*4;g.tick(4)
            frames.append(g.screen.image.copy().resize((480,432),Image.Resampling.NEAREST))
        force_fixture=False;put('stage_due',[1]);g.tick(50)
        wait(lambda:read('stage_id')==16 and not read('stage_loading'))
        if cgb:
            values=[];saved=g.memory[0xFF6A]
            for i in range(48,56):g.memory[0xFF6A]=i;values.append(g.memory[0xFF6B])
            g.memory[0xFF6A]=saved
            expected=[r|(gg<<5)|(b<<10) for r,gg,b in ((0,0,0),(9,26,31),(25,28,29),(1,3,7))]
            assert [int.from_bytes(bytes(values[i:i+2]),'little') for i in range(0,8,2)]==expected,'Leaving the canyon must restore enemy aircraft colors'
        frames[0].save(ROOT/f'build/{"cgb" if cgb else "dmg"}-canyon-forward-preview.gif',save_all=True,append_images=frames[1:],duration=67,loop=0)
        print(f'{"CGB" if cgb else "DMG"}: pillar bases {bases}, growing scales, opaque-pixel impact/avoidance, OAM/scanline budget and pause passed')
    finally:g.stop(save=False)
run(False);run(True)
(ROOT/'build/canyon-motion-validation.json').write_text(json.dumps(dict(rom_sha256=hashlib.sha256((ROOT/'build/afterburner.gb').read_bytes()).hexdigest(),models=['DMG','CGB'],perspective_wall_flow=True,moving_pillars=True,alpha_collisions=True),indent=2)+'\n')

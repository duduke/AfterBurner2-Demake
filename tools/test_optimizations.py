"""Exact projection, precomputed patches, consistent clocks and atomic OAM QA."""
from pathlib import Path
import re
from pyboy import PyBoy
from graphics_layout import MAP_OFFSET,CGB_MAP_OFFSET,CGB_ATTR_OFFSET,CGB_ROLL_BANK

ROOT=Path(__file__).resolve().parents[1]
rom=(ROOT/'build/afterburner.gb').read_bytes()
symbols={p[1]:int(p[2],16) for line in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}
assert symbols['s__GSFINAL']+symbols['l__GSFINAL']<=0x4000, 'Fixed ROM startup code must not overlap bank 1'
table=(ROOT/'src/roll_tables.h').read_text()
def products(name):
    body=table.split(name)[1].split('= {')[1].split('};')[0]
    return list(map(int,re.findall(r'-?\d+',body)))
xs=products('project_x');ys=products('project_y')
C=(256,237,181,98,0,-98,-181,-237,-256,-237,-181,-98,0,98,181,237)
for step in range(16):
    sine=(step+12)&15
    for x in range(160):
        for y in range(128):
            a=xs[step*160+x]-ys[sine*128+y];b=xs[sine*160+x]+ys[step*128+y]
            assert -32768<=a<=32767 and -32768<=b<=32767
            assert a==(x-80)*C[step]-(y-64)*C[sine]
            assert b==(x-80)*C[sine]+(y-64)*C[step]

def check_spans(base,map_offset,n,span_offset=None):
    maps=[rom[base+map_offset+i*360:base+map_offset+(i+1)*360] for i in range(n)]
    spans=base+(map_offset+n*360 if span_offset is None else span_offset);total=0
    for i,m in enumerate(maps):
        for row in range(18):
            changed=[x for x in range(20) if m[row*20+x]!=maps[(i-1)%n][row*20+x]]
            x,width=rom[spans+(i*18+row)*2:spans+(i*18+row)*2+2]
            expected=(min(changed),max(changed)-min(changed)+1) if changed else (0,0)
            assert (x,width)==expected;total+=width
    return total/n
for view in range(25):
    for angle in range(5):check_spans((3+view*5+angle)*16384,MAP_OFFSET,4)
    for angle in range(5):
        base=(3+view*5+angle)*16384
        check_spans(base,CGB_MAP_OFFSET,4,CGB_ATTR_OFFSET+1440)
        check_spans(base,CGB_ATTR_OFFSET,4,CGB_ATTR_OFFSET+1440+144)
    check_spans((130+view)*16384,0,16)
    check_spans((CGB_ROLL_BANK+view)*16384,0,16,11520)
    check_spans((CGB_ROLL_BANK+view)*16384,5760,16,12096)
assert check_spans((3+23*5)*16384,MAP_OFFSET,4)<270, 'Ocean animation should transfer materially less than 360 cells'

def run(cgb):
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb)
    gb.set_emulation_speed(0);updates=0;stressing=False;fixture_applied=False;reference=[];commits=0;errors=[];edges=False
    def read(name):return gb.memory[symbols['_'+name]&65535]
    def put(name,values):
        for i,value in enumerate(values):gb.memory[(symbols['_'+name]&65535)+i]=value&255
    def update(_):
        nonlocal updates
        updates+=1;put('invincible',[255]);put('stage_id',[1]);put('stage_frames',[244,1]);put('stage_time',[244,1]);put('stage_due',[0])
    def stress(_):
        nonlocal fixture_applied
        if not stressing:return
        fixture_applied=True
        for name,value in dict(px=80,py=88,bank_amount=0,bank_stage=0,invincible=0,reticle_x=80,reticle_y=88,selected_targets=3,lock=0).items():put(name,[value])
        put('enemies',[1,100,64,88,0,0,1,0,0,0, 1,32,96,88,0,0,0,0,0,0])
        put('incoming',[1,20,60,88,60,88,80,92, 1,20,100,88,100,88,80,92])
        put('shots',[1,70,88,1,70,88,80,88, 1,90,88,1,90,88,80,88])
        put('missile',[1,76,88,1,76,88,64,88]);put('missile2',[1,84,88,1,84,88,96,88])
    def queued(_):
        nonlocal reference
        if not stressing or not fixture_applied:return
        base=symbols['_sprite_commands']&65535
        if edges:
            # Saturate through line 127, then force partial-span rejections
            # and verify that a failed claim leaves line 119 available.
            commands=[[i,8*i%152,y,i,0] for i,y in enumerate([120]*10+[121,127,128,119]+[112]*10)]
            put('sprite_count',[len(commands)])
            put('sprite_commands',[byte for command in commands for byte in command])
        commands=[list(gb.memory[base+i*5:base+i*5+5]) for i in range(read('sprite_count'))]
        if not edges and len(commands)!=35:errors.append(('combat allocation',len(commands)))
        counts=[0]*128;reference={}
        for id,x,y,tile,prop in commands:
            if cgb and id<24 and prop<2:prop=gb.memory[(symbols['_aircraft_active_colors']&65535)+id]
            if cgb and id<12 and read('player_vram_bank'):prop|=8
            lines=range(y,min(y+8,128))
            if any(counts[line]>=10 for line in lines):continue
            for line in lines:counts[line]+=1
            reference[id]=[(y+16)&255,(x+8)&255,tile,prop]
    def commit(_):
        nonlocal commits
        if not stressing or not read('sprites_ready'):return
        commits+=1
        if commits<6:return
        base=symbols['_next_oam']&65535
        for i in range(40):
            data=list(gb.memory[base+i*4:base+i*4+4])
            if i in reference:
                if data!=reference[i]:errors.append((i,data,reference[i]))
            elif data[0]:errors.append(('not hidden',i,data))
    try:
        gb.tick(300);gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(40)
        if cgb:assert gb.memory[0xFF4D]&128, 'CGB must enable double-speed mode'
        gb.hook_register(0,symbols['_update']&65535,update,None)
        gb.tick(60);before=updates;gb.tick(600);count=updates-before
        assert abs(count-200)<=4,f'Gameplay must run at 20 Hz in both modes: {count} updates in ten seconds'
        gb.hook_register(0,symbols['_render']&65535,stress,None)
        address=symbols['_sprites_batch'];gb.hook_register(address>>16,address&65535,queued,None)
        gb.hook_register(0,symbols['_sprites_commit']&65535,commit,None)
        stressing=True
        for _ in range(150):
            gb.tick(1)
            for y in range(128):
                assert sum(0<gb.memory[0xFE00+i*4]<160 and gb.memory[0xFE00+i*4]-16<=y<gb.memory[0xFE00+i*4]-8 for i in range(40))<=10
        assert commits>20 and not errors,f'Batched OAM must match atomic priority allocation: {errors[:3]}'
        assert all(gb.memory[0xFE00+i*4] for i in range(12)), 'Player must retain priority under sprite congestion'
        edges=True;commits=0
        gb.tick(40)
        assert commits>8 and not errors,f'Partial scanline claims must stay atomic: {errors[:3]}'
        print(f'{"CGB" if cgb else "DMG"}: CPU mode, shared 20 Hz clock, atomic sprite priority and scanline limit passed ({count} updates/10s)')
    finally:gb.stop(save=False)

run(False);run(True)
print('All 327680 visible projections exactly match; every normal/roll patch span covers the original map differences')

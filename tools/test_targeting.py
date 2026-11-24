"""Exercise persistent bounds-based multi-lock and independent missile targets."""
from pathlib import Path
from pyboy import PyBoy
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
symbols={p[1]:int(p[2],16)&0xFFFF for line in (ROOT/'build/afterburner.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}

def enemy(age=30,lane=0,direction=1,active=1,pattern=0):return [active,age,80,62,0,lane&255,direction,pattern,0,0]
def run(cgb):
    mode='cgb' if cgb else 'dmg'
    gb=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=False,cgb=cgb)
    gb.set_emulation_speed(0);pending={};frozen=None;player=(80,88);stage=1;picture=None
    snapshots=[];held=set()
    request=0;applied=-1
    def read(name):return gb.memory[symbols['_'+name]]
    def block(name,length):
        address=symbols['_'+name]
        return list(gb.memory[address:address+length])
    def put(name,values):
        if isinstance(values,int):values=[values]
        for i,value in enumerate(values):pending[symbols['_'+name]+i]=value&255
    def direct(name,values):
        for i,value in enumerate(values):gb.memory[symbols['_'+name]+i]=value&255
    def fixture(_):
        nonlocal applied
        applied=request
        direct('px',[player[0]]);direct('py',[player[1]])
        direct('stage_id',[stage]);direct('stage_time',[44,1]);direct('stage_frames',[44,1])
        direct('stage_due',[0]);direct('health',[3]);direct('invincible',[0]);direct('tick',[0])
        direct('incoming',[0]*16);direct('spawn_timer',[200])
        if frozen is not None:direct('enemies',frozen)
        for address,value in pending.items():gb.memory[address]=value
        pending.clear()
    def observed(_):
        if picture is not None:
            depth=picture
            direct('px',[80]);direct('py',[108]);direct('bank_stage',[0]);direct('bank_amount',[0])
            direct('reticle_x',[80]);direct('reticle_y',[84]);direct('selected_targets',[3]);direct('lock',[0])
            direct('enemies',[1,depth,45,60,0,0,1,0,0,0, 1,132-depth,115,82,0,0,0,0,0,1])
            if depth==130:
                gb.memory[symbols['_enemies']+3]=118;gb.memory[symbols['_enemies']+13]=124
            direct('incoming',[1,20,30,104,30,104,80,108, 1,45,140,44,140,44,80,108])
            direct('shots',[1,74,86,1,74,86,80,84, 1,86,86,1,86,86,80,84])
            direct('missile',[1,60,102,1,60,102,45,60]);direct('missile2',[1,100,104,1,100,104,115,82])
        snapshots.append(dict(request=applied,buttons=read('buttons_down'),mask=read('selected_targets'),lock=read('lock'),ammo=read('ammo'),score=read('score'),
            paths=block('enemies',20),shots=block('shots',16),incoming=block('incoming',16),
            first=list(gb.memory[symbols['_missile']:symbols['_missile']+8]),
            second=list(gb.memory[symbols['_missile2']:symbols['_missile2']+8]),
            targets=(read('missile_target'),read('missile_target2'))))
    def step(keys=()):
        nonlocal held,request
        keys=set(keys)
        for key in held-keys:gb.button_release(key)
        for key in keys-held:gb.button_press(key)
        held=keys;before=len(snapshots);request+=1
        bits={'right':1,'left':2,'up':4,'down':8,'a':16,'b':32,'select':64,'start':128}
        expected=sum(bits[k] for k in keys)
        for _ in range(80):
            gb.tick(1)
            if len(snapshots)>before and snapshots[-1]['request']==request and snapshots[-1]['buttons']==expected:return snapshots[-1]
        raise AssertionError(f'{mode}: no gameplay update')
    def setup(enemies,xy=(80,88),mask=0,ammo=12):
        nonlocal frozen,player,stage
        frozen=enemies;player=xy;stage=1
        put('selected_targets',mask);put('ammo',ammo);put('score',[0,0]);put('cooldown',200)
        put('shots',[0]*16);put('missile',[0]*8);put('missile2',[0]*8)
        put('enemy_visual',[255,255]);put('lock',2)
    def assert_sprite_limit():
        for y in range(128):
            assert sum(0<gb.memory[0xFE00+i*4]<160 and gb.memory[0xFE00+i*4]-16<=y<gb.memory[0xFE00+i*4]-8 for i in range(40))<=10
    try:
        gb.tick(300);gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(40)
        gb.hook_register(0,symbols['_update'],fixture,None)
        gb.hook_register(0,symbols['_render'],observed,None)
        # Small front aircraft at (88,61): its right edge touches the 8x8
        # logical reticle. One pixel farther must not select it, on either model.
        setup(enemy(lane=12)+enemy(active=0));assert step()['mask']==0
        setup(enemy(lane=11)+enemy(active=0));assert step()['mask']==1
        player=(120,108);assert step()['mask']==1, 'Selection must persist after moving away'
        # Medium aircraft use their larger current bounds, rather than the old
        # fixed 22x20 proximity region.
        setup(enemy(age=49,lane=13)+enemy(active=0));assert step()['mask']==0
        setup(enemy(age=49,lane=12)+enemy(active=0));assert step()['mask']==1
        # Sweep across two distinct aircraft and retain both selections.
        setup(enemy(lane=-16)+enemy(lane=16),xy=(64,88));assert step()['mask']==1
        player=(96,88);assert step()['mask']==3
        player=(120,108);assert step()['mask']==3
        gb.button_press('start');gb.tick(8);gb.button_release('start');gb.tick(40)
        assert read('state')==2 and read('selected_targets')==3
        gb.button_press('b');gb.tick(10);gb.button_release('b');gb.tick(10)
        assert read('ammo')==12 and not read('missile') and not read('missile2'), 'Paused salvos must not fire'
        gb.button_press('start');gb.tick(8);gb.button_release('start')
        for _ in range(200):
            gb.tick(1)
            if read('state')==1 and not read('stage_loading') and not read('music_paused'):break
        assert read('state')==1 and read('selected_targets')==3
        fired=step(('b',));assert fired['ammo']==10 and fired['first'][0] and fired['second'][0]
        assert fired['targets']==(0,1), 'Each missile needs its own assigned target'
        step();again=step(('b',));assert again['ammo']==10, 'Do not spend ammunition on duplicate in-flight targets'
        frozen=None
        for _ in range(90):
            result=step()
            if result['first'][0]:assert result['targets'][0]==0
            if result['second'][0]:assert result['targets'][1]==1
            if result['score']==20:break
        assert result['score']==20 and result['mask']==0, 'Both moving targets must be destroyed and deselected'
        assert step()['first'][0]==0 and step()['second'][0]==0
        # One round launches exactly one missile; the other enemy stays selected.
        setup(enemy(lane=-16)+enemy(lane=16),xy=(120,108),mask=3,ammo=1)
        step();result=step(('b',))
        assert result['ammo']==0 and result['first'][0] and not result['second'][0] and result['mask']==3
        step();assert step(('b',))['ammo']==0
        # No selected target: B cannot consume ammunition or launch a missile.
        setup(enemy(lane=-16)+enemy(lane=16),xy=(120,108));step();result=step(('b',))
        assert result['ammo']==12 and not result['first'][0] and not result['second'][0]
        # A departing or destroyed target cancels only its own tracking missile.
        setup(enemy(active=0)+enemy(lane=16),xy=(120,108),mask=3)
        put('missile',[1,70,100,1,0,0,0,0]);put('missile2',[1,120,100,1,0,0,0,0])
        put('missile_target',0);put('missile_target2',1)
        result=step();assert not result['first'][0] and result['second'][0] and result['mask']==2
        frozen=enemy(active=0)+enemy(active=0)
        result=step();assert not result['second'][0] and result['mask']==0
        # New-wave slot reuse cannot inherit the previous aircraft's lock.
        put('selected_targets',3);put('spawn_timer',0)
        result=step();assert result['mask']==0
        # Ground-service stages clear all selections and both missiles.
        setup(enemy()+enemy(),xy=(80,88),mask=3);stage=2
        put('missile',[1,70,100,1,0,0,0,0]);put('missile2',[1,90,100,1,0,0,0,0])
        result=step();assert result['mask']==0 and not result['first'][0] and not result['second'][0]
        # Compare every age of the stock paths with the original signed formulas.
        for pattern in (0,1):
            for direction in (0,1):
                setup(enemy(active=0)+enemy(active=0))
                for age in range(1,133):
                    lanes=(-24,24)
                    frozen=sum((enemy(age-1,lane,direction,pattern=pattern) for lane in lanes),[])
                    depth=age if direction else 132-age
                    expected=[80+(int(lane*(66-age)*(32+depth)/5280) if pattern
                                  else int(lane*(32+depth)/80)) for lane in lanes]
                    update=step()
                    assert [update['paths'][slot] for slot in (2,12)]==expected, (pattern,direction,age)
        # Exercise both projectile lifetimes with signed deltas on both axes.
        setup(enemy(active=0)+enemy(active=0))
        for age in range(1,49):
            put('incoming',[1,age-1,0,0,255,0,10,50, 1,age-1,0,0,0,255,210,210])
            if age<=12:
                put('shots',[1,0,0,age-1,255,0,10,50, 1,0,0,age-1,0,255,210,210])
            update=step()
            for name,life,axes in (('incoming',48,(2,3)),('shots',12,(1,2))):
                if age>life:continue
                for slot,(x0,y0,x1,y1) in enumerate(((255,0,10,50),(0,255,210,210))):
                    x,y=[update[name][slot*8+axis] for axis in axes]
                    assert (x,y)==(x0+int((x1-x0)*age/life),y0+int((y1-y0)*age/life)), (name,age)
        # Every aircraft scale has two independent pairs of opposing brackets.
        # Their four released OAM slots must stay available for future effects.
        stage=1
        for picture in (20,60,100,130):
            for _ in range(12):step()
            gb.tick(3);assert_sprite_limit()
            assert all(gb.memory[0xFE00+i*4] for i in range(32,36)), 'Both pairs of brackets must be visible'
            assert [gb.memory[0xFE00+i*4+2] for i in range(32,36)]==[38,41]*2
            assert all(not gb.memory[0xFE00+i*4] for i in range(36,40)), 'Two locks must release four OAM slots'
            assert all(gb.memory[0xFE00+i*4]<=136 for i in range(32,36)), 'Brackets must not cover the status window'
            assert gb.memory[0xFE00+28*4+2]==26, 'Two locks must leave reticle and boxes in separate OAM slots'
            gb.screen.image.save(ROOT/f'build/{mode}-multi-lock-{picture}.png')
        print(f'{mode.upper()}: bounds overlap, persistent two-target selection, salvos, independent homing, ammunition, target loss, services and OAM passed')
    finally:gb.stop(save=False)

run(False);run(True)
sheet=Image.new('RGB',(960,240),(12,20,30));draw=ImageDraw.Draw(sheet)
for i,mode in enumerate(('dmg','cgb')):
    draw.text((i*480+8,4),f'{mode.upper()} two-target lock',fill='white')
    sheet.paste(Image.open(ROOT/f'build/{mode}-multi-lock-60.png').resize((240,216),Image.Resampling.NEAREST),(i*480+120,20))
sheet.save(ROOT/'build/multi-lock-preview.png')

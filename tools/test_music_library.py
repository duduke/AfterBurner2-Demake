"""Real title controls, every additional music order, stereo and stage selection."""
from pathlib import Path
import json,math,wave,subprocess,hashlib
import numpy as np
from pyboy import PyBoy
ROOT=Path(__file__).resolve().parents[1];ROM=(ROOT/'build/afterburner.gb').read_bytes()
S={p[1]:int(p[2],16) for line in (ROOT/'build/afterburner.noi').read_text().splitlines() if len(p:=line.split())==3 and p[0]=='DEF'}
REPORT=json.loads((ROOT/'assets/music/library.json').read_text());results=[]

def bank_offset(bank,address):
    return bank*16384+address-0x4000

def check_takeoff_arrangement():
    report=REPORT['tracks'][0]
    table=S['_final_takeoff_patterns']
    start=bank_offset(table>>16,table&65535)
    slides=gates=noise_attacks=0
    for order in range(report['source_orders']):
        for ch in range(4):
            at=start+order*12+ch*3
            pattern=bank_offset(ROM[at],int.from_bytes(ROM[at+1:at+3],'little'))
            for row in range(pattern,pattern+192,3):
                _,control,param=ROM[row:row+3]
                effect=control&15
                slides+=ch<2 and effect in (1,2) and param>0
                gates+=ch<3 and effect==14 and param>0
                noise_attacks+=ch==3 and control>>4!=0
    assert slides==report['pitch_slide_rows']>0
    assert gates==report['source_gate_rows']>0
    assert noise_attacks==sum(report['percussion_attacks'].values())
    assert set(report['percussion_attacks'])=={'10','11'}

check_takeoff_arrangement()

def run(cgb):
    g=PyBoy(str(ROOT/'build/afterburner.gb'),window='null',sound_emulated=True,cgb=cgb);g.set_emulation_speed(0)
    errors=[];seen=set();selected=0;expected_count=66
    def read(n):return g.memory[S['_'+n]&65535]
    def word(n):a=S['_'+n]&65535;return g.memory[a]|g.memory[a+1]<<8
    def put(n,v):
        for i,x in enumerate(v):g.memory[(S['_'+n]&65535)+i]=x
    def tap(key):
        expected=(1 if read('state') in (0,2) else 2) if key=='start' else None
        g.button_press(key);g.tick(6);g.button_release(key);g.tick(12)
        if expected is not None:
            for _ in range(200):
                if read('state')==expected and not read('stage_loading'):break
                g.tick(1)
    def verify(_):
        try:
            order=g.memory[(S['_hUGE_mute_mask']&65535)+6]>>1
            assert read('music_track')==selected and order<expected_count
            assert read('music_loaded_order')==order
            bank=read('music_bank');table=word('music_order_table')
            at=bank*16384+table-0x4000+order*12
            for ch in range(4):
                b=ROM[at+ch*3];ptr=int.from_bytes(ROM[at+ch*3+1:at+ch*3+3],'little');offset=b*16384+ptr-0x4000
                a=(S['_music_pattern_buffer']&65535)+ch*192
                assert bytes(g.memory[a:a+192])==ROM[offset:offset+192],(order,ch)
            seen.add(order)
        except Exception as error:errors.append(str(error))
    try:
        g.tick(300);assert read('state')==0 and read('music_track')==0
        # Actual background art above prompts; all title sprites are hidden.
        base=S['_intro_map' if cgb else '_intro_dmg_map'];offset=(base>>16)*16384+(base&65535)-0x4000
        assert bytes(g.memory[0x9800+y*32+x] for y in range(14) for x in range(20))==ROM[offset:offset+280]
        assert not any(g.memory[0xFE00+i*4] for i in range(40))
        g.screen.image.resize((640,576),resample=0).save(ROOT/f'build/{"cgb" if cgb else "dmg"}-startup.png')
        for index,report in enumerate(REPORT['tracks'],1):
            tap('right');selected=index;expected_count=report['source_orders'];seen.clear();errors.clear()
            assert read('music_track')==selected and read('music_start_track')==selected
            assert read('music_bank')==171
            g.hook_register(0,S['_hUGE_dosound'],verify,None)
            # Restart at the first order through a real left/right selection pair.
            g.hook_deregister(0,S['_hUGE_dosound']);tap('left');tap('right')
            g.hook_register(0,S['_hUGE_dosound'],verify,None)
            previous=0;loop=None;clips=[];duration=report['expected_rom_duration_seconds']
            for frame in range(math.ceil((duration+3)*59.7275)):
                g.tick(1,False,True)
                assert g.memory[0xFF12]>>4<=7 and g.memory[0xFF21]>>4<=9
                assert g.memory[0xFF1C]&0x60!=0x20
                if 32*59.7275<=frame<54*59.7275:clips.append(g.sound.ndarray.copy())
                order=g.memory[(S['_hUGE_mute_mask']&65535)+6]>>1
                if previous==expected_count-1 and order==0:loop=frame;break
                previous=order
            assert loop is not None and abs(loop/59.7275-duration)<3
            assert seen==set(range(expected_count)) and not errors,(seen,errors[:3])
            samples=np.concatenate(clips).astype(np.int16);ac=samples.astype(float)-samples.mean(axis=0)
            assert np.sqrt(np.mean(ac*ac))>2 and np.sqrt(np.mean((ac[:,0]-ac[:,1])**2))>1
            if cgb:
                name=('final-takeoff','super-stripe')[index-1];raw=ROOT/f'build/{name}-raw.wav';out=ROOT/f'build/{name}-preview.wav'
                with wave.open(str(raw),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(g.sound.sample_rate);w.writeframes((samples*128).astype('<i2').tobytes())
                subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw),'-af','highpass=f=20,volume=2,alimiter=limit=0.95',str(out)],check=True)
            g.hook_deregister(0,S['_hUGE_dosound'])
            results.append(dict(model='CGB' if cgb else 'DMG',title=report['title'],orders_verified=len(seen),loop_seconds=loop/59.7275,rms=float(np.sqrt(np.mean(ac*ac))),stereo_difference_rms=float(np.sqrt(np.mean((ac[:,0]-ac[:,1])**2)))))
            print(f'{"CGB" if cgb else "DMG"}: {report["title"]}, every {expected_count} order streamed exactly, loop {loop/59.7275:.2f}s, stereo and quiet mix passed')
        # Wrap selection in both directions, then start with the chosen score.
        tap('right');assert read('music_track')==0
        tap('left');assert read('music_track')==2
        tap('start');assert read('state')==1 and read('music_track')==2,(read('state'),read('music_track'),read('stage_loading'))
        # Pause freezes the chosen song and resume continues it.
        tap('start');assert read('state')==2
        t=word('music_ticks');g.tick(120);assert word('music_ticks')==t
        tap('start');assert read('state')==1;g.tick(30);assert word('music_ticks')>t
        for stage,track in ((8,0),(16,1)):
            put('stage_id',[stage-1]);put('stage_due',[1]);g.tick(50)
            assert read('stage_id')==stage and read('music_track')==track
        # Isolate cannon ownership from unrelated enemy explosions/impacts.
        def clear_threats(_):
            put('health',[3]);put('invincible',[255]);put('enemies',[0]*20);put('incoming',[0]*16)
        g.hook_register(0,S['_update'],clear_threats,None)
        g.button_press('a');borrowed=0
        for _ in range(120):
            g.tick(1);borrowed|=g.memory[(S['_hUGE_mute_mask']&65535)]
        g.button_release('a');g.tick(30)
        assert borrowed&2 and borrowed&8 and not read('pulse_sfx_frames') and not read('noise_sfx_frames'),(borrowed,read('pulse_sfx_frames'),read('noise_sfx_frames'),read('state'))
        assert read('music_track')==1 and read('music_bank')==171
        print(f'{"CGB" if cgb else "DMG"}: title selection/wrap, chosen starting score, pause/resume and stage-block rotation passed')
    finally:g.stop(save=False)
run(False);run(True)
(ROOT/'build/music-library-validation.json').write_text(json.dumps(dict(rom_sha256=hashlib.sha256(ROM).hexdigest(),results=results,title_and_stage_controls=True,gameplay_sfx_sharing=True),indent=2)+'\n')

"""Validate real ROM audio, source-song looping, pause, restart and SFX sharing."""
from pathlib import Path
import json
import math
import subprocess
import wave
import argparse
import re
import numpy as np
from pyboy import PyBoy

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--rom',type=Path,default=ROOT/'build/afterburner.gb')
parser.add_argument('--metadata',type=Path,default=ROOT/'assets/music/conversion.json')
parser.add_argument('--output-dir',type=Path,default=ROOT/'build')
args=parser.parse_args();args.output_dir.mkdir(parents=True,exist_ok=True)
metadata=json.loads(args.metadata.read_text())
order_count=metadata['source_orders'];restart_order=metadata.get('restart_order',2)
rom=args.rom.read_bytes()
symbols={p[1]:int(p[2],16) for line in args.rom.with_suffix('.noi').read_text().splitlines()
         if len(p:=line.split())==3 and p[0]=='DEF'}
for name in ('_main','_audio_restart','_hUGE_dosound'):
    assert symbols[name]<0x4000, f'{name} must remain in fixed ROM0'

def run(cgb):
    gb=PyBoy(str(args.rom),window='null',sound_emulated=True,cgb=cgb)
    gb.set_emulation_speed(0)
    verified_orders=set();bend_errors=[];bend_seen=set();expected_bend={};bend_writes=0;forced_mute=None;mute_test_done=False
    def byte(name): return gb.memory[symbols['_'+name]]
    def word(name):
        address=symbols['_'+name];return gb.memory[address]|gb.memory[address+1]<<8
    def tap(key):
        expected=(2 if byte('state')==1 else 1) if key=='start' else None
        gb.button_press(key);gb.tick(8);gb.button_release(key);gb.tick(40)
        if expected is not None:
            for _ in range(180):
                if byte('state')==expected and not byte('stage_loading') and byte('music_paused')==(expected==2):break
                gb.tick(1)
    def verify_cache(_):
        nonlocal forced_mute
        if forced_mute is not None:gb.memory[symbols['_hUGE_mute_mask']]=forced_mute;forced_mute=None
        assert gb.memory[0xFF25]==(0xFE if byte('pulse_sfx_frames') else 0xDE), 'Stereo routing was not applied before playback'
        order=gb.memory[symbols['_hUGE_mute_mask']+6]>>1
        assert order<order_count and byte('music_loaded_order')==order
        descriptor=2*16384+(symbols['_music_patterns']&0xFFFF)-0x4000+order*12
        for ch in range(4):
            bank=rom[descriptor+ch*3]
            pointer=int.from_bytes(rom[descriptor+ch*3+1:descriptor+ch*3+3],'little')
            offset=bank*16384+pointer-0x4000
            cache=symbols['_music_pattern_buffer']+ch*192
            assert bytes(gb.memory[cache:cache+192])==rom[offset:offset+192], f'Wrong streamed pattern at order {order}, channel {ch}'
        verified_orders.add(order)
    gb.hook_register(0,symbols['_hUGE_dosound'],verify_cache,None)
    if '_music_bend' in symbols:
        folder=args.rom.parent
        text=(folder/'music_expression.h').read_text()
        offsets=list(map(int,re.search(r'bend_order_offsets\[\]=\{([^}]+)',text)[1].split(',')))
        mapping=list(map(int,re.search(r'bend_curve_map\[\]=\{([^}]+)',text)[1].split(',')))
        values=list(map(int,re.findall(r'\d+',(folder/'bend_curves.c').read_text().split('={')[1])))
        def begin_bend(_):
            nonlocal forced_mute,mute_test_done
            try:
                channel=gb.register_file.D;local=gb.register_file.E;tick=gb.register_file.A
                order=gb.memory[symbols['_hUGE_mute_mask']+6]>>1
                curve=mapping[offsets[order]+local];period=values[curve*6+min(tick,5)]
                bend_seen.add(curve)
                # One explicit ownership test: a borrowed pulse channel must
                # receive no bend writes until it is returned to the driver.
                if channel==1 and not mute_test_done:
                    forced_mute=gb.memory[symbols['_hUGE_mute_mask']]
                    gb.memory[symbols['_hUGE_mute_mask']]=forced_mute|2;mute_test_done=True
                muted=bool(gb.memory[symbols['_hUGE_mute_mask']]&(1<<channel))
                expected_bend[channel]=(period,muted)
            except Exception as error:bend_errors.append(str(error))
        start=symbols['_music_bend']&65535;bank=symbols['_music_bend']>>16
        gb.hook_register(bank,start,begin_bend,None)
        code=rom[bank*16384+start-0x4000:bank*16384+start-0x4000+256]
        for register,channel,high in ((0x13,0,False),(0x14,0,True),(0x18,1,False),(0x19,1,True)):
            matches=[i for i in range(len(code)-1) if code[i:i+2]==bytes((0xE0,register))]
            assert len(matches)==1,'Expected one actual APU write per frequency byte'
            def write_bend(_,channel=channel,high=high):
                nonlocal bend_writes
                period,muted=expected_bend.get(channel,(0,True));actual=gb.register_file.A
                wanted=(period>>8)&7 if high else period&255
                if muted or actual!=wanted:bend_errors.append((channel,high,actual,wanted,muted))
                bend_writes+=1
            gb.hook_register(bank,start+matches[0],write_bend,None)
    try:
        for _ in range(300):
            gb.tick(1)
            if byte('music_ready') and gb.memory[0xFF40]&0x80:break
        assert byte('music_ready')==1 and byte('state')==0
        # Driver 6.1.3 layout, verified against the vendored assembly:
        # mute mask +5 = row, +6 = current order (byte offset, twice UI index).
        order_address=symbols['_hUGE_mute_mask']+6
        row_address=order_address-1
        buffers=[];seen=set();last_order=0;loop_frame=None
        frames=math.ceil((metadata['expected_rom_duration_seconds']+5)*59.7275)
        for frame in range(frames):
            gb.tick(1,False,True)
            assert gb.memory[0xFF12]>>4 <=7, 'Melody exceeded the quieter lead mix'
            assert gb.memory[0xFF1C]&0x60 != 0x20, 'Wave instrument exceeded the quieter half-volume mix'
            assert gb.memory[0xFF21]>>4 <=9, 'Music percussion exceeded the softened mix'
            if frame<5400: buffers.append(gb.sound.ndarray.copy())
            order=gb.memory[order_address];row=gb.memory[row_address]
            assert order%2==0 and order<order_count*2 and row<64, 'Invalid music order/row'
            seen.add(order//2)
            if last_order==(order_count-1)*2 and order==restart_order*2:
                loop_frame=frame;break
            last_order=order
        assert seen==set(range(order_count)), f'Song sequence lost orders: {seen}'
        assert verified_orders==seen, 'Not every order passed the WRAM streaming check'
        assert loop_frame is not None, f'Song must loop to restart order {restart_order}; last order {last_order}, row {row}'
        if '_music_bend' in symbols:
            assert not bend_errors and len(bend_seen)==metadata['bend_curves'],f'MIDI curves/APU writes incorrect: {bend_errors[:3]}, {len(bend_seen)} curves'
            assert bend_writes>100 and mute_test_done,'Must exercise bent frequencies and borrowed-channel ownership'
        expected=metadata['expected_rom_duration_seconds']
        assert abs(loop_frame/59.7275-expected)<3, 'Unexpected song tempo/duration'
        samples=np.concatenate(buffers).astype(np.int16)
        ac=samples.astype(float)-samples.mean(axis=0)
        assert np.sqrt(np.mean(ac*ac))>2, 'Music output is silent or stuck DC'
        assert len(np.unique(samples))>20, 'Missing audio dynamics'
        stereo_difference=float(np.sqrt(np.mean((ac[:,0]-ac[:,1])**2)))
        assert stereo_difference>0.5, 'Stereo music must have different left/right content'
        if not cgb:
            raw=args.output_dir/'afterburner-music-raw.wav'
            with wave.open(str(raw),'wb') as output:
                output.setnchannels(2);output.setsampwidth(2);output.setframerate(gb.sound.sample_rate)
                output.writeframes((samples*256).tobytes())
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw),'-af',
                            'highpass=f=20,volume=2,alimiter=limit=0.95',str(args.output_dir/'afterburner-music-preview.wav')],check=True)
        restarts=word('music_restarts');tap('start')
        assert byte('state')==1 and word('music_restarts')==restarts+1
        assert word('music_ticks')<80, 'Music must restart with a new run'
        gb.tick(180)  # Carrier-launch sequence precedes enemy waves.
        gb.button_press('a');pulse_muted=False;noise_muted=False
        for _ in range(360):
            gb.tick(1);mask=gb.memory[symbols['_hUGE_mute_mask']]
            pulse_muted|=bool(mask&2);noise_muted|=bool(mask&8)
        gb.button_release('a');gb.tick(20)
        assert pulse_muted, 'Gun must temporarily borrow pulse channel 2'
        assert noise_muted, 'Enemy missiles must temporarily borrow noise channel 4'
        assert not byte('pulse_sfx_frames'), 'Gun channel must return to music'
        before=word('music_ticks');gb.tick(30)
        assert word('music_ticks')>before, 'SFX must not stop the music player'
        tap('start');assert byte('state')==2
        frozen=word('music_ticks');gb.tick(60)
        assert word('music_ticks')==frozen and gb.memory[0xFF25]==0, 'Pause must freeze/silence music'
        tap('start');assert byte('state')==1
        for _ in range(60):
            if word('music_ticks')>frozen:break
            gb.tick(1)
        # The driver can immediately cut an individual voice on the resumed
        # song row; the mixer need not still be 0xFF after that driver tick.
        assert word('music_ticks')>frozen and not byte('music_paused') and gb.memory[0xFF25]!=0, 'Resume must restart playback and enable the audio mixer'
        result=dict(mode='CGB' if cgb else 'DMG',rms=float(np.sqrt(np.mean(ac*ac))),
                    stereo_difference_rms=stereo_difference,
                    loop_seconds=None if loop_frame is None else loop_frame/59.7275,orders_seen=len(seen),bend_curves_verified=len(bend_seen),bend_apu_writes=bend_writes)
        print(result)
        return result
    finally:gb.stop(save=False)

results=[run(False),run(True)]
(args.output_dir/'audio-validation.json').write_text(json.dumps(results,indent=2)+'\n')

"""Arrange the supplied four-channel XM for hUGETracker v6 / hUGEDriver.

No external Python dependencies. Song notes/order are retained; sampled timbres
are approximated with pulse/noise instruments and 32-sample waveforms. The
conversion report records compromises and channel allocation.
"""
from pathlib import Path
import argparse
import collections
import hashlib
import json
import math
import struct

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/music'
EMPTY=(90,0,0,0)
TONES={1,2,3,4,8}
DRUMS={9,10,11}

def read_xm(path):
    data=path.read_bytes()
    assert data[:17]==b'Extended Module: ', 'Not an XM module'
    u16=lambda p:struct.unpack_from('<H',data,p)[0]
    u32=lambda p:struct.unpack_from('<I',data,p)[0]
    length,restart,channels,np,ni,flags,speed,bpm=struct.unpack_from('<8H',data,64)
    assert channels==4 and speed==3 and bpm==139, 'This arrangement targets Afterburner.xm'
    pos=60+u32(60); patterns=[]
    for _ in range(np):
        header=u32(pos); rows=u16(pos+5); size=u16(pos+7); ptr=pos+header; end=ptr+size
        pattern=[]
        for row in range(rows):
            cells=[]
            for channel in range(channels):
                values=[0]*5
                if size:
                    flag=data[ptr];ptr+=1
                    if flag&128:
                        for i in range(5):
                            if flag&(1<<i):values[i]=data[ptr];ptr+=1
                    else:values=[flag,*data[ptr:ptr+4]];ptr+=4
                cells.append(values)
            pattern.append(cells)
        assert ptr==end
        patterns.append(pattern);pos=end
    instruments=[]
    for _ in range(ni):
        header=u32(pos); name=data[pos+4:pos+26].split(b'\0')[0].decode('latin1').strip(); count=u16(pos+27)
        samples=[]
        if count:
            sh=u32(pos+29); ptr=pos+header; sampleptr=ptr+count*sh
            for i in range(count):
                size=u32(ptr); loop=u32(ptr+4); looplen=u32(ptr+8); bits=data[ptr+14]
                assert not bits&16, 'Unexpected 16-bit sample'
                value=0; decoded=[]
                for delta in data[sampleptr:sampleptr+size]:
                    value=(value+delta)&255; decoded.append(value-256 if value>=128 else value)
                samples.append(dict(loop=loop,looplen=looplen,relative=struct.unpack_from('b',data,ptr+16)[0],
                                    volume=data[ptr+12],pcm=decoded))
                sampleptr+=size;ptr+=sh
            pos=sampleptr
        else:pos+=header
        instruments.append(dict(name=name,samples=samples))
    assert pos==len(data)
    return dict(title=data[17:37].decode('latin1').strip(' \0'),orders=list(data[80:80+length]),
                restart=restart,speed=speed,bpm=bpm,patterns=patterns,instruments=instruments,sha256=hashlib.sha256(data).hexdigest())

def pitch(note,wave=False):
    # 128-sample loops at XM relative-note +24 give approximately concert pitch
    # at the XM note name. hUGE's note zero is C3; XM's note 1 is C0.
    # The driver's C_3 table starts at ~65.4 Hz on pulse / ~32.7 Hz on wave.
    result=note-25+(12 if wave else 0)
    while result<0:result+=12
    while result>71:result-=12
    return result

def convert_pattern(pattern, report):
    channels=[[] for _ in range(4)]
    current=[1]*4; memory=[{} for _ in range(4)]; last_owner=[2,1,None,None]
    last_inst=[1,1,1,1]; last_note=[24]*4
    volumes=[64]*4; output_volumes=[7,10,8,0]
    for r,cells in enumerate(pattern):
        output=[list(EMPTY) for _ in range(4)]
        for src,(note,inst,vol,effect,param) in enumerate(cells):
            if inst:current[src]=inst
            if inst:volumes[src]=64
            if 0x10<=vol<=0x50:volumes[src]=vol-0x10
            if effect in (1,2,3,4,6,10):
                if param:memory[src][effect]=param
                else:param=memory[src].get(effect,0)
            instrument=current[src]
            dest=0 if src==2 else 1 if src==1 else 2
            if instrument in DRUMS:
                if 1<=note<=96:
                    # Noise priorities: snare > kick > hi-hat on shared rows.
                    rank={9:2,10:3,11:1}[instrument]
                    prior=output[3][1]
                    if not prior or rank>prior:
                        output[3]=[{9:40,10:24,11:58}[instrument],rank,0,0]
                    report['percussion_events']+=1
                if dest<2 and last_owner[dest]==src and (note or inst):
                    output[dest]=[90,0,12,0]
                continue
            if instrument not in TONES: continue
            if src==3 and output[2][0]!=90:
                report['overlapping_wave_notes_reduced']+=1;continue
            target=output[dest]
            if note==97:
                if last_owner[dest]==src:target[:]=[90,0,12,0]
                continue
            if 1<=note<=96:
                target[0]=pitch(note,dest==2)
                target[1]=5 if instrument==8 else instrument
                last_note[dest]=target[0];last_inst[dest]=target[1];last_owner[dest]=src
                report['tonal_note_events']+=1
                if note<(13 if dest==2 else 25):report['low_notes_raised_one_or_more_octaves']+=1
            elif last_owner[dest]!=src:continue
            elif inst:
                target[1]=5 if instrument==8 else instrument
            fx,fp=0,0
            if effect==0 and param:fx,fp=0,param
            elif effect in (1,2,3):
                period=131072/(65.4064*2**(last_note[dest]/12))
                fx=effect;fp=max(1,min(255,round(param*period*math.log(2)/192))) if param else 0
            elif effect in (4,6):
                # hUGE vibrato alternates pitches; this approximates XM's sine LFO.
                p=param if effect==4 else memory[src].get(4,0x24)
                fx,fp=4,(max(0,15-(p>>4))<<4)|max(1,min(15,(p&15)))
                if effect==6: report['combined_vibrato_volume_slide_approximations']+=1
            elif effect==10 and param:
                up=param>>4; down=param&15
                level=round(volumes[src]*12/64)
                if dest==0:level=min(level,7)
                if dest==2:level=min(level,8)
                if level!=output_volumes[dest] or note:
                    fx,fp=12,level;output_volumes[dest]=level
                volumes[src]=max(0,min(64,volumes[src]+(up-down)*2))
            elif effect not in (0,8,13,16):report['other_effects'][str(effect)]+=1
            if 0x10<=vol<=0x50 and not (fx or fp):fx,fp=12,round((vol-0x10)*12/64)
            if dest==2 and fx==12:fp=min(fp,8)
            if dest==0:
                if target[1]:target[1]+=5  # Separate quiet lead copies; harmony keeps its instruments.
                if fx==12:fp=min(fp,7)
            target[2:]=[fx,fp]
        # Preserve break rows. Driver encodes break target row+1.
        breaks=[((p>>4)*10+(p&15)) for _,_,_,e,p in cells if e==13]
        if breaks:
            output[3][2:]=[13,min(64,breaks[-1]+1)]
        # XM 139 BPM/speed 3 -> ~3.223 vblanks/row. Two extra ticks per nine
        # rows give ~139.17 BPM at 59.7275 Hz, avoiding timer ISR contention.
        ticks=3+int(((r+1)*2)//9 > (r*2)//9)
        # Set every row: keeps repeated pattern entry tempo deterministic.
        free=next((i for i in (3,2,1,0) if not (output[i][2] or output[i][3])),None)
        if free is not None:output[free][2:]=[15,ticks]
        else:report['rows_without_tempo_slot']+=1
        for ch in range(4):channels[ch].append(tuple(output[ch]))
    while len(channels[0])<64:
        for ch in range(4):channels[ch].append(EMPTY)
    if len(pattern)<64 and not any(cell[2]==13 for cell in (c[len(pattern)-1] for c in channels)):
        row=list(channels[3][len(pattern)-1]);row[2:]=[13,1];channels[3][len(pattern)-1]=tuple(row)
    return channels

def ss(text):
    value=text.encode('utf8')[:255]
    return bytes([len(value)])+value+bytes(255-len(value))
def u32(n):return struct.pack('<I',n)

def uge_instrument(kind,index):
    name=('Pulse '+str(index+1)) if kind==0 else ('XM wave '+str(index+1)) if kind==1 else ('Hi-hat','Snare','Kick')[min(index,2)]
    vol=(7 if 5<=index<10 else 10) if kind==0 else (5,9,9)[min(index,2)] if kind==2 else 0
    if kind==0 and 5<=index<10:
        name='Quiet lead '+str(index-4)
        index-=5
    duty=(2,1,0,2,2)[min(index,4)]
    # The same v6 record layout is used for all three instrument types.
    record=u32(kind)+ss(name)+u32(0)+bytes([0,vol])+u32(1)+bytes([2 if kind==2 else 0])+u32(0)+u32(0)+u32(0)+bytes([duty if kind==0 else 0])
    record+=u32(2 if kind==1 else 0)+u32(min(index,4) if kind==1 else 0)+u32(0)+bytes([0])
    record+=b''.join(u32(90)+u32(0)+u32(0)+u32(0)+bytes([0]) for _ in range(64))
    return record

def build(path):
    song=read_xm(path); OUT.mkdir(parents=True,exist_ok=True)
    report=collections.defaultdict(int);report['other_effects']=collections.Counter()
    converted=[convert_pattern(p,report) for p in song['patterns']]
    pool=[]; orders=[[] for _ in range(4)]
    for position,p in enumerate(song['orders']):
        for ch in range(4):
            data=list(converted[p][ch])
            if position==len(song['orders'])-1 and ch==3:
                last=next((r for r,cells in enumerate(song['patterns'][p]) if any(c[3]==13 for c in cells)),len(song['patterns'][p])-1)
                # hUGEDriver 6.1.3 uses a one-based next-order command value.
                data[last]=(data[last][0],data[last][1],11,song['restart']+1)
            key=tuple(data)
            if key not in pool:pool.append(key)
            orders[ch].append(pool.index(key))
    waveforms=[]
    for number in (1,2,3,4,8):
        sample=song['instruments'][number-1]['samples'][0]
        pcm=sample['pcm'][sample['loop']:sample['loop']+sample['looplen']]
        lo,hi=min(pcm),max(pcm)
        waveforms.append([round((pcm[i*len(pcm)//32]-lo)*15/(hi-lo or 1)) for i in range(32)])
    waveforms += [[0]*32 for _ in range(16-len(waveforms))]
    result=u32(6)+ss('Afterburner - Game Boy arrangement')+ss('Dubmood / Razor 1911; original: David Lowe')+ss('Arranged from supplied Afterburner.xm. Pulse lead/harmony, wave bass, noise drums. See conversion.json for approximations.')
    result+=b''.join(uge_instrument(kind,index) for kind in range(3) for index in range(15))
    result+=bytes(v for wave in waveforms for v in wave)+u32(3)+bytes([0])+u32(0)+u32(len(pool))
    for i,pattern in enumerate(pool):
        result+=u32(i)
        for note,inst,fx,param in pattern:result+=u32(note)+u32(inst)+u32(0)+u32(fx)+bytes([param])
    for order in orders:result+=u32(len(order)+1)+b''.join(u32(v) for v in order)+u32(0)
    result+=u32(0)*16
    (OUT/'afterburner.uge').write_bytes(result)
    used_rows=[next((r+1 for r,cells in enumerate(song['patterns'][p]) if any(c[3]==13 for c in cells)),len(song['patterns'][p])) for p in song['orders']]
    ticks=0; tempo=3
    for p,count in zip(song['orders'],used_rows):
        for row in range(count):
            for ch in range(4):
                cell=converted[p][ch][row]
                if cell[2]==15:tempo=cell[3]
            ticks+=tempo
    report.update(source_sha256=song['sha256'],source_title=song['title'],source_orders=len(song['orders']),
                  source_patterns=len(song['patterns']),uge_patterns=len(pool),estimated_driver_bytes=len(pool)*192+len(song['orders'])*8+400,
                  source_bpm=song['bpm'],source_speed=song['speed'],approx_bpm=sum(used_rows)*3*2.5*59.7275/ticks,
                  source_used_rows=sum(used_rows),source_duration_seconds=sum(used_rows)*3*2.5/song['bpm'],
                  expected_rom_duration_seconds=ticks/59.7275,
                  mix=dict(wave_output_level='50 percent; pattern volume commands capped to half level',noise_start_volumes=[5,9,9],pulse_melody='7 of 15; separate lead instruments and capped pattern volumes',pulse_harmony='unchanged',gameplay_sound_effects='unchanged'),
                  allocation=['XM channel 3 melody -> pulse 1','XM channel 2 harmony -> pulse 2','XM channels 1/4 melodic parts -> wave','XM percussion instruments 9/10/11 -> noise'],
                  approximations=['Sampled timbres replaced with Game Boy instruments; waveform loops downsampled to 32 4-bit samples.',
                  'Notes below the pulse/wave hardware range octave-folded upward.','XM stereo panning and global volume not reproduced.',
                  'Pitch slide and vibrato rates approximated in Game Boy frequency units.','Combined vibrato/volume-slide keeps vibrato.',
                  'Sample volume envelopes are not copied; row volumes/slides are quantized to hardware levels.'])
    (OUT/'conversion.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('xm',type=Path);build(parser.parse_args().xm)

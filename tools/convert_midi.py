"""Reproducible MIDI-to-hUGE arrangement for the supplied After Burner score."""
from pathlib import Path
from collections import Counter, defaultdict, deque
import argparse
import bisect
import hashlib
import json
import math
import struct

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/music'
EMPTY=(90,0,0,0)
FPS=59.7275

def read_midi(path):
    data=path.read_bytes()
    assert data[:4]==b'MThd', 'Expected a Standard MIDI File'
    length=struct.unpack_from('>I',data,4)[0]
    fmt,count,division=struct.unpack_from('>HHH',data,8)
    assert fmt in (0,1) and not division&0x8000, 'Expected synchronous PPQN MIDI'
    tracks=[];events=[];pos=8+length
    for track in range(count):
        assert data[pos:pos+4]==b'MTrk'
        size=struct.unpack_from('>I',data,pos+4)[0];pos+=8;end=pos+size
        tick=0;running=None;name='';track_events=[]
        def vlq():
            nonlocal pos
            value=0
            for _ in range(4):
                byte=data[pos];pos+=1;value=(value<<7)|(byte&127)
                if byte<128:return value
            raise ValueError('Invalid MIDI variable-length integer')
        while pos<end:
            tick+=vlq();status=data[pos]
            if status>=128:
                pos+=1
                if status<240:running=status
            else:
                assert running is not None
                status=running
            if status==255:
                kind=data[pos];pos+=1;n=vlq();payload=data[pos:pos+n];pos+=n
                if kind==3:name=payload.decode('latin1').strip('\0 ')
                event=(tick,track,'meta',kind,payload)
            elif status in (240,247):
                n=vlq();payload=data[pos:pos+n];pos+=n
                event=(tick,track,'sysex',status,payload)
            else:
                kind=status>>4;channel=status&15;n=1 if kind in (12,13) else 2
                payload=tuple(data[pos:pos+n]);pos+=n
                event=(tick,track,kind,channel,payload)
            track_events.append(event);events.append(event)
        assert pos==end
        tracks.append(dict(name=name,events=track_events,end_tick=tick))
    assert pos==len(data)
    events.sort(key=lambda e:(e[0],e[1]))
    tempos=[(0,500000)]
    for tick,_,kind,number,payload in events:
        if kind=='meta' and number==81:tempos.append((tick,int.from_bytes(payload,'big')))
    tempo_by_tick=dict(tempos);tempos=sorted(tempo_by_tick.items())
    ticks=[t for t,_ in tempos];seconds=[0.0]
    for (a,tempo),(b,_) in zip(tempos,tempos[1:]):seconds.append(seconds[-1]+(b-a)*tempo/division/1e6)
    def time(tick):
        i=bisect.bisect_right(ticks,tick)-1
        return seconds[i]+(tick-ticks[i])*tempos[i][1]/division/1e6
    programs=[0]*16;volumes=[100]*16;expression=[127]*16;sustain=[False]*16
    active=defaultdict(deque);held=[[] for _ in range(16)];notes=[];bends=[]
    def finish(note,tick):
        note['end_tick']=tick;note['start']=time(note['tick']);note['end']=time(tick)
        if note['end']>note['start']:notes.append(note)
    for tick,track,kind,ch,payload in events:
        if kind==12:programs[ch]=payload[0]
        elif kind==14:bends.append((tick,ch,(payload[0]|payload[1]<<7)-8192))
        elif kind==11:
            control,value=payload
            if control==7:volumes[ch]=value
            elif control==11:expression[ch]=value
            elif control==64:
                sustain[ch]=value>=64
                if not sustain[ch]:
                    for note in held[ch]:finish(note,tick)
                    held[ch].clear()
            elif control in (120,123):
                for key in list(active):
                    if key[0]==ch:
                        for note in active.pop(key):finish(note,tick)
                for note in held[ch]:finish(note,tick)
                held[ch].clear()
        elif kind==9 and payload[1]:
            pitch,velocity=payload
            active[ch,pitch].append(dict(track=track,channel=ch,pitch=pitch,velocity=velocity,
                volume=volumes[ch],expression=expression[ch],program=programs[ch],tick=tick))
        elif kind==8 or kind==9:
            pitch=payload[0]
            if active[ch,pitch]:
                note=active[ch,pitch].popleft()
                if sustain[ch] and ch!=9:held[ch].append(note)
                else:finish(note,tick)
    final=max(t['end_tick'] for t in tracks)
    for queue in active.values():
        for note in queue:finish(note,final)
    for queue in held:
        for note in queue:finish(note,final)
    return dict(format=fmt,ppqn=division,tracks=tracks,notes=sorted(notes,key=lambda n:(n['tick'],n['track'])),
        tempos=tempos,time=time,duration=time(final),bends=bends,sha256=hashlib.sha256(data).hexdigest())

def inspect(path):
    song=read_midi(path)
    print('Duration',song['duration'],'PPQN',song['ppqn'],'tempos',song['tempos'],'bends',len(song['bends']))
    for i,track in enumerate(song['tracks']):
        notes=[n for n in song['notes'] if n['track']==i]
        if not notes:print(i,track['name'],'(metadata)');continue
        print(i,track['name'],len(notes),'channels',sorted({n['channel']+1 for n in notes}),
              'programs',Counter(n['program'] for n in notes),'range',min(n['pitch'] for n in notes),max(n['pitch'] for n in notes),
              'from/to',round(min(n['start'] for n in notes),2),round(max(n['end'] for n in notes),2))

def arrange(path,capture=False):
    song=read_midi(path)
    assert song['ppqn']==480 and song['tempos'][-1]==(1920,348837), 'Review timing for a different score'
    start=3240;step=120;intro=3840
    total=math.ceil((max(n['end_tick'] for n in song['notes'])-start)/step)
    starts=defaultdict(list);ends=defaultdict(list)
    for number,n in enumerate(song['notes']):
        first=max(0,round((n['tick']-start)/step))
        last=max(first+1,round((n['end_tick']-start)/step))
        starts[first].append((number,n));ends[last].append(number)
    active={};previous=[None]*3;channels=[[] for _ in range(4)]
    selected=Counter();folded=0;selected_notes=[[] for _ in range(3)];row_ticks=[]
    # Name, duty, initial volume, envelope decay. Every lead is <=7/15.
    pulse=[('Lead soft',1,5,0),('Lead medium',1,6,0),('Lead strong',1,7,0),
           ('Keys soft',2,4,2),('Keys medium',2,5,2),('Keys strong',2,6,2),
           ('Guitar soft',0,4,1),('Guitar strong',0,5,1),
           ('Orchestra soft',2,5,2),('Orchestra strong',2,6,2),('Pad',2,3,0)]
    def priority(n,dest):
        ch=n['channel']
        if dest==0:return {3:100,0:80}.get(ch,-1)
        if dest==1:return {10:90,5:70,6:50,7:40,11:20}.get(ch,-1)
        return 100 if ch==8 else -1
    def instrument(n):
        ch=n['channel'];strength=n['velocity']*n['volume']*n['expression']/(127**3)
        if ch==3:return 1+min(2,round(strength*3))
        if ch==0:return 4+min(2,round(strength*4))
        if ch==10:return 9+int(strength>.5)
        if ch==11:return 11
        return 7+int(strength>.3)
    def chip_pitch(n,dest):
        nonlocal folded
        value=n['pitch']-(24 if dest==2 else 36)
        while value<0:value+=12;folded+=1
        while value>71:value-=12;folded+=1
        return value
    for row in range(total):
        for number in ends[row]:active.pop(number,None)
        for number,n in starts[row]:
            if n['channel']!=9:active[number]=n
        cells=[list(EMPTY) for _ in range(4)]
        for dest in range(3):
            candidates=[(number,n) for number,n in active.items() if priority(n,dest)>=0]
            # Keep a melodic chord's upper voice rather than fast, buzzy arpeggios.
            chosen=max(candidates,key=lambda pair:(priority(pair[1],dest),pair[1]['tick']//step,pair[1]['pitch'])) if candidates else None
            if capture:selected_notes[dest].append(chosen[1] if chosen else None)
            if chosen:
                number,n=chosen;selected[n['channel']+1]+=1
                identity=(number,n['pitch'])
                if identity!=previous[dest]:
                    cells[dest]=[chip_pitch(n,dest),1 if dest==2 else instrument(n),0,0]
                previous[dest]=identity
            elif previous[dest] is not None:
                cells[dest]=[90,0,12,0];previous[dest]=None
        drums=[n for _,n in starts[row] if n['channel']==9]
        if drums:
            rank=lambda n:4 if n['pitch'] in (49,52,55,57) else 3 if n['pitch'] in (38,40) else 2 if n['pitch'] in (35,36) else 1
            n=max(drums,key=lambda n:(rank(n),n['velocity']))
            pitch=n['pitch']
            note,inst=(36,1) if pitch in (35,36) else (24,2) if pitch in (38,40) else (48,4) if pitch in (49,52,55,57) else (58,3) if pitch in (42,44,46) else (32,5)
            cells[3]=[note,inst,0,0]
        for ch in range(4):channels[ch].append(tuple(cells[ch]))
    # Keep the pickup separate, so the main score's four-bar patterns align.
    lengths=[(intro-start)//step]
    while sum(lengths)<total:lengths.append(min(64,total-sum(lengths)))
    pool=[];orders=[[] for _ in range(4)];offset=0;frames=0
    ideal=step*song['tempos'][-1][1]/song['ppqn']/1e6*FPS
    for position,length in enumerate(lengths):
        rows=[list(channels[ch][offset:offset+length]) for ch in range(4)]
        for r in range(length):
            # Repeat the same sub-frame timing within every pattern to preserve
            # deduplication. Error is below 0.2% at the score's 172 BPM.
            ticks=round((r+1)*ideal)-round(r*ideal);frames+=ticks
            if capture:row_ticks.append(ticks)
            choices=(2,1,0) if r==length-1 and (length<64 or position==len(lengths)-1) else (3,2,1,0)
            free=next(ch for ch in choices if rows[ch][r][2]==0)
            cell=list(rows[free][r]);cell[2:]=[15,ticks];rows[free][r]=tuple(cell)
        if position==len(lengths)-1:
            # Loop to the musical intro (order 1), skipping the drum pickup.
            cell=list(rows[3][-1]);cell[2:]=[11,2];rows[3][-1]=tuple(cell)
        elif length<64:
            cell=list(rows[3][-1]);cell[2:]=[13,1];rows[3][-1]=tuple(cell)
        if position==0:
            cell=list(rows[2][0]);assert cell[2]==0
            cell[2:]=[8,0xDE];rows[2][0]=tuple(cell)
        for ch in range(4):
            pattern=tuple(rows[ch]+[EMPTY]*(64-length))
            if pattern not in pool:pool.append(pattern)
            orders[ch].append(pool.index(pattern))
        offset+=length
    report=dict(source_type='MIDI',source_title='After Burner (SC-55 GS MIDI)',source_sha256=song['sha256'],
        source_duration_seconds=song['duration'],source_start_seconds=song['time'](start),
        source_bpm=60000000/348837,source_orders=len(lengths),source_used_rows=total,
        uge_patterns=len(pool),expected_rom_duration_seconds=frames/FPS,restart_order=1,
        selected_channel_rows=dict(selected),octave_folds=folded,pitch_bend_events=len(song['bends']),
        allocation=['Pulse 1: MIDI 4 lead, MIDI 1 keyboard',
                    'Pulse 2: MIDI 11 accents, MIDI 6/7/8 guitar, MIDI 12 pad upper voice',
                    'Wave: MIDI 9 bass','Noise: MIDI 10 drums'],
        approximations=['SC-55 samples/GS effects replaced with chip instruments.',
                        'Octave doubles (MIDI 2/3) and delayed lead copy (MIDI 5) omitted.',
                        'Polyphonic guitar/pad chords reduced to upper voice; no fast chord arpeggios.',
                        'Notes quantized to sixteenths; duration error below 0.2 percent.',
                        'Pitch bends, aftertouch and GS SysEx effects omitted; source panning replaced with arranged stereo.',
                        'Initial MIDI setup silence trimmed; drum pickup retained.'],
        mix=dict(pulse_melody_max=7,pulse_harmony_max=6,wave_output_level='50 percent',noise_max=8,
                 stereo='lead left; accompaniment right; bass and drums centered; effects centered'))
    if capture:return pool,orders,pulse,report,dict(song=song,notes=selected_notes,lengths=lengths,row_ticks=row_ticks,start=start,step=step)
    return pool,orders,pulse,report

def write_uge(pool,orders,pulse,waveform=None,title='After Burner - MIDI Game Boy arrangement'):
    from convert_music import ss,u32
    def inst(kind,name,duty=0,volume=0,decay=0,wave=0):
        record=u32(kind)+ss(name)+u32(0)+bytes([0,volume])+u32(1)+bytes([decay])+u32(0)*3+bytes([duty])
        record+=u32(2 if kind==1 else 0)+u32(wave)+u32(0)+bytes([0])
        return record+b''.join(u32(90)+u32(0)*3+bytes([0]) for _ in range(64))
    result=u32(6)+ss(title)+ss('User-supplied SC-55 GS MIDI; source credits unverified')+ss('Four-voice arrangement; see conversion.json for allocation and approximations.')
    result+=b''.join(inst(0,*p) for p in pulse)+b''.join(inst(0,'Unused') for _ in range(15-len(pulse)))
    result+=inst(1,'Triangle bass')+b''.join(inst(1,'Unused') for _ in range(14))
    noises=[('Kick',0,8,2),('Snare',0,8,1),('Hi hat',0,4,1),('Cymbal',0,6,3),('Tom',0,6,2)]
    result+=b''.join(inst(2,*p) for p in noises)+b''.join(inst(2,'Unused') for _ in range(10))
    triangle=waveform if waveform is not None else [round(15*(1-abs((i-15.5)/15.5))) for i in range(32)]
    result+=bytes(triangle)+bytes(32*15)+u32(5)+bytes([0])+u32(0)+u32(len(pool))
    for i,pattern in enumerate(pool):
        result+=u32(i)
        for note,instrument,fx,param in pattern:result+=u32(note)+u32(instrument)+u32(0)+u32(fx)+bytes([param])
    for order in orders:result+=u32(len(order)+1)+b''.join(u32(v) for v in order)+u32(0)
    result+=u32(0)*16
    (OUT/'afterburner.uge').write_bytes(result)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('midi',type=Path)
    parser.add_argument('--inspect',action='store_true');args=parser.parse_args()
    if args.inspect:inspect(args.midi)
    else:
        pool,orders,pulse,report=arrange(args.midi)
        write_uge(pool,orders,pulse)
        (OUT/'conversion.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))

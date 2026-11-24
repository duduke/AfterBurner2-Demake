"""Arrange the two supplied MIDI scores and bank their official hUGE exports.

The original After Burner arrangement is deliberately left byte-for-byte intact.
"""
from pathlib import Path
from collections import defaultdict,Counter
from bisect import bisect_right
import json,math,re,subprocess
import convert_midi as midi
ROOT=Path(__file__).resolve().parents[1]
PROFILES=(('final_takeoff','THE FINAL TAKEOFF',{0:100,2:80,3:60,4:40},{5:90,6:80,7:70},1),
          ('super_stripe','SUPER STRIPE',{1:100,6:60},{3:90,2:75,5:60,8:40},4))
PULSE=[('Lead soft',1,5,0),('Lead medium',1,6,0),('Lead strong',1,7,0),
       ('Keys soft',2,4,2),('Keys medium',2,5,2),('Keys strong',2,6,2),
       ('Guitar soft',0,4,1),('Guitar strong',0,5,1),
       ('Brass soft',2,5,2),('Brass strong',2,6,2),('Organ',2,3,0)]

def final_percussion(drums):
    # Prioritize the backbeat and bass drum when both GS rhythm parts strike.
    def voice(note):
        pitch=note['pitch']
        if pitch in (38,40):return 6,24,2
        if pitch in (35,36):return 5,36,1
        if pitch in (49,52,55,57):return 4,48,4
        if pitch in (41,43,45,47,48,50):return 3,32+(pitch-41),5
        if pitch in (44,46,51,53,56,59):return 2,52 if pitch==46 else 58,3
        return 1,62,3
    chosen=max(drums,key=lambda n:(voice(n)[0],n['velocity']))
    _,note,instrument=voice(chosen)
    return chosen,note,instrument

def arrange(folder,title,lead,harmony,bass):
    source=folder/'source.mid';song=midi.read_midi(source);step=song['ppqn']//4
    final_takeoff=folder.name=='final_takeoff'
    drum_channels={9}
    if final_takeoff:
        # The source's GS mode assignment makes MIDI channel 11 a second drum part.
        assert any(kind=='sysex' and payload[2:8]==bytes.fromhex('42 12 40 1a 15 02')
                   for track in song['tracks'] for _,_,kind,_,payload in track['events'])
        drum_channels.add(10)
        periods=[int(value) for value in re.findall(r'^dw (\d+)',(
            ROOT/'vendor/hugedriver/include/hUGE_note_table.inc').read_text(),re.M)]
        bends=defaultdict(list)
        for tick,ch,value in song['bends']:
            bends[ch].append((tick,value))
        bend_ticks={ch:[event[0] for event in events] for ch,events in bends.items()}
        def bend_at(ch,tick):
            index=bisect_right(bend_ticks.get(ch,()),tick)-1
            return 12*bends[ch][index][1]/8192 if index>=0 else 0
    played_period=[0,0]
    bend_rows=0
    articulated_rows=0
    start=min(n['tick'] for n in song['notes'])//step*step
    total=math.ceil((max(n['end_tick'] for n in song['notes'])-start)/step)
    starts=defaultdict(list);ends=defaultdict(list)
    for i,n in enumerate(song['notes']):
        first=max(0,round((n['tick']-start)/step))
        end=(n['end_tick']-start)/step
        last=max(first+1,math.ceil(end) if final_takeoff else round(end))
        starts[first].append((i,n));ends[last].append(i)
    channels=[[] for _ in range(4)];previous=[None]*3;active={};selected=Counter();percussion=Counter();frames=0;ideal_frames=0
    for row in range(total):
        row_start=start+row*step
        row_end=row_start+step
        duration=song['time'](row_end)-song['time'](row_start)
        ideal_frames+=duration*midi.FPS
        ticks=round(ideal_frames)-frames;frames+=ticks;assert 1<=ticks<=31
        for i in ends[row]:active.pop(i,None)
        for i,n in starts[row]:
            if n['channel'] not in drum_channels:active[i]=n
        cells=[list(midi.EMPTY) for _ in range(4)]
        for dest,priorities in enumerate((lead,harmony,{bass:100})):
            choices=[(i,n) for i,n in active.items() if n['channel'] in priorities]
            choice=max(choices,key=lambda v:(priorities[v[1]['channel']],v[1]['tick']//step,v[1]['pitch'])) if choices else None
            if final_takeoff and dest==1 and previous[0] is not None:
                # Pair the upper synth stabs with their lower harmony when the
                # guitar is sustaining. Keep fresh guitar attacks audible.
                guitar_attack=choice is not None and any(i==choice[0] for i,_ in starts[row])
                if active[previous[0][0]]['channel']==2 and not guitar_attack:
                    stabs=[(i,n) for i,n in starts[row] if n['channel']==3]
                    if stabs:choice=max(stabs,key=lambda v:v[1]['pitch'])
            if choice:
                i,n=choice;selected[n['channel']+1]+=1;identity=(i,n['pitch'])
                note=n['pitch']-(24 if dest==2 else 36)
                while note<0:note+=12
                while note>71:note-=12
                if identity!=previous[dest]:
                    strength=n['velocity']*n['volume']*n['expression']/127**3
                    program=n['program']
                    inst=1 if dest==2 else (7+int(strength>.3) if 24<=program<=31 else 11 if 16<=program<=23 else 9+int(strength>.5) if 56<=program<=63 else 1+min(2,round(strength*3)))
                    cells[dest]=[note,inst,0,0]
                    if final_takeoff and dest<2:
                        pitched=max(0,min(71,round(note+bend_at(n['channel'],max(row_start,n['tick'])))))
                        cells[dest][0]=pitched
                        played_period[dest]=periods[pitched]
                if final_takeoff:
                    end_delta=song['time'](n['end_tick'])-song['time'](row_start)
                    gate=round(end_delta/duration*ticks)
                    if 0<gate<ticks and row:
                        cells[dest][2:]=[14,gate]
                        articulated_rows+=1
                    elif dest<2 and ticks>1:
                        bend=bend_at(n['channel'],row_end-1)
                        # hUGE's slide effects apply on ticks 1..N-1.
                        target=round(2048-(2048-periods[note])*2**(-bend/12))
                        target=max(periods[0],min(periods[71],target))
                        rate=round((target-played_period[dest])/(ticks-1))
                        if rate:
                            assert abs(rate)<=255
                            cells[dest][2:]=[1 if rate>0 else 2,abs(rate)]
                            played_period[dest]+=rate*(ticks-1)
                            bend_rows+=1
                previous[dest]=identity
            elif previous[dest] is not None:
                cells[dest]=[90,0,14 if final_takeoff else 12,0];previous[dest]=None
        drums=[n for _,n in starts[row] if n['channel'] in drum_channels]
        if drums and final_takeoff:
            n,note,inst=final_percussion(drums)
            percussion[n['channel']+1]+=1
            cells[3]=[note,inst,0,0]
        elif drums:
            rank=lambda n:4 if n['pitch'] in (49,52,55,57) else 3 if n['pitch'] in (38,40) else 2 if n['pitch'] in (35,36) else 1
            n=max(drums,key=lambda n:(rank(n),n['velocity']));p=n['pitch']
            note,inst=(36,1) if p in (35,36) else (24,2) if p in (38,40) else (48,4) if p in (49,52,55,57) else (58,3) if p in (42,44,46) else (32,5)
            cells[3]=[note,inst,0,0]
        tempo_channels=(2,1,0) if final_takeoff and row==total-1 else (2,1,0,3)
        free=next((ch for ch in tempo_channels if cells[ch][2]==0),2)
        cells[free][2:]=[15,ticks]
        if row==total-1:cells[3][2:]=[11,1] # Return to first musical order.
        elif row%64==63:pass
        if row==0:
            free=next(ch for ch in range(4) if cells[ch][2]==0);cells[free][2:]=[8,0xDE]
        for ch in range(4):channels[ch].append(tuple(cells[ch]))
    pool=[];orders=[[] for _ in range(4)]
    for first in range(0,total,64):
        for ch in range(4):
            pattern=tuple(channels[ch][first:first+64]+[midi.EMPTY]*max(0,first+64-total))
            if pattern not in pool:pool.append(pattern)
            orders[ch].append(pool.index(pattern))
    waveform=None
    if final_takeoff:
        # A slightly brighter wave bass keeps the plucked line audible in mono.
        waveform=[round(7.5 + 5.5*math.sin(i*math.tau/32) + 1.6*math.sin(i*math.tau/16)) for i in range(32)]
    midi.OUT=folder;midi.write_uge(pool,orders,PULSE,waveform=waveform,title=title)
    # The shared serializer writes the historical filename; give each score its own name.
    uge=folder/'song.uge';(folder/'afterburner.uge').replace(uge)
    report=dict(title=title,source_sha256=song['sha256'],source_duration_seconds=song['duration'],source_start_seconds=song['time'](start),
                expected_rom_duration_seconds=frames/midi.FPS,source_orders=len(orders[0]),restart_order=0,uge_patterns=len(pool),
                selected_channel_rows=dict(selected),pitch_bend_events=len(song['bends']),
                allocation=dict(lead=[c+1 for c in lead],accompaniment=[c+1 for c in harmony],bass=bass+1,drums=10),
                approximations=['Four monophonic chip voices replace MIDI instruments; upper chord voice retained.',
                                'Sixteenth-note quantization with source tempo changes and accumulated timing error below one VBlank.',
                                'Pitch bends, GS effects, duplicated voices and aftertouch omitted; stereo arranged for Game Boy.'],
                mix=dict(lead_max=7,accompaniment_max=6,wave='50 percent',percussion_max=8))
    if final_takeoff:
        report['allocation']['drums']=[10,11]
        report['percussion_attacks']=dict(percussion)
        report['pitch_slide_rows']=bend_rows
        report['source_gate_rows']=articulated_rows
        report['approximations']=[
            'Both GS rhythm parts share one noise channel. Snare, kick and prominent cymbal hits take priority.',
            'Sixteenth-note attacks follow the source tempo. Tick-level gates retain short stabs and bass rests.',
            'Pulse slides approximate the source 12-semitone MIDI bend range. Stereo and chip timbres are arranged for Game Boy.',
        ]
    (folder/'conversion.json').write_text(json.dumps(report,indent=2)+'\n')
    return uge,report

def generate():
    capacity={bank:16384 for bank in (249,250,251)}
    for b in capacity:
        motion=ROOT/'src/motion'/f'data_{b:03d}.c'
        if motion.exists():
            capacity[b]-=int(re.search(rf'scenery_motion_{b}\[(\d+)\]',motion.read_text())[1])
    bank=249;used=0;chunks={};reports=[]
    for ident,title,lead,harmony,bass in PROFILES:
        folder=ROOT/'assets/music'/ident;uge,report=arrange(folder,title,lead,harmony,bass)
        export=folder/'export.c'
        subprocess.run([str(ROOT/'.tools/hugetracker/uge2source'),str(uge),'-b','171',ident+'_song',str(export)],check=True)
        text=export.read_text();count=report['source_orders'];locations={}
        patterns=list(re.finditer(r'static const unsigned char (P\d+)\[\] = \{.*?\n\};',text,re.S))
        for p in patterns:
            if used+192>capacity[bank]:bank+=1;used=0
            assert bank in capacity,'Additional music exceeds reserved ROM space'
            old=p[1];name=ident+'_'+old;locations[old]=(bank,name)
            chunks.setdefault(bank,[]).append(p[0].replace('static const','const').replace(old+'[]',name+'[]'))
            used+=192
        text=re.sub(r'static const unsigned char P\d+\[\] = \{.*?\n\};','',text,flags=re.S)
        tables=[]
        for ch in range(1,5):
            match=re.search(rf'static const unsigned char\* const order{ch}\[\] = \{{(.*?)\}};',text)
            names=match[1].split(',');assert len(names)==count;tables.append(names)
            text=text[:match.start()]+f'static const unsigned char* const order{ch}[] = {{'+','.join(f'music_pattern_buffer+{(ch-1)*192}' for _ in names)+'};'+text[match.end():]
        text=text.replace('#include "hUGEDriver.h"','#include "hUGEDriver.h"\n#include "music_data.h"')
        text+='\n'+''.join(f'extern const unsigned char {name}[];\n' for _,name in locations.values())
        text+=f'const MusicPattern {ident}_patterns[{count}][4] = {{\n'
        for order in range(count):text+='{'+','.join('{'+str(locations[names[order]][0])+','+locations[names[order]][1]+'}' for names in tables)+'},\n'
        text+='};\n';(ROOT/'assets/music'/f'library_{ident}.c').write_text(text)
        report['pattern_banks']=sorted(set(b for b,_ in locations.values()));report['metadata_bank']=171
        report['pattern_bytes']=len(patterns)*192;reports.append(report)
        (folder/'conversion.json').write_text(json.dumps(report,indent=2)+'\n')
    for old in (ROOT/'assets/music').glob('library_patterns_*.c'):old.unlink()
    for bank,parts in chunks.items():
        (ROOT/'assets/music'/f'library_patterns_{bank}.c').write_text(f'#pragma bank {bank}\n#include "hUGEDriver.h"\n'+'\n'.join(parts)+'\n')
    (ROOT/'assets/music/library.json').write_text(json.dumps(dict(tracks=reports,metadata_bank=171,pattern_banks=sorted(chunks)),indent=2)+'\n')
    print(json.dumps([(r['title'],r['source_orders'],r['uge_patterns'],r['expected_rom_duration_seconds'],r['pattern_banks']) for r in reports],indent=2))
if __name__=='__main__':generate()

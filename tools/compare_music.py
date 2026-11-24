"""Build an isolated expressive soundtrack candidate and matching A/B clips.

The main ROM, UGE and exported music are never replaced. MIDI-derived bend
curves run through hUGEDriver effect 6, using its native per-tick callback.
"""
from pathlib import Path
import bisect,hashlib,json,math,re,shutil,subprocess,wave
import numpy as np
from pyboy import PyBoy
import convert_midi as midi

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/music-comparison';CANDIDATE=OUT/'candidate';REFERENCE=OUT/'reference'
FPS=59.7275

def ranges(song):
    selector=[None]*16;msb=[127]*16;lsb=[127]*16;coarse=[2]*16;fine=[0]*16
    result=[[(0,2.0)] for _ in range(16)]
    events=sorted((event for track in song['tracks'] for event in track['events']),key=lambda e:(e[0],e[1]))
    for tick,_,kind,ch,payload in events:
        if kind!=11:continue
        control,value=payload
        if control in (99,98):selector[ch]='nrpn'
        elif control in (101,100):
            selector[ch]='rpn'
            if control==101:msb[ch]=value
            else:lsb[ch]=value
        elif selector[ch]=='rpn' and (msb[ch],lsb[ch])==(0,0) and control in (6,38):
            if control==6:coarse[ch]=value
            else:fine[ch]=value
            result[ch].append((tick,coarse[ch]+fine[ch]/100))
    return result

def expression():
    pool,orders,pulse,report,capture=midi.arrange(ROOT/'assets/music/afterburner-sc-55-gs-.mid',capture=True)
    song=capture['song'];bend_ranges=ranges(song)
    events=[[(tick,value) for tick,ch,value in song['bends'] if ch==channel] for channel in range(16)]
    times=[[tick for tick,_ in values] for values in events]
    table=[int(n) for n in re.findall(r'^dw (\d+)',(ROOT/'vendor/hugedriver/include/hUGE_note_table.inc').read_text(),re.M)]
    def semitones(channel,tick):
        points=events[channel];index=bisect.bisect_right(times[channel],tick)-1
        if index<0:return 0.0
        previous,value=points[index]
        if index+1<len(points):
            following,next_value=points[index+1]
            if following-previous<=120:value+=(next_value-value)*(tick-previous)/(following-previous)
        sensitivity=bend_ranges[channel][bisect.bisect_right([t for t,_ in bend_ranges[channel]],tick)-1][1]
        return value/8192*sensitivity
    curves=[];curve_lookup={};curve_map=[];order_offsets=[];new_pool=[];new_orders=[[] for _ in range(4)]
    cursor=0;bent_rows=0;clipped=0;previous=[None,None];previous_period=[None,None]
    for order,length in enumerate(capture['lengths']):
        patterns=[[list(cell) for cell in pool[orders[ch][order]]] for ch in range(4)]
        local=[];order_offsets.append(len(curve_map))
        for row in range(length):
            absolute=cursor+row;ticks=capture['row_ticks'][absolute]
            for ch in range(2):
                note=capture['notes'][ch][absolute]
                if note is None:previous[ch]=previous_period[ch]=None;continue
                identity=(note['tick'],note['pitch'],note['channel'])
                pitch=note['pitch']-36
                while pitch<0:pitch+=12
                while pitch>71:pitch-=12
                nominal=table[pitch];values=[];nonzero=False
                for tick in range(ticks):
                    source_tick=capture['start']+absolute*capture['step']+tick*capture['step']/ticks
                    bend=semitones(note['channel'],source_tick);nonzero|=abs(bend)>0.001
                    value=round(2048-(2048-nominal)/(2**(bend/12)))
                    if not 0<=value<=2047:clipped+=1
                    values.append(max(0,min(2047,value)))
                reset=previous[ch]==identity and previous_period[ch] is not None and previous_period[ch]!=nominal
                if nonzero or reset:
                    curve=tuple(values+[values[-1]]*(6-len(values)))
                    assert len(curve)==6
                    if curve not in curve_lookup:curve_lookup[curve]=len(curves);curves.append(curve)
                    global_id=curve_lookup[curve]
                    if global_id not in local:local.append(global_id)
                    assert len(local)<=256
                    cell=patterns[ch][row]
                    if cell[2]==15:
                        target=next(c for c in (3,2,1,0) if c!=ch and patterns[c][row][2]==0)
                        patterns[target][row][2:]=cell[2:]
                    else:assert cell[2]==0,'A bend must not replace a channel effect'
                    cell[2:]=[6,local.index(global_id)];bent_rows+=1
                previous[ch]=identity;previous_period[ch]=values[-1]
        curve_map.extend(local)
        for ch in range(4):
            pattern=tuple(tuple(cell) for cell in patterns[ch])
            if pattern not in new_pool:new_pool.append(pattern)
            new_orders[ch].append(new_pool.index(pattern))
        cursor+=length
    assert len(curves)*12<=16384 and clipped==0
    assert bend_ranges[3][-1][1]==12 and bend_ranges[5][-1][1]==12
    for ch in range(4):
        for order in range(len(orders[ch])):
            assert all(a[:2]==b[:2] for a,b in zip(pool[orders[ch][order]],new_pool[new_orders[ch][order]])), 'An expression pass must preserve notes and instrument assignments'
    # A fuller pulse duty with a one-step lower peak keeps the original mix
    # close in loudness, rather than making the new instruments louder.
    pulse=[list(p) for p in pulse]
    for i in range(3):pulse[i]=[pulse[i][0].replace('Lead','Warm lead'),2,pulse[i][2]-1,0]
    for i in (6,7):pulse[i]=[pulse[i][0].replace('Guitar','Round guitar'),1,pulse[i][2]-1,2]
    for i in (3,4,5):pulse[i][3]=3
    bass=[round(7.5+6*math.sin(2*math.pi*i/32)+0.6*math.sin(4*math.pi*i/32)) for i in range(32)]
    midi.OUT=CANDIDATE;midi.write_uge(new_pool,new_orders,pulse,waveform=bass)
    report.update(uge_patterns=len(new_pool),comparison_candidate=True,bend_rows=bent_rows,bend_curves=len(curves),bend_curve_bytes=len(curves)*12,bend_clipped_samples=clipped,
                  bend_ranges={str(ch+1):values for ch,values in enumerate(bend_ranges) if events[ch]},
                  candidate_changes=['MIDI pitch bends on allocated pulse voices, sampled at music ticks.','Warmer lead/guitar duties with lower peak volumes.','Softer keyboard decay and rounded half-volume bass.','No added arpeggios; notes, percussion, channel allocation and stereo preserved.'])
    report['mix']['pulse_melody_max']=6
    report['approximations']=[a.replace('Pitch bends, aftertouch','Aftertouch') for a in report['approximations']]
    (CANDIDATE/'conversion.json').write_text(json.dumps(report,indent=2)+'\n')
    # The curve IDs are local to each order, so the score can use more than
    # 256 distinct absolute-frequency curves without expanding tracker cells.
    rows=',\n'.join('{'+','.join(map(str,curve))+'}' for curve in curves)
    (CANDIDATE/'bend_curves.c').write_text('#pragma bank 2\n#include <stdint.h>\nconst uint16_t music_bend_curves[][6]={\n'+rows+'\n};\n')
    header='''#include <gb/gb.h>
extern const uint16_t music_bend_curves[][6];
volatile uint16_t comparison_bend_calls=0;
volatile uint16_t comparison_bend_skipped=0;
static const uint16_t bend_order_offsets[]={ORDER_OFFSETS};
static const uint16_t bend_curve_map[]={CURVE_MAP};
void music_bend(uint8_t tick,uint16_t param) {
    uint8_t channel=param>>8,order=((&hUGE_mute_mask)[6]>>1);
    uint16_t curve,period;
    if(channel>1) return;
    if(hUGE_mute_mask&(1u<<channel)) {comparison_bend_skipped++;return;}
    curve=bend_curve_map[bend_order_offsets[order]+(uint8_t)param];
    if(tick>5) tick=5;
    period=music_bend_curves[curve][tick];
    if(channel==0) {NR13_REG=period;NR14_REG=(period>>8)&7;}
    else {NR23_REG=period;NR24_REG=(period>>8)&7;}
    comparison_bend_calls++;
}
static const hUGERoutine_t music_routines[16]={ROUTINES};
'''.replace('ORDER_OFFSETS',','.join(map(str,order_offsets))).replace('CURVE_MAP',','.join(map(str,curve_map))).replace('ROUTINES',','.join(['(hUGERoutine_t)music_bend']*16))
    (CANDIDATE/'music_expression.h').write_text(header)
    return report

def export():
    target=CANDIDATE/'afterburner.c'
    subprocess.run([str(ROOT/'.tools/hugetracker/uge2source'),str(CANDIDATE/'afterburner.uge'),'-b','2','afterburner_song',str(target)],check=True)
    source=target.read_text();patterns=list(re.finditer(r'static const unsigned char (P\d+)\[\] = \{.*?\n\};',source,re.S))
    count=66;orders=[]
    for ch in range(1,5):
        match=re.search(rf'static const unsigned char\* const order{ch}\[\] = \{{(.*?)\}};',source)
        names=match.group(1).split(',');assert len(names)==count;orders.append(names)
        source=source[:match.start()]+f'static const unsigned char* const order{ch}[] = {{'+','.join(f'music_pattern_buffer+{(ch-1)*192}' for _ in names)+'};'+source[match.end():]
    banks=[128,129,249,251,252,253,254,255];locations={};chunks=[]
    for stale in CANDIDATE.glob('afterburner_patterns_*.c'):stale.unlink()
    for index,match in enumerate(patterns):
        bank=banks[index//80];name=match[1];locations[name]=bank
        if index%80==0:chunks.append(f'#pragma bank {bank}\n#include "hUGEDriver.h"\n')
        chunks[-1]+=match[0].replace('static const','const')+'\n'
    source=re.sub(r'static const unsigned char P\d+\[\] = \{.*?\n\};','',source,flags=re.S)
    source=source.replace('#include "hUGEDriver.h"','#include "hUGEDriver.h"\n#include "music_data.h"\n#include "music_expression.h"')
    source=source.replace('noise_instruments, NULL, waves','noise_instruments, (const hUGERoutine_t **)music_routines, waves')
    source+='\n'+''.join(f'extern const unsigned char {name}[];\n' for name in locations)
    source+='\nconst MusicPattern music_patterns[MUSIC_ORDER_COUNT][4]={\n'
    source+=''.join('{'+','.join('{'+str(locations[names[order]])+','+names[order]+'}' for names in orders)+'},\n' for order in range(count))+'};\n'
    target.write_text(source)
    for i,chunk in enumerate(chunks):(CANDIDATE/f'afterburner_patterns_{i}.c').write_text(chunk)
    shutil.copyfile(ROOT/'assets/music/music_data.h',CANDIDATE/'music_data.h')

def build():
    objdir=CANDIDATE/'obj';objdir.mkdir(exist_ok=True)
    lcc=str(ROOT/'.tools/gbdk/bin/lcc');objects=[]
    for source in [CANDIDATE/'afterburner.c',CANDIDATE/'bend_curves.c']+sorted(CANDIDATE.glob('afterburner_patterns_*.c')):
        target=objdir/(source.stem+'.o')
        subprocess.run([lcc,'-I'+str(ROOT/'vendor/hugedriver/include'),'-I'+str(ROOT/'src'),'-I'+str(CANDIDATE),'-c','-o',str(target),str(source)],check=True)
        objects.append(str(target))
    database=subprocess.run(['make','-pn'],cwd=ROOT,capture_output=True,text=True,check=True).stdout
    current=re.search(r'^OBJECTS := (.*)$',database,re.M)[1].split()
    linked=[];inserted=False
    for obj in current:
        if obj.startswith('build/obj/assets/music/'):
            if not inserted:linked.extend(objects);inserted=True
        else:linked.append(str(ROOT/obj))
    command=[lcc,'-Wm-yc','-Wm-ynAFTERBURNER','-Wm-yt0x19','-Wm-yo256','-Wl-m','-Wl-j','-o',str(CANDIDATE/'afterburner.gb')]+linked+[str(ROOT/'vendor/hugedriver/gbdk/hUGEDriver.lib')]
    result=subprocess.run(command,capture_output=True,text=True)
    (CANDIDATE/'link.log').write_text(result.stdout+result.stderr)
    assert result.returncode==0 and 'overflow' not in result.stdout+result.stderr and 'Multiple write' not in result.stdout+result.stderr,(result.stdout+result.stderr)[-2000:]

def render(path,output):
    gb=PyBoy(str(path),window='null',sound_emulated=True,cgb=False);gb.set_emulation_speed(0)
    symbols={p[1]:int(p[2],16) for line in path.with_suffix('.noi').read_text().splitlines() if len(p:=line.split())==3 and p[0]=='DEF'}
    def byte(name):return gb.memory[symbols['_'+name]&65535]
    buffers=[];selected=0;sections=((22,32),(57,69));frames=[]
    try:
        for _ in range(300):
            gb.tick(1)
            if byte('music_ready') and gb.memory[0xFF40]&0x80:break
        for frame in range(math.ceil(70*FPS)):
            gb.tick(1,False,True)
            seconds=frame/FPS
            part=next((i for i,(start,end) in enumerate(sections) if start<=seconds<end),None)
            if part is not None:
                if part!=selected and buffers:buffers.append(np.zeros((int(gb.sound.sample_rate*0.75),2),dtype=np.int16))
                selected=part;buffers.append(gb.sound.ndarray.copy().astype(np.int16))
        samples=np.concatenate(buffers);ac=samples.astype(float)-samples.mean(axis=0)
        calls=0
        if '_comparison_bend_calls' in symbols:
            address=symbols['_comparison_bend_calls']&65535;calls=gb.memory[address]|gb.memory[address+1]<<8
            assert calls>10,'The comparison must actually play the MIDI bend routines'
        raw=output.with_name(output.stem+'-raw.wav')
        with wave.open(str(raw),'wb') as wav:
            wav.setnchannels(2);wav.setsampwidth(2);wav.setframerate(gb.sound.sample_rate);wav.writeframes((samples*256).tobytes())
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw),'-af','highpass=f=20,volume=2,alimiter=limit=0.95',str(output)],check=True)
        return dict(rms=float(np.sqrt(np.mean(ac*ac))),peak=int(np.max(np.abs(samples))),bend_calls=calls,sections_seconds=sections)
    finally:gb.stop(save=False)

def main():
    CANDIDATE.mkdir(parents=True,exist_ok=True);REFERENCE.mkdir(exist_ok=True)
    original=ROOT/'build/afterburner.gb';before=hashlib.sha256(original.read_bytes()).hexdigest()
    for suffix in ('.gb','.noi'):shutil.copyfile(original.with_suffix(suffix),REFERENCE/('afterburner'+suffix))
    for name in ('afterburner.uge','conversion.json'):shutil.copyfile(ROOT/'assets/music'/name,REFERENCE/name)
    report=expression();export();build()
    before_audio=render(REFERENCE/'afterburner.gb',OUT/'music-before.wav')
    after_audio=render(CANDIDATE/'afterburner.gb',OUT/'music-candidate.wav')
    assert 0.7<after_audio['rms']/before_audio['rms']<1.3,'Candidate loudness moved too far from the reference'
    assert hashlib.sha256(original.read_bytes()).hexdigest()==before,'The production ROM must not be replaced'
    (OUT/'comparison.json').write_text(json.dumps(dict(reference_rom_sha256=before,candidate_rom_sha256=hashlib.sha256((CANDIDATE/'afterburner.gb').read_bytes()).hexdigest(),before=before_audio,candidate=after_audio,arrangement=report),indent=2)+'\n')
    print(json.dumps(dict(before=before_audio,candidate=after_audio,curves=report['bend_curves'],bend_rows=report['bend_rows']),indent=2),flush=True)

if __name__=='__main__':main()

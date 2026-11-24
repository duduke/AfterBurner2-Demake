"""Time complete aircraft cache misses in the DMG renderer.

Sampled phases use sparse ROM patch records. Each render changes the aircraft's
bank pose or roll angle to force a miss. Guest cycles include interrupt and VRAM
wait time. Prep samples without VBlank isolate work before the first VRAM write.
"""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean, median

from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ('damaged_flight', 'damaged_roll', 'rolled_enemy')
SAMPLES = 240


def read_symbols(rom):
    return {p[1]: int(p[2], 16) for line in rom.with_suffix('.noi').read_text().splitlines()
            if len(p := line.split()) == 3 and p[0] == 'DEF'}


def summarize(values):
    ordered = sorted(values)
    return dict(samples=len(values), median=median(values),
                p95=ordered[(len(ordered)-1)*95//100], mean=round(mean(values), 1))


def run(rom, symbols, scenario):
    gb = PyBoy(str(rom), window='null', sound_emulated=False, cgb=False)
    gb.set_emulation_speed(0)
    function = '_aircraft_enemy' if scenario == 'rolled_enemy' else '_aircraft_player'
    # GBDK's far-call trampoline enters the destination via RST $20. Its
    # immediately following instruction restores the caller's ROM bank.
    bank_return = symbols['___sdcc_bcall_ehl'] + 10
    assert rom.read_bytes()[bank_return-1:bank_return+1] == b'\xe7\xe1'
    samples = []
    errors = []
    current = None
    frame = None
    interrupts = 0

    def put(name, *values):
        address = symbols['_'+name] & 65535
        gb.memory[address:address+len(values)] = values

    def hook(name, callback):
        address = symbols[name]
        gb.hook_register(address >> 16, address & 65535, callback, None)

    def fixture(_):
        nonlocal frame
        if len(samples) == SAMPLES:
            frame = None
            return
        index = len(samples)
        rolling = scenario != 'damaged_flight'
        health = 3 if scenario == 'rolled_enemy' else 1 + (index//3)%2
        animation_tick = 8 if scenario == 'rolled_enemy' else (index%3)*(4 if rolling else 2)
        for key, value in dict(stage_id=1,stage_due=0,health=health,invincible=255,
                               px=80,py=88,bank_stage=index%5,spawn_timer=200,
                               selected_targets=0,roll_active=int(rolling),roll_step=index%16,
                               roll_frames=2,roll_phase_started=0,tick=animation_tick).items():
            put(key, value)
        put('stage_frames', 244, 1)
        put('stage_time', 244, 1)
        if scenario == 'rolled_enemy':
            depth = (20,60,100)[index%3]
            front = (index//3)%2
            age = depth if front else 132-depth
            put('enemies', 1,age,80,64,0,0,front,0,0,(index//6)%3,*([0]*10))
        else:
            put('enemies', *([0]*20))
        for name in ('incoming', 'shots', 'missile', 'missile2'):
            put(name, *([0]*(16 if name in ('incoming','shots') else 8)))
        frame = index

    def begin(_):
        nonlocal current, frame
        if frame is None:
            return
        sp = gb.register_file.SP
        if gb.memory[sp] | gb.memory[sp+1]<<8 != bank_return:
            errors.append('Expected the GBDK banked-call trampoline return on the stack')
            return
        current = dict(start=gb._cycles(), sp=sp+2, irq_start=interrupts, reads=0)
        frame = None

    def vblank(_):
        nonlocal interrupts
        interrupts += 1

    def read_bank(_):
        if current is not None:
            current['reads'] += 1

    def upload(_):
        if current is not None and 'prep' not in current:
            current['prep'] = gb._cycles() - current['start']
            current['prep_vblanks'] = interrupts - current['irq_start']

    def returned(_):
        nonlocal current
        if current is None or gb.register_file.SP != current['sp']:
            return
        if 'prep' not in current:
            errors.append(f'Fixture did not force a cache miss in {scenario}')
            current = None
            return
        current['total'] = gb._cycles() - current['start']
        samples.append(current)
        current = None

    try:
        gb.tick(300)
        gb.button_press('start')
        gb.tick(8)
        gb.button_release('start')
        gb.tick(40)
        hook('_render', fixture)
        hook(function, begin)
        hook('_aircraft_copy', read_bank)
        if '_aircraft_apply_patch' in symbols:
            hook('_aircraft_apply_patch', read_bank)
        hook('_aircraft_blit', upload)
        gb.hook_register(0, bank_return, returned, None)
        gb.hook_register(0, 0x40, vblank, None)
        for _ in range(SAMPLES*12):
            gb.tick(1)
            assert not errors, errors[0] if errors else ''
            if len(samples) == SAMPLES:
                break
        assert len(samples) == SAMPLES, f'Missing samples in {scenario}'
        return dict(scenario=scenario,
                    cache_miss_cycles=summarize([sample['total'] for sample in samples]),
                    prep_cycles=summarize([sample['prep'] for sample in samples]),
                    prep_without_vblank_cycles=summarize([sample['prep'] for sample in samples if not sample['prep_vblanks']]),
                    banked_read_transactions=summarize([sample['reads'] for sample in samples]))
    finally:
        gb.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROOT/'build/afterburner.gb')
    parser.add_argument('--output', type=Path, default=ROOT/'build/performance-aircraft-patches.json')
    options = parser.parse_args()
    symbols = read_symbols(options.rom)
    results = [run(options.rom, symbols, scenario) for scenario in SCENARIOS]
    report = dict(model='DMG', rom_sha256=hashlib.sha256(options.rom.read_bytes()).hexdigest(),
                  samples_per_case=SAMPLES, method=__doc__.strip(), results=results)
    output = json.dumps(report, indent=2)
    options.output.write_text(output+'\n')
    print(output)


if __name__ == '__main__':
    main()

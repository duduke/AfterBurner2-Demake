"""Profile VRAM traffic on repeatable, input-driven DMG barrel rolls."""
import argparse
import hashlib
import json
from pathlib import Path

from pyboy import PyBoy
from benchmark_aircraft_patches import read_symbols, summarize

ROOT = Path(__file__).resolve().parents[1]


def profile(rom, scenery_symbols, frames):
    data = rom.read_bytes()
    symbols = read_symbols(rom)
    local = {p[1]: int(p[2], 16) for line in scenery_symbols.read_text().splitlines()
             if len(p := line.split()) == 4 and p[0] == '0' and p[3] in ('R', 'GR')}
    scenery_base = symbols['_scenery_vblank'] - local['_scenery_vblank']

    def address(name):
        return scenery_base + local[name]

    def after_call(start, end, target):
        operand = b'\xcd' + target.to_bytes(2, 'little')
        first = data.index(operand, start, end)
        assert data.find(operand, first + 3, end) < 0
        return first + 3

    def poll_branch(start):
        assert data[start:start + 6] == b'\xf0\x41\xe6\x02\x20\xfa', hex(start)
        return start + 4

    copy_map = address('_copy_map')
    register_width = 'map_row_ready$' in local
    map_return = after_call(symbols['_scenery_vblank'], symbols['_roll_prepare'], copy_map)
    art_return = after_call(symbols['_render'], symbols['_main'], symbols['_roll_prepare'])
    art_poll = data.index(b'\xf0\x41\xe6\x02\x20\xfa', symbols['_set_sprite_data'], symbols['_set_sprite_data']+80)
    far_return = symbols['___sdcc_bcall_ehl']+10
    assert data[far_return-1:far_return+1] == b'\xe7\xe1'

    gb = PyBoy(str(rom), window='null', sound_emulated=True, cgb=False)
    gb.set_emulation_speed(0)
    reports = {'adjacent_map': [], 'full_map': [], 'roll_art': [], 'roll_request': []}
    tilemap = art = request = None
    render_times = []
    updates = 0

    def read(name):
        return gb.memory[symbols['_'+name]&65535]

    def put(name, *values):
        start = symbols['_'+name]&65535
        gb.memory[start:start+len(values)] = values

    def fixture(_):
        nonlocal updates
        updates += 1
        for name,value in dict(stage_id=1,stage_due=0,health=3,invincible=255,
                               px=80,py=104,bank_amount=0,bank_stage=0,spawn_timer=200,
                               selected_targets=3,missile_target=0,missile_target2=1).items():
            put(name,value)
        put('stage_time',244,1)
        put('stage_frames',244,1)
        put('enemies',1,60,44,66,0,224,1,0,0,0,1,60,116,86,0,32,0,0,0,1)
        put('shots',1,66,82,1,66,82,80,80,1,94,82,1,94,82,80,80)
        put('missile',1,44,110,1,44,110,60,80)
        put('missile2',1,116,110,1,116,110,100,80)
        put('incoming',1,15,30,98,30,98,80,108,1,20,130,48,130,48,80,108)

    def begin_request(_):
        nonlocal request
        request = dict(start=gb._cycles(),sp=gb.register_file.SP+2)

    def end_request(_):
        nonlocal request
        if request is not None and request['sp'] == gb.register_file.SP:
            reports['roll_request'].append(dict(
                total=gb._cycles()-request['start'],
                before_copy=request.get('before_copy',0)))
            request = None

    def begin_copy(_):
        nonlocal tilemap
        if not read('map_roll'):
            return
        tilemap = dict(start=gb._cycles(),wait=0,bytes=0,mode=read('map_mode'))
        if request is not None:
            request['before_copy'] = tilemap['start']-request['start']

    def row(_):
        if tilemap is not None:
            tilemap['bytes'] += (gb.register_file.B if register_width
                                 else gb.memory[gb.register_file.SP+6])

    def map_poll(_):
        if tilemap is not None and gb.register_file.A:
            tilemap['wait'] += 32

    def end_copy(_):
        nonlocal tilemap
        if tilemap is not None:
            tilemap['total'] = gb._cycles()-tilemap.pop('start')
            reports['adjacent_map' if tilemap.pop('mode')==1 else 'full_map'].append(tilemap)
            tilemap = None

    def begin_art(_):
        nonlocal art
        if read('roll_active') and read('roll_loaded') != read('roll_step'):
            art = dict(start=gb._cycles(),wait=0)

    def art_poll_hook(_):
        if art is not None and gb.register_file.A:
            art['wait'] += 32

    def end_art(_):
        nonlocal art
        if art is not None:
            art['total'] = gb._cycles()-art.pop('start')
            reports['roll_art'].append(art)
            art = None

    def hook(symbol, callback):
        target = symbols[symbol]
        gb.hook_register(target>>16,target&65535,callback,None)

    try:
        gb.tick(300)
        gb.button_press('start')
        gb.tick(8)
        gb.button_release('start')
        gb.tick(40)
        hook('_update',fixture)
        gb.tick(90)
        updates = 0
        hook('_render',lambda _: render_times.append(gb._cycles()))
        hook('_scenery_roll',begin_request)
        gb.hook_register(0,far_return,end_request,None)
        gb.hook_register(0,copy_map,begin_copy,None)
        gb.hook_register(0,map_return,end_copy,None)
        row_call = address('map_row_ready$' if register_width else '_copy_row')
        gb.hook_register(0,row_call,row,None)
        for label in ('map_wait_single$', 'map_pair$', 'map_triple$', 'map_wait_triple$'):
            if label in local:
                gb.hook_register(0,poll_branch(address(label)),map_poll,None)
        hook('_roll_prepare',begin_art)
        gb.hook_register(0,art_return,end_art,None)
        gb.hook_register(0,poll_branch(art_poll),art_poll_hook,None)
        direction = 'left'
        held = False
        for _ in range(frames):
            if not read('roll_active'):
                if held:
                    gb.button_release('select')
                    gb.button_release(direction)
                    direction = 'right' if direction == 'left' else 'left'
                    held = False
                else:
                    gb.button_press('select')
                    gb.button_press(direction)
                    held = True
            gb.tick(1)
    finally:
        gb.stop(save=False)

    for group, samples in reports.items():
        assert samples, group
    assert all(sample['bytes'] == 20 * 18 for sample in reports['full_map'])
    assert all(0 < sample['bytes'] <= 20 * 18 for sample in reports['adjacent_map'])
    return dict(model='DMG',frames=frames,updates=updates,
                renders_per_second=len(render_times)*59.7275/frames,
                rom_sha256=hashlib.sha256(data).hexdigest(),
                method='Stage 2 sustained combat with alternating roll input. Failed STAT polls are 32 guest cycles each. Roll request time before copy includes queue setup, VBlank wait and interrupt dispatch.',
                groups={name:{key:summarize([s[key] for s in samples]) for key in samples[0]}
                        for name,samples in reports.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=ROOT/'build/afterburner.gb')
    parser.add_argument('--scenery-symbols', type=Path, default=ROOT/'build/obj/src/scenery.sym')
    parser.add_argument('--frames', type=int, default=1800)
    parser.add_argument('--output', type=Path, default=ROOT/'build/performance-roll-vram.json')
    options = parser.parse_args()
    report = json.dumps(profile(options.rom, options.scenery_symbols, options.frames), indent=2)
    options.output.write_text(report+'\n')
    print(report)


if __name__ == '__main__':
    main()

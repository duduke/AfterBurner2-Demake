"""Build static cruise maps and eight frames for their shared terrain tiles."""

from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import re

from generate_stages import STAGES, build_maps, world
from graphics_layout import FONT_BASE, TILE_BYTES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/motion'
DMG_COUNT, CGB_COUNT = 6, 12
ANGLES = (0, -1, -3, 1, 3)
SCRIPTED_VIEWS = {0, 2, 10, 18, 22, 24}
SCENE_BYTES = 12402
CODE_BANK_BUDGETS = {
    2: 14000, 172: 11000, 173: 15000, 174: 12000, 175: 12000,
    202: 6500, 240: 9000, 243: 8500, 248: 7500, 251: 10000, 253: 9500,
}


def planes(tile):
    return int.from_bytes(bytes(tile[::2]), 'little'), int.from_bytes(bytes(tile[1::2]), 'little')


def distance(a, b):
    return (a[0] ^ b[0]).bit_count() + 2 * (a[1] ^ b[1]).bit_count()


def compile_scene(pool, maps, atlas, count):
    sequences = list(zip(*maps))
    frequency = Counter(sequences)
    moving = [seq for seq in frequency if len(set(seq)) > 1]
    moving.sort(key=frequency.__getitem__, reverse=True)
    moving = moving[:count]
    first = len(atlas) - count
    original = [planes(tile) for tile in pool]
    resident = [planes(tile) for tile in atlas[:first]]
    animated = {seq: first + i for i, seq in enumerate(moving)}

    @lru_cache(maxsize=None)
    def nearest(tile):
        return min(range(first), key=lambda i: distance(resident[i], original[tile]))

    remap = {}
    for seq in frequency:
        if seq in animated:
            remap[seq] = animated[seq]
            continue
        # Keep static edges and landmarks faithful to the loaded atlas.
        candidates = {nearest(tile) for tile in seq}
        target = [original[tile] for tile in seq]
        best = min(sorted(candidates), key=lambda i: sum(distance(t, resident[i]) for t in target))
        error = sum(distance(t, resident[best]) for t in target)
        if len(set(seq)) > 1:
            for candidate, index in animated.items():
                score = sum(distance(t, original[tile]) for t, tile in zip(target, candidate))
                if score < error:
                    best, error = index, score
        remap[seq] = best

    tilemap = [remap[seq] for seq in sequences]
    patterns = bytes(value for phase in range(8) for seq in moving for value in pool[seq[phase]])
    return tilemap, patterns, len(moving), sum(i >= first for i in tilemap)


def atlas_for(view):
    source = (ROOT / f'src/stages/stage_{view:02d}_0.c').read_text()
    raw = bytes(int(value, 16) for value in re.findall(r'0x([0-9a-f]{2})', source))
    assert len(raw) == TILE_BYTES + 4096
    return [raw[i:i+16] for i in range(0, len(raw), 16)]

def dmg_patterns(data, view):
    if view in (10, 13, 21):
        return bytes(v for lo, hi in zip(data[::2], data[1::2]) for v in (lo & hi, (~lo) & 255))
    return bytes(v for lo, hi in zip(data[::2], data[1::2]) for v in (hi & ~lo, hi & lo))


def bank_space():
    sizes = {b: 16384-SCENE_BYTES for b in range(3, 128)}
    sizes.update({b: 16384-6336 for b in range(130, 155)})
    sizes.update({b: 16384-12672 for b in range(176, 201)})
    for path in (ROOT / 'src/enhancements').glob('data_*.c'):
        bank, size = map(int, re.search(r'enhance_data_(\d+)\[(\d+)\]', path.read_text()).groups())
        sizes[bank] -= size
    sizes.update(CODE_BANK_BUDGETS)
    for bank in CODE_BANK_BUDGETS:
        music=ROOT / f'assets/music/library_patterns_{bank}.c'
        if music.exists():
            used=len(re.findall(r'^const unsigned char ',music.read_text(),re.M))*192
            sizes[bank]=min(sizes[bank],16384-used)
    return sizes


def generate():
    banks = bank_space()
    blobs = {bank: bytearray() for bank in banks}
    locations = {}

    def pack(data):
        data = bytes(data)
        if data in locations:
            return locations[data]
        bank = min((bank for bank in banks if banks[bank] >= len(data)),
                   key=lambda bank: banks[bank], default=None)
        if bank is None:
            raise RuntimeError(f'No ROM bank can hold a {len(data)}-byte scenery record')
        label = '{' + f'{bank},scenery_motion_{bank}+{len(blobs[bank])}' + '}'
        blobs[bank].extend(data)
        banks[bank] -= len(data)
        locations[data] = label
        return label

    records = []
    restore = []
    report = []
    for view, (name, _, _) in enumerate(STAGES):
        if view in SCRIPTED_VIEWS:
            records.extend(['{{0,0},{0,0},{0,0},{0,0},0,0}'] * len(ANGLES))
            restore.append('{{0,0},{0,0}}')
            continue
        atlas = atlas_for(view)
        restore.append('{' + ','.join((
            pack(dmg_patterns(b''.join(atlas[FONT_BASE-DMG_COUNT:FONT_BASE]), view)),
            pack(b''.join(atlas[-CGB_COUNT:])),
        )) + '}')
        worlds = [world(view, 0, materials=True, texture_offset=2*phase) for phase in range(8)]
        for angle in ANGLES:
            pool, maps, materials = build_maps(worlds, angle, 8, materials=True)
            assert all(tags == materials[0] for tags in materials)
            dmg, dmg_tiles, dmg_count, dmg_cells = compile_scene(pool, maps, atlas[:FONT_BASE], DMG_COUNT)
            cgb, cgb_tiles, cgb_count, cgb_cells = compile_scene(pool, maps, atlas, CGB_COUNT)
            cgb_map = [i if i < FONT_BASE else i-FONT_BASE for i in cgb]
            attrs = [tag | (8 if i >= FONT_BASE else 0) for tag, i in zip(materials[0], cgb)]
            assert dmg_count and cgb_count
            records.append('{' + ','.join((pack(dmg), pack(cgb_map+attrs), pack(dmg_patterns(dmg_tiles, view)),
                                         pack(cgb_tiles), str(dmg_count), str(cgb_count))) + '}')
            report.append(dict(view=view, angle=angle, dmg_tiles=dmg_count, cgb_tiles=cgb_count,
                               dmg_cells=dmg_cells, cgb_cells=cgb_cells))

    OUT.mkdir(exist_ok=True)
    for path in OUT.glob('*.c'):
        path.unlink()
    declarations = []
    for bank, blob in blobs.items():
        if not blob:
            continue
        label = f'scenery_motion_{bank}'
        lines = [','.join(map(str, blob[i:i+32])) for i in range(0, len(blob), 32)]
        (OUT / f'data_{bank:03d}.c').write_text(
            f'/* Generated cruise scenery. */\n#pragma bank {bank}\n#include <stdint.h>\n'
            f'const uint8_t {label}[{len(blob)}]={{\n' + ',\n'.join(lines) + '\n};\n')
        declarations.append(f'extern const uint8_t {label}[];\n')
    (OUT / 'views.c').write_text(
        '#pragma bank 174\n#include "../scenery_motion.h"\n' + ''.join(declarations)
        + 'const MotionScene motion_scenes[125]={\n' + ',\n'.join(records) + '\n};\n'
        + 'const MotionSource motion_restore[25][2]={\n' + ',\n'.join(restore) + '\n};\n')
    total = sum(map(len, blobs.values()))
    (ROOT / 'assets/scenery-motion.json').write_text(json.dumps(
        dict(phases=8, pattern_bytes_and_maps=total, scenes=report), indent=2) + '\n')
    print(f'Packed {len(report)} eight-phase cruise views into {total} bytes')


if __name__ == '__main__':
    generate()

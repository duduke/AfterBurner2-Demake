"""Read the linked cruise map and pattern records without using the generator."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = (ROOT / 'build/afterburner.gb').read_bytes()
SYMBOLS = {p[1]: int(p[2], 16) for line in (ROOT / 'build/afterburner.noi').read_text().splitlines()
           if len(p := line.split()) == 3 and p[0] == 'DEF'}


def offset(bank, address):
    return bank * 16384 + address - 0x4000


def cruise_frame(view, angle, phase, cgb):
    location = SYMBOLS['_motion_scenes']
    at = offset(location >> 16, location & 65535) + (view*5 + angle)*14

    def source(index):
        field = at + index*3
        return offset(ROM[field], int.from_bytes(ROM[field+1:field+3], 'little'))

    count = ROM[at + 12 + int(cgb)]
    assert 1 <= count <= (12 if cgb else 6)
    map_address = source(int(cgb))
    map_bytes = ROM[map_address:map_address+360]
    attrs = ROM[map_address+360:map_address+720] if cgb else None
    pattern_address = source(2 + int(cgb)) + phase*count*16
    return map_bytes, attrs, ROM[pattern_address:pattern_address+count*16]

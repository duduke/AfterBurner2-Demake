"""Exact Q8 products for the existing sixteen camera angles, in ROM171."""
from pathlib import Path
C=(256,237,181,98,0,-98,-181,-237,-256,-237,-181,-98,0,98,181,237)
out='/* Generated exact products; included only by roll_math.c (ROM171). */\n'
for name,size,origin in (('project_x',160,80),('project_y',128,64)):
    out+=f'static const int16_t {name}[16][{size}] = {{\n'
    for c in C:out+='{'+','.join(str((x-origin)*c) for x in range(size))+'},\n'
    out+='};\n'
Path(__file__).resolve().parents[1].joinpath('src/roll_tables.h').write_text(out)

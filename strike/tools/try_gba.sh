#!/bin/sh
# build + run a scripted session and make a contact sheet: try_gba.sh frames events [cols]
make -s -C gba 2>&1 | grep -iE "error|warning|undefined|overflow|redline-strike|\.iw|\.bss"
sym=$(arm-none-eabi-nm build/redline_gba.elf | grep ' T$' | cut -d' ' -f1)
rm -f /tmp/s_*; ${MGBA_RUN:-/opt/kit/mgba_run} build/redline-strike.gba $1 /tmp/s_ "$2,$(($1-1))?$sym/84" | python3 -c "
import sys
for l in sys.stdin:
    b=bytes(int(x,16) for x in l.split()[2:]); v=[int.from_bytes(b[i:i+4],'little') for i in range(0,84,4)]
    print(dict(zip('vbl frames late busy busymax state stage kills score hull sprites objmax tdraw'.split(),v)),'lines-per-frame histogram (x40):',v[13:])"
python3 tools/shots.py /tmp/t.png ${3:-4} /tmp/s_*.ppm

#!/bin/sh
# build.sh cgb|dmg  (run from strike/). Needs GBDK-2020 4.5 in $GBDK_HOME
set -e
M=$1; G=${GBDK_HOME:-../.tools/gbdk}; O=build/$M; L=$G/bin/lcc
mkdir -p $O; [ -f $O/pack.bin ] && [ -z "$(find gb tools -name '*.py' -newer $O/pack.bin)" ] || python3 gb/gen_gb.py $M $O
D=""; F="-Wm-yn$( [ $M = cgb ] && echo REDLINEC || echo REDLINE )"; [ $M = cgb ] && { D="-DCGB"; F="$F -Wm-yC"; }
X="core late music plat_$M"; [ $M = dmg ] && X="$X plat_dmg1"
rm -f $O/*.o; for f in $X; do $L $D -I$O -Igb -Wf--opt-code-speed -Wf--max-allocs-per-node3000 -c -o $O/$f.o gb/$f.c & done; $L $D -I$O -Igb -c -o $O/assets.o $O/assets.c & $L $D -I$O -Igb -c -o $O/assets0.o $O/assets0.c & wait
$L $F -Wm-yt0x19 -Wm-yo256 -Wl-m -Wl-j -o $O/code.gb $(for f in $X; do echo $O/$f.o; done) $O/assets.o $O/assets0.o
python3 gb/pack.py $O/code.gb $O/pack.bin build/redline-strike.$( [ $M = cgb ] && echo gbc || echo gb )

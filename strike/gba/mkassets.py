"""header.bin (fixed by the console's boot check) + assets.s/.h wrapping every generated blob"""
import sys,os,glob
b=sys.argv[1]
logo=bytes.fromhex("24ffae51699aa2213d84820a84e409ad11248b98c0817f21a352be199309ce2010464a4af82731ec58c7e83382e3cebf85f4df94ce4b09c194568ac01372a7fc9f844d73a3ca9a615897a327fc039876231dc7610304ae56bf38840040a70efdff52fe036f9530f197fbc08560d68025a963be03014e38e2f9a234ffbb3e0344780090cb88113a9465c07c6387f03cafd625e48b380aac7221d4f807")
h=logo+b'REDLINESTRIK'+b'ARSE'+b'00'+bytes([0x96,0,0])+bytes(7)+bytes([0]); c=(-(sum(h[156:])+0x19))&255; h+=bytes([c,0,0]); assert len(h)==188
open(f'{b}/header.bin','wb').write(h)
s='.section .assets,"a"\n'; mu='.section .music,"a"\n'; H='#pragma once\n'
for d,t in((f'{b}/gba','u8'),(f'{b}/audio','s8')):
    for f in sorted(glob.glob(d+'/*.bin')+glob.glob(d+'/*.pcm')):
        n=os.path.basename(f).split('.')[0]; n=('m_' if t=='s8' and not n.startswith('sfx') else 'a_')+n; e=f'.balign 16\n.global {n}\n{n}: .incbin "{f}"\n'; m=n[:2]=='m_'; mu+=e*m; s+=e*(not m); H+=f'extern const {t} {n}[]; enum{{ {n}_len={os.path.getsize(f)} }};\n'
s+='.balign 16\n.space 64\n'
open(f'{b}/assets.s','w').write(s+mu+'.balign 16\n.space 64\n'); open(f'{b}/assets.h','w').write(H)

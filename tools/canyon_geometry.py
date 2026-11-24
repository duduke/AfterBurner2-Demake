"""Shared canyon cross sections used by art generation and collision ROM data."""
HEIGHT=288

def section(stage,y):
    if y<48:return (0,255,0,0)
    depth=max(0,y-62);phase=depth%128
    bend=phase if phase<32 else 64-phase if phase<96 else phase-128
    center=80+bend//(2 if stage==15 else 4)
    half=(62-y)*3+24 if y<62 else (22 if stage==15 else 24)+depth//3
    left=max(0,center-half);right=min(255,center+half)
    a=b=0
    return left,right,a,b

def blocked(stage,x,y):
    if not 0<=y<HEIGHT:return False
    l,r,a,b=section(stage,y)
    return x<l or x>r or (a!=b and a<=x<=b)

if __name__=='__main__':
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/'src/canyon_geometry.h'
    text='/* Generated shared world-space canyon wall and pillar spans. */\nstatic const uint8_t canyon_sections[2][288][4] = {\n'
    for stage in (7,15):text+='{\n'+''.join('{'+','.join(map(str,section(stage,y)))+'},\n' for y in range(HEIGHT))+'},\n'
    path.write_text(text+'};\n')

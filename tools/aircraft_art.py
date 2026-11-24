"""Original rear/front jet silhouettes and control/exhaust animation."""
from generate_assets import polygon,mig21,rear_jet
from aircraft_details import enemy_detail

FAMILIES=('MiG-21 delta','MiG-23 swept wing','Mirage delta','F-104 needle',
          'MiG-29 twin tail','Su-27 heavy fighter','Draken double delta',
          'Viggen canard','Su-25 attack jet','F-111 swing wing','YF-23 diamond')

# Eight-pixel silhouettes are hand drawn: distinct wing/fin layouts survive
# distance reduction instead of all becoming the same resampled cross.
TINY_REAR=(
 ('00030000','00030000','00333000','03323300','33333333','00311300','00011000','00010000'),
 ('00030000','00030000','00323000','30323303','03333330','00311300','00011000','00010000'),
 ('00030000','00030000','00333000','00323000','03333330','33311333','00011000','00010000'),
 ('00030000','00030000','00030000','33323333','00030000','00313000','00010000','00010000'),
 ('00300300','00300300','00333300','03322330','33333333','00100100','00100100','00000000'),
 ('00300300','00300300','03322330','33322333','03333330','03100130','00100100','00000000'),
 ('00030000','00333000','03323300','33323333','03333330','00311300','00011000','00010000'),
 ('00030000','03333330','00030000','00323000','03333330','33311333','00011000','00010000'),
 ('00030000','00333000','33333333','33322333','00333300','03100130','00100100','00000000'),
 ('00030000','00333000','30023003','03333330','00333300','03100130','00100100','00000000'),
 ('00300300','00033000','00322300','03322330','33333333','03100130','00100100','00000000'))

def animate(p,front,frame):
    if not frame:return p
    if frame==2:
        peak=animate(p,front,1)
        # Start the glint at the canopy, or the pulse at the nozzle tip.
        changes=[(x,y) for y,row in enumerate(p) for x,v in enumerate(row) if v!=peak[y][x]]
        changes.sort(key=lambda xy:(xy[1] if front else -xy[1],xy[0]))
        middle=[row[:] for row in p]
        for x,y in changes[:max(1,len(changes)//2)]:middle[y][x]=peak[y][x]
        return middle
    p=[row[:] for row in p];h=len(p);w=len(p[0]);c=w//2
    if front:
        # A moving canopy glint and nose reflection, never an exhaust plume.
        for y in range(2,h-2):
            if p[y][c] in (1,2):p[y][c]=3;break
        for y in range(3,h-2):
            if p[y][max(0,c-1)]:p[y][max(0,c-1)]=1;break
        for y in ((5,6) if w==8 else (9,10)):
            for x in range(max(0,c-1),min(w,c+2)):
                if p[y][x]:p[y][x]=1
    else:
        # Dark hot core plus flickering plume edges at each visible nozzle.
        bright=[(x,y) for y in range(h//2,h) for x in range(w) if p[y][x]==1]
        if bright:
            x,y=bright[len(bright)//2];p[y][x]=3
            x,y=max(bright,key=lambda v:v[1]);xx=x-1 if x>c else x+1
            if 0<=xx<w:p[y][xx]=1
        for y in ((5,6) if w==8 else (10,11)):
            for x in range(max(0,c-1),min(w,c+2)):
                if p[y][x]:p[y][x]=3
    return p

def enemy_pixels(family,width,front=False,frame=0):
    if width==8:
        p=[[int(v) for v in row] for row in TINY_REAR[family]]
        if front and family==0:
            p=[[int(v) for v in row] for row in ('00000000','00033000','00322300','33333333','03322330','00333300','00033000','00000000')]
        elif front:
            # Raise the wing line and replace the tail exhaust with an intake.
            p=p[1:]+[[0]*8]
            p[5][3]=p[5][4]=3;p[6][3]=2;p[6][4]=3
            p[2][3]=1;p[2][4]=2
        return animate(p,front,frame)
    if family==0:return animate([[int(v) for v in row] for row in mig21(width,front)],front,frame)
    p=[[0]*width for _ in range(16)];c=(width-1)/2
    def pts(points):return [(round(c+x*(width-1)/23),y) for x,y in points]
    def pair(points,color=2):
        polygon(p,pts(points),color);polygon(p,pts([(-x,y) for x,y in points]),color)
    shift=-2 if front else 0
    wings={
      1:[(-2,6+shift),(-11,11+shift),(-8,12+shift),(-3,10+shift)],
      2:[(-1,4+shift),(-11,12+shift),(-2,11+shift)],
      3:[(-2,8+shift),(-11,8+shift),(-11,10+shift),(-2,10+shift)],
      4:[(-2,5+shift),(-6,7+shift),(-11,11+shift),(-5,10+shift),(-2,12+shift)],
      5:[(-2,4+shift),(-7,7+shift),(-11,10+shift),(-10,12+shift),(-2,11+shift)],
      6:[(-1,3+shift),(-5,6+shift),(-6,9+shift),(-11,12+shift),(-2,12+shift)],
      7:[(-1,7+shift),(-11,12+shift),(-2,11+shift)],
      8:[(-2,6+shift),(-11,7+shift),(-11,10+shift),(-3,10+shift)],
      9:[(-2,5+shift),(-11,12+shift),(-6,11+shift),(-2,9+shift)],
     10:[(-1,4+shift),(-11,9+shift),(-5,13+shift),(-2,11+shift)]}[family]
    pair(wings)
    if family==7:pair([(-1,3),(-6,5),(-5,6),(-1,5)])
    pair([(-1,10),(-6,13),(-5,14),(-1,12)])
    twin=family in (4,5,9,10)
    polygon(p,pts([(-1,2 if front else 5),(1,2 if front else 5),(3,10),(2,13),(-2,13),(-3,10)]),2)
    if not front:
        if family in (4,5,10):
            pair([(-3,1),(-5 if family!=10 else -7,0),(-4,8),(-2,9)])
        else:polygon(p,pts([(0,0),(1,2),(1,9),(-1,9)]),2)
        centers=(round(c-2),round(c+2)) if twin else (round(c),)
        for x in centers:
            for dy,dxs in ((-1,(-1,0,1)),(0,(-1,0,1)),(1,(-1,0,1))):
                for dx in dxs:
                    if 0<=x+dx<width:p[11+dy][x+dx]=1
            p[13][x]=p[14][x]=1
    else:
        if family in (4,5,10):pair([(-3,2),(-4,1),(-3,6),(-2,7)])
        else:polygon(p,pts([(0,1),(1,3),(1,6),(-1,6)]),2)
        cx=round(c);p[5][cx]=p[6][cx]=1
        for y in (9,10,11):
            for x in range(max(0,cx-2),min(width,cx+3)):p[y][x]=3 if y!=10 or x!=cx else 2
        if twin:p[10][max(0,cx-3)]=p[10][min(width-1,cx+3)]=2
    return animate(enemy_detail(p,front),front,frame)

def player_pixels(pitch,frame):
    p=rear_jet(pitch)
    if not frame:return p
    if frame>=3:
        # The exhaust pulse travels from one nozzle to the other between
        # the existing poses, including the matching stabilator trim.
        left=player_pixels(pitch,1)
        right=player_pixels(pitch,0 if frame==3 else 2)
        return [a[:16]+b[16:] for a,b in zip(left,right)]
    for cx in (11,20):
        if frame==1:
            p[18][cx]=3;p[20][cx-1]=p[20][cx+1]=1
            p[21][cx-1]=1
        else:
            p[17][cx-1]=p[17][cx+1]=3
            p[19][cx]=3;p[21][cx+1]=1
    # One-pixel stabilator trim stays within the existing sprite canvas.
    for x in (6,7,24,25):
        p[20][x]=2 if frame==1 else 3
    return p

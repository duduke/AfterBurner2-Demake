"""Interior panel and light details, preserving aircraft silhouette footprints."""
def player_detail(p,pitch):
    nose=(8,5,12,6,10)[pitch];wing=(12,10,14,11,13)[pitch]
    def mark(x,y,c):
        if 0<=y<24 and 0<=x<32 and p[y][x]:p[y][x]=c
    # A dark windscreen frame, canopy reflection and center spine.
    for y in range(nose+2,min(nose+5,16)):
        mark(14,y,3);mark(17,y,3)
    mark(15,nose+2,1);mark(16,nose+3,1)
    for x,y in ((5,wing+3),(6,wing+3),(25,wing+3),(26,wing+3),
                (10,14),(21,14),(10,16),(21,16)):
        mark(x,y,1)
    # Hinges and individual nacelle cowl seams remain inside the existing art.
    for x,y in ((12,15),(19,15),(8,18),(23,18),(7,20),(24,20)):
        mark(x,y,3)
    return p

def enemy_detail(p,front):
    h=len(p);w=len(p[0]);c=w//2
    if w<=8:return p
    def mark(x,y,v):
        if 0<=y<h and 0<=x<w and p[y][x]:p[y][x]=v
    # Leading-edge glints and dark aileron breaks differ from the central canopy.
    for side in (-1,1):
        x=c+side*(w//3)
        occupied=[y for y in range(5,min(h,13)) if p[y][x]]
        if occupied:
            mark(x,occupied[0],1)
            if len(occupied)>2:mark(x,occupied[-2],3)
    if front:
        mark(c,4,1);mark(c-1,5,1);mark(c+1,7,3)
    else:
        mark(c-1,7,1);mark(c+1,8,3)
        for x in (c-2,c+2):mark(x,12,3)
    return p

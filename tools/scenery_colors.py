"""CGB material palettes; pixel geometry and DMG shades remain independent."""

def palettes(index,kind,base):
    sky,cloud,ground,shadow=base
    dark=sum(sky)<40
    water=(2,6,15) if dark else (3,12,24) if kind=='refuel' else (2,15,27)
    foam=(17,23,30) if dark else (24,31,31)
    water_shadow=(1,6,15) if not dark else (1,2,7)
    if kind in ('sunrise','sunset','dawn','cloudsea','refuel'):
        water=ground;foam=cloud;water_shadow=shadow
    vegetation=((20,27,10),(5,19,7),(1,9,4))
    if kind=='forest':vegetation=((17,24,9),(4,14,6),(1,7,3))
    elif kind not in ('coast','runway'):vegetation=(cloud,ground,shadow)
    rock=((29,23,13),(22,14,7),(12,7,4))
    if kind in ('mountains','icepeaks'):
        rock=((31,31,31),(16,22,26),(7,12,19)) if kind=='icepeaks' or index==19 else ((29,24,25),(17,13,23),(9,6,15))
    elif kind in ('sunrise','sunset','dawn'):rock=(cloud,(20,12,19),(10,5,14))
    elif kind in ('night','stronghold','refuel','storm'):rock=(cloud,ground,shadow)
    structures=((30,30,27),(15,19,22),(7,10,15))
    if kind=='stronghold':structures=((31,26,8),(13,15,24),(4,6,13))
    accent=((31,25,5),(27,10,3),(12,5,8))
    if kind=='volcano':accent=((31,23,3),(27,4,2),(5,3,5))
    elif kind in ('snow','icepeaks'):accent=((31,31,31),(18,26,30),(9,16,23))
    # Color 0 is identical in every material palette: sky at diagonal edges
    # must not develop seams when neighboring tiles select different palettes.
    return [base,(sky,cloud,ground,shadow),(sky,foam,water,water_shadow),
            (sky,*vegetation),(sky,*rock),(sky,*structures),(sky,*accent)]

def material_vote(pixels):
    counts=[0]*7
    for row in pixels:
        for value in row:
            if value&3:counts[value>>2]+=1
    return max(range(7),key=lambda i:counts[i]) if any(counts) else 1

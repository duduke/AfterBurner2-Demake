#pragma bank 202
#include <string.h>
#include "scenery.h"
#include "roll.h"
#include "scenery_internal.h"
#include "scenery_motion.h"
/* Foreground staging keeps all ROM reads and row expansion outside VBlank.
   Each 32-wide map is 576 bytes, aligned for CGB general-purpose DMA. */
/* Four complete phases fit in spare WRAM. Once warm, normal ground animation
   selects a DMA buffer without expanding 36 packed ROM rows every time. */
static uint8_t storage[4*1152+15];
static uint16_t cache_keys[4];
static uint8_t cache_valid=0,next_buffer=0;
uint8_t *cgb_dma_maps;
void scenery_expand_cgb(uint8_t bank,const uint8_t *map,const uint8_t *attrs);
void scenery_prepare_cgb(void) BANKED {
    uint8_t bank,entry,row;
    uint8_t *dest;
    const uint8_t *map,*attrs;
    uint16_t key=((uint16_t)map_view<<7)|((uint16_t)map_angle<<3)|(map_roll ? 4 : map_phase);
    if(map_mode==MAP_CRUISE) key=0x8000|((uint16_t)map_view<<4)|map_angle;
    for(entry=0;entry<4;entry++) {
        if((cache_valid&(1u<<entry)) && cache_keys[entry]==key) break;
    }
    if(entry<4) {
        cgb_dma_maps=(uint8_t *)((((uint16_t)storage+15)&0xFFF0)+(uint16_t)entry*1152);
        return;
    }
    entry=next_buffer;next_buffer=(next_buffer+1)&3;
    cache_keys[entry]=key;
    cache_valid|=1u<<entry;
    cgb_dma_maps=(uint8_t *)((((uint16_t)storage+15)&0xFFF0)+(uint16_t)entry*1152);
    if(map_mode==MAP_CRUISE) {
        bank=scenery_map_bank;map=scenery_map;attrs=map+360;
    } else if(map_roll) {
        bank=176+map_view;
        map=((const CgbRollScene *)0x4000)->maps[map_angle];
        attrs=((const CgbRollScene *)0x4000)->attrs[map_angle];
    } else {
        bank=3+map_view*5+map_angle;
        map=((const SceneData *)0x4000)->cgb_maps[map_phase];
        attrs=((const SceneData *)0x4000)->cgb_attrs[map_phase];
    }
    scenery_expand_cgb(bank,map,attrs);
    if(map_roll || (map_view!=7 && map_view!=15)) return;
    dest=cgb_dma_maps;
    for(row=0;row<18;row++,dest+=32) {
        memset(dest+20,dest[19],6);memset(dest+26,dest[0],6);
        memset(dest+596,dest[595],6);memset(dest+602,dest[576],6);
    }
}

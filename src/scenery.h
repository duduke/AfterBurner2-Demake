#ifndef SCENERY_H
#define SCENERY_H
#include <stdint.h>
#include <gb/gb.h>
#include "font.h"
typedef struct {
    uint8_t tile_count, dmg_palette;
    uint16_t colors[4];
    uint8_t tiles[FONT_BASE*16];
    uint8_t maps[4][360];
    uint8_t phase_spans[4][18][2];
    uint8_t cgb_maps[4][360],cgb_attrs[4][360];
    uint8_t cgb_spans[4][18][2],cgb_attr_spans[4][18][2];
    uint8_t cgb_tiles[4096];
    uint16_t cgb_colors[28];
} SceneData;
void scenery_load(uint8_t view,uint8_t angle,uint8_t phase);
void scenery_phase(uint8_t view,uint8_t angle,uint8_t phase) BANKED;
void scenery_roll(uint8_t view,uint8_t step) BANKED;
void scenery_dirty(uint8_t x,uint8_t y,uint8_t width) BANKED;
void scenery_vblank(void);
void video_off(void);
#endif

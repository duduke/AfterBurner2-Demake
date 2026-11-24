#ifndef SCENERY_MOTION_H
#define SCENERY_MOTION_H

#include <gb/gb.h>
#include "font.h"

#define DMG_MOTION_SLOTS 6
#define CGB_MOTION_SLOTS 12
#define DMG_MOTION_FIRST (FONT_BASE-DMG_MOTION_SLOTS)
#define CGB_MOTION_FIRST (256-CGB_MOTION_SLOTS)
#define MAP_CRUISE 3
#define MAP_TEXTURE 4

typedef struct {
    uint8_t bank;
    const uint8_t *data;
} MotionSource;

typedef struct {
    MotionSource dmg_map,cgb_map,dmg_tiles,cgb_tiles;
    uint8_t dmg_count,cgb_count;
} MotionScene;

extern const MotionScene motion_scenes[125];
extern const MotionSource motion_restore[25][2];
extern uint8_t motion_active,motion_bank,motion_first,motion_count;
extern const uint8_t *motion_data;
void scenery_cruise(uint8_t view,uint8_t angle,uint8_t phase) BANKED;

#endif

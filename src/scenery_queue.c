#pragma bank 174
#include "scenery.h"
#include "roll.h"
#include "scenery_internal.h"
#include "scenery_motion.h"
#include <gb/cgb.h>

uint8_t motion_active,motion_bank,motion_first,motion_count;
const uint8_t *motion_data;

static void queue_texture(const MotionSource *source,uint8_t first,uint8_t count,uint8_t phase) {
    motion_bank=source->bank;
    motion_first=first;
    motion_count=count;
    motion_data=source->data+((uint16_t)count*phase<<4);
}

static void restore_texture(void) {
    if(!motion_active) return;
    if(_cpu==CGB_TYPE) queue_texture(&motion_restore[cached_view][1],CGB_MOTION_FIRST,CGB_MOTION_SLOTS,0);
    else queue_texture(&motion_restore[cached_view][0],DMG_MOTION_FIRST,DMG_MOTION_SLOTS,0);
    motion_active=0;
}

void scenery_cruise(uint8_t view,uint8_t angle,uint8_t phase) BANKED {
    const MotionScene *scene;
    uint8_t geometry=!motion_active || cached_view!=view || cached_angle!=angle;
    if(!geometry && cached_phase==phase) return;
    scene=&motion_scenes[view*5+angle];
    map_mode=geometry ? MAP_CRUISE : MAP_TEXTURE;
    map_roll=0;map_view=view;map_angle=angle;map_phase=phase;
    if(_cpu==CGB_TYPE) {
        queue_texture(&scene->cgb_tiles,CGB_MOTION_FIRST,scene->cgb_count,phase);
        if(geometry) {
            scenery_map_bank=scene->cgb_map.bank;scenery_map=scene->cgb_map.data;
            scenery_prepare_cgb();
        }
    } else {
        queue_texture(&scene->dmg_tiles,DMG_MOTION_FIRST,scene->dmg_count,phase);
        scenery_map_bank=scene->dmg_map.bank;scenery_map=scene->dmg_map.data;
    }
    motion_active=1;
    map_pending=1;
}

void scenery_dirty(uint8_t x,uint8_t y,uint8_t width) BANKED {
    uint8_t right=x+width;
    if(y>=18 || x>=20 || !width) return;
    if(right>20) right=20;
    if(x<dirty_left[y]) dirty_left[y]=x;
    if(right>dirty_right[y]) dirty_right[y]=right;
}
void scenery_phase(uint8_t view,uint8_t angle,uint8_t phase) BANKED {
    while(map_pending) {}
    map_mode=0;span_index=phase;
    if(!motion_active && !cached_roll && cached_view==view && cached_angle==angle) {
        if(phase==cached_phase) map_mode=2;
        else if(phase==((cached_phase+1)&3)) map_mode=1;
        else if(phase==((cached_phase+3)&3)) {map_mode=1;span_index=cached_phase;}
    }
    restore_texture();
    map_roll=0;map_view=view;map_angle=angle;map_phase=phase;
    if(_cpu==CGB_TYPE) scenery_prepare_cgb();
    else {
        const SceneData *scene=(const SceneData *)0x4000;
        scenery_map_bank=3+view*5+angle;
        scenery_map=scene->maps[phase];
        dmg_spans=&scene->phase_spans[span_index][0][0];
    }
    map_pending=1;while(map_pending) { }
}
void scenery_roll(uint8_t view,uint8_t step) BANKED {
    while(map_pending) {}
    map_mode=0;span_index=step;
    if(cached_roll && cached_view==view) {
        if(step==cached_angle) map_mode=2;
        else if(step==((cached_angle+1)&15)) map_mode=1;
        else if(step==((cached_angle+15)&15)) {map_mode=1;span_index=cached_angle;}
    }
    restore_texture();
    map_roll=1;map_view=view;map_angle=step;
    if(_cpu==CGB_TYPE) scenery_prepare_cgb();
    else {
        const RollScene *scene=(const RollScene *)0x4000;
        scenery_map_bank=130+view;
        scenery_map=scene->maps[step];
        dmg_spans=&scene->spans[span_index][0][0];
    }
    map_pending=1;
    while(map_pending) { }
}

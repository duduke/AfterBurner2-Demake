#ifndef SCENERY_INTERNAL_H
#define SCENERY_INTERNAL_H
#include <stdint.h>
extern volatile uint8_t map_pending;
extern uint8_t map_view,map_angle,map_phase,map_roll,map_mode,span_index;
extern uint8_t cached_view,cached_angle,cached_phase,cached_roll;
extern uint8_t dirty_left[18],dirty_right[18];
extern uint8_t *cgb_dma_maps;
extern uint8_t scenery_map_bank;
extern const uint8_t *scenery_map,*dmg_spans;
void scenery_prepare_cgb(void) BANKED;
void scenery_commit_cgb(void) BANKED;
#endif

#ifndef AIRCRAFT_H
#define AIRCRAFT_H
#include <gb/gb.h>
typedef struct {uint8_t bank;const uint8_t *data;} AircraftSource;
extern uint8_t player_tile;
extern uint8_t player_animation,enemy_design,enemy_animation[2];
extern uint8_t player_vram_bank,player_damage_stage;
extern int8_t player_pitch;
void aircraft_player(uint8_t pose) BANKED;
void aircraft_enemy(uint8_t index,uint8_t count,uint8_t visual) BANKED;
void aircraft_enemy_colors(uint8_t index,uint8_t visual,uint8_t *dest) BANKED;
void aircraft_blit(uint8_t bank,uint8_t slot,uint8_t count,const uint8_t *data);
void aircraft_copy(uint8_t bank,void *dest,const void *data,uint8_t count);
void aircraft_apply_patch(uint8_t bank,uint8_t *dest,const uint8_t *record,uint8_t mask_bytes) __sdcccall(1);
#endif

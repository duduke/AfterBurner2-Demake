#ifndef HUD_H
#define HUD_H
#include <gb/gb.h>
typedef struct {uint16_t score;uint8_t health,ammo,stage,status;} HudState;
extern HudState hud_state;
void hud_reset(void) BANKED;
void hud_update(void) BANKED;
#endif

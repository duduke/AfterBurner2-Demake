#ifndef CANYON_H
#define CANYON_H
#include <gb/gb.h>
/* SCY grows while diving: the horizon moves upward. Climbing reverses it.
   The full flight box spans 16 pixels, about 50 percent more travel. */
#define FLIGHT_SCROLL(y) ((uint8_t)(((uint16_t)((y)-64)*3u)>>3))
int8_t canyon_scroll(void) BANKED;
/* dx tests the jet as if it sat dx pixels to the side (0 = where it is). */
uint8_t canyon_contact(int8_t dx) BANKED;
void player_hit(void) BANKED;
void canyon_pillars_render(void) BANKED;
uint8_t canyon_pillar_contact(void) BANKED;
#endif

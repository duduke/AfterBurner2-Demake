#ifndef STAGE_EXTRAS_H
#define STAGE_EXTRAS_H
#include <gb/gb.h>
/* Landing approach: the player flies the approach until the flare while a
   guide box drifts along the glide path; time inside it sets a grade. */
extern uint8_t guide_x,guide_y,landing_on,landing_reload;
void landing_begin(void) BANKED;
void landing_track(void) BANKED;
uint8_t landing_glide(uint8_t from,uint8_t to) BANKED;
uint8_t landing_grade(void) BANKED;
#endif

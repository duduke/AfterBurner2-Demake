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
/* Refueling: hold the aim marker on the swaying basket to load missiles
   (one per 6 steps) and, after 60 steps, repair one hull point. */
extern uint8_t basket_x,basket_y,refuel_on;
void refuel_begin(void) BANKED;
uint8_t refuel_update(void) BANKED;
/* One gameplay twist per stage. Storm hides distant jets in cloud; night
   shows them only as a blinking point; volcanic stages send fire up from
   the ground; arctic stages push the jet with wind gusts. */
enum { TWIST_NONE, TWIST_STORM, TWIST_NIGHT, TWIST_VOLCANO, TWIST_WIND };
void twist_update(void) BANKED;
uint8_t twist_hide_far(void) BANKED;
#endif

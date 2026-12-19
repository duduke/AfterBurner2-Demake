#ifndef STAGE_EXTRAS_H
#define STAGE_EXTRAS_H
#include <gb/gb.h>
/* Stage timing in display frames (moved here from main.c). */
#define LAND_ALIGN 160u
#define LAND_FLARE 470u
#define LAND_TOUCHDOWN 500u
#define LAND_REARM 560u
#define LAND_TAKEOFF 780u
#define SERVICE_END 896u
/* This file's code sits in bank 173 to keep the fixed ROM0 bank under its
   16 KiB limit: main.c lives in ROM0, so new logic goes here instead. */

/* Landing approach: the player flies the approach until the flare while a
   guide box drifts along the glide path; time inside it sets a grade. */
#define LANDING_AUTOPILOT 1u
#define LANDING_HUD 2u
extern uint8_t landing_on;
void landing_begin(void) BANKED;
uint8_t landing_step(void) BANKED;

/* Canyon scrapes: logic steps since the last first touch. Above
   CANYON_NUDGE the jet is still sliding clear; 1..CANYON_NUDGE a second
   touch costs health. canyon_clean stays 1 for a run with no touches. */
#define CANYON_SCRAPE 30u
#define CANYON_NUDGE 20u
extern uint8_t canyon_scrape,canyon_clean;
uint8_t canyon_touch(void) BANKED;

/* Smoother jet on Color: position at the start of the last logic step. */
extern uint8_t prev_px,prev_py;
uint16_t player_draw_pos(void) BANKED;

/* Where to draw the landing guide or refueling basket, if either shows. */
extern uint8_t marker_x,marker_y;
uint8_t service_marker(void) BANKED;
/* Refueling: hold the aim marker on the swaying basket to load missiles
   (one per 6 steps) and, after 60 steps, repair one hull point. */
extern uint8_t refuel_on;
void refuel_begin(void) BANKED;
uint8_t refuel_update(void) BANKED;
/* One gameplay twist per stage. Storm hides distant jets in cloud; night
   shows them only as a blinking point; volcanic stages send fire up from
   the ground; arctic stages push the jet with wind gusts. */
enum { TWIST_NONE, TWIST_STORM, TWIST_NIGHT, TWIST_VOLCANO, TWIST_WIND };
void twist_update(void) BANKED;
uint8_t twist_hide_far(void) BANKED;
#endif

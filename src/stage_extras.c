#pragma bank 173
#include "stage_extras.h"
#include "audio.h"
extern uint8_t px,py,ammo,health,reticle_x,reticle_y;
extern uint16_t stage_time,score;

/* A slow side-to-side drift, in pixels, sampled every 16 display frames. */
static const int8_t sway[16]={0,6,11,14,16,14,11,6,0,-6,-11,-14,-16,-14,-11,-6};
static uint8_t distance(uint8_t a,uint8_t b) { return a>b ? a-b : b-a; }

uint8_t guide_x=80,guide_y=78,landing_on,landing_reload;
static uint8_t landing_hits,landing_steps;

void landing_begin(void) BANKED {
    landing_hits=landing_steps=landing_on=landing_reload=0;
    guide_x=80;guide_y=78;
}
/* Called each step before the flare (stage_time < 470). The guide follows
   the autopilot's glide path (level at 78 until 160, then down toward the
   runway) with a sideways drift that eases out as touchdown nears. */
void landing_track(void) BANKED {
    int8_t drift=sway[(stage_time>>4)&15];
    if(stage_time>=320) drift>>=1;
    guide_x=80+drift;
    guide_y=stage_time<160 ? 78 : 78+(uint8_t)((stage_time-160)*24/340);
    landing_on=distance(px,guide_x)<=8 && distance(py,guide_y)<=6;
    if(landing_on) landing_hits++;
    landing_steps++;
}
/* Autopilot after the flare: move up to 4 px a step toward the target. */
uint8_t landing_glide(uint8_t from,uint8_t to) BANKED {
    if(from+4<to) return from+4;
    if(from>to+4) return from-4;
    return to;
}
/* Called once at touchdown. Returns steps per reloaded missile. */
uint8_t landing_grade(void) BANKED {
    uint8_t share=landing_steps ? (uint16_t)landing_hits*4/landing_steps : 0;
    landing_on=0;
    if(share>=3) {score+=300;audio_sfx(2);return 5;}   /* 75% or more inside */
    if(share>=2) {score+=150;audio_sfx(2);return 10;}  /* half or more */
    return 15;                                          /* the old pace */
}

#define SERVICE_STEPS_END 888u   /* display frames: just before the 896 end */
uint8_t basket_x=80,basket_y=56,refuel_on;
static uint8_t refuel_hits,refuel_repaired;
void refuel_begin(void) BANKED {
    refuel_hits=refuel_repaired=refuel_on=0;
    basket_x=80;basket_y=56;
}
/* Called each step of a refueling stage. Returns 1 when ammo or hull
   changed, so the caller can redraw the HUD. */
uint8_t refuel_update(void) BANKED {
    uint8_t changed=0;
    basket_x=80+sway[(stage_time>>4)&15];
    basket_y=56+(sway[((stage_time>>5)+4)&15]>>2);
    refuel_on=distance(reticle_x,basket_x)<=6 && distance(reticle_y,basket_y)<=6;
    if(refuel_on) {
        refuel_hits++;
        if(!(refuel_hits%6) && ammo<12) {ammo++;changed=1;}
        if(refuel_hits>=60 && !refuel_repaired && health<3) {health++;refuel_repaired=1;changed=1;audio_sfx(2);}
    }
    /* Never leave the player short: top up to 6 missiles before the end. */
    if(stage_time>=SERVICE_STEPS_END && ammo<6) {ammo=6;changed=1;}
    return changed;
}

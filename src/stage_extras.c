#pragma bank 173
#include <gb/cgb.h>
#include "stage_extras.h"
#include "audio.h"
#include "combat.h"
#include "canyon.h"
#include "roll.h"
#include "assets.h"
extern uint8_t px,py,ammo,health,reticle_x,reticle_y,invincible;
extern uint8_t landing_state,landing_ammo;
extern int8_t bank_amount;
extern volatile uint8_t logic_divider;
extern uint16_t stage_time,score;
extern uint8_t stage_id,tick;
extern Incoming incoming[2];

/* A slow side-to-side drift, in pixels, sampled every 16 display frames. */
static const int8_t sway[16]={0,6,11,14,16,14,11,6,0,-6,-11,-14,-16,-14,-11,-6};
static uint8_t distance(uint8_t a,uint8_t b) { return a>b ? a-b : b-a; }

static uint8_t guide_x=80,guide_y=78,landing_reload;
uint8_t landing_on;
static uint8_t landing_hits,landing_steps;

void landing_begin(void) BANKED {
    landing_hits=landing_steps=landing_on=landing_reload=0;
    guide_x=80;guide_y=78;
}
/* Called each step before the flare (stage_time < 470). The guide follows
   the autopilot's glide path (level at 78 until 160, then down toward the
   runway) with a sideways drift that eases out as touchdown nears. */
static void landing_track(void) {
    int8_t drift=sway[(stage_time>>4)&15];
    if(stage_time>=320) drift>>=1;
    guide_x=80+drift;
    guide_y=stage_time<160 ? 78 : 78+(uint8_t)((stage_time-160)*24/340);
    landing_on=distance(px,guide_x)<=8 && distance(py,guide_y)<=6;
    if(landing_on) landing_hits++;
    landing_steps++;
}
/* Autopilot after the flare: move up to 4 px a step toward the target. */
static uint8_t landing_glide(uint8_t from,uint8_t to) {
    if(from+4<to) return from+4;
    if(from>to+4) return from-4;
    return to;
}
/* Called once at touchdown. Returns steps per reloaded missile. */
static uint8_t landing_grade(void) {
    uint8_t share=landing_steps ? (uint16_t)landing_hits*4/landing_steps : 0;
    landing_on=0;
    if(share>=3) {score+=300;audio_sfx(2);return 5;}   /* 75% or more inside */
    if(share>=2) {score+=150;audio_sfx(2);return 10;}  /* half or more */
    return 15;                                          /* the old pace */
}

#define SERVICE_STEPS_END 888u   /* display frames: just before the 896 end */
static uint8_t basket_x=80,basket_y=56;
uint8_t refuel_on;
static uint8_t refuel_hits,refuel_repaired;
void refuel_begin(void) BANKED {
    refuel_hits=refuel_repaired=refuel_on=0;
    basket_x=80;basket_y=56;
}
/* Called each step of a refueling stage. Returns 1 when ammo or hull
   changed, so the caller can redraw the HUD. */
uint8_t refuel_update(void) BANKED {
    uint8_t changed=0;
    if(!stage_services[stage_id] || stage_id==2 || stage_id==22) return 0;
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

/* Stage numbers are 0-based here: 8 is stage 9 (volcanic), 12 stage 13
   (storm), 13 and 21 stages 14 and 22 (night), 16-17 stages 17-18 (arctic). */
static const uint8_t twists[23]={
    0,0,0,0,0,0,0,0,TWIST_VOLCANO,0,0,0,TWIST_STORM,TWIST_NIGHT,0,0,
    TWIST_WIND,TWIST_WIND,0,0,0,TWIST_NIGHT,0,
};
static uint8_t twist_timer;
/* Called each combat step, before the enemies move. */
void twist_update(void) BANKED {
    uint8_t twist=twists[stage_id],i;
    if(twist==TWIST_VOLCANO) {
        /* Every 5 seconds, a burst rises from the ground toward the jet,
           using a free incoming-fire slot, so WARN and dodging work as usual. */
        if(++twist_timer>=100) for(i=0;i<2;i++) if(!incoming[i].active) {
            Incoming *b=&incoming[i];
            twist_timer=0;
            b->active=1;b->age=0;
            b->x=b->origin_x=48+((uint8_t)(stage_time*13)&63);
            b->y=b->origin_y=118;
            b->target_x=px;b->target_y=py+4;
            audio_sfx(1);break;
        }
    } else if(twist==TWIST_WIND) {
        /* Gusts alternate sides for about 4 seconds each, with calm between:
           one pixel every other step, so steering always wins. */
        uint8_t phase=(stage_time>>8)&3;
        if((phase&1) && (tick&1)) {
            if(phase==1 && px<120) px++;
            else if(phase==3 && px>40) px--;
        }
    }
}
/* Whether a distant (single-tile) enemy is hidden this frame. */
uint8_t twist_hide_far(void) BANKED {
    uint8_t twist=twists[stage_id];
    if(twist==TWIST_STORM) return 1;
    if(twist==TWIST_NIGHT) return (tick&4)!=0;
    return 0;
}

/* One landing-stage step (stages 3 and 23). Before the flare the player
   steers and is graded; then the autopilot flares, lands and rearms. */
uint8_t landing_step(void) BANKED {
    uint8_t old_state=landing_state,old_ammo=ammo,flags=0;
    bank_amount=0; invincible=0;
    landing_state=0;
    if(stage_time<LAND_FLARE) landing_track();
    else {
        flags=LANDING_AUTOPILOT;
        px=landing_glide(px,80);
        py=landing_glide(py,stage_time<LAND_TOUCHDOWN ? 78+(stage_time-LAND_ALIGN)*24/(LAND_TOUCHDOWN-LAND_ALIGN) : 102);
    }
    if(stage_time>=LAND_TOUCHDOWN) {
        landing_state=1;
        if(!landing_reload) landing_reload=landing_grade();
    }
    if(stage_time>=LAND_REARM) {
        uint8_t loaded=landing_ammo+1+(stage_time-LAND_REARM)/landing_reload;
        ammo=loaded>12 ? 12 : loaded;
        landing_state=ammo==12 ? 3 : 2;
    }
    if(stage_id==2 && stage_time>=LAND_TAKEOFF) {
        landing_state=4;
        py=102-(stage_time-LAND_TAKEOFF)*26/(SERVICE_END-LAND_TAKEOFF);
    }
    if(old_state!=landing_state || old_ammo!=ammo) flags|=LANDING_HUD;
    return flags;
}

uint8_t canyon_scrape,canyon_clean;
/* A wall touch in a canyon. The first touch scrapes: the jet slides toward
   open air and keeps sliding for half a second. A second touch in the
   following half second returns 1, and the caller applies the hit. */
uint8_t canyon_touch(void) BANKED {
    if(!canyon_scrape || canyon_scrape>CANYON_NUDGE) {
        int8_t push=!canyon_contact(-8) ? -4 : !canyon_contact(8) ? 4 : px<80 ? 4 : -4;
        px=push<0 ? (px>44 ? px-4 : 40) : (px<116 ? px+4 : 120);
        if(!canyon_scrape) {canyon_scrape=CANYON_SCRAPE;canyon_clean=0;audio_sfx(1);}
        return 0;
    }
    canyon_scrape=0;canyon_clean=0;
    return 1;
}

uint8_t prev_px=80,prev_py=88;
/* Color only, outside rolls: the jet is drawn between its last two logic
   positions by the display frames since the step (0, 1 or 2 of 3). This
   lags the logic by one step (about 50 ms) but moves every frame instead
   of in 2-pixel jumps 20 times a second. Returns y<<8 | x. */
uint16_t player_draw_pos(void) BANKED {
    uint8_t f=logic_divider,x=px,y=py;
    if(_cpu==CGB_TYPE && !roll_active && f<3) {
        x=prev_px+(int8_t)(((int16_t)px-prev_px)*f/3);
        y=prev_py+(int8_t)(((int16_t)py-prev_py)*f/3);
    }
    return ((uint16_t)y<<8)|x;
}

uint8_t marker_x,marker_y;
uint8_t service_marker(void) BANKED {
    if(stage_id==2 || stage_id==22) {
        if(stage_time>=LAND_FLARE) return 0;
        marker_x=guide_x;marker_y=guide_y;return 1;
    }
    if(!stage_services[stage_id]) return 0;
    marker_x=basket_x;marker_y=basket_y;return 1;
}

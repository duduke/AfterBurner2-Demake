#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
#include "assets.h"
#include "audio.h"
#include "intro.h"
#include "ending.h"
#include "scenery.h"
#include "scenery_internal.h"
#include "scenery_motion.h"
#include "roll.h"
#include "sprites.h"
#include "hud.h"
#include "menu.h"
#include "font.h"
#include "combat.h"
#include "canyon.h"
#include "stage_extras.h"
#include "aircraft.h"

/* Gameplay uses the same VBlank-paced clock on both CPU speeds. */
Enemy enemies[2];
Shot shots[2], missile, missile2;
Incoming incoming[2];
uint8_t px, py, frame, tick, health, ammo, cooldown, missile_target, missile_target2;
uint8_t selected_targets;
uint8_t state, previous, lock, invincible, spawn_timer, wave;
volatile uint8_t death_frames;
volatile uint8_t logic_due,logic_divider;
uint8_t input_pending;
uint8_t death_pose,menu_choice;
volatile uint8_t buttons_down, buttons_pressed;
volatile uint8_t video_ready, video_off_pending;
uint8_t world_bank, world_phase;
uint8_t world_view, stage_id, banner_active;
uint8_t world_roll=255;
volatile uint8_t stage_due, stage_loading;
volatile uint16_t stage_frames;
uint16_t stage_time;
uint8_t landing_state,landing_ammo,landing_x,landing_y;
/* Canyon scrape window, in logic steps: >CANYON_NUDGE still sliding clear,
   1..CANYON_NUDGE a second touch costs health, 0 nothing recent. */
static uint8_t canyon_scrape,canyon_clean;
/* Player position at the start of the last logic step. On Color the jet is
   drawn between this and the current position, so it moves every frame. */
static uint8_t prev_px=80,prev_py=88;
/* Original Game Boy: the sprite list changes only when a logic step ran or
   the input changed, so frames in between keep the last list instead of
   rebuilding it. Cleared wherever the sprites are hidden. */
static uint8_t sprites_built,built_tick,built_keys;
#define CANYON_SCRAPE 30u
#define CANYON_NUDGE 20u
#define LAND_ALIGN 160u
#define LAND_FLARE 470u
#define LAND_TOUCHDOWN 500u
#define LAND_REARM 560u
#define LAND_TAKEOFF 780u
#define SERVICE_END 896u
int8_t bank_amount;
uint8_t bank_stage;
uint8_t wave_index, reticle_x, reticle_y;
uint8_t player_pose, enemy_visual[2];
extern uint8_t player_tile,enemy_tiles[2];
uint16_t score;
static uint8_t textbuf[21];
static const palette_color_t hud_pal[] = {RGB(25,29,30),RGB(20,24,26),RGB(10,15,20),RGB(1,3,8)};

static void input_vblank(void) {
    uint8_t keys=joypad();
    /* Do this before music: a busy driver tick may consume the VBlank window. */
    if(video_off_pending) { LCDC_REG&=~LCDCF_ON; video_off_pending=0; }
    scenery_vblank();
    /* CGB VRAM DMA needs the earliest part of VBlank. The OAM staging copy
       only touches WRAM, so it can safely follow the map transfer. */
    sprites_commit();
    if(state==1 && roll_active && roll_frames<255) roll_frames++;
    if(state==5 && death_frames<96) death_frames++;
    if(state==4 && ending_frames<900) ending_frames++;
    buttons_pressed|=keys&~buttons_down;
    buttons_down=keys;
    if(state==1 && !stage_loading && !stage_due) {
        /* Services take 15 seconds. Obstacle-only canyon runs take 30. */
        stage_frames++;
        if(!stage_wave_goal && stage_frames>=((stage_id==7 || stage_id==15) ? 1792u : SERVICE_END)) stage_due=1;
        /* A fixed 20 Hz simulation keeps both CPU modes balanced. Rendering,
           music, stage transitions and roll timing keep the display clock. */
        if(++logic_divider==3) {logic_divider=0;if(logic_due<4) logic_due++;}
    }
}

void video_off(void) {
    if(!(LCDC_REG&LCDCF_ON)) return;
    if(!video_ready) { DISPLAY_OFF; return; }
    video_off_pending=1;
    while(video_off_pending) { /* acknowledged at the next safe VBlank */ }
}

static void text(uint8_t x,uint8_t y,const char *s,uint8_t window) {
    uint8_t n=0;
    /* Read bank-1 stage names before entering the banked font renderer. */
    while(*s && n<20) textbuf[n++]=*s++;
    textbuf[n]=0;font_write(x,y,(const char *)textbuf,window);
}
static uint8_t distance(uint8_t a,uint8_t b) { return a>b ? a-b : b-a; }
static uint8_t aim_x(void) { return 80+((int16_t)px-80)*3/4; }
static uint8_t enemy_half_width(const Enemy *e) {
    uint8_t depth=e->direction ? e->age : 132-e->age;
    return depth<38 ? 4 : depth<93 ? 8 : 12;
}
static uint8_t enemy_half_height(const Enemy *e) { return enemy_half_width(e)==4 ? 4 : 8; }
static void refresh_lock(void) { lock=selected_targets&1 ? 0 : selected_targets&2 ? 1 : 2; }
static void sound(uint8_t kind) {
    audio_sfx(kind);
}
static uint8_t landing_stage(void) { return stage_id==2 || stage_id==22; }
static uint8_t refuel_stage(void) { return stage_services[stage_id] && !landing_stage(); }
static void hud(void) {
    hud_state.status=incoming[0].active || incoming[1].active ? 1 : landing_stage() ? (landing_state==0 && landing_on ? 10 : 2+landing_state) : stage_services[stage_id] ? (refuel_on ? 11 : 7) : lock<2 ? 8 : (stage_id==7 || stage_id==15) ? 9 : 0;
    hud_update();
}
static uint8_t scene_view(void) { return stage_id==0 && stage_time>=180 ? 23 : stage_id; }
static uint8_t scene_phase(void) {
    uint8_t phase;
    if(stage_id==0 && stage_time<180) return stage_time/45;
    if(landing_stage()) { phase=stage_time/LAND_ALIGN; return phase>3 ? 3 : phase; }
    if(stage_services[stage_id]) { phase=stage_time/(SERVICE_END/4u); return phase>3 ? 3 : phase; }
    /* Reverse the texture phases so the ground travels down toward the
       camera. Two logic ticks per phase gives four times the old speed. */
    return (0u-(tick>>1))&3;
}
static void banner(void) {
    banner_active=stage_time<120;
    if(banner_active) text(0,1+(FLIGHT_SCROLL(py)>>3),stage_names[stage_id],0);
}
static void scene(void) {
    uint8_t loading=stage_loading;
    stage_loading=1;
    world_view=scene_view(); world_phase=scene_phase();
    scenery_load(world_view,world_bank,world_phase);
    move_bkg((stage_id==7 || stage_id==15) ? (uint8_t)canyon_scroll() : 0,FLIGHT_SCROLL(py));
    banner(); stage_loading=loading;
}
static void next_stage(void) {
    uint8_t i;
    stage_loading=1; video_off(); clear_combat();roll_cancel();world_roll=255;
    sprites_ready=0;sprites_built=0;
    /* A canyon run with no scrape and no hit earns a bonus. */
    if((stage_id==7 || stage_id==15) && canyon_clean) score+=200;
    logic_due=0;logic_divider=0;input_pending=0;
    for(i=0;i<40;i++) if(stage_id!=22 || (i>=12 && i<32) || i>=36) hide_sprite(i);
    if(stage_id==22) {
        stage_due=0; state=4;
        scene(); hud(); ending_begin();
    } else {
        stage_id++; audio_stage(stage_id); stage_frames=0; stage_time=0; stage_due=0;
        begin_waves(!stage_services[stage_id] && stage_id!=7 && stage_id!=15);
        world_bank=0; bank_stage=0; bank_amount=0; spawn_timer=30; canyon_scrape=0; canyon_clean=1;
        if(landing_stage()) {
            landing_state=0; landing_ammo=ammo; landing_x=px; landing_y=py; landing_begin();
        } else if(stage_services[stage_id]) refuel_begin();
        scene(); hud();
    }
    if(_cpu==CGB_TYPE) sprites_init_colors();
    stage_loading=0; DISPLAY_ON;
}
static void reset_game(void) {
    uint8_t i;
    uint8_t was_on=LCDC_REG&LCDCF_ON;
    stage_loading=1; video_off();
    if(_cpu==CGB_TYPE) {set_bkg_palette(7,1,hud_pal);sprites_init_colors();}
    sprites_ready=0;sprites_built=0;
    SHOW_SPRITES;
    px=80; py=88; health=3; ammo=12; score=0; frame=0; tick=0; canyon_scrape=0; prev_px=80; prev_py=88;
    world_bank=0; world_phase=0; bank_amount=0; bank_stage=0;
    world_view=255; stage_id=0; stage_frames=0; stage_time=0; stage_due=0;
    roll_cancel();world_roll=255;
    logic_due=0;logic_divider=0;input_pending=0;hud_reset();
    cooldown=0; invincible=0; spawn_timer=30; wave=0; wave_index=0;
    begin_waves(1);
    missile.active=missile2.active=0; selected_targets=0; lock=2;
    reticle_x=80; reticle_y=64; player_pose=255;
    landing_state=0; landing_ammo=12; landing_x=80; landing_y=88;
    death_frames=0;death_pose=255;menu_choice=0;
    for(i=0;i<2;i++) { enemies[i].active=0; incoming[i].active=0; enemy_visual[i]=255; }
    for(i=0;i<2;i++) shots[i].active=0;
    scene(); hud(); audio_stage(0); audio_restart();
    SHOW_WIN;
    stage_loading=0;
    if(was_on) DISPLAY_ON;
}
/* Append the command with sequential stores. The assembler ABI passes
   id in A, tile in E, and x, y and palette on the stack. */
static void sprite(uint8_t id,uint8_t tile,uint8_t x,uint8_t y,uint8_t palette) __naked {
__asm
    ld b,a
    ld c,e
    ld a,(#_roll_active)
    or a
    jr Z,command_room$
    ldhl sp,#2
    ld a,(hl+)
    cp #160
    jr NC,command_done$
    ld a,(hl)
    cp #121
    jr NC,command_done$
command_room$:
    ld hl,#_sprite_count
    ld a,(hl)
    cp #40
    jr Z,command_done$
    inc (hl)
    ld e,a
    ld d,#0
    add a,a
    add a,a
    add a,e
    ld e,a
    ld hl,#_sprite_commands
    add hl,de
    ld a,b
    ld (hl+),a
    push hl
    ldhl sp,#4
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld b,(hl)
    pop hl
    ld a,e
    ld (hl+),a
    ld a,d
    ld (hl+),a
    ld a,c
    ld (hl+),a
    ld a,(#__cpu)
    cp #0x11
    ld a,b
    jr Z,command_prop$
    cp #2
    ld a,#0x10
    jr Z,command_prop$
    xor a
command_prop$:
    ld (hl),a
command_done$:
    pop hl
    add sp,#3
    jp (hl)
__endasm;
}
static void plane(uint8_t id,uint8_t tile,uint8_t x,uint8_t y,uint8_t palette) {
    sprite(id,tile,x-8,y-8,palette); sprite(id+1,tile+1,x,y-8,palette);
    sprite(id+2,tile+2,x-8,y,palette); sprite(id+3,tile+3,x,y,palette);
}
/* The player is queued first. Keep the tile, sprite ID and top-left
   coordinates in registers while writing its 4-by-3 command grid. */
static void player(uint8_t tile,uint8_t sx,uint8_t sy) __naked {
__asm
    ld b,a
    ld a,e
    sub #16
    ld e,a
    ldhl sp,#2
    ld a,(hl)
    sub #12
    ld d,a
    ld c,#0
    ld hl,#_sprite_commands
player_tile$:
    ld a,(#_roll_active)
    or a
    jr Z,player_emit$
    ld a,e
    cp #160
    jr NC,player_advance$
    ld a,d
    cp #121
    jr NC,player_advance$
player_emit$:
    ld a,c
    ld (hl+),a
    ld a,e
    ld (hl+),a
    ld a,d
    ld (hl+),a
    ld a,b
    ld (hl+),a
    xor a
    ld (hl+),a
    ld a,(#_sprite_count)
    inc a
    ld (#_sprite_count),a
player_advance$:
    inc b
    inc c
    ld a,c
    cp #12
    jr Z,player_done$
    and #3
    ld a,e
    jr Z,player_row$
    add #8
    ld e,a
    jr player_tile$
player_row$:
    sub #24
    ld e,a
    ld a,d
    add #8
    ld d,a
    jr player_tile$
player_done$:
    pop hl
    inc sp
    jp (hl)
__endasm;
}
static void kill(uint8_t i) {
    enemies[i].boom=18; score+=10; sound(2);
    /* Double kill: the other jet of the pair is still exploding. */
    if(enemies[i^1].active && enemies[i^1].boom) score+=20;
    selected_targets&=~(1u<<i); refresh_lock();
}
static void continue_game(void) {
    uint8_t i;
    stage_loading=1;video_off();clear_combat();roll_cancel();world_roll=255;
    sprites_ready=0;sprites_built=0;
    logic_due=0;logic_divider=0;input_pending=0;
    for(i=0;i<40;i++) hide_sprite(i);
    health=3;ammo=12;px=80;py=88;invincible=120;cooldown=0;spawn_timer=60;canyon_scrape=0;prev_px=80;prev_py=88;
    bank_amount=0;bank_stage=0;world_bank=0;player_pose=255;
    death_frames=0;death_pose=255;
    scene();hud();stage_loading=0;state=1;DISPLAY_ON;
}
static void show_death_menu(void) {
    uint8_t i,y;
    state=3;menu_choice=0;video_off();sprites_ready=0;sprites_built=0;
    for(i=0;i<40;i++) hide_sprite(i);
    for(i=0;i<18;i++) textbuf[i]=FONT_BASE;
    for(y=4;y<16;y++) set_bkg_tiles(1,y,18,1,textbuf);
    if(_cpu==CGB_TYPE) set_bkg_palette(0,1,hud_pal);
    draw_death_menu();hud();DISPLAY_ON;
}
/* Both projectile lifetimes are 3 * 2^shift. After shifting the unsigned
   product, n <= 765. Since 64 = 3 * 21 + 1, splitting n at bit 6 reduces
   the remaining division to a lookup. Apply the sign last. */
static const uint8_t thirds[75]={
    0,0,0,1,1,1,2,2,2,3,3,3,4,4,4,
    5,5,5,6,6,6,7,7,7,8,8,8,9,9,9,
    10,10,10,11,11,11,12,12,12,13,13,13,14,14,14,
    15,15,15,16,16,16,17,17,17,18,18,18,19,19,19,
    20,20,20,21,21,21,22,22,22,23,23,23,24,24,24,
};
static uint8_t projectile_axis(uint8_t origin,uint8_t target,uint8_t age,uint8_t shift) {
    uint16_t scaled=((uint16_t)distance(origin,target)*age)>>shift;
    uint8_t high=scaled>>6;
    uint8_t offset=high*21+thirds[(scaled&63)+high];
    return target<origin ? origin-offset : origin+offset;
}
void update(uint8_t keys,uint8_t pressed) {
    uint8_t i,j,threat;
    Enemy *e;
    prev_px=px;prev_py=py;
    if(landing_stage()) {
        uint8_t old_state=landing_state,old_ammo=ammo;
        /* The player flies the approach, graded by time inside the drifting
           guide box. Autopilot flares, lands and rearms; a better approach
           reloads faster and scores a bonus. Rolls stay disabled. */
        bank_amount=0; invincible=0;
        landing_state=0;
        if(stage_time<LAND_FLARE) landing_track();
        else {
            keys&=~(J_LEFT|J_RIGHT|J_UP|J_DOWN);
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
        if(old_state!=landing_state || old_ammo!=ammo) hud();
    }
    if(stage_id==0 && stage_time<180) {
        /* Scripted catapult climb; the carrier passes underneath and behind. */
        px=80; py=100-stage_time*24/180;
        keys&=~(J_LEFT|J_RIGHT|J_UP|J_DOWN);
    }
    roll_update(keys,pressed,!landing_stage() && !(stage_id==0 && stage_time<180),bank_stage);
    if(roll_active) keys&=~(J_LEFT|J_RIGHT|J_UP|J_DOWN);
    /* Player-center box: x 40..120, y 64..108; full sprite stays above HUD. */
    if(keys&J_LEFT && px>40) px-=2;
    if(keys&J_RIGHT && px<120) px+=2;
    /* Pull back (Down) to climb; push forward (Up) to dive. */
    if(keys&J_DOWN && py>64) py=py>65 ? py-2 : 64;
    if(keys&J_UP && py<108) py=py<107 ? py+2 : 108;
    if(!roll_active) {
        int8_t target=(keys&J_LEFT) && !(keys&J_RIGHT) ? -12 : (keys&J_RIGHT) && !(keys&J_LEFT) ? 12 : 0;
        /* Build roll while held; release/reversal eases back through level. */
        if(bank_amount<target) {
            bank_amount+=target==0 || bank_amount<0 ? 2 : 1;
            if(bank_amount>target) bank_amount=target;
        } else if(bank_amount>target) {
            bank_amount-=target==0 || bank_amount>0 ? 2 : 1;
            if(bank_amount<target) bank_amount=target;
        }
        bank_stage=bank_amount<0 ? (bank_amount<=-10 ? 2 : 1) : bank_amount>0 ? (bank_amount>=10 ? 4 : 3) : 0;
        /* In canyons, stop at the middle bank angle. Full bank tilts the walls
           around the horizon far enough to swing them across the jet. */
        if((stage_id==7 || stage_id==15) && (bank_stage==2 || bank_stage==4)) bank_stage--;
    }
    /* The aiming point follows the player; missile lock never moves it. */
    reticle_x=aim_x(); reticle_y=py-24;
    if(invincible) invincible--;
    if(cooldown) cooldown--;
    if((stage_id==7 || stage_id==15) && canyon_contact(0)) {
        if(!canyon_scrape || canyon_scrape>CANYON_NUDGE) {
            /* First touch scrapes: slide toward open air instead of losing
               health. Keep sliding for the first half second after it. */
            int8_t push=!canyon_contact(-8) ? -4 : !canyon_contact(8) ? 4 : px<80 ? 4 : -4;
            px=push<0 ? (px>44 ? px-4 : 40) : (px<116 ? px+4 : 120);
            if(!canyon_scrape) {canyon_scrape=CANYON_SCRAPE;canyon_clean=0;sound(1);}
        } else {
            canyon_scrape=0;canyon_clean=0;
            player_hit();if(state==5) return;
        }
    }
    if(canyon_scrape) canyon_scrape--;
    if(stage_services[stage_id] || (stage_id==0 && stage_time<180)) {
        if(refuel_stage() && refuel_update()) hud();
        clear_combat(); frame++; tick++; return;
    }
    twist_update();
    if(spawn_timer) spawn_timer--;
    if(stage_wave_goal && !enemies[0].active && !enemies[1].active && (wave_in_progress || !spawn_timer)) {
        update_waves();
        if(stage_due) return;
    }
    threat=difficulty+STAGE_TIER(stage_id);
    for(i=0;i<2;i++) {
        e=&enemies[i];
        if(!e->active || e->boom || e->delay) selected_targets&=~(1u<<i);
        if(!e->active) continue;
        if(e->delay) { e->delay--; continue; }
        if(e->boom) { if(!--e->boom) e->active=0; continue; }
        e->age++;
        {
            uint8_t depth=e->direction ? e->age : 132-e->age;
            int16_t lateral=enemy_path_x(e);
            /* Use the path tangent, not rounded screen pixels or camera motion. */
            int16_t turn=e->pattern ? (e->direction ? 17-(int16_t)e->age : (int16_t)e->age-115) : (e->direction ? 1 : -1);
            turn*=e->lane;
            e->bank=turn<0 ? 1 : turn>0 ? 2 : 0;
            /* Front waves expand outward; rear waves overtake and recede. */
            e->x=80+lateral-((int16_t)px-80)/8;
            e->y=42+(((uint16_t)depth*5)>>3);
        }
        /* An 8x8 aiming area touches the aircraft's current rendered bounds.
           Keep the selection when the reticle moves away; both models use
           identical acquisition geometry despite the larger DMG marker. */
        if(distance(e->x,reticle_x)<=enemy_half_width(e)+4 &&
           distance(e->y,reticle_y)<=enemy_half_height(e)+4) selected_targets|=1u<<i;
        /* Incoming fighters attack head-on; overtakers fire from behind and ahead. */
        if(e->age==(e->direction ? 32 : 12) ||
           (threat>=1 && e->age==(e->direction ? 80 : 70)) ||
           (threat>=2 && e->age==(e->direction ? 56 : 41)) ||
           (threat>=3 && e->age==(e->direction ? 104 : 96))) {
            for(j=0;j<2;j++) if(!incoming[j].active) {
                Incoming *p=&incoming[j];
                p->active=1; p->age=0; p->x=p->origin_x=e->x; p->y=p->origin_y=e->y;
                /* Aim at launch, leaving time to move clear before impact. */
                p->target_x=px; p->target_y=py+4; sound(1); break;
            }
        }
        if(e->age>=132 && !e->boom) {
            e->active=0; selected_targets&=~(1u<<i);
        }
    }
    refresh_lock();
    if(((keys|pressed)&J_A) && !cooldown) {
        for(i=0;i<2;i++) if(!shots[i].active) {
            Shot *s=&shots[i];
            s->active=1; s->age=0; s->x=s->origin_x=px; s->y=s->origin_y=py-8;
            s->target_x=reticle_x; s->target_y=reticle_y;
            cooldown=10; sound(0); break;
        }
    }
    for(i=0;i<2;i++) if(incoming[i].active) {
        Incoming *p=&incoming[i];
        p->age++;
        p->x=projectile_axis(p->origin_x,p->target_x,p->age,4);
        p->y=projectile_axis(p->origin_y,p->target_y,p->age,4);
        /* Depth matters: a distant missile can overlap the jet without hitting. */
        if(p->age>=44 && distance(p->x,px)<10 && distance(p->y,py+4)<7) {
            p->active=0;
            player_hit();if(state==5) return;
        } else if(p->age>=48) p->active=0;
    }
    if((pressed&J_B) && ammo) {
        uint8_t fired=0;
        for(i=0;i<2 && ammo;i++) if((selected_targets&(1u<<i)) &&
            !(missile.active && missile_target==i) && !(missile2.active && missile_target2==i)) {
            Shot *s;
            if(!missile.active) { s=&missile; missile_target=i; }
            else if(!missile2.active) { s=&missile2; missile_target2=i; }
            else break;
            s->active=1; s->age=0; s->x=px+(s==&missile ? -7 : 7); s->y=py-12;
            ammo--; fired=1;
        }
        if(fired) sound(1);
    }
    for(i=0;i<2;i++) {
        Shot *s=i ? &missile2 : &missile;
        uint8_t target=i ? missile_target2 : missile_target;
        if(!s->active) continue;
        e=&enemies[target];
        if(!e->active || e->boom || ++s->age>=120) { s->active=0; continue; }
        /* Follow the assigned aircraft in both axes, including a target that
           crosses the missile's path. Never switch to another selected jet. */
        if(s->x<e->x) s->x+=distance(s->x,e->x)>3 ? 3 : distance(s->x,e->x);
        else if(s->x>e->x) s->x-=distance(s->x,e->x)>3 ? 3 : distance(s->x,e->x);
        if(s->y<e->y) s->y+=distance(s->y,e->y)>4 ? 4 : distance(s->y,e->y);
        else if(s->y>e->y) s->y-=distance(s->y,e->y)>4 ? 4 : distance(s->y,e->y);
        if(distance(e->x,s->x)<6 && distance(e->y,s->y)<6) { kill(target); s->active=0; }
    }
    for(i=0;i<2;i++) if(shots[i].active) {
        Shot *s=&shots[i];
        if(s->age>=12) s->active=0;
        else {
            s->age++;
            s->x=projectile_axis(s->origin_x,s->target_x,s->age,2);
            s->y=projectile_axis(s->origin_y,s->target_y,s->age,2);
            for(j=0;j<2;j++) {
                e=&enemies[j];
                if(e->active && !e->delay && !e->boom && e->y<py-8 &&
                   distance(e->x,s->x)<9 && distance(e->y,s->y)<9) {
                    s->active=0; kill(j); break;
                }
            }
        }
    }
    frame++;
    tick++;
}
static void render_weapons(void) {
    uint8_t i,x,y;
    for(i=0;i<2;i++) {
        if(shots[i].active && roll_point(shots[i].x,shots[i].y,&x,&y)) sprite(24+i,24,x-4,y-4,2);
    }
    if(missile.active && roll_point(missile.x,missile.y,&x,&y)) sprite(27,25,x-4,y-4,2);
    if(missile2.active && roll_point(missile2.x,missile2.y,&x,&y)) sprite(26,25,x-4,y-4,2);
    if((stage_services[stage_id] && !refuel_stage()) || !roll_point(reticle_x,reticle_y,&x,&y)) return;
    if(_cpu==CGB_TYPE || selected_targets==3) {
        sprite(28,26,x-4,y-4,lock<2 ? 2 : 0);
    } else {
        sprite(28,34,x-8,y-8,2); sprite(36,35,x,y-8,2);
        sprite(37,36,x-8,y,2); sprite(38,37,x,y,2);
    }
}
static void render_target_boxes(void) {
    uint8_t i,id=32;
    if(stage_services[stage_id]) return;
    for(i=0;i<2;i++) if(selected_targets&(1u<<i)) {
        Enemy *e=&enemies[i];
        uint8_t w=enemy_half_width(e),h=enemy_half_height(e);
        uint8_t x,y,bottom;
        if(!roll_point(e->x,e->y,&x,&y)) continue;
        bottom=y+h-2;
        /* A selected fighter can pass close to the camera; keep its lower
           lock brackets above the status window rather than covering it. */
        if(bottom>120) bottom=120;
        sprite(id++,38,x-w-6,y-h-6,3);
        sprite(id++,41,x+w-2,bottom,3);
    }
}
void render(uint8_t keys) {
    uint8_t i,base,x,y,draw_x,draw_y;
    Enemy *e;
    if(stage_id==0 && stage_time<180) keys=J_DOWN;
    if(landing_stage() && (landing_state || stage_time>=LAND_FLARE)) keys=landing_state==4 || landing_state==0 ? J_DOWN : 0;
    if(roll_prepare()) {player_pose=255;enemy_visual[0]=enemy_visual[1]=255;}
    /* Original Game Boy only. Rolls, the pillar canyon, landings and
       refueling animate between steps, so they always rebuild. */
    if(_cpu==CGB_TYPE || !sprites_built || built_tick!=tick || built_keys!=keys ||
       roll_active || stage_id==15 || landing_stage() || refuel_stage()) {
    /* Prioritize player and incoming threats when sprite scanlines are crowded. */
    sprite_count=0;
    {
        /* Color only, outside rolls: draw the jet between its last two logic
           positions by the display frames since the step (0, 1 or 2 of 3).
           This lags the logic by one step (about 50 ms) but moves every
           frame instead of in 2-pixel jumps 20 times a second. */
        uint8_t f=logic_divider;
        if(_cpu==CGB_TYPE && !roll_active && f<3) {
            draw_x=prev_px+(int8_t)(((int16_t)px-prev_px)*f/3);
            draw_y=prev_py+(int8_t)(((int16_t)py-prev_py)*f/3);
        } else {draw_x=px;draw_y=py;}
    }
    if((_cpu!=CGB_TYPE || !invincible || (invincible&4)) && roll_point(draw_x,draw_y,&x,&y)) {
        uint8_t pose=(keys&J_DOWN ? 5 : keys&J_UP ? 10 : 0)+bank_stage;
        aircraft_player(pose);
        player(player_tile,x,y);
    }
    if(landing_stage() && landing_state>=1 && landing_state<=3) {
        sprite(32,32,px-10,py+8,0); sprite(33,32,px+3,py+8,0);
        sprite(34,33,px-8,py+12,0); sprite(35,33,px,py+12,0);
    }
    /* Approach guide: the two lock-box corners around the glide point. */
    if(landing_stage() && stage_time<LAND_FLARE && roll_point(guide_x,guide_y,&x,&y)) {
        sprite(32,38,x-14,y-12,3); sprite(33,41,x+6,y+4,3);
    }
    /* Refueling basket: the same corners around the drifting target. */
    if(refuel_stage() && roll_point(basket_x,basket_y,&x,&y)) {
        sprite(32,38,x-14,y-12,3); sprite(33,41,x+6,y+4,3);
    }
    for(i=0;i<2;i++) {
        if(incoming[i].active && roll_point(incoming[i].x,incoming[i].y,&x,&y)) sprite(29+i,incoming[i].age<28 ? 30 : 31,x-4,y-4,2);
    }
    render_target_boxes();
    if(stage_id==15) canyon_pillars_render();
    if(_cpu!=CGB_TYPE) render_weapons();
    for(i=0;i<2;i++) {
        uint8_t count;
        uint8_t depth;
        uint8_t scale,visual;
        e=&enemies[i]; base=12+i*6;
        if(!e->active || e->delay || !roll_point(e->x,e->y,&x,&y)) {
            enemy_visual[i]=255;
            continue;
        }
        depth=e->direction ? e->age : 132-e->age;
        /* Storm and night stages hide or blink jets while they are far. */
        if(!e->boom && depth<38 && twist_hide_far()) {enemy_visual[i]=255;continue;}
        scale=depth<38 ? 2 : depth<93 ? 1 : 0;
        count=e->boom || depth<38 ? 1 : depth<93 ? 4 : 6;
        visual=e->direction*9+scale*3+e->bank;
        if(!e->boom) {
            aircraft_enemy(i,count,visual);
            enemy_visual[i]=visual;
        }
        if(e->boom) {if(roll_active) roll_boom();sprite(base,27+((e->boom-1)/6),x-4,y-4,2);}
        else if(depth<38) sprite(base,enemy_tiles[i],x-4,y-4,1);
        else if(depth<93) plane(base,enemy_tiles[i],x,y,1);
        else {
            uint8_t slot;
            for(slot=0;slot<6;slot++) sprite(base+slot,enemy_tiles[i]+slot,
                x-12+(slot%3)*8,y-8+(slot/3)*8,1);
        }
    }
    if(_cpu==CGB_TYPE) render_weapons();
    sprites_flush();
    sprites_built=1;built_tick=tick;built_keys=keys;
    }
    {
        uint8_t bank=bank_stage;
        uint8_t view=scene_view();
        if(roll_active) {
            if(world_roll!=roll_step) {scenery_roll(view,roll_step);world_roll=roll_step;}
        } else if(view!=world_view) {
            world_bank=bank;
            scene();
        } else if(view && !stage_services[stage_id] && !banner_active) {
            uint8_t phase=(0u-tick)&7;
            if(!map_pending && (!motion_active || phase!=world_phase || bank!=world_bank)) {
                world_roll=255;world_bank=bank;world_phase=phase;
                scenery_cruise(view,bank,phase);
            }
        } else {
            uint8_t phase=scene_phase();
            if(world_roll!=255 || bank!=world_bank || phase!=world_phase || (banner_active && stage_time>=120)) {
                world_roll=255;world_bank=bank;world_phase=phase;
                scenery_phase(view,bank,phase);banner();
            }
        }
    }
    move_bkg((stage_id==7 || stage_id==15) ? (uint8_t)canyon_scroll() : 0,roll_active ? 0 : FLIGHT_SCROLL(py));
    if(!(tick&7)) hud();
}
void main(void) {
    uint8_t keys,pressed,i;
    uint16_t rendered_frame;
    video_off();
    if(_cpu==CGB_TYPE) cpu_fast();
    SWITCH_ROM(1);
    BGP_REG=0xE4; OBP0_REG=_cpu==CGB_TYPE ? 0xE4 : 0xC0;
    if(_cpu!=CGB_TYPE) OBP1_REG=0xC0;
    set_bkg_data(FONT_BASE,FONT_COUNT,background_tiles);
    if(_cpu==CGB_TYPE) set_sprite_data(24,10,effect_tiles);
    else set_sprite_data(24,14,dmg_effect_tiles);
    set_sprite_data(38,4,target_box_tiles);
    if(_cpu==CGB_TYPE) {
        uint8_t attrs[20];
        for(i=0;i<20;i++) attrs[i]=7;
        VBK_REG=1; set_win_tiles(0,0,20,1,attrs); set_win_tiles(0,1,20,1,attrs); VBK_REG=0;
        set_bkg_palette(7,1,hud_pal);sprites_init_colors();
    }
    add_VBL(input_vblank);
    video_ready=1;
    audio_init();
    for(i=0;i<40;i++) hide_sprite(i);
    reset_game(); state=0; previous=0;
    move_win(7,128); SHOW_BKG; SHOW_SPRITES;
    intro_show();
    rendered_frame=sys_time;
    while(1) {
        /* A scenery commit may already have waited through VBlank. Start the
           next frame immediately in that case instead of losing another one. */
        if(sys_time==rendered_frame) vsync();
        rendered_frame=sys_time;
        __critical { keys=buttons_down; pressed=buttons_pressed; buttons_pressed=0; stage_time=stage_frames; }
        previous=keys;
        if(state==3) {
            if(pressed&J_UP) {menu_choice=0;draw_death_menu();}
            if(pressed&J_DOWN) {menu_choice=1;draw_death_menu();}
            if(pressed&(J_A|J_START)) {
                if(menu_choice) {reset_game();state=1;} else continue_game();
                pressed=0;keys&=~(J_A|J_B|J_START);
            }
        } else if((pressed&J_START) && state!=5) {
            if(state==0 || state==4) { reset_game(); state=1; }
            else if(state==1) {
                while(map_pending) vsync();
                state=2;logic_due=0;input_pending=0;audio_pause(1);text(7,10,"PAUSED",0);
            }
            else {state=1;logic_due=0;logic_divider=0;if(roll_active) scenery_roll(world_view,roll_step);else scene();audio_pause(0);}
        }
        if(state==0) intro_tick(pressed);
        if(state==4) ending_tick();
        if(state==1) {
            if(stage_due) next_stage();
            if(state!=1) continue;
            input_pending|=pressed;
            while(logic_due && state==1 && !stage_due) {
                __critical {logic_due--;}
                update(keys,input_pending);input_pending=0;
            }
            if(state==1) render(keys);
            else if(state==5) {
                sprites_ready=0;sprites_built=0;
                for(i=0;i<40;i++) hide_sprite(i);
                hud();
            }
        }
        if(state==5) {
            render_death();
            if(death_frames>=96) show_death_menu();
        }
    }
}

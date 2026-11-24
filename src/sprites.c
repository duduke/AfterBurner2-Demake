#pragma bank 172
#include "sprites.h"
#include <string.h>
#include <gb/cgb.h>
#include "aircraft_colors.h"
#include "roll.h"
#include "aircraft.h"
#include "enhancements.h"
#include "aircraft_animation_colors.h"
#include "aircraft_extra_colors.h"
extern uint8_t player_pose,enemy_visual[2],pillar_palette_ready;
static const palette_color_t aircraft_palettes[8][4]={
    {RGB(0,0,0),RGB(31,26,10),RGB(21,24,27),RGB(1,3,7)},
    {RGB(0,0,0),RGB(29,21,12),RGB(17,21,18),RGB(1,3,7)},
    {RGB(23,29,31),RGB(31,29,16),RGB(31,17,2),RGB(31,5,2)},
    {RGB(0,0,0),RGB(2,3,5),RGB(31,31,31),RGB(31,26,1)},
    {RGB(0,0,0),RGB(10,25,31),RGB(29,30,31),RGB(1,3,7)},
    {RGB(0,0,0),RGB(31,21,3),RGB(16,19,23),RGB(1,3,7)},
    {RGB(0,0,0),RGB(9,26,31),RGB(25,28,29),RGB(1,3,7)},
    {RGB(0,0,0),RGB(31,18,3),RGB(19,23,17),RGB(1,3,7)}
};
SpriteCommand sprite_commands[40];
uint8_t sprite_count;
OAM_item_t next_oam[40];
volatile uint8_t sprites_ready;
static uint8_t scanlines[128];

static uint8_t sprite_remaining;
uint8_t aircraft_active_colors[24];
static uint8_t use_colors=0,cached_pose=255,cached_visual[2]={255,255},cached_angle=254;
static uint8_t cached_player_frame=255,cached_design=255,cached_enemy_frame[2]={255,255};
void sprites_init_colors(void) BANKED {
    set_sprite_palette(0,8,&aircraft_palettes[0][0]);
    use_colors=1;pillar_palette_ready=0;
}
static void prepare_colors(void) {
    uint8_t i,enemy,angle=roll_active ? roll_step : 255;
    if(player_pose!=255 && (player_pose!=cached_pose || angle!=cached_angle || player_animation!=cached_player_frame)) {
        if(player_animation>=3) {
            uint8_t orientation=roll_active ? 25+roll_step : player_pose;
            aircraft_copy(253,aircraft_active_colors,player_motion_colors+
                ((uint16_t)(player_animation-3)*41+orientation)*12,12);
        } else if(!roll_active && player_pose>=15 && player_pose<25) memcpy(aircraft_active_colors,extra_player_colors[player_animation][player_pose-15],12);
        else if(player_animation) memcpy(aircraft_active_colors,roll_active ? animated_roll_colors[player_animation-1][roll_step] : animated_player_colors[player_animation-1][player_pose<15 ? player_pose : 0],12);
        else memcpy(aircraft_active_colors,roll_active ? rolled_player_colors[roll_step] : player_colors[player_pose<15 ? player_pose : 0],12);
        cached_pose=player_pose;
        cached_player_frame=player_animation;
    }
    for(i=0;i<2;i++) {
        if(enemy_visual[i]!=cached_visual[i] || angle!=cached_angle || enemy_design!=cached_design || enemy_animation[i]!=cached_enemy_frame[i]) {
            enemy=enemy_visual[i]<18 ? enemy_visual[i] : 0;
            aircraft_enemy_colors(i,enemy,aircraft_active_colors+12+i*6);
            cached_visual[i]=enemy_visual[i];
            cached_enemy_frame[i]=enemy_animation[i];
        }
    }
    cached_angle=angle;cached_design=enemy_design;
}

/* A scanline count starts at 118, so only a full line has bit 7 set.
   OR the covered lines together before claiming any of them. */
void sprites_batch(void) __naked {
__asm
    xor a
    ld (#_sprites_ready),a
    ld hl,#_next_oam
    ld de,#4
    ld b,#10
sprite_clear_y$:
    .rept 4
    ld (hl),a
    add hl,de
    .endm
    dec b
    jr NZ,sprite_clear_y$
    ld hl,#_scanlines
    ld b,#16
    ld a,#118
sprite_clear_lines$:
    .rept 8
    ld (hl+),a
    .endm
    dec b
    jr NZ,sprite_clear_lines$
    ld a,(#_sprite_count)
    ld (#_sprite_remaining),a
    ld hl,#_sprite_commands
sprite_next$:
    ld a,(#_sprite_remaining)
    or a
    jp Z,sprite_done$
    push hl
    inc hl
    inc hl
    ld a,(hl)
    ld e,a
    ld d,#0
    cp #128
    jr NC,sprite_emit$
    ld hl,#_scanlines
    add hl,de
    cp #121
    jr NC,sprite_partial$
    xor a
    .rept 8
    or (hl)
    inc hl
    .endm
    rlca
    jr C,sprite_reject$
    .rept 8
    dec hl
    inc (hl)
    .endm
    jr sprite_emit$
sprite_partial$:
    ld a,#128
    sub e
    ld b,a
    ld c,b
    xor a
sprite_check$:
    or (hl)
    inc hl
    dec c
    jr NZ,sprite_check$
    rlca
    jr C,sprite_reject$
sprite_claim$:
    dec hl
    inc (hl)
    dec b
    jr NZ,sprite_claim$
sprite_emit$:
    pop bc
    ld a,(bc)
    inc bc
    ld d,a
    push de
    add a,a
    add a,a
    ld e,a
    ld d,#0
    ld hl,#_next_oam
    add hl,de
    pop de
    ld a,e
    add #16
    ld (hl+),a
    ld a,(bc)
    inc bc
    add #8
    ld (hl+),a
    inc bc
    ld a,(bc)
    inc bc
    ld (hl+),a
    ld a,(bc)
    inc bc
    ld e,a
    ld a,(#_use_colors)
    or a
    jr Z,sprite_raw_prop$
    ld a,d
    cp #24
    jr NC,sprite_raw_prop$
    ld a,e
    cp #2
    jr NC,sprite_check_bank$
    push hl
    push bc
    ld l,d
    ld h,#0
    ld bc,#_aircraft_active_colors
    add hl,bc
    ld e,(hl)
    pop bc
    pop hl
sprite_check_bank$:
    ld a,d
    cp #12
    jr NC,sprite_raw_prop$
    ld a,(#_player_vram_bank)
    or a
    jr Z,sprite_raw_prop$
    ld a,e
    or #8
    jr sprite_store_prop$
sprite_raw_prop$:
    ld a,e
sprite_store_prop$:
    ld (hl),a
    ld h,b
    ld l,c
    jr sprite_advance$
sprite_reject$:
    pop hl
    ld de,#5
    add hl,de
sprite_advance$:
    ld a,(#_sprite_remaining)
    dec a
    ld (#_sprite_remaining),a
    jp sprite_next$
sprite_done$:
    ld a,#1
    ld (#_sprites_ready),a
    ret
__endasm;
}
void sprites_flush(void) BANKED {
    if(_cpu==CGB_TYPE) prepare_colors();
    sprites_batch();
}

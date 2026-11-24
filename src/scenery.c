#include <gb/gb.h>
#include <gb/cgb.h>
#include "scenery.h"
#include "roll.h"
#include "scenery_internal.h"
#include "scenery_motion.h"

#define VIEW ((const SceneData *)0x4000)
/* 0 = full map, 1 = changed row spans, 2 = text damage only.
   MAP_CRUISE and MAP_TEXTURE are defined in scenery_motion.h. */
volatile uint8_t map_pending;
uint8_t map_view,map_angle,map_phase,map_roll,map_mode,span_index;
uint8_t scenery_map_bank;
const uint8_t *scenery_map,*dmg_spans;
uint8_t cached_view=255,cached_angle,cached_phase,cached_roll;
uint8_t dirty_left[18],dirty_right[18];
static uint8_t dmg_tile[16];

/* Six guard columns on each side permit smooth +/-40px canyon turns
   without exposing uninitialized tilemap memory. The edges remain rock/sky. */
extern uint8_t canyon_guard_edges[36],canyon_guard_mask;
void canyon_guards_commit(void) BANKED;
static void canyon_guards(const uint8_t *map) {
    uint8_t y;
    for(y=0;y<18;y++,map+=20) {
        canyon_guard_edges[y*2]=map[19];canyon_guard_edges[y*2+1]=map[0];
    }
    canyon_guards_commit();
}
void scenery_load(uint8_t view,uint8_t angle,uint8_t phase) {
    uint8_t bank=CURRENT_BANK,was_on=LCDC_REG&LCDCF_ON,row;
    canyon_guard_mask=0;
    video_off();motion_active=0;SWITCH_ROM(3+view*5+angle);
    if(_cpu==CGB_TYPE) set_bkg_data(0,VIEW->tile_count,VIEW->tiles);
    else {
        uint8_t tile,lo,hi;const uint8_t *data=VIEW->tiles;
        for(tile=0;tile<VIEW->tile_count;tile++) {
            for(row=0;row<16;row+=2) {
                lo=*data++;hi=*data++;
                if(VIEW->dmg_palette==0x27) {dmg_tile[row]=lo&hi;dmg_tile[row+1]=~lo;}
                else {dmg_tile[row]=hi&~lo;dmg_tile[row+1]=hi&lo;}
            }
            set_bkg_data(tile,1,dmg_tile);
        }
    }
    if(_cpu==CGB_TYPE) {
        VBK_REG=1;set_bkg_data(0,0,VIEW->cgb_tiles);
        set_bkg_tiles(0,0,20,18,VIEW->cgb_attrs[phase]);
        if(view==7 || view==15) canyon_guards(VIEW->cgb_attrs[phase]);
        VBK_REG=0;
        set_bkg_tiles(0,0,20,18,VIEW->cgb_maps[phase]);
    } else set_bkg_tiles(0,0,20,18,VIEW->maps[phase]);
    if(view==7 || view==15) canyon_guards(_cpu==CGB_TYPE ? VIEW->cgb_maps[phase] : VIEW->maps[phase]);
    if(_cpu==CGB_TYPE) set_bkg_palette(0,7,VIEW->cgb_colors);
    BGP_REG=_cpu==CGB_TYPE ? VIEW->dmg_palette : 0xE4;
    for(row=0;row<18;row++) {dirty_left[row]=255;dirty_right[row]=0;}
    cached_view=view;cached_angle=angle;cached_phase=phase;cached_roll=0;
    SWITCH_ROM(bank);if(was_on) DISPLAY_ON;
}
/* Copy a span within one VRAM page. VBlank callers cannot be preempted
   between the PPU check and the last write. */
static void copy_row(const uint8_t *source,uint16_t dest,uint8_t width) __naked __sdcccall(0) {
__asm
    ldhl sp,#2
    ld a,(hl+)
    ld c,a
    ld a,(hl+)
    ld b,a
    ld a,(hl+)
    ld e,a
    ld a,(hl+)
    ld d,a
    ld a,(hl)
    ld h,b
    ld l,c
    ld b,a
_scenery_transfer_row::
    ; HL is ROM, DE is VRAM, and B is the nonzero byte count.
map_chunk$:
    ld a,b
    cp #8
    jr C,map_triple_size$
    ; LY 144..152 leaves at least one full VBlank line before drawing.
    ldh a,(#0x44)
    cp #144
    jr C,map_triple_size$
    cp #153
    jr NC,map_triple_size$
    .rept 8
    ld a,(hl+)
    ld (de),a
    inc e
    .endm
    ld a,b
    sub #8
    ld b,a
    jr NZ,map_chunk$
    ret
map_triple_size$:
    ld a,b
    cp #3
    jr C,map_pair$
map_wait_triple$:
    ; Sample Mode 0/1. The last of three writes completes within 72 dots,
    ; before the following 80-dot Mode 2 can give way to Mode 3.
    ldh a,(#0x41)
    and #2
    jr NZ,map_wait_triple$
    .rept 3
    ld a,(hl+)
    ld (de),a
    inc e
    .endm
    ld a,b
    sub #3
    ld b,a
    jr NZ,map_triple_size$
    ret
map_pair$:
    ldh a,(#0x41)
    and #2
    jr NZ,map_pair$
    ld a,(hl+)
    ld (de),a
    inc e
    dec b
    ret Z
    ld a,(hl+)
    ld (de),a
    ret
__endasm;
}

static uint8_t map_row;

/* Keep the ROM, span and VRAM row cursors in registers. Full maps skip span
   and dirty-cell checks. Partial maps union each span with any text damage. */
static void copy_map(const uint8_t *map,const uint8_t *spans) __naked __sdcccall(1) {
__asm
    ld h,d
    ld l,e
    ld de,#0x9800
    xor a
    ld (#_map_row),a
map_next_row$:
    push hl
    push de
    ld a,(#_map_mode)
    or a
    jr Z,map_full_row$
    cp #MAP_CRUISE
    jr Z,map_full_row$
    cp #1
    jr NZ,map_dirty_only$
    ld a,(bc)
    inc bc
    ld h,a
    ld a,(bc)
    inc bc
    ld l,a
    jr map_merge_dirty$
map_dirty_only$:
    ld hl,#0
map_merge_dirty$:
    ; H and L hold the left column and width of the span.
    push bc
    push hl
    ld a,(#_map_row)
    ld e,a
    ld d,#0
    ld hl,#_dirty_right
    add hl,de
    ld a,(hl)
    pop hl
    or a
    jr Z,map_dirty_done$
    ld b,a
    ld a,h
    add a,l
    cp b
    jr NC,map_right_ready$
    ld a,b
map_right_ready$:
    ld c,a
    ld a,l
    or a
    push hl
    ld hl,#_dirty_left
    add hl,de
    ld a,(hl)
    pop hl
    jr Z,map_start_ready$
    cp h
    jr NC,map_dirty_width$
map_start_ready$:
    ld h,a
map_dirty_width$:
    ld a,c
    sub h
    ld l,a
map_dirty_done$:
    pop bc
    jr map_write_row$
map_full_row$:
    ld hl,#20
map_write_row$:
    ld a,l
    or a
    jr Z,map_advance_row$
    push bc
    ld b,l
    ld c,h
    ; Saved row starts are at SP+2 (VRAM) and SP+4 (ROM).
    ldhl sp,#2
    ld a,(hl+)
    add a,c
    ld e,a
    ld d,(hl)
    inc hl
    ld a,(hl+)
    add a,c
    ld h,(hl)
    ld l,a
    jr NC,map_row_ready$
    inc h
map_row_ready$:
    call _scenery_transfer_row
    pop bc
map_advance_row$:
    pop de
    pop hl
    ld a,l
    add #20
    ld l,a
    jr NC,map_source_ready$
    inc h
map_source_ready$:
    ld a,e
    add #32
    ld e,a
    jr NC,map_dest_ready$
    inc d
map_dest_ready$:
    ld a,(#_map_row)
    inc a
    ld (#_map_row),a
    cp #18
    jp NZ,map_next_row$
    ret
__endasm;
}
void scenery_vblank(void) {
    uint8_t bank,row;
    if(!map_pending) return;
    bank=CURRENT_BANK;
    if(map_mode!=MAP_TEXTURE) {
        if(_cpu==CGB_TYPE) scenery_commit_cgb();
        else {
            SWITCH_ROM(scenery_map_bank);
            copy_map(scenery_map,dmg_spans);
            if(!map_roll && (map_view==7 || map_view==15)) canyon_guards(scenery_map);
        }
        for(row=0;row<18;row++) {dirty_left[row]=255;dirty_right[row]=0;}
    }
    if(motion_count) {
        uint8_t previous=VBK_REG;
        if(_cpu==CGB_TYPE) VBK_REG=1;
        SWITCH_ROM(motion_bank);
        copy_row(motion_data,0x8000u+((uint16_t)motion_first<<4),motion_count<<4);
        if(_cpu==CGB_TYPE) VBK_REG=previous;
        motion_count=0;
    }
    cached_view=map_view;cached_angle=map_angle;cached_phase=map_phase;cached_roll=map_roll;
    SWITCH_ROM(bank);map_pending=0;
}

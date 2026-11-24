#pragma bank 202
#include <gb/cgb.h>
#include "intro.h"
#include "font.h"
#include "audio.h"
#include "combat.h"
#include "sprites.h"
extern const uint8_t intro_tiles[],intro_map[],intro_attrs[],intro_tile_count;
extern const uint8_t intro_dmg_tiles[],intro_dmg_map[],intro_dmg_tile_count;
extern const palette_color_t intro_palettes[32];
extern uint8_t stage_loading,world_view,world_bank,world_phase;
extern void video_off(void);
static uint8_t blink=255;
static const char track_names[3][18]={"AFTER BURNER","THE FINAL TAKEOFF","SUPER STRIPE"};
static const char difficulty_labels[DIFFICULTY_COUNT][21]={
    "   UP DOWN - EASY   ",
    "  UP DOWN - NORMAL  ",
    "   UP DOWN - HARD   "
};
static void label(uint8_t x,uint8_t y,const char *text) {
    char copy[21];uint8_t i=0;
    while(text[i] && i<20) {copy[i]=text[i];i++;} copy[i]=0;
    font_write(x,y,copy,0);
}
static void track_label(void) {
    uint8_t length=0;
    label(0,16,"                    ");
    while(track_names[music_start_track][length]) length++;
    label((20-length)/2,16,track_names[music_start_track]);
}
void intro_show(void) BANKED {
    uint8_t i;
    stage_loading=1;video_off();HIDE_WIN;
    world_view=24;world_bank=0;world_phase=0;move_bkg(0,0);
    sprites_ready=0;for(i=0;i<40;i++) hide_sprite(i);
    set_bkg_data(0,_cpu==CGB_TYPE ? intro_tile_count : intro_dmg_tile_count,_cpu==CGB_TYPE ? intro_tiles : intro_dmg_tiles);
    if(_cpu==CGB_TYPE) {
        VBK_REG=1;set_bkg_tiles(0,0,20,18,intro_attrs);VBK_REG=0;
        set_bkg_palette(0,8,intro_palettes);
    }
    BGP_REG=0x1B;set_bkg_tiles(0,0,20,18,_cpu==CGB_TYPE ? intro_map : intro_dmg_map);
    label(4,14,"PRESS START");label(2,17,"LEFT RIGHT MUSIC");track_label();blink=255;
    label(0,15,difficulty_labels[difficulty]);
    stage_loading=0;DISPLAY_ON;
}
void intro_tick(uint8_t pressed) BANKED {
    uint8_t phase=(uint8_t)sys_time>>5;
    if((pressed&(J_UP|J_DOWN))==J_UP) {
        difficulty=difficulty==DIFFICULTY_EASY ? DIFFICULTY_HARD : difficulty-1;
        label(0,15,difficulty_labels[difficulty]);
    } else if((pressed&(J_UP|J_DOWN))==J_DOWN) {
        difficulty=difficulty==DIFFICULTY_HARD ? DIFFICULTY_EASY : difficulty+1;
        label(0,15,difficulty_labels[difficulty]);
    }
    if(pressed&(J_LEFT|J_RIGHT)) {
        if(pressed&J_RIGHT) music_start_track=music_start_track==2 ? 0 : music_start_track+1;
        else music_start_track=music_start_track ? music_start_track-1 : 2;
        audio_select(music_start_track);track_label();
    }
    if(phase!=blink) {blink=phase;label(4,14,phase&1 ? "           " : "PRESS START");}
}

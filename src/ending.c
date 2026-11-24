#pragma bank 175
#include <gb/cgb.h>
#include "ending.h"
#include "aircraft.h"
#include "font.h"
#include "sprites.h"
extern uint8_t px,py,tick,health,stage_loading;
extern uint16_t score;
extern void video_off(void);
extern const uint8_t ending_tiles[],ending_map[],ending_tile_count;
volatile uint16_t ending_frames;
static uint8_t phase=0,last_taxi=255;
static const uint8_t blank[20]={0};
static const palette_color_t colors[4]={RGB(1,3,8),RGB(31,22,8),RGB(12,18,24),RGB(31,31,28)};
static void label(uint8_t x,uint8_t y,const char *s) {font_write(x,y,s,0);}
void ending_begin(void) BANKED {
    ending_frames=0;phase=0;last_taxi=255;
    label(2,3,"SAFE ON DECK");
}
static void homecoming(void) {
    uint8_t i;
    stage_loading=1;video_off();sprites_ready=0;HIDE_WIN;HIDE_SPRITES;
    for(i=0;i<40;i++) hide_sprite(i);
    move_bkg(0,0);set_bkg_data(0,ending_tile_count,ending_tiles);
    if(_cpu==CGB_TYPE) {
        VBK_REG=1;for(i=0;i<18;i++) set_bkg_tiles(0,i,20,1,blank);VBK_REG=0;
        set_bkg_palette(0,1,colors);
    }
    BGP_REG=0x1B;set_bkg_tiles(0,0,20,18,ending_map);
    label(2,1,"MISSION COMPLETE");label(1,3,"WELCOME HOME PILOT");
    label(2,15,"23 STAGES CLEARED");
    stage_loading=0;DISPLAY_ON;
}
void ending_tick(void) BANKED {
    uint8_t frame,i,j;
    SpriteCommand *command;
    char number[12]="SCORE 00000";
    uint16_t value=score,time;
    __critical {time=ending_frames;}
    if(time<180) {
        frame=time>>2;if(frame==last_taxi) return;last_taxi=frame;
        px=80;py=102-time/18;aircraft_player(0);sprite_count=0;
        for(i=0;i<12;i++) {
            command=&sprite_commands[i];command->id=i;command->x=64+((i&3)<<3);command->y=py-12+((i>>2)<<3);
            command->tile=player_tile+i;command->prop=0;
        }
        sprite_count=12;sprites_flush();return;
    }
    if(!phase) {homecoming();phase=1;}
    if(time>=420 && phase==1) {
        label(0,3,"ALL 23 STAGES CLEAR  ");
        for(j=0;j<5;j++) {number[10-j]='0'+value%10;value/=10;}
        label(0,14,"                    ");label(0,15,"                    ");
        label(4,14,number);
        label(4,15,score>=1000 && health>=2 ? "RANK ACE      " : score>=500 ? "RANK VETERAN  " : "RANK PILOT    ");
        label(1,17,"START TO FLY AGAIN");phase=2;
    }
}

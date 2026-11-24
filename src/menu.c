#pragma bank 175
#include "menu.h"
#include <gb/cgb.h>
#include "font.h"
extern uint8_t menu_choice;
extern volatile uint8_t death_frames;
extern uint8_t death_pose,px,py;
static const uint8_t blank[18]={0};
void render_death(void) BANKED {
    uint8_t i,pose=death_frames/12;
    if(pose>7) pose=7;
    if(pose!=death_pose) {load_death_art(pose);death_pose=pose;}
    for(i=0;i<16;i++) {
        set_sprite_tile(i,42+i);set_sprite_prop(i,_cpu==CGB_TYPE ? 2 : S_PALETTE);
        move_sprite(i,px-16+(i%4)*8+8,py-16+(i/4)*8+16);
    }
}
static void label(uint8_t x,uint8_t y,const char *s) {
    font_write(x,y,s,0);
}
void draw_death_menu(void) BANKED {
    uint8_t y;
    if(_cpu==CGB_TYPE) {
        VBK_REG=1;
        for(y=4;y<16;y++) set_bkg_tiles(1,y,18,1,blank);
        VBK_REG=0;
    }
    label(5,6,"GAME OVER");
    label(4,9,menu_choice==0 ? "- CONTINUE" : "  CONTINUE");
    label(4,11,menu_choice==1 ? "- RESTART" : "  RESTART");
    label(3,13,"UP DOWN SELECT");label(5,14,"A OR START");
}

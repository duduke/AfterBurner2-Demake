#pragma bank 175
#include <gb/cgb.h>
#include "font.h"
#include "scenery.h"
static uint8_t buffer[20];
static const uint8_t blank[20]={0};
void font_write(uint8_t x,uint8_t y,const char *s,uint8_t window) BANKED {
    uint8_t n=0,c;
    while(*s && n<20) {
        c=*s++;
        buffer[n++]=FONT_BASE+(c>='A' && c<='Z' ? c-'A'+12 : c>='0' && c<='9' ? c-'0'+2 : c=='-' ? 1 : 0);
    }
    if(window) set_win_tiles(x,y,n,1,buffer);
    else {
        if(_cpu==CGB_TYPE) {VBK_REG=1;set_bkg_tiles(x,y,n,1,blank);VBK_REG=0;}
        set_bkg_tiles(x,y,n,1,buffer);scenery_dirty(x,y,n);
    }
}

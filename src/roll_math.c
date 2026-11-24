#pragma bank 171
#include <gb/gb.h>
#include "roll.h"
#include "roll_tables.h"

static uint8_t roll_armed=1,roll_start;
uint8_t roll_phase,roll_phase_started;
static const int16_t cosine[16]={256,237,181,98,0,-98,-181,-237,-256,-237,-181,-98,0,98,181,237};
static uint8_t projection_step=255;
static const int16_t *xc,*xs,*yc,*ys;

void roll_cancel(void) BANKED {roll_active=0;roll_frames=0;roll_phase=0;roll_phase_started=0;roll_armed=1;}
void roll_update(uint8_t keys,uint8_t pressed,uint8_t allowed,uint8_t bank) BANKED {
    uint8_t chord=(keys&J_SELECT) && ((keys&(J_LEFT|J_RIGHT))==J_LEFT || (keys&(J_LEFT|J_RIGHT))==J_RIGHT);
    if(!chord) roll_armed=1;
    if(!allowed) {roll_active=0;roll_frames=0;return;}
    if(roll_active) {
        if(chord) roll_armed=0;
        /* Advance one visible orientation at a time, even when a busy music
           or VRAM-upload frame takes longer than the nominal eight VBlanks. */
        if((uint8_t)(roll_frames-roll_phase_started)>=8) {
            if(roll_phase==15) {roll_active=0;return;}
            roll_phase++;roll_phase_started=roll_frames;
        }
        roll_step=(roll_start+(roll_direction<0 ? roll_phase : 16-roll_phase))&15;
        return;
    }
    if(chord && roll_armed && (pressed&(J_SELECT|J_LEFT|J_RIGHT))) {
        roll_direction=(keys&J_LEFT) ? -1 : 1;
        roll_start=bank==1 ? 1 : bank==2 ? 2 : bank==3 ? 15 : bank==4 ? 14 : 0;
        roll_step=roll_start;roll_phase=0;roll_phase_started=0;roll_frames=0;roll_active=1;roll_armed=0;
    }
}
uint8_t roll_project(uint8_t x,uint8_t y,uint8_t *sx,uint8_t *sy) BANKED {
    int16_t dx,dy,xx,yy,c,s;
    if(!roll_active) {*sx=x;*sy=y;return 1;}
    if(x<160 && y<128) {
        if(projection_step!=roll_step) {
            xc=project_x[roll_step];xs=project_x[(roll_step+12)&15];
            yc=project_y[roll_step];ys=project_y[(roll_step+12)&15];projection_step=roll_step;
        }
        /* Products and sums fit signed 16-bit in the visible flight area.
           Division retains the old truncation toward zero, pixel for pixel. */
        xx=80+(xc[x]-ys[y])/256;yy=64+(xs[x]+yc[y])/256;
    } else {
        /* Rare off-screen inputs retain their original projection semantics. */
        dx=(int16_t)x-80;dy=(int16_t)y-64;c=cosine[roll_step];s=cosine[(roll_step+12)&15];
        xx=80+((int32_t)dx*c-(int32_t)dy*s)/256;
        yy=64+((int32_t)dx*s+(int32_t)dy*c)/256;
    }
    if(xx<0 || xx>=160 || yy<0 || yy>=128) return 0;
    *sx=xx;*sy=yy;return 1;
}

#pragma bank 201
#include "canyon.h"
#include <gb/cgb.h>
#include "roll.h"
#include "canyon_geometry.h"
extern uint8_t stage_id,px,py,bank_stage,invincible;
extern uint16_t stage_time;
static const int8_t banks[5]={0,-1,-3,1,3};
static const int8_t tight_turns[32]={0,4,10,18,26,34,40,40,34,24,12,0,-10,-20,-30,-38,-40,-36,-28,-16,-4,8,20,30,36,30,20,8,-4,-12,-8,-4};
/* Side samples sit 6 px from the centre, so the jet clears a wall a little
   sooner than its widest pixel; narrow sections feel less cramped. */
static const int8_t sample_x[5]={0,-6,6,-6,6},sample_y[5]={0,-4,-4,4,4};
int8_t canyon_scroll(void) BANKED {
    int16_t bend;
    uint8_t phase;
    if((stage_id!=7 && stage_id!=15) || roll_active) return 0;
    if(stage_id==15) {
        phase=(stage_time>>4)&31;
        bend=tight_turns[phase];
        bend=bend+((int16_t)tight_turns[(phase+1)&31]-bend)*(int16_t)(stage_time&15)/16;
        /* Three-quarter amplitude: the sharpest bends now slide the walls at
           about 34 px/s, below the jet's 40 px/s steering speed. */
        return (bend*3)>>2;
    }
    phase=(stage_time>>2)&127;
    bend=phase<32 ? phase : phase<96 ? 64-(int16_t)phase : (int16_t)phase-128;
    return bend*5/4;
}
uint8_t canyon_contact(int8_t dx) BANKED {
    uint8_t i,index=stage_id==15;
    int8_t bank=roll_active ? 0 : banks[bank_stage];
    int16_t x,y,u,v;
    int8_t drift=canyon_scroll();
    const uint8_t *row;
    if((stage_id!=7 && stage_id!=15) || invincible || stage_time<90) return 0;
    for(i=0;i<5;i++) {
        x=(int16_t)px+dx+sample_x[i]+drift;
        /* Overscan columns repeat the first/last visible rock tile. */
        if(x<0) x=(uint8_t)x&7;
        else if(x>=160) x=152+(x&7);
        y=(int16_t)py+sample_y[i];
        if(!roll_active) y+=FLIGHT_SCROLL(py);
        /* Inverse of the normal map shear. During a full roll the aircraft
           and world rotate together, leaving these logical points unchanged. */
        u=x-(((int16_t)bank*(y-64))>>1);
        v=y+(((int16_t)bank*(x-80))>>1);
        if(v<0 || v>=288) continue;
        row=canyon_sections[index][v];u=(uint8_t)u;
        if(u<row[0] || u>row[1] || (row[2]!=row[3] && u>=row[2] && u<=row[3])) return 1;
    }
    return stage_id==15 ? canyon_pillar_contact() : 0;
}

/* Offscreen edge tiles animate with the rock face. Cache both VRAM banks so
   DMG writes only changed guard rows instead of 216 tiles every phase. */
uint8_t canyon_guard_edges[36],canyon_guard_mask=0;
static uint8_t guard_previous[2][36],guard_tiles[6];
void canyon_guards_commit(void) BANKED {
    uint8_t bank=_cpu==CGB_TYPE ? VBK_REG&1 : 0,y,side,i,value;
    for(y=0;y<18;y++) for(side=0;side<2;side++) {
        value=canyon_guard_edges[y*2+side];
        if(!(canyon_guard_mask&(1u<<bank)) || guard_previous[bank][y*2+side]!=value) {
            for(i=0;i<6;i++) guard_tiles[i]=value;
            set_bkg_tiles(side ? 26 : 20,y,6,1,guard_tiles);
            guard_previous[bank][y*2+side]=value;
        }
    }
    canyon_guard_mask|=1u<<bank;
}

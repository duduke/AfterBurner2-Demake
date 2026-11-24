#pragma bank 254
#include <gb/cgb.h>
#include "canyon.h"
#include "sprites.h"
#include "combat.h"
#include "aircraft.h"
#include "roll.h"
#include "enhancements.h"
extern uint8_t stage_id,px,py,bank_stage,invincible;
extern uint16_t stage_time;
extern Enemy enemies[2];
extern const uint8_t pillar_art[5120],pillar_roll_art[16384];
uint8_t pillar_palette_ready=0;
static uint8_t cache_keys[2][5]={{255,255,255,255,255},{255,255,255,255,255}};
static uint8_t next_cache[5]={0,0,0,0,0};
static uint8_t line[2];
static const uint8_t widths[5]={8,16,16,24,24},heights[5]={8,16,24,24,32};
static const uint8_t tiles[5]={31,27,21,12,0};
static const int8_t banks[5]={0,-1,-3,1,3};
static const int8_t formations[6][2]={{-16,20},{18,-20},{-6,24},{-24,8},{8,-24},{-22,22}};
static uint8_t formation(uint8_t index) {
    uint8_t value=(stage_time+(index ? 128 : 0))>>8;
    if(value>=6) value-=6;
    return value;
}
static const int8_t sample_x[5]={0,-8,8,-8,8},sample_y[5]={0,-4,-4,4,4};
static const palette_color_t rock_palette[4]={RGB(0,0,0),RGB(30,25,15),RGB(22,14,7),RGB(8,4,2)};
static uint8_t scale(uint8_t age) {return age<64 ? 0 : age<128 ? 1 : age<168 ? 2 : age<208 ? 3 : 4;}
static const uint8_t *source(uint8_t index,uint8_t *bank) {
    uint8_t model=_cpu==CGB_TYPE ? 0 : 1,style=formation(index)%3;
    uint8_t orientation=roll_active ? 5+roll_step : bank_stage;
    AircraftSource record;
    if(style) {
        aircraft_copy(252,&record,pillar_variant_sources+((uint16_t)(style-1)*2+model)*21+orientation,3);
        *bank=record.bank;return record.data;
    }
    if(roll_active) {*bank=255;return pillar_roll_art+((uint16_t)model*16+roll_step)*512;}
    *bank=254;return pillar_art+((uint16_t)model*5+bank_stage)*512;
}
static uint8_t position(uint8_t index,uint8_t age,uint8_t size,int16_t *left,int16_t *top) {
    int16_t u=formations[formation(index)][index]*((int16_t)age+32)/128;
    uint16_t depth=(((uint16_t)age*age)>>2)*3u;
    int16_t v=62+(depth>>9)-heights[size]/2;
    int16_t x,y,b;
    uint8_t sx,sy;
    if(roll_active) {
        if(!roll_point(80+u,v,&sx,&sy)) return 0;
        x=sx;y=sy;
    } else {
        b=banks[bank_stage];v-=64;
        x=80+(4*u+2*b*v)/(4+b*b);
        y=64+(4*v-2*b*u)/(4+b*b);
        x-=canyon_scroll();y-=FLIGHT_SCROLL(py);
    }
    *left=x-widths[size]/2;*top=y-heights[size]/2;
    return 1;
}
void canyon_pillars_render(void) BANKED {
    uint8_t age[2],order[2],i,j,size,count,id,bank,orientation,actor,key,slot,base;
    int16_t x,y,xx,yy;
    const uint8_t *art;
    SpriteCommand *command;
    /* Canyon runs own these slots only while the enemy actors are inactive. */
    if(stage_id!=15 || enemies[0].active || enemies[1].active) return;
    orientation=roll_active ? 5+roll_step : bank_stage;
    if(_cpu==CGB_TYPE && !pillar_palette_ready) {set_sprite_palette(6,1,rock_palette);pillar_palette_ready=1;}
    age[0]=(uint8_t)stage_time;age[1]=age[0]+128;
    order[0]=age[0]>=age[1] ? 0 : 1;order[1]=1-order[0];
    for(i=0;i<2;i++) {
        actor=order[i];size=scale(age[actor]);
        if(!position(actor,age[actor],size,&x,&y)) continue;
        key=orientation+(formation(actor)%3)*21;
        slot=0;
        if(_cpu==CGB_TYPE) {
            if(cache_keys[0][size]==key) slot=0;
            else if(cache_keys[1][size]==key) slot=1;
            else slot=next_cache[size];
            next_cache[size]=slot^1;
        }
        base=(slot ? 96 : 94)+tiles[size];
        count=(widths[size]>>3)*(heights[size]>>3);id=i ? 32 : 12;
        if(cache_keys[slot][size]!=key) {
            art=source(actor,&bank);
            if(_cpu==CGB_TYPE) VBK_REG=slot;
            aircraft_blit(bank,base,count,art+(uint16_t)tiles[size]*16);
            if(_cpu==CGB_TYPE) VBK_REG=0;
            cache_keys[slot][size]=key;
        }
        for(j=0;j<count;j++) {
            xx=x+(j%(widths[size]>>3))*8;yy=y+(j/(widths[size]>>3))*8;
            if(xx<0 || xx>152 || yy<0 || yy>120 || sprite_count==40) continue;
            command=&sprite_commands[sprite_count++];
            command->id=id+j;command->x=xx;command->y=yy;
            command->tile=base+j;command->prop=_cpu==CGB_TYPE ? 6|(slot ? S_BANK : 0) : 0;
        }
    }
}
uint8_t canyon_pillar_contact(void) BANKED {
    uint8_t i,j,age,size,bank,sx,sy;
    int16_t left,top,x,y;
    uint16_t offset;
    const uint8_t *art;
    if(stage_id!=15 || invincible || stage_time<90) return 0;
    for(i=0;i<2;i++) {
        age=(uint8_t)stage_time+(i ? 128 : 0);
        if(age<144) continue;
        size=scale(age);art=source(i,&bank);
        if(!position(i,age,size,&left,&top)) continue;
        for(j=0;j<5;j++) {
            if(!roll_point(px+sample_x[j],py+sample_y[j],&sx,&sy)) continue;
            x=(int16_t)sx-left;y=(int16_t)sy-top;
            if(x<0 || y<0 || x>=widths[size] || y>=heights[size]) continue;
            offset=(uint16_t)tiles[size]*16+((y>>3)*(widths[size]>>3)+(x>>3))*16+(y&7)*2;
            if(bank==254) {line[0]=art[offset];line[1]=art[offset+1];}
            else aircraft_copy(bank,line,art+offset,2);
            if((line[0]|line[1])&(128u>>(x&7))) return 1;
        }
    }
    return 0;
}

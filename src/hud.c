#pragma bank 173
#include "hud.h"
#include "font.h"
HudState hud_state;
extern uint16_t score;
extern uint8_t health,ammo,stage_id;
static HudState previous;
static uint8_t valid,buffer[20];
static void label(uint8_t x,uint8_t y,const char *s) {
    uint8_t n=0;
    while(*s && n<19) {buffer[n]=*s++;n++;}
    buffer[n]=0;font_write(x,y,(const char *)buffer,1);
}
static void number(uint8_t x,uint8_t y,uint16_t value,uint8_t digits) {
    uint8_t n=digits;
    while(n) {buffer[--n]=(value%10)+FONT_BASE+2;value/=10;}
    set_win_tiles(x,y,digits,1,buffer);
}
void hud_reset(void) BANKED {valid=0;}
void hud_update(void) BANKED {
    uint8_t status=hud_state.status;
    hud_state.score=score;hud_state.health=health;hud_state.ammo=ammo;hud_state.stage=stage_id;
    if(!valid) {label(0,0,"SCORE      HULL");label(0,1,"MSL    STG");}
    if(!valid || hud_state.score!=previous.score) number(6,0,hud_state.score,4);
    if(!valid || hud_state.health!=previous.health) number(16,0,hud_state.health,1);
    if(!valid || hud_state.ammo!=previous.ammo) number(4,1,hud_state.ammo,2);
    if(!valid || hud_state.stage!=previous.stage) number(12,1,hud_state.stage+1,2);
    if(!valid || status!=previous.status)
        label(15,1,status==1 ? "WARN" : status==2 ? "APPR" : status==3 ? "LAND" : status==4 ? "LOAD" : status==5 ? "RDY " : status==6 ? "LIFT" : status==7 ? "FUEL" : status==8 ? "LOCK" : status==9 ? "CNYN" : status==10 ? "ON  " : status==11 ? "FILL" : "    ");
    previous=hud_state;valid=1;
}

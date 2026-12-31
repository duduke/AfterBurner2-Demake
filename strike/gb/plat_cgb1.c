/* Game Boy Color display, the parts that need not live in bank 0: loading, light, fades and still pictures */
#pragma bank 1
#include "game.h"
extern uint8_t xmode,mapof[2],flip,sw_bank[96],sm_bank[18],sw_n[9]; extern volatile uint8_t c_n; extern uint16_t sw_addr[96],sm_addr[18]; extern uint8_t plat[12]; extern uint16_t bgp_[32],obp_[32];
static uint8_t lstep,lwant,lpal,bolt;
void plat_load(void){
  uint8_t i; uint16_t j;
  vsync();DISPLAY_OFF;GO1(); LCDC_REG=0x27;
  VBK_REG=1;memset((void*)0x9800,7,0x800);VBK_REG=0;memset((void*)0x9800,0x64+38,0x800);
  vcopy(FONT_B,FONT_A,0x9640,28*16);vcopy(FONT_B,FONT_A+28*16,0x8800,16*16);
  for(i=0;i<32;i++){bgp_[i]=bg_pal[stage*32u+i];obp_[i]=obj_pal[i];}
  for(i=0;i<8;i++){obp_[12+i]=en_pal[st[i>>2]*4+(i&3)];}
  j=WTAB_A+stage*288u; vcopy(WTAB_B,j,(uint16_t)sw_bank,96); vcopy(WTAB_B,j+96,(uint16_t)sw_addr,192); for(i=0;i<18;i++){sm_bank[i]=m_bank[stage*18u+i];sm_addr[i]=m_addr[stage*18u+i];} for(i=0;i<9;i++)sw_n[i]=w_n[stage*9u+i];
  mapof[0]=mapof[1]=255; front=0;flip=0;xmode=0;plshown=255;plpend=0;c_n=0;lstep=0;lwant=0;lpal=7;
  /* fill the visible buffer so the first frame is complete */
  j=stage*18u; {uint8_t b=m_bank[j];uint16_t a=m_addr[j]; vcopy(b,a,0x9880,672);VBK_REG=1;vcopy(b,a+672,0x9880,672);VBK_REG=0;} mapof[0]=0;
  vcopy(sw_bank[0],sw_addr[0],0x8900,3008);
  { uint8_t k; vcopy(PLAYER_B,PLAYER_A+(10%PLAYER_PER_BANK)*384u,0x8000,384);vcopy(PLAYER_B,PLAYER_A+10*384u,0x8180,384); for(k=0;k<12;k++)plat[k]=player_attr[120+k]; plbuf=0; }
}
/* light: one background palette per frame, in the lines after the ground stream has finished */

void plat_light(void){
  uint8_t b[16],n; uint16_t a;
  if(cleared|over)return;
  lwant=wave==255?0:wave>7?7:wave;
  if((stage==2||stage==7)&&!(frame&63)&&!(DIV_REG&7)){bolt=6;lpal=0;SFX(SFX_BIG);}
  if(bolt){ if(!--bolt)lpal=0; n=bolt?8:lstep; }
  else { if(lpal>6&&lstep!=lwant){lstep+=lstep<lwant?1:-1;lpal=0;} n=lstep; }
  if(lpal>6)return;
  a=LIGHT_A+((stage*9u+n)*7u+lpal)*8u; if(bolt&&lpal<6){ bcopy(LIGHT_B,(const uint8_t*)a,b,16); GO1(); set_bkg_palette(lpal,2,(uint16_t*)b); lpal+=2; } else { bcopy(LIGHT_B,(const uint8_t*)a,b,8); GO1(); set_bkg_palette(lpal,1,(uint16_t*)b); lpal++; }
}
static void pals(void){set_bkg_palette(0,8,bgp_);set_sprite_palette(0,8,obp_);}
void plat_world_on(void){pals();LCDC_REG=0xE7&~0x40&~0x10;}
void plat_fade(uint8_t lv){ /* 0 = black .. 8 = full */
  static uint16_t t[32]; uint8_t i,k; uint16_t c;
  for(k=0;k<2;k++){ for(i=0;i<32;i++){c=k?obp_[i]:bgp_[i]; t[i]=(((c&31)*lv)>>3)|((((c>>5)&31)*lv>>3)<<5)|((((c>>10)&31)*lv>>3)<<10);} vsync(); if(k)set_sprite_palette(0,8,t);else set_bkg_palette(0,8,t); }
  GO1();
}
typedef struct{uint8_t b0,b1,ab,pb; uint16_t t0,t1,at,pal;}Pic;
#define PIC(N) {N##_T0_B,N##_T1_B,N##_AT_B,N##_PAL_B,N##_T0_A,N##_T1_A,N##_AT_A,N##_PAL_A}
static const Pic pics[3]={PIC(TITLE),PIC(ENDING),PIC(DECK)};
void plat_picture(uint8_t w){
  uint8_t x,y; uint8_t row[20]; uint16_t v=0x9800,i=0; const Pic*p=&pics[w];
  vsync();DISPLAY_OFF;GO1(); memset((void*)shadow_OAM,0,160);
  VBK_REG=0;vcopy(p->b0,p->t0,0x8000,2880);VBK_REG=1;vcopy(p->b1,p->t1,0x8000,2880);
  for(y=0;y<18;y++){ bcopy(p->ab,(const uint8_t*)(p->at+i),row,20);
    for(x=0;x<20;x++){uint8_t b=y>8;VBK_REG=1;*(uint8_t*)(v+x)=row[x]|(b?8:0);VBK_REG=0;*(uint8_t*)(v+x)=(uint8_t)(b?i+x-180:i+x);} v+=32;i+=20; }
  VBK_REG=0;vcopy(FONT_B,FONT_A,0x8B40,FONT_TILES*16);
  bcopy(p->pb,(const uint8_t*)p->pal,(uint8_t*)bgp_,64);
  obp_[0]=0;obp_[1]=0x2108;obp_[2]=0x7eb0;obp_[3]=0x7fff; SCX_REG=SCY_REG=0; LCDC_REG=0x93; plat_fade(0);
}

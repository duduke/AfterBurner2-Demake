/* Game Boy Color display: the whole world is streamed at double speed, up to 188 tiles per frame.
 *  VBlank   : flip buffers, then 84 tiles by general DMA
 *  HBlanks  : the other 104 by HBlank DMA while the game logic runs from bank 0. When the jet's picture changes its 24
 *             tiles go first and a line interrupt chains the ground behind them, so the ground never waits for the jet.
 * Buffer A = map 9800 + tile bank 0, buffer B = map 9C00 + tile bank 1. The HUD is the window, parked on map row 0. */
#include "game.h"
uint8_t xmode; static uint8_t mapof[2],xbank,xn,flip,pbank_,loaded; static uint16_t xaddr,paddr; uint8_t plat[12]; static uint8_t platn[12];
static uint8_t lstep,lwant,lpal,bolt;
uint8_t tvb; uint16_t bgp_[32],obp_[32];
#define DMA(src,dst,len) do{HDMA1_REG=(uint8_t)((src)>>8);HDMA2_REG=(uint8_t)(src);HDMA3_REG=(uint8_t)((dst)>>8);HDMA4_REG=(uint8_t)(dst);HDMA5_REG=(len);}while(0)
void vcopy(uint8_t b,uint16_t s,uint16_t d,uint16_t n){const uint8_t*p=(const uint8_t*)s;uint8_t*q=(uint8_t*)d;SWITCH_ROM(b);while(n--)*q++=*p++;GO1();}
static uint8_t c_bank,c_vbk; static volatile uint8_t c_n; static uint16_t c_src,c_dst;
static void ride(void) NONBANKED { if(c_n){ while(!(HDMA5_REG&0x80)); SWITCH_ROM(c_bank); VBK_REG=c_vbk; DMA(c_src,c_dst,c_n); c_n=0; } }
void plat_init(void){cpu_fast();SHOW_BKG;LYC_REG=25;add_LCD(ride);STAT_REG=0x40;set_interrupts(VBL_IFLAG|LCD_IFLAG);}
void plat_vbl(void){
  uint8_t back;
  if(flip){front^=1;flip=0;t_flips++;}
  LCDC_REG=front?0xEF&~0x40&~0x10|0x08:0xE7&~0x40&~0x10; SCX_REG=0; SCY_REG=104-hy; WY_REG=hudrows==2?128:136; WX_REG=7;
  back=front^1;
  VBK_REG=0; SWITCH_ROM(xbank);
  if(xmode==1){ uint16_t m=back?0x9C80:0x9880,a; DMA(xaddr,m,41); VBK_REG=1; a=xaddr+(back?1344:672); DMA(a,m,41); VBK_REG=0; }
  else if(xmode==2){ VBK_REG=back; DMA(xaddr,0x8900u,83); c_src=xaddr+84*16; c_dst=0x8900u+84*16; c_vbk=back; c_bank=xbank; flip=1; if(!plpend)DMA(c_src,c_dst,0x80|(uint8_t)(xn-85)); }
  if(plpend){ uint8_t i; uint16_t d; VBK_REG=0; plbuf^=1; for(i=0;i<12;i++)plat[i]=platn[i]; d=plbuf?0x8180:0x8000; SWITCH_ROM(pbank_); DMA(paddr,d,0x80|23); plpend=0; if(xmode==2)c_n=0x80|(uint8_t)(xn-85); }
  tvb=LY_REG;
}
void plat_sync(void){while(c_n);while(!(HDMA5_REG&0x80));VBK_REG=0;}
static uint8_t sw_bank[96],sm_bank[18],sw_n[9]; static uint16_t sw_addr[96],sm_addr[18];
void plat_plan(void){
  static uint8_t lastb,sw; uint8_t back=front^1,w=(wang<<1)|wmir,a,p;
  if(wang==0)w=0;
  /* each new tilt costs two map uploads, so while the wings are still moving only every other step is shown */
  if(!roll&&(uint8_t)bank!=lastb&&sw<10&&((sw^w)&1)*(w>1)*(sw>1)==0){ a=sw>>1; if((a>wang?a-wang:wang-a)<2)w=sw; }
  lastb=(uint8_t)bank; sw=w;
  if(flip)back^=1;                                 /* the flip happens before the next transfer */
  /* jet frame */
  if(plf!=plshown){ uint8_t k; const uint8_t*s; plshown=plf; k=plf; pbank_=PLAYER_B; if(k>=PLAYER_PER_BANK){k-=PLAYER_PER_BANK;pbank_++;} paddr=PLAYER_A+k*384u; s=player_attr+plf*12u; for(k=0;k<12;k++)platn[k]=s[k]; plpend=1; }
  if(mapof[back]!=w&&xmode!=1){ xmode=1; mapof[back]=w; xbank=sm_bank[w]; xaddr=sm_addr[w]; return; }
  a=mapof[back]>>1; p=(uint8_t)(phase>>4); xn=sw_n[a]; if(a<5)a=(a<<4)+p; else a=80+((a-5)<<2)+(p>>2);
  xbank=sw_bank[a]; xaddr=sw_addr[a]; xmode=2;
}
void plat_load(void){
  uint8_t i; uint16_t j;
  vsync();DISPLAY_OFF;GO1(); LCDC_REG=0x27;
  VBK_REG=1;memset((void*)0x9800,7,0x800);VBK_REG=0;memset((void*)0x9800,0x64+38,0x800);
  vcopy(FONT_B,FONT_A,0x9640,28*16);vcopy(FONT_B,FONT_A+28*16,0x8800,16*16);
  for(i=0;i<32;i++){bgp_[i]=bg_pal[stage*32u+i];obp_[i]=obj_pal[i];}
  for(i=0;i<8;i++){obp_[12+i]=en_pal[(i<4?typA:typB)*4+(i&3)];}
  for(i=0;i<96;i++){sw_bank[i]=w_bank[stage*96u+i];sw_addr[i]=w_addr[stage*96u+i];} for(i=0;i<18;i++){sm_bank[i]=m_bank[stage*18u+i];sm_addr[i]=m_addr[stage*18u+i];} for(i=0;i<9;i++)sw_n[i]=w_n[stage*9u+i];
  mapof[0]=mapof[1]=255; front=0;flip=0;xmode=0;plshown=255;plpend=0;c_n=0;lstep=0;lwant=0;lpal=7;
  /* fill the visible buffer so the first frame is complete */
  j=stage*18u; {uint8_t b=m_bank[j];uint16_t a=m_addr[j]; vcopy(b,a,0x9880,672);VBK_REG=1;vcopy(b,a+672,0x9880,672);VBK_REG=0;} mapof[0]=0;
  j=stage*96u; vcopy(w_bank[j],w_addr[j],0x8900,3008);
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
void plat_picture(uint8_t w){
  uint8_t x,y; uint8_t row[20]; uint16_t v=0x9800,i=0;
  vsync();DISPLAY_OFF;GO1(); memset((void*)shadow_OAM,0,160);
  VBK_REG=0;vcopy(w?ENDING_T0_B:TITLE_T0_B,w?ENDING_T0_A:TITLE_T0_A,0x8000,2880);VBK_REG=1;vcopy(w?ENDING_T1_B:TITLE_T1_B,w?ENDING_T1_A:TITLE_T1_A,0x8000,2880);
  for(y=0;y<18;y++){ bcopy(w?ENDING_AT_B:TITLE_AT_B,(const uint8_t*)((w?ENDING_AT_A:TITLE_AT_A)+i),row,20);
    for(x=0;x<20;x++){uint8_t b=y>8;VBK_REG=1;*(uint8_t*)(v+x)=row[x]|(b?8:0);VBK_REG=0;*(uint8_t*)(v+x)=(uint8_t)(b?i+x-180:i+x);} v+=32;i+=20; }
  VBK_REG=0;vcopy(FONT_B,FONT_A,0x8B40,FONT_TILES*16);
  bcopy(w?ENDING_PAL_B:TITLE_PAL_B,(const uint8_t*)(w?ENDING_PAL_A:TITLE_PAL_A),(uint8_t*)bgp_,64);
  obp_[0]=0;obp_[1]=0x2108;obp_[2]=0x7eb0;obp_[3]=0x7fff; SCX_REG=SCY_REG=0; LCDC_REG=0x93; plat_fade(0);
}

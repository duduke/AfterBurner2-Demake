/* Game Boy Color display: the whole world is streamed at double speed, up to 188 tiles per frame.
 *  VBlank   : flip buffers, then 84 tiles by general DMA
 *  HBlanks  : the other 104 by HBlank DMA while the game logic runs from bank 0. When the jet's picture changes its 24
 *             tiles go first and a line interrupt chains the ground behind them, so the ground never waits for the jet.
 * Buffer A = map 9800 + tile bank 0, buffer B = map 9C00 + tile bank 1. The HUD is the window, parked on map row 0. */
#include "game.h"
uint8_t xmode; uint8_t mapof[2],flip; static uint8_t xbank,xn,pbank_; static uint16_t xaddr,paddr; uint8_t plat[12]; static uint8_t platn[12];
uint8_t tvb; uint16_t bgp_[32],obp_[32];
#define DMA(src,dst,len) do{HDMA1_REG=(uint8_t)((src)>>8);HDMA2_REG=(uint8_t)(src);HDMA3_REG=(uint8_t)((dst)>>8);HDMA4_REG=(uint8_t)(dst);HDMA5_REG=(len);}while(0)
void vcopy(uint8_t b,uint16_t s,uint16_t d,uint16_t n){const uint8_t*p=(const uint8_t*)s;uint8_t*q=(uint8_t*)d;SWITCH_ROM(b);while(n--)*q++=*p++;GO1();}
static uint8_t c_bank,c_vbk; volatile uint8_t c_n; static uint16_t c_src,c_dst;
static void ride(void) NONBANKED { if(c_n){ while(!(HDMA5_REG&0x80)); SWITCH_ROM(c_bank); VBK_REG=c_vbk; DMA(c_src,c_dst,c_n); c_n=0; } }
void plat_init(void){cpu_fast();SHOW_BKG;LYC_REG=25;add_LCD(ride);add_VBL(pcm_sync);STAT_REG=0x40;set_interrupts(VBL_IFLAG|LCD_IFLAG);}
void plat_vbl(void){
  uint8_t back;
  if(flip){front^=1;flip=0;t_flips++;}
  LCDC_REG=front?0xEF&~0x40&~0x10|0x08:0xE7&~0x40&~0x10; SCX_REG=0; SCY_REG=104-hy; WY_REG=hudrows==2?128:136; WX_REG=7;
  back=front^1;
  if(obq==1&&xmode!=1){ /* a new aircraft type takes this VBlank instead of the ground: 76 tiles, slot B straddles the tile banks */
    uint16_t a=en_addr[obkind]; SWITCH_ROM(1); xmode=en_bank[obkind]; a=en_addr[obkind]; SWITCH_ROM(xmode); xmode=0; VBK_REG=0;
    if(obslot){ DMA(a,0x87C0u,3); VBK_REG=1; a+=64; DMA(a,0x8000u,71); } else DMA(a,0x8300u,75);
    obq=2; if(plpend)goto jet; return; }
  { static uint8_t rest; if(gmode&&plpend&&xmode==2&&!rest){xmode=0;rest=1;}else rest=0; }   /* large aircraft need the time after the stream, so there the jet goes alone */
  VBK_REG=0; SWITCH_ROM(xbank);
  if(xmode==1){ uint16_t m=back?0x9C80:0x9880,a; DMA(xaddr,m,41); VBK_REG=1; a=xaddr+(back?1344:672); DMA(a,m,41); VBK_REG=0; }
  else if(xmode==2){ VBK_REG=back; DMA(xaddr,0x8900u,83); c_src=xaddr+84*16; c_dst=0x8900u+84*16; c_vbk=back; c_bank=xbank; flip=1; if(!plpend)DMA(c_src,c_dst,0x80|(uint8_t)(xn-85)); }
  if(plpend){ jet:; uint8_t i; uint16_t d; VBK_REG=0; plbuf^=1; for(i=0;i<12;i++)plat[i]=platn[i]; d=plbuf?0x8180:0x8000; SWITCH_ROM(pbank_); DMA(paddr,d,0x80|23); plpend=0; if(xmode==2)c_n=0x80|(uint8_t)(xn-85); }
  tvb=LY_REG;
}
void plat_sync(void){while(c_n)pcm_idle();while(!(HDMA5_REG&0x80))pcm_idle();VBK_REG=0;}
uint8_t sw_bank[96],sm_bank[18],sw_n[9]; uint16_t sw_addr[96],sm_addr[18];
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

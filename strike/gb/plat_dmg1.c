/* Original Game Boy display, the parts that need not live in bank 0 */
#pragma bank 1
#include "plat_dmg.h"
extern uint8_t bgpt[],scyt[],scxt[];
static void run(uint8_t b,uint16_t s,uint16_t d,uint8_t n){Run*r=&rq[rqn++];r->b=b;r->s=s;r->d=d;r->n=n;}
/* queue picture n; where: 0 = floor tiles + map 9800, 1 = strip tiles + map 9C80 (small pictures: half h of them) */
static void queue_pic(uint8_t n,uint8_t where,uint8_t h){
  uint16_t i=(rdir?88u:0)+stage*11u+n,a=ro_addr[i]; uint8_t b=ro_bank[i],small=(n==0||n==RN-1),k;
  uint16_t sz=small?672u:RFULL*16u;
  rqn=rqi=0; run(b,a,!where?0x9000:h?0x8AA0:0x8800,small?56:RFULL*4/3); run(b,a+sz+((small?h:where)?340u:0),where?0x9C80:0x9800,128|17);
  if(plf!=plshown){ k=plf; plshown=k; b=PLAYER_B; if(k>=PLAYER_PER_BANK){k-=PLAYER_PER_BANK;b++;} run(b,PLAYER_A+k*384u,plbuf?0x8000:0x8180,32); rjet=1; }
  rn=n; rbuf=where; rst=2;
}
/* called at the very end of every frame */
void plat_roll(void){
  uint8_t t;
  if(!rst){ if(!roll||job||jleft||vgo)return; rdir=rolldir<0; queue_pic(0,1,(stw&1)^1); }
  if(rst==3){ if(rpub)return;                       /* wait until the interrupt has put the last picture up */
    if(rn==RN-1){ uint8_t w; rqn=rqi=0; w=0;          /* put the level view back: floor tiles, strip half 1, its map, the sky */
      run(fl_bank[stage],fl_addr[stage],0x9000,RFULL*4/3); run(st_b[w],st_a[w],0x8AA0,56); run(st_b[w],st_a[w]+NSTRIP*16+120,0x9800+16u*32,128|6);
      run(SKYROWS_B,SKYROWS_A,0x9800,128|5); run(SKYROWS_B,SKYROWS_A,0x9800+11u*32,128|5); rst=4; mapst[0]=255; mapst[1]=0; }
    else { t=roll?(uint8_t)(roll+2)/3:RN; if(t<=rn)t=rn+1;
      if(t>=RN-1){ t=rbuf?(rn<RN-2?RN-2:rn):RN-1; } queue_pic(t,rbuf^1,0); } }
  if(!rlc){ if(rst==2&&rqi>=rqn&&!vgo){ if(rjet){plbuf^=1;rjet=0;} rpub=1; rst=3; } return; }   /* level view still up: early() does the copying above the floor */
  c_lim=136; pump();
  if(vgo)return;
  /* leftovers of a tile run ride in VBlank */
  if(rqi<rqn){ Run*r=&rq[rqi]; if(!(r->n&128)&&r->n&&!vgo){ t=r->n>=8?8:r->n; if(t==8||t==4){ vn=t==8?6:3; vb=r->b;vs=r->s;vd=r->d; r->s+=t*12u;r->d+=t*12u;r->n-=t; vgo=1; } } return; }
  if(vgo)return;
  if(rst==4){ stw=1; pr[1]=(uint8_t)(160-hy); scy_=pr[1]; rpub=2; rst=0; plshown=255; if(rjet){plbuf^=1;rjet=0;} return; }
  if(rst==2){ if(rjet){plbuf^=1;rjet=0;} rpub=1; rst=3; }
}
void plat_load(void){
  uint8_t i,j; uint16_t k; uint8_t s;
  vsync();world=0;IE_REG&=~LCD_IFLAG;STAT_REG=0;DISPLAY_OFF;GO1();
  for(i=0;i<6;i++){st_b[i]=st_bank[stage*6+i];st_a[i]=st_addr[stage*6+i];}
  vcopy(fl_bank[stage],fl_addr[stage],0x9000+T_FLOOR*16u,NFLOOR*16u);
  for(i=0;i<4;i++)vcopy(fm_bank[stage],fm_addr[stage]+i*32u,0x9800+(22u+i)*32u,32);
  vcopy(FONT_B,FONT_A,0x8000+HUDBASE*16u,FONT_TILES*16u);
  s=sky_shade[stage]; for(i=0;i<16;i++)*(uint8_t*)(0x9000+T_SKY*16u+i)=(i&1)?((s&2)?255:0):((s&1)?255:0);
  memset((void*)0x9800,T_SKY,22*32); memset((void*)0x9C00,HUDBASE+38,64);
  k=T_STA<128?0x9000+T_STA*16u:0x8000+T_STA*16u;
  for(i=0;i<NSTRIP;i++){uint8_t t=T_STA+i;vcopy(st_b[0],st_a[0]+i*16u,t<128?0x9000+t*16u:0x8000+t*16u,16);}
  for(j=0;j<6;j++)vcopy(st_b[0],st_a[0]+NSTRIP*16u+j*20,0x9800+(5u+j)*32u,20);
  vcopy(bg_bank[stage],bg_addr[stage],0xD000,0x800);
  for(i=0;i<FL_LINES;i++)scyt[i]=scyt[i+128]=scyT[i];
  mapst[0]=0;mapst[1]=255;stw=0;job=jleft=vgo=hqn=0;rst=rlc=rpub=rjet=rv_on=0;for(i=0;i<RN;i++){r_rc[i]=ro_c[i];r_rs[i]=ro_s[i];}plbuf=0;plshown=255;latacc=0;latshown=255;fph=0;
  vcopy(PLAYER_B,PLAYER_A+10*384u,0x8000,384);vcopy(PLAYER_B,PLAYER_A+10*384u,0x8180,384);
}
void plat_fade(uint8_t lv){static const uint8_t p[9]={0xFF,0xFF,0xFE,0xFE,0xF9,0xF9,0xE9,0xE4,0xE4};BGP_REG=p[lv];OBP0_REG=lv>6?0x1C:0xFF;}
typedef struct{uint8_t tb,mb; uint16_t t,n,m;}Pic;
#define PIC(N) {N##_T_B,N##_M_B,N##_T_A,N##_T_N,N##_M_A}
static const Pic pics[3]={PIC(TITLE),PIC(ENDING),PIC(DECK)};
void plat_picture(uint8_t w){
  uint8_t y; const Pic*p=&pics[w]; uint16_t i=p->m;
  vsync();world=0;IE_REG&=~LCD_IFLAG;STAT_REG=0;DISPLAY_OFF;GO1();memset((void*)shadow_OAM,0,160);
  /* map values are tile+128, so the file fills 8800-97FF in order */
  vcopy(p->tb,p->t,0x8800,p->n);
  for(y=0;y<18;y++){vcopy(p->mb,i,0x9800+y*32u,20);i+=20;}
  vcopy(FONT_B,FONT_A,0x8000+OFONT*16u,FONT_TILES*16u);
  SCX_REG=SCY_REG=0;plat_fade(0);LCDC_REG=0x83;
}

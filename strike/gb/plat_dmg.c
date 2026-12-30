/* Original Game Boy display.
 *  sky + tilting horizon strip : ordinary tiles, double buffered strip streamed in VBlank
 *  floor                       : an interrupt in every HBlank rewrites SCY, SCX and BGP, giving a textured
 *                                perspective plane that moves at the full 59.7 Hz
 * The interrupt handler lives in RAM so its operands can be patched instead of loaded. */
#include "game.h"
uint8_t __at(0xD000) bgpt[0x800];          /* 16 depth phases x 128 */
uint8_t __at(0xD800) scyt[0x100];          /* two mirrored halves: the low index carries the phase's half page */
uint8_t __at(0xD900) scxt[0x100];
uint8_t isr_ram[48]; uint8_t plat[12]; uint8_t tvb;
static uint8_t world,half_,scy_,bgp0; static uint8_t jbank,jleft,jleft3,jkind,mapst[2],stw,isrend,isrl0,nextend,job; static uint16_t jsrc,jdst; static uint8_t latacc;
static uint8_t st_b[6]; static uint16_t st_a[6];
#define SKYROW(b) ((b)?11:0)                /* sky rows 0-4 + strip rows 5-10, and the same again from row 11 */
void lyc_first(void) NAKED { /* first floor line reached: restore the patched opening bytes and switch to HBlank */
__asm
	push	af
	ld	a,#0xF5
	ld	(_isr_ram),a
	ld	a,#0xE5
	ld	(_isr_ram+1),a
	ld	a,#0x21
	ld	(_isr_ram+2),a
	ld	a,#0x08
	ldh	(_STAT_REG+0),a
	xor	a
	ldh	(_IF_REG+0),a
	pop	af
	reti
__endasm;
}
static const uint8_t isr_code[]={0xF5,0xE5, 0x21,0,0xD8, 0x3E,0, 0x86, 0xE0,0x42, 0x24, 0x7E, 0xE0,0x43, 0x26,0xD0, 0x7E, 0xE0,0x47, 0x7D, 0x3C, 0xEA,0,0, 0xFE,0, 0x28,3, 0xE1, 0xF1, 0xD9,
  /* last line: HUD palette, back to waiting for next frame */ 0x3E,0xE4, 0xE0,0x47, 0xAF, 0xE0,0x41, 0xE0,0x0F, 0xE1, 0xF1, 0xD9};
/*        0    1     2  3 4     5   6  7     8  9     10    11    12 13    14 15    16    17 18    19    20    21 22 23  24 25  26 27  28    29    30 */
ISR_VECTOR(VECTOR_STAT, isr_ram)
void vcopy(uint8_t b,uint16_t s,uint16_t d,uint16_t n){const uint8_t*p=(const uint8_t*)s;uint8_t*q=(uint8_t*)d;SWITCH_ROM(b);while(n--)*q++=*p++;GO1();}
/* VBlank upload, first thing in the interrupt: queued HUD cells, then either vn tiles (straight-line pops, 72 cycles each)
 * or two 20-cell map rows. The main loop only prepares the parameters, so nothing here is spent on arithmetic. */
uint16_t sp_save; uint8_t vn,vb,vgo; uint16_t vs,vd; uint8_t hqn,hq[8];
void upload(void) NAKED {
__asm
	ld	a,(_hqn)
	or	a
	jr	z,3$
	ld	b,a
	ld	hl,#_hq
	ld	d,#0x9C
2$:	ld	a,(hl+)
	ld	e,a
	ld	a,(hl+)
	ld	(de),a
	dec	b
	jr	nz,2$
	xor	a
	ld	(_hqn),a
3$:	ld	a,(_vgo)
	or	a
	ret	z
	ld	c,a
	ldh	a,(__current_bank)
	push	af
	ld	a,(_vb)
	ld	(0x2000),a
	ld	(_sp_save),sp
	ld	hl,#_vd
	ld	a,(hl+)
	ld	d,(hl)
	ld	e,a
	ld	hl,#_vs
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	dec	c
	jr	nz,5$
	ld	sp,hl
	ld	h,d
	ld	l,e
	ld	a,(_vn)
	ld	b,a
1$:
	.rept 8
	pop	de
	ld	a,e
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	.endm
	dec	b
	jr	nz,1$
	ld	hl,#_sp_save
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	ld	sp,hl
	jr	6$
5$:	.rept 20
	ld	a,(hl+)
	ld	(de),a
	inc	e
	.endm
	ld	a,e
	add	a,#12
	ld	e,a
	jr	nc,7$
	inc	d
7$:	.rept 20
	ld	a,(hl+)
	ld	(de),a
	inc	e
	.endm
6$:	xor	a
	ld	(_vgo),a
	pop	af
	ld	(0x2000),a
	ret
__endasm;
}
static uint16_t ss; FN void slide(void) NAKED { /* 88 bytes into both halves of the table */
__asm
	ld	a,(_ss)
	ld	l,a
	ld	a,(_ss+1)
	ld	h,a
	ld	de,#_scxt
	.rept 88
	ld	a,(hl+)
	ld	(de),a
	set	7,e
	ld	(de),a
	res	7,e
	inc	e
	.endm
	ret
__endasm;
}
static uint8_t pr[8]; static uint8_t rowsn; static uint8_t fph,latshown;
/* runs inside the VBlank interrupt, so the floor stays up even if a game frame takes too long */
FN void arm(void) NONBANKED {
  if(!world)return;
  upload();
  /* The floor scrolls from here at the full 59.7 Hz whatever the game logic does */
  fph+=spd; half_=(fph&16)?0x80:0; isr_ram[15]=0xD0+(fph>>5);
  if(pr[0]){ t_flips++; WY_REG=pr[2]; isr_ram[6]=pr[3]; rowsn=pr[5]; LYC_REG=pr[6]; scy_=pr[1]; bgp0=pr[7]; pr[0]=0; }
  isr_ram[25]=half_+rowsn;
  SCX_REG=0; SCY_REG=scy_; BGP_REG=bgp0; isr_ram[4]=0xD8; isr_ram[3]=half_;
  IE_REG&=~LCD_IFLAG;                    /* DMG quirk again: arming STAT raises a request at once */
  isr_ram[0]=0xC3; isr_ram[1]=(uint8_t)(uint16_t)lyc_first; isr_ram[2]=(uint8_t)((uint16_t)lyc_first>>8);
  STAT_REG=0x40; IF_REG&=~LCD_IFLAG; IE_REG|=LCD_IFLAG;
}
void plat_init(void){uint8_t i;for(i=0;i<sizeof(isr_code);i++)isr_ram[i]=isr_code[i]; isr_ram[22]=(uint8_t)((uint16_t)&isr_ram[3]);isr_ram[23]=(uint8_t)((uint16_t)&isr_ram[3]>>8); SHOW_BKG; add_VBL(arm);}
void plat_blank(uint8_t on){ if(on){vsync();world=0;IE_REG&=~LCD_IFLAG;DISPLAY_OFF;}else{world=1;LCDC_REG=0xE7&~0x10;} }
/* line up the next slice of the pending upload for the coming VBlank */
FN void lineup(void){
  uint8_t k;
  if(!vgo){
    if(jleft){ k=jleft>8?8:jleft; vn=k; vb=jbank; vs=jsrc; vd=jdst; jsrc+=k<<4; jdst+=k<<4; jleft-=k; vgo=1; }
    else if(job==1){plbuf^=1;job=0;}
    else if(job==2){job=3;jleft3=3;}
    else if(job==3){ uint8_t b=(stw&1)^1; if(!jleft3){job=0;stw^=1;} else { k=(3-jleft3)<<1; vb=jbank; vs=st_a[mapst[b]]+NSTRIP*16+(b?120:0)+k*20; vd=0x9800+(uint16_t)(SKYROW(b)+5+k)*32u; jleft3--; vgo=2; } }
  }
}
void plat_vbl(void){
  uint8_t k;
  lineup();
  tvb=LY_REG;
  music_fetch();
  /* slide the floor sideways: both halves of the table, only when it moved */
  k=(latacc>>3)&31; if(k!=latshown){ latshown=k; ss=(uint16_t)(scxT+k*88u); slide(); }
  pr[0]=0;
  /* publish the finished set of parameters in one go */
  pr[1]=(uint8_t)((SKYROW(stw&1)+9)*8-hy); pr[3]=(uint8_t)-hy; pr[5]=((hudrows==2?127:135)-hy-15); pr[6]=hy+15; pr[2]=hudrows==2?128:136; pr[7]=flash?0x1B:0xE4; pr[0]=1;
}
void plat_sync(void){}
void plat_plan(void){
  static uint8_t turn; uint8_t w,k;
  latacc+=(uint8_t)((bank>>2)+(vx>>4));
  if(job)return;
  w=wang>3?2:wang>1?1:0; if(w&&wmir)w+=3;
  k=plf!=plshown;                         /* the jet and the horizon take turns; in a roll the jet comes first */
  if(mapst[stw&1]!=w&&!(k&&(roll||turn))){ uint8_t b=(stw&1)^1; turn=1; mapst[b]=w; jbank=st_b[w]; jsrc=st_a[w]; jdst=b?0x8000+T_STB*16u:0x8000+T_STA*16u; jleft=NSTRIP; job=2; }
  else if(k){ k=plf; turn=0; plshown=k; jbank=PLAYER_B; if(k>=PLAYER_PER_BANK){k-=PLAYER_PER_BANK;jbank++;} jsrc=PLAYER_A+k*384u; jdst=plbuf?0x8000:0x8180; jleft=24; job=1; }
  else return;
  lineup();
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
  mapst[0]=0;mapst[1]=255;stw=0;job=jleft=vgo=hqn=0;plbuf=0;plshown=255;latacc=0;latshown=255;fph=0;
  vcopy(PLAYER_B,PLAYER_A+10*384u,0x8000,384);vcopy(PLAYER_B,PLAYER_A+10*384u,0x8180,384);
}
void plat_world_on(void){world=1;pr[0]=0;half_=0;scy_=72-hy;bgp0=0xE4;LYC_REG=hy+15;isr_ram[6]=(uint8_t)-hy;isr_ram[15]=0xD0;rowsn=135-hy-15;BGP_REG=0xE4;OBP0_REG=0x1C;OBP1_REG=0x1C;WX_REG=7;LCDC_REG=0xE7&~0x10;}
void plat_fade(uint8_t lv){static const uint8_t p[9]={0xFF,0xFF,0xFE,0xFE,0xF9,0xF9,0xE9,0xE4,0xE4};BGP_REG=p[lv];OBP0_REG=lv>6?0x1C:0xFF;}
void plat_picture(uint8_t w){
  uint8_t y; uint16_t i=0; uint16_t n=w?ENDING_T_N:TITLE_T_N,m;
  vsync();world=0;IE_REG&=~LCD_IFLAG;STAT_REG=0;DISPLAY_OFF;GO1();memset((void*)shadow_OAM,0,160);
  /* map values are tile+128, so the file fills 8800-97FF in order */
  vcopy(w?ENDING_T_B:TITLE_T_B,w?ENDING_T_A:TITLE_T_A,0x8800,n);
  for(y=0;y<18;y++){vcopy(w?ENDING_M_B:TITLE_M_B,(w?ENDING_M_A:TITLE_M_A)+i,0x9800+y*32u,20);i+=20;}
  vcopy(FONT_B,FONT_A,0x8000+OFONT*16u,FONT_TILES*16u);
  SCX_REG=SCY_REG=0;plat_fade(0);LCDC_REG=0x83;
}

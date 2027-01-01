/* Original Game Boy display.
 *  sky + tilting horizon strip : ordinary tiles, double buffered strip streamed in VBlank
 *  floor                       : an interrupt in every HBlank rewrites SCY, SCX and BGP, giving a textured
 *                                perspective plane that moves at the full 59.7 Hz
 * The interrupt handler lives in RAM so its operands can be patched instead of loaded. */
#include "plat_dmg.h"
uint8_t __at(0xD000) bgpt[0x800];          /* 16 depth phases x 128 */
uint8_t __at(0xD800) scyt[0x100];          /* two mirrored halves: the low index carries the phase's half page */
uint8_t __at(0xD900) scxt[0x100];
uint8_t isr_ram[48]; uint8_t plat[12]; uint8_t tvb;
uint8_t world,half_,scy_,bgp0; uint8_t jbank,jleft,jleft3,jkind,mapst[2],stw,job; uint16_t jsrc,jdst; uint8_t latacc;
uint8_t st_b[6]; uint16_t st_a[6];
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
	ldh	a,(_IF_REG+0)
	and	#0xFD                  /* only this request: the music timer may be waiting too */
	ldh	(_IF_REG+0),a
	pop	af
	reti
__endasm;
}
static const uint8_t isr_code[]={0xF5,0xE5, 0x21,0,0xD8, 0x3E,0, 0x86, 0xE0,0x42, 0x24, 0x7E, 0xE0,0x43, 0x26,0xD0, 0x7E, 0xE0,0x47, 0x7D, 0x3C, 0xEA,0,0, 0xFE,0, 0x28,3, 0xE1, 0xF1, 0xD9,
  /* last line: HUD palette, back to waiting for next frame */ 0x3E,0xE4, 0xE0,0x47, 0xAF, 0xE0,0x41, 0x21,0x0F,0xFF, 0xCB,0x8E, 0xE1, 0xF1, 0xD9};
/*        0    1     2  3 4     5   6  7     8  9     10    11    12 13    14 15    16    17 18    19    20    21 22 23  24 25  26 27  28    29    30 */
ISR_VECTOR(VECTOR_STAT, isr_ram)
void pcm_isr(void); ISR_VECTOR(VECTOR_TIMER, pcm_isr)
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
uint16_t ss; FN void slide(void) NAKED { /* 88 bytes into both halves of the table */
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
uint8_t pr[8]; int8_t r_rc[RN],r_rs[RN]; uint8_t rowsn; uint8_t fph,latshown;
/* ---- full barrel roll. The floor interrupt goes quiet and whole pictures are flipped instead, copied 12 bytes per HBlank
 * in whatever part of the frame the game logic leaves over (plus 8 tiles per VBlank). Pictures alternate between the
 * strip tiles (map 9C80) and the floor tiles (map 9800); afterwards the level view is put back behind the last one. ---- */
uint8_t rv_on; int8_t rv_c,rv_s; uint8_t rst,rn,rbuf,rlc,rscy,rpub,rjet,rdir;   /* rlc: LCDC while a picture is up, 0 = level view */
Run rq[6]; uint8_t rqn,rqi;  /* n: units of 12 bytes; 128|n: map rows */
uint8_t c_n,c_lim; uint16_t c_s,c_d; uint16_t c_sp;
void hcopy(void) NAKED {
__asm
	di
	ld	(_c_sp),sp
	ld	a,(_c_n)
	ld	b,a
	ld	hl,#_c_s
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	ld	sp,hl
	ld	hl,#_c_d
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
1$:	ldh	a,(_LY_REG+0)
	ld	c,a
	ld	a,(_c_lim)
	cp	c
	jr	c,9$
	ldh	a,(_IF_REG+0)
	and	#4                     /* a music block is due: step out and let it in */
	jr	nz,9$
2$:	ldh	a,(_STAT_REG+0)
	and	#3
	jr	nz,2$
	.rept 6
	pop	de
	ld	a,e
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	.endm
	ldh	a,(_STAT_REG+0)
	and	#3
	cp	#3
	jr	z,3$
	dec	b
	jr	nz,1$
	jr	9$
3$:	add	sp,#-12
	ld	de,#-12
	add	hl,de
	jr	1$
9$:	ld	a,l
	ld	(_c_d),a
	ld	a,h
	ld	(_c_d+1),a
	ld	(_c_s),sp
	ld	a,b
	ld	(_c_n),a
	ld	hl,#_c_sp
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	ld	sp,hl
	ei
	ret
__endasm;
}
void hrows(void) NAKED { /* map rows: 2 x 10 bytes, then on to the next row */
__asm
	di
	ld	(_c_sp),sp
	ld	a,(_c_n)
	ld	b,a
	ld	hl,#_c_s
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	ld	sp,hl
	ld	hl,#_c_d
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
1$:	ldh	a,(_LY_REG+0)
	ld	c,a
	ld	a,(_c_lim)
	cp	c
	jr	c,9$
	ldh	a,(_IF_REG+0)
	and	#4                     /* a music block is due: step out and let it in */
	jr	nz,9$
	ld	c,#2
2$:	ldh	a,(_STAT_REG+0)
	and	#3
	jr	nz,2$
	.rept 5
	pop	de
	ld	a,e
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	.endm
	ldh	a,(_STAT_REG+0)
	and	#3
	cp	#3
	jr	z,3$
	dec	c
	jr	nz,2$
	ld	de,#12
	add	hl,de
	dec	b
	jr	nz,1$
	jr	9$
3$:	add	sp,#-10
	ld	de,#-10
	add	hl,de
	jr	2$
9$:	ld	a,l
	ld	(_c_d),a
	ld	a,h
	ld	(_c_d+1),a
	ld	(_c_s),sp
	ld	a,b
	ld	(_c_n),a
	ld	hl,#_c_sp
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	ld	sp,hl
	ei
	ret
__endasm;
}
void pump(void){
  uint8_t t; while(rqi<rqn){ Run*r=&rq[rqi]; if(vgo)return; if(!(r->n&127)){rqi++;continue;} t=LY_REG; if(t>=c_lim)return;
    SWITCH_ROM(r->b); c_s=r->s;c_d=r->d;c_n=r->n&127; if(r->n&128)hrows();else hcopy(); GO1(); r->s=c_s;r->d=c_d;r->n=(r->n&128)|c_n; } }
/* first picture of a roll: the floor interrupt still owns the lower screen, so copy during the sky lines instead */
static void early(void){ c_lim=hy+6; while(LY_REG>=144||LY_REG==0); pump(); }
/* runs inside the VBlank interrupt, so the floor stays up even if a game frame takes too long */
FN void arm(void) NONBANKED {
  pcm_sync();
  if(!world)return;
  upload();
  if(rpub){ if(rpub==2){rlc=0;rv_on=0;LCDC_REG=0xE7&~0x10;}
    else{ rlc=rbuf?0xE7&~0x10|8:0xE7&~0x10; rscy=rbuf?32:0; rv_on=1; rv_c=r_rc[rn]; rv_s=rdir?-r_rs[rn]:r_rs[rn]; } rpub=0; }
  if(rlc){ IE_REG&=~LCD_IFLAG; STAT_REG=0; LCDC_REG=rlc; SCX_REG=0; SCY_REG=rscy; fph+=spd; if(pr[0]){t_flips++;WY_REG=pr[2];BGP_REG=pr[7];} return; }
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
    else if(job==5){job=0;obq=2;}
    else if(job==2){job=3;jleft3=3;}
    else if(job==3){ uint8_t b=(stw&1)^1; if(!jleft3){job=0;stw^=1;} else { k=(3-jleft3)<<1; vb=jbank; vs=st_a[mapst[b]]+NSTRIP*16+(b?120:0)+k*20; vd=0x9800+(uint16_t)(SKYROW(b)+5+k)*32u; jleft3--; vgo=2; } }
  }
}
void plat_vbl(void){
  uint8_t k;
  if(rst==2&&!rlc)early();
  lineup();
  tvb=LY_REG;
  music_fetch();
  /* slide the floor sideways: both halves of the table, only when it moved */
  k=(latacc>>3)&31; if(k!=latshown){ latshown=k; ss=SCXT_A+k*88u; SWITCH_ROM(SCXT_B); slide(); GO1(); }
  pr[0]=0;
  /* publish the finished set of parameters in one go */
  pr[1]=(uint8_t)((SKYROW(stw&1)+9)*8-hy); pr[3]=(uint8_t)-hy; pr[5]=((hudrows==2?127:135)-hy-15); pr[6]=hy+15; pr[2]=hudrows==2?128:136; pr[7]=flash?0x1B:0xE4; pr[0]=1;
}
void plat_sync(void){}
void plat_plan(void){
  static uint8_t turn; uint8_t w,k;
  latacc+=(uint8_t)((bank>>2)+(vx>>4));
  if(job||rst||rlc||roll)return;
  if(obq==1){ jbank=en_bank[obkind];jsrc=en_addr[obkind];jdst=0x8000+ID_EN*16u*2;jleft=EN_OBJS*2;job=5;lineup();return; }   /* a new aircraft type: six VBlanks */
  w=wang>3?2:wang>1?1:0; if(w&&wmir)w+=3;
  k=plf!=plshown;                         /* the jet and the horizon take turns; in a roll the jet comes first */
  if(mapst[stw&1]!=w&&!(k&&(roll||turn))){ uint8_t b=(stw&1)^1; turn=1; mapst[b]=w; jbank=st_b[w]; jsrc=st_a[w]; jdst=b?0x8000+T_STB*16u:0x8000+T_STA*16u; jleft=NSTRIP; job=2; }
  else if(k){ k=plf; turn=0; plshown=k; jbank=PLAYER_B; if(k>=PLAYER_PER_BANK){k-=PLAYER_PER_BANK;jbank++;} jsrc=PLAYER_A+k*384u; jdst=plbuf?0x8000:0x8180; jleft=24; job=1; }
  else return;
  lineup();
}
void plat_world_on(void){world=1;pr[0]=0;half_=0;scy_=72-hy;bgp0=0xE4;LYC_REG=hy+15;isr_ram[6]=(uint8_t)-hy;isr_ram[15]=0xD0;rowsn=135-hy-15;BGP_REG=0xE4;OBP0_REG=0x1C;OBP1_REG=0x04;WX_REG=7;LCDC_REG=0xE7&~0x10;}

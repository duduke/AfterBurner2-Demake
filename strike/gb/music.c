/* Four-voice player: lead on pulse 1, arpeggiated power chords or harmony on pulse 2, wave bass, noise drums.
 * One row is a 16th note; row length is 8.8 fixed point so the tempo matches the GBA score. */
#include "game.h"
enum{SONG_ONCE=1,SONG_SHAPES=2,SONG_PCM=4}; /* shapes: chord rows are 128|shape<<4|root above G#2 (converted music), not open and muted fifths */
static const uint8_t shape1[8]={7,4,3,5,3,4,4,3},shape2[8]={12,7,7,7,6,8,10,10};
static uint8_t have,mb,row[4],n1,n2,n3,flags,playing,arp,arpk,a1,a2,s4,s1,cur,vib,kick; static uint16_t ma,rows,loop,ri,acc,step,f1,f3;
static const uint8_t wave_bass[16]={0xFF,0xFE,0xDC,0xBA,0x98,0x76,0x65,0x54,0xCB,0xA9,0x87,0x65,0x43,0x21,0x10,0x00};
/* ---- recorded songs ---------------------------------------------------------------------------------------------------
 * The wave channel plays 4-bit sound, 32 samples at a time, and the timer interrupt hands it the next 32. There are 5, 6 or 8
 * such blocks in every frame. VBlank restarts the timer so that they always fall at the same screen lines, all of them outside
 * VBlank, where the interrupt handler of the display would hold them up. The channel has to be off while its memory is written;
 * that gap is 88 us (half of it on Color). The converter knows all these times (WAVE in converter/core.js) and must be changed with them.
 * The handler lets other interrupts in, because the floor on Game Boy needs every HBlank.
 * Game Boy reads the cartridge directly. On Color the bank belongs to the ground stream most of the time, so a ring of
 * 64 blocks at D000 is filled instead, wherever the game waits anyway, and there the song may lie beyond bank 255. */
volatile uint8_t pcm_on; static uint8_t p_hi,p_first; static uint16_t p_a,p_e,p_l;
#ifdef CGB
static uint8_t p_x; static volatile uint8_t p_r,p_w; static uint16_t p_b,p_eb,p_lb; static uint8_t p_more;
static uint8_t __at(0xD000) ring[1024];
void pcm_isr(void) NAKED {
__asm
	push	af
	ei
	push	hl
	ld	a,(_pcm_on)
	or	a
	jr	z,9$
	ldh	a,(_TMA_REG+0)
	ld	hl,#_p_x
	xor	(hl)
	ldh	(_TMA_REG+0),a
	ld	hl,#_p_w
	ld	a,(_p_r)
	cp	(hl)
	jr	nz,1$
	xor	a
	ldh	(_NR30_REG+0),a
	jr	9$
1$:	swap	a
	ld	h,a
	and	#0xF0
	ld	l,a
	ld	a,h
	and	#3
	or	#0xD0
	ld	h,a
	xor	a
	ldh	(_NR30_REG+0),a
	ld	a,(hl+)
	ldh	(0x30),a
	ld	a,(hl+)
	ldh	(0x31),a
	ld	a,(hl+)
	ldh	(0x32),a
	ld	a,(hl+)
	ldh	(0x33),a
	ld	a,(hl+)
	ldh	(0x34),a
	ld	a,(hl+)
	ldh	(0x35),a
	ld	a,(hl+)
	ldh	(0x36),a
	ld	a,(hl+)
	ldh	(0x37),a
	ld	a,(hl+)
	ldh	(0x38),a
	ld	a,(hl+)
	ldh	(0x39),a
	ld	a,(hl+)
	ldh	(0x3a),a
	ld	a,(hl+)
	ldh	(0x3b),a
	ld	a,(hl+)
	ldh	(0x3c),a
	ld	a,(hl+)
	ldh	(0x3d),a
	ld	a,(hl+)
	ldh	(0x3e),a
	ld	a,(hl+)
	ldh	(0x3f),a
	ld	a,#0x80
	ldh	(_NR30_REG+0),a
	ld	a,(_p_hi)
	ldh	(_NR34_REG+0),a
	ld	hl,#_p_r
	ld	a,(hl)
	inc	a
	and	#63
	ld	(hl),a
9$:	pop	hl
	pop	af
	reti
__endasm;
}
static uint8_t*fd;
/* 16 bytes, interrupts off: nothing else knows about the ninth bank bit. The ground stream reads its own bank at the start of
 * every HBlank, so the copy starts with mode 2 and is over (200 clocks) before the line's HBlank can come (252 at the least). */
static void feed(void) NAKED {
__asm
	ld	hl,#_fd
	ld	a,(hl+)
	ld	d,(hl)
	ld	e,a
	ld	hl,#_p_b
	ld	a,(hl+)
	ld	b,a
	ld	c,(hl)
	ld	hl,#_p_a
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	di
	ldh	a,(_LCDC_REG+0)
	rlca
	jr	nc,3$
	ldh	a,(_LY_REG+0)
	cp	#143
	jr	nc,3$
1$:	ldh	a,(_STAT_REG+0)        /* leave a mode 2 that is already running */
	and	#3
	cp	#2
	jr	z,1$
2$:	ldh	a,(_STAT_REG+0)
	and	#3
	cp	#2
	jr	nz,2$
3$:	ld	a,c
	ld	(0x3000),a
	ld	a,b
	ld	(0x2000),a
	.rept 16
	ld	a,(hl+)
	ld	(de),a
	inc	e
	.endm
	xor	a
	ld	(0x3000),a
	ldh	a,(__current_bank)
	ld	(0x2000),a
	ei
	ret
__endasm;
}
/* called wherever the game waits anyway; one block at a time */
void pcm_idle(void) NONBANKED {
  if(!pcm_on||!p_more||(uint8_t)((p_w+1)&63)==p_r||TIMA_REG>0xFA)return;   /* a block is due within the next line: do not hold it up */
  fd=ring+((uint16_t)p_w<<4); feed(); p_a+=16; if(p_a==0x8000){p_a=0x4000;p_b++;}
  if(p_a==p_e&&p_b==p_eb){ if(flags&SONG_ONCE)p_more=0; p_a=p_l;p_b=p_lb; }
  p_w=(p_w+1)&63;
}
static void pcm_feed(void){ uint8_t n=8; while(n--&&(uint8_t)((p_w-p_r)&63)<16)pcm_idle(); }   /* only when it runs low */
#else
static uint8_t p_b,p_eb,p_lb,p_once,p_c;   /* p_c: blocks to go in this frame of the song */
void pcm_isr(void) NAKED { /* the way to the halt has to fit between the HBlank interrupts of two floor lines: 47 cycles */
__asm
	push	af
	ei
	push	hl
	ld	a,(_p_b)
	ld	(0x2000),a
	ld	hl,#_p_a
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
	ldh	a,(_STAT_REG+0)        /* floor lines: go right after the line's own interrupt, so that no other one falls into the gap. */
	and	#8                     /* the next one then runs up to 40 cycles late, which it can just afford */
	jr	z,4$
	halt
	nop
4$:	di
	xor	a
	ldh	(_NR30_REG+0),a
	ld	a,(hl+)
	ldh	(0x30),a
	ld	a,(hl+)
	ldh	(0x31),a
	ld	a,(hl+)
	ldh	(0x32),a
	ld	a,(hl+)
	ldh	(0x33),a
	ld	a,(hl+)
	ldh	(0x34),a
	ld	a,(hl+)
	ldh	(0x35),a
	ld	a,(hl+)
	ldh	(0x36),a
	ld	a,(hl+)
	ldh	(0x37),a
	ld	a,(hl+)
	ldh	(0x38),a
	ld	a,(hl+)
	ldh	(0x39),a
	ld	a,(hl+)
	ldh	(0x3a),a
	ld	a,(hl+)
	ldh	(0x3b),a
	ld	a,(hl+)
	ldh	(0x3c),a
	ld	a,(hl+)
	ldh	(0x3d),a
	ld	a,(hl+)
	ldh	(0x3e),a
	ld	a,(hl+)
	ldh	(0x3f),a
	ld	a,#0x80
	ldh	(_NR30_REG+0),a
	ld	a,(_p_hi)
	ldh	(_NR34_REG+0),a
	ei
	ld	a,l
	ld	(_p_a),a
	ld	a,h
	ld	(_p_a+1),a
	add	a,a
	jr	c,1$
5$:	ld	hl,#_p_c
	dec	(hl)
	jr	z,2$
	ldh	a,(_STAT_REG+0)        /* open sky: blocks fire a little later, to make up for the wait on floor lines. Is the next one on the floor? */
	and	#8
	jr	nz,9$
	ldh	a,(_IE_REG+0)
	and	#2
	jr	z,9$
	ldh	a,(_LYC_REG+0)
	ld	l,a
	ldh	a,(_LY_REG+0)
	add	a,#30
	cp	l
	jr	c,9$
	ldh	a,(_TIMA_REG+0)
	add	a,#7
	ldh	(_TIMA_REG+0),a
9$:	ldh	a,(__current_bank)
	ld	(0x2000),a
	pop	hl
	pop	af
	reti
1$:	ld	a,#0x40                /* next bank */
	ld	(_p_a+1),a
	ld	hl,#_p_b
	inc	(hl)
	jr	5$
2$:	ld	(hl),#5                /* songs are whole frames long, so this is the only place to look for the end */
	ld	hl,#_p_a
	ld	a,(_p_e)
	cp	(hl)
	jr	nz,9$
	inc	hl
	ld	a,(_p_e+1)
	cp	(hl)
	jr	nz,9$
	ld	a,(_p_eb)
	ld	l,a
	ld	a,(_p_b)
	cp	l
	jr	nz,9$
	ld	a,(_p_lb)
	ld	(_p_b),a
	ld	a,(_p_l)
	ld	(_p_a),a
	ld	a,(_p_l+1)
	ld	(_p_a+1),a
	ld	a,(_p_once)
	or	a
	jr	z,9$
	xor	a
	ld	(_pcm_on),a
	ldh	(_NR32_REG+0),a
	ldh	(_TAC_REG+0),a
	jr	9$
__endasm;
}
#endif
#ifdef CGB
ISR_VECTOR(VECTOR_TIMER, pcm_isr)   /* on Game Boy it sits beside the STAT vector: the linker misplaces vectors that come from two files */
#endif
void pcm_hold(uint8_t h) NONBANKED { TAC_REG=h?0:
#ifdef CGB
  7; }
#else
  6; }
#endif
/* from the VBlank interrupt: the first block of a frame is due in ten lines */
void pcm_sync(void) NONBANKED {
  if(!pcm_on)return; DIV_REG=0;TIMA_REG=p_first;
#ifndef CGB
  /* blocks are cut for their place in the frame: start with the first one, and catch up if one was lost */
  if(pcm_on==2){pcm_on=1;pcm_hold(0);} else while(p_c!=5){ p_a+=16; if(p_a==0x8000){p_a=0x4000;p_b++;} if(p_a==p_e&&p_b==p_eb){p_a=p_l;p_b=p_lb;} if(!--p_c)p_c=5; }
#endif
}
void music_play(uint8_t n){
  uint8_t i;
  pcm_on=0; IE_REG&=~TIM_IFLAG; pcm_hold(1); IF_REG&=~TIM_IFLAG;   /* hcopy() watches the request bit, so it must not stay up */
  NR52_REG=0x80;NR51_REG=0xFF;NR50_REG=0x77;NR30_REG=0;for(i=0;i<16;i++)((volatile uint8_t*)0xFF30)[i]=wave_bass[i];NR30_REG=0x80;NR32_REG=0;
  NR10_REG=0;NR12_REG=0;NR22_REG=0;NR42_REG=0;NR14_REG=0x80;NR24_REG=0x80;NR44_REG=0x80;
  { const Song*s=&music_dir.s[n]; mb=s->bank;ma=s->addr;rows=s->rows;step=s->step;loop=s->loop;flags=s->flags; }
  ri=0;acc=0;playing=!(flags&SONG_PCM);n1=n2=n3=s1=s4=arp=kick=0;have=0;
  if(flags&SONG_PCM){ const Song*s=&music_dir.s[n]; uint8_t t=s->blocks==8?137:s->blocks==6?183:219;   /* wave period = timer period in units of 64 clocks */
    p_a=s->addr;p_b=s->bank;p_e=s->rows;p_eb=s->step;p_l=s->loop;p_lb=s->lbank; p_hi=0x87; NR33_REG=-t; NR32_REG=0x20;
#ifdef CGB
    p_r=p_w=0;p_more=1; pcm_on=1; pcm_feed(); p_x=(t&1)?(uint8_t)(-(t>>1))^(uint8_t)(-(t>>1)-1):0; p_first=-35; TMA_REG=-(t>>1);
#else
    p_once=flags&SONG_ONCE; p_c=5; p_first=-94; TMA_REG=-(t+2);
#endif
    TIMA_REG=p_first;
#ifdef CGB
    pcm_hold(0); pcm_on=1;
#else
    pcm_on=2;   /* pcm_sync() starts it with the next frame */
#endif
    IE_REG|=TIM_IFLAG; }
}
/* a song longer than one bank (4096 rows) starts on a bank boundary.
 * the score lives in switched banks, so the next row is fetched during the late phase */
void music_fetch(void){
#ifdef CGB
  if(pcm_on){pcm_feed();return;}
#endif
  if(have||!playing||ri>=rows)return;bcopy(mb+(uint8_t)(ri>>12),(const uint8_t*)(ma+((ri&0xfff)<<2)),row,4);have=1;}
FN void drum(uint8_t d){
  static const uint8_t v[7]={0,0x41,0x52,0xA2,0xB1,0xC2,0x94},p[7]={0,0x11,0x12,0x56,0x55,0x34,0x20};
  if(d==4||d==3){kick=6;} if(s4)return; NR41_REG=0;NR42_REG=v[d];NR43_REG=p[d];NR44_REG=0x80;
}
static void sfx_run(void){
  uint8_t q=sfxq; sfxq=0;
  if(s4&&!--s4){cur=0;} if(s1&&!--s1){NR12_REG=0;NR14_REG=0x80;NR10_REG=0;}
  if(q==SFX_LOCK){NR10_REG=0;NR11_REG=0x80;NR12_REG=0xA2;NR13_REG=0x90;NR14_REG=0x87;s1=7;}
  else if(q==SFX_WARN){NR10_REG=0x1C;NR11_REG=0x40;NR12_REG=0xC1;NR13_REG=0x60;NR14_REG=0x87;s1=9;}
  else if(q==SFX_START){NR10_REG=0x27;NR11_REG=0x80;NR12_REG=0xC5;NR13_REG=0x00;NR14_REG=0x86;s1=30;}
  else if(q&&(q>=cur||!s4)){ static const uint8_t v[10]={0,0x91,0xF3,0xF6,0xC3,0,0,0x0A,0xF4,0},p[10]={0,0x33,0x65,0x76,0x43,0,0,0x42,0x6B,0},l[10]={0,3,22,55,20,0,0,22,34,0};
    if(l[q]){cur=q;s4=l[q];NR41_REG=0;NR42_REG=v[q];NR43_REG=p[q];NR44_REG=0x80;} }
  if(cur==SFX_FIRE&&!(s4&3))NR43_REG=0x43+((20-s4)&0x1c?0x10:0); 
}
void music_tick(void){
  uint8_t n; uint16_t f;
  sfx_run(); if(!playing)return;
  if(acc<0x100){ /* new row */
      if(!have&&(ri<rows))return; acc+=step;
      if(ri>=rows){ if(flags&SONG_ONCE){playing=0;NR12_REG=0;NR22_REG=0;NR32_REG=0;NR14_REG=0x80;NR24_REG=0x80;return;} ri=loop; }
      have=0; ri++; if(ri>=rows&&!(flags&SONG_ONCE))ri=loop;
      if(n=row[0]){ if(n==1){if(!s1){NR12_REG=0x51;NR14_REG=0x80|(f1>>8);}n1=0;} else {n1=n;vib=0;f1=freqs[n];if(!s1){NR10_REG=0;NR11_REG=0x80;NR12_REG=0xC4;NR13_REG=(uint8_t)f1;NR14_REG=0x80|(f1>>8);}} }
      if(n=row[1]){ if(n==1){if(!arp){NR22_REG=0;NR24_REG=0x80;}n2=0;} else if(n&128){arp=1;arpk=0;NR21_REG=0x40;if(flags&SONG_SHAPES){n2=21+(n&15);n=(n>>4)&7;a1=shape1[n];a2=shape2[n];NR22_REG=0x84;}else{n2=n&63;a1=7;a2=12;NR22_REG=(n&64)?0x71:0x84;}f=freqs[n2];NR23_REG=(uint8_t)f;NR24_REG=0x80|(f>>8);} else {arp=0;n2=n;f=freqs[n];NR21_REG=0x40;NR22_REG=0x74;NR23_REG=(uint8_t)f;NR24_REG=0x80|(f>>8);} }
      if(n=row[2]){ if(n==1){NR32_REG=0;n3=0;} else {n3=n;f3=freqs[n+12>95?95:n+12]; f3=freqs[n]; NR30_REG=0x80;NR32_REG=0x20;NR33_REG=(uint8_t)f3;NR34_REG=0x80|(f3>>8);} }
      if(row[3])drum(row[3]);
    }
  acc-=0x100;
  if(n1&&!s1){ if(++vib>12){static const int8_t v[8]={0,1,2,1,0,-1,-2,-1};NR13_REG=(uint8_t)(f1+v[vib&7]);if(vib>200)vib=16;} }
  if(arp&&n2){ if(++arpk==6)arpk=0; if(!(arpk&1)){f=freqs[n2+(arpk==2?a1:arpk==4?a2:0)];NR23_REG=(uint8_t)f;NR24_REG=(f>>8);} }
  if(kick){ static const uint8_t k[7]={0,18,20,23,27,32,40}; f=freqs[k[kick]]; if(--kick){NR32_REG=0x20;}else{f=f3;if(!n3)NR32_REG=0;} NR33_REG=(uint8_t)f;NR34_REG=f>>8; }
}

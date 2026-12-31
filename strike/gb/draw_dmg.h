/* Original Game Boy: object list writers in assembly and the per-frame draw. Included by core.c.
 * ol = bytes of the (page aligned) object list used so far. */
uint8_t ol,sm[5][3]; DL dl[NE];
typedef struct{uint8_t y,x,t,n;}Row; Row r_;
void one(uint8_t x,uint8_t y,uint8_t id,uint8_t at) NAKED { x;y;id;at;
__asm
	ld	c,a
	ld	a,(_ol)
	cp	#157
	jr	nc,1$
	ld	b,a
	ldhl	sp,#2
	ld	a,(hl+)
	add	a,a
	ld	d,a
	ld	a,(hl)
	ld	l,b
	ld	b,a
	ld	h,#>(_shadow_OAM)
	ld	a,e
	add	a,#8
	ld	(hl+),a
	ld	a,c
	add	a,#4
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	ld	a,b
	ld	(hl+),a
	ld	a,l
	ld	(_ol),a
1$:	pop	hl
	pop	af
	jp	(hl)
__endasm;
}
/* 16x16 symmetric: one stored tile pair and its mirror image. centre x,y */
void half2(uint8_t x,uint8_t y,uint8_t id,uint8_t at) NAKED { x;y;id;at;
__asm
	ld	c,a
	ld	a,(_ol)
	cp	#153
	jr	nc,1$
	ld	b,a
	ldhl	sp,#2
	ld	a,(hl+)
	add	a,a
	ld	d,a
	ld	a,(hl)
	ld	l,b
	ld	b,a
	ld	h,#>(_shadow_OAM)
	ld	a,e
	add	a,#8
	ld	e,a
	ld	(hl+),a
	ld	a,c
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	ld	a,b
	ld	(hl+),a
	ld	a,e
	ld	(hl+),a
	ld	a,c
	add	a,#8
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	ld	a,b
	or	#0x20
	ld	(hl+),a
	ld	a,l
	ld	(_ol),a
1$:	pop	hl
	pop	af
	jp	(hl)
__endasm;
}
/* r_.n objects going right from r_.x, tiles counting up (left half) or down and mirrored (right half) */
void rowu(void) NAKED {
__asm
	ld	hl,#_r_
	ld	a,(hl+)
	ld	e,a
	ld	a,(hl+)
	ld	c,a
	ld	a,(hl+)
	ld	d,a
	ld	b,(hl)
	ld	a,(_ol)
	ld	l,a
	ld	h,#>(_shadow_OAM)
1$:	ld	a,e
	ld	(hl+),a
	ld	a,c
	ld	(hl+),a
	add	a,#8
	ld	c,a
	ld	a,d
	ld	(hl+),a
	inc	d
	inc	d
	xor	a
	ld	(hl+),a
	dec	b
	jr	nz,1$
	ld	a,c
	ld	(_r_+1),a
	ld	a,d
	ld	(_r_+2),a
	ld	a,l
	ld	(_ol),a
	ret
__endasm;
}
void rowd(void) NAKED {
__asm
	ld	hl,#_r_
	ld	a,(hl+)
	ld	e,a
	ld	a,(hl+)
	ld	c,a
	ld	a,(hl+)
	ld	d,a
	ld	b,(hl)
	ld	a,(_ol)
	ld	l,a
	ld	h,#>(_shadow_OAM)
1$:	ld	a,e
	ld	(hl+),a
	ld	a,c
	ld	(hl+),a
	add	a,#8
	ld	c,a
	ld	a,d
	ld	(hl+),a
	dec	d
	dec	d
	ld	a,#0x20
	ld	(hl+),a
	dec	b
	jr	nz,1$
	ld	a,l
	ld	(_ol),a
	ret
__endasm;
}
/* 3 or 4 objects wide, one row */
void sym1(uint8_t x,uint8_t y,uint8_t id,uint8_t four){
  if(ol>144)return; r_.y=y+8; r_.t=(uint8_t)(id<<1); r_.n=2;
  if(four){r_.x=x-8;rowu();r_.t-=2;rowd();}
  else{r_.x=x-4;rowu();r_.t-=4;r_.n=1;rowd();}
}
/* two rows, 4 or 5 wide */
void sym2(uint8_t x,uint8_t y,uint8_t id,uint8_t five){
  uint8_t t=(uint8_t)(id<<1); if(ol>120)return;
  if(five){ x-=12; r_.y=y;r_.x=x;r_.t=t;r_.n=3;rowu();r_.t-=4;r_.n=2;rowd(); r_.y=y+16;r_.x=x;r_.t=t+6;r_.n=3;rowu();r_.t-=4;r_.n=2;rowd(); }
  else{ x-=8; r_.n=2; r_.y=y;r_.x=x;r_.t=t;rowu();r_.t-=2;rowd(); r_.y=y+16;r_.x=x;r_.t=t+4;rowu();r_.t-=2;rowd(); }
}
void oclear(void) NAKED { /* hide the rest of the list */
__asm
	ld	a,(_ol)
	ld	l,a
	ld	h,#>(_shadow_OAM)
	ld	de,#4
	ld	b,#160
	ld	c,#0
1$:	ld	a,l
	cp	a,b
	ret	nc
	ld	(hl),c
	add	hl,de
	jr	1$
__endasm;
}
#include "wreck.h"
void draw(void){
  uint8_t i,k,n,x,y; static uint8_t rotn; DL*d;
  _shadow_OAM_base=0; ol=0;                          /* no OAM DMA from a half-built list */
  if(!over&&gmode<2)half2(rx,ry,ID_RET,0);
  if(gone){ uint8_t*q=dby; k=(frame&4?S_FLIPX:0)|(frame&8?S_FLIPY:0); x=plbuf?12:0; for(i=0;i<12;i++,q++)if(*q)one(dbx[i],*q,x+i,k); wreck(); }
  if(over?!gone:(!(inv&4)||bot)){ r_.y=ply;r_.x=plx-16;r_.t=plbuf?24:0;r_.n=6;rowu(); r_.y=ply+16;r_.x=plx-16;rowu(); }
  if(over&&!gone)burning();
  if((keys&J_A)&&!over&&trt<3){static const uint8_t f[3]={20,40,54};k=f[trt];one(trx0+mul6(trx,k),try0+mul6(try_,k),ID_TRC,0);trt++;}
  if(six)one(plx+((six&8)?14:-14),(uint8_t)(ply+44-((~six&7)<<3)),ID_TRC,0);
  if(fe){ EShot*q=es; uint8_t*s=sm[0]; for(i=3;i;i--,q++,s+=3){if(!q->on)continue; x=q->sx;y=q->sy; if(x<4||x>156)continue;
    if(q->sz==2)sym2(x,y,ID_EMIS2,0);else if(q->sz)half2(x,y,ID_EMIS1,0);else one(x,y,ID_EMIS0,0);
    k=q->t; if(k>6)one(s[0],s[1],ID_SMK0,0); if(!(k&3)){s[0]=x;s[1]=y;} } }
  if(fp){ PShot*p=ps; uint8_t*s=sm[3]; for(i=2;i;i--,p++,s+=3){if(!p->on)continue; k=far_s[p->t]; x=p->x0+mul6((int8_t)(p->tx-p->x0),k);y=p->y0+mul6((int8_t)(p->ty-p->y0),k);
    one(x,y,ID_PMIS0,0); k=p->t; if(k>3)one(s[0],s[1]+2,ID_SMK0,0); if(k&1){s[0]=x;s[1]=y;} } }
  if(++rotn>=NE)rotn=0; k=rotn; d=&dl[k];            /* rotate priority so the 10 per line limit flickers fairly */
  for(n=NE;n;n--){
    i=d->k; if(i){ uint8_t id; x=d->x;y=d->y;id=d->id;
      if(i==1)one(x,y,id,0);else if(i==2)half2(x,y,id,0);else if(i<5)sym1(x,y,id,i-3);else if(i==5)sym2(x,y,id,1);
      if(d->lock&&((frame^n)&1))half2(x,y,ID_LOCK,0); }
    d++; if(++k>=NE){k=0;d=dl;} }
  if(fb){ Boom*b=bm; fb=0; for(i=4;i;i--,b++){ uint8_t t=b->t; if(!t)continue; fb=1; x=b->x;y=b->y;
    if(t<14&&(b->big||t>5))sym2(x,y,ID_BOOML0,0);else half2(x,y,ID_BOOMS0,(t&2)?S_FLIPY:0);
    if(++t>18)t=0; b->t=t; if(y>hy)b->y=y+1; } }
  oclear();
  if(!gmode)_shadow_OAM_base=(uint8_t)((uint16_t)shadow_OAM>>8);
}

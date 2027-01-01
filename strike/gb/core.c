/* REDLINE STRIKE (Game Boy / Game Boy Color): everything that runs every frame. Lives in bank 0, because on the
 * Color the ground is still being streamed out of a switched bank by HBlank DMA while this code runs. */
#include "game.h"
static uint8_t EN_HALF;   /* DMG load shedding: while set, each fighter moves every other frame, two path steps at a time */
Enemy en[NE]; EShot es[3]; PShot ps[2]; Boom bm[4];
uint8_t plx,ply,hy,rx,ry,hull,lives,ammo,chain,chaint,inv,roll,frame,stage,demo,locks,warn,shake,spd,phase,wave,wt,alive,over,heat,burnlock,plf,plbuf,plshown,plpend,front,late_frames,cleared,rollcd,flash,bot;
int8_t bank,rolldir,vx,vy,wang; uint8_t wmir; uint8_t score[7],hi[7]; uint8_t keys,hit,prevk; uint16_t mesgt; uint8_t retry;
uint8_t six; /* frames left with a fighter on our tail */
uint8_t *op; uint8_t st[2],obq,obslot,obkind,gmode,cruise=32,gx,gy,ghit; uint16_t t_frames,t_vbl,t_flips; uint8_t t_worst; volatile uint8_t sfxq;
static uint8_t fxacc,yacc; static uint8_t tapl,tapr; static int8_t rc,rs; static int8_t trx,try_; static uint8_t trt,trx0,try0; uint8_t rngv=77;
uint8_t fe; static uint8_t fp,fb; /* any enemy missile / own missile / blast alive: lets quiet frames skip whole loops */
uint8_t obn; uint8_t gone,dbx[12],dby[12];
#ifdef CGB
#define TILE(id) ((uint8_t)((id)<<1)&0x7f)
#define BK(id) ((id)&64?8:0)
#define PAL_E(e) ((e)->type?4:3)
enum{P_FIRE=5,P_RET=6,P_MIS=7};
#else
#define TILE(id) ((uint8_t)((id)<<1))
#define BK(id) 0
#define PAL_E(e) 0
enum{P_FIRE=0,P_RET=0,P_MIS=0};
#endif
FN uint8_t rnd(void){rngv=(uint8_t)(rngv*5+17+DIV_REG);return rngv;}

/* signed (a*b)>>6 for |a|,|b| <= 127 */
FN int8_t mul6(int8_t a,int8_t b) NAKED {
  a;b;
__asm
	; a in A, b in E
	ld	d,a
	xor	a,e
	push	af		; sign
	ld	a,d
	bit	7,a
	jr	z,1$
	cpl
	inc	a
1$:	ld	c,a		; |a|
	ld	a,e
	bit	7,a
	jr	z,2$
	cpl
	inc	a
2$:	ld	h,a		; |b| multiplier
	ld	l,#0
	ld	b,l
	; HL = |b|:0, shift-add 8x8
	add	hl,hl
	jr	nc,3$
	add	hl,bc
3$:
	.rept 7
	add	hl,hl
	jr	nc,.+3
	add	hl,bc
	.endm
	add	hl,hl		; >>6 : take bits 6..13
	add	hl,hl
	ld	a,h
	pop	de
	bit	7,d
	ret	z
	cpl
	inc	a
	ret
__endasm;
}

#ifdef CGB
#define PUT(Y,X,T,A) do{*op++=(Y);*op++=(X);*op++=(T);*op++=(A);obn++;}while(0)
/* n objects in a row: 26 cycles each. rs_* are the arguments */
static uint8_t r_y,r_x,r_t,r_a,r_n,r_d;
FN void row(void) NAKED {
__asm
	ld	a,(_op)
	ld	l,a
	ld	a,(_op+1)
	ld	h,a
	ld	a,(_r_x)
	ld	c,a
	ld	a,(_r_t)
	ld	d,a
	ld	a,(_r_a)
	ld	e,a
	ld	a,(_r_n)
	ld	b,a
1$:	ld	a,(_r_y)
	ld	(hl+),a
	ld	a,c
	ld	(hl+),a
	add	a,#8
	ld	c,a
	ld	a,d
	ld	(hl+),a
	ld	a,(_r_d)
	add	a,d
	ld	d,a
	ld	a,e
	ld	(hl+),a
	dec	b
	jr	nz,1$
	ld	a,l
	ld	(_op),a
	ld	a,h
	ld	(_op+1),a
	ret
__endasm;
}
/* symmetric metasprite: only the left half is stored */
FN void half2(uint8_t x,uint8_t y,uint8_t id,uint8_t at){ /* 16x16, centre x,y */
  if(obn>38)return; uint8_t t=TILE(id);at|=BK(id);y+=8;PUT(y,x,t,at);PUT(y,x+8,t,at|S_FLIPX);
}
FN void one(uint8_t x,uint8_t y,uint8_t id,uint8_t at){if(obn>39)return;PUT(y+8,x+4,TILE(id),at|BK(id));}
FN void sym(uint8_t x,uint8_t y,uint8_t id,uint8_t cols,uint8_t rows,uint8_t at){
  uint8_t hc=(cols+1)>>1,r,c,t; x=x+8-(cols<<2); y=y+16-(rows<<3);
  if(obn+cols*rows>40)return;
  (void)c;(void)t; at|=BK(id); r_y=y;
  for(r=rows;r;r--){
    r_x=x; r_t=TILE(id); r_a=at; r_n=hc; r_d=2; row();
    r_x=x+(hc<<3); r_n=cols>>1; r_t=TILE(id+r_n-1); r_a=at|S_FLIPX; r_d=(uint8_t)-2; row();
    id+=hc; r_y+=16;}
  obn+=cols*rows;
}
FN void full(uint8_t x,uint8_t y,uint8_t id,uint8_t cols,uint8_t at){
  uint8_t c,t; if(obn+cols>40)return; x=x+8-(cols<<2);y+=8;
  (void)c;(void)t; r_y=y;r_x=x;r_a=at|BK(id);r_n=cols; if(at&S_FLIPX){r_t=TILE(id+cols-1);r_d=(uint8_t)-2;}else{r_t=TILE(id);r_d=2;} row(); obn+=cols;
}
extern uint8_t en_id[14]; extern uint8_t plat[12];
#else
extern uint8_t en_id[14];
#endif

void add_score(uint8_t h,uint8_t t){ /* digits, score[6] is ones */
  score[5]+=t; while(score[5]>9){score[5]-=10;h++;} score[4]+=h;
  while(score[4]>9){score[4]-=10;if(++score[3]>9){score[3]=0;if(++score[2]>9){score[2]=0;if(++score[1]>9){score[1]=0;++score[0];}}}}
}
FN void boom(uint8_t x,uint8_t y,uint8_t big){static uint8_t k;Boom*b=&bm[k];k=(k+1)&3;b->t=1;b->x=x;b->y=y;b->big=big;fb=1;}
FN void lose(Enemy*e,uint8_t i){if(e->lock){e->lock=0;locks--;}e->on=0;alive--;
#ifndef CGB
  dl[i].k=0;
#endif
  if(ps[0].tgt==i)ps[0].tgt=255;if(ps[1].tgt==i)ps[1].tgt=255;}
FN void kill(Enemy*e,uint8_t i){
  uint8_t b=1; if(chaint&&chain<8)chain++;else if(!chaint)chain=1; chaint=100; if(spd>40)b=2;
  if(e->gnd){ghit++;SFX(SFX_BOOM);add_score(2*b,0);boom(e->sx,e->sy-6,1);lose(e,i);return;}
  if(e->boss){add_score((e->boss>1?8:25)*b,0);if(e->boss>1){ammo+=6;if(ammo>99)ammo=99;}boom(e->sx-10,e->sy-6,1);boom(e->sx+12,e->sy+4,1);SFX(SFX_BIG);shake=20;}else{add_score(e->kind>7?chain*b+3:chain*b,e->kind&3?5:0);SFX(SFX_BOOM);}
  boom(e->sx,e->sy,(e->fl&7)>2);lose(e,i);
}
FN void hurt(void){
  if(inv|cleared)return; inv=90;shake=16;flash=5;chain=0;chaint=0;SFX(SFX_HIT); if(hull)hull--; if(!hull){over=1;boom(plx-8,ply,1);boom(plx+10,ply-4,1);SFX(SFX_BIG);}
}
FN void autopilot(void){
  uint8_t i,bs=255; Enemy*e=en,*b=0;
  if(gmode>1){ if(gx>plx+2)keys|=J_RIGHT;else if(gx+2<plx)keys|=J_LEFT; if(gy>ply+2)keys|=J_UP;else if(gy+2<ply)keys|=J_DOWN; return; }
  keys=J_A;
  for(i=NE;i;i--,e++)if(e->on&&e->vis&&!e->lock&&(e->fl&64)){uint8_t d=ABS8(e->sx-rx);if(d<bs){bs=d;b=e;}}
  if(b){if(b->sx>rx+5)keys|=J_RIGHT;else if(b->sx+5<rx)keys|=J_LEFT;if(b->sy>ry+5)keys|=J_UP;else if(b->sy+5<ry)keys|=J_DOWN;}
  else {if(plx>86)keys|=J_LEFT;else if(plx<74)keys|=J_RIGHT;}
  if((warn>34||(six&&six<110))&&!roll&&!rollcd){keys&=~(J_LEFT|J_RIGHT);if(frame&2)keys|=plx>80?J_LEFT:J_RIGHT;}
  if(locks&&!(frame&15))keys|=J_B; if((frame&128)&&heat>30)keys|=J_SELECT;
}
FN void player(void){
  int8_t t; uint8_t d;
  if(tapl)tapl--; if(tapr)tapr--;
  if(!roll&&!rollcd&&gmode<2){
    if(hit&J_LEFT){if(tapl){roll=1;rolldir=-1;SFX(SFX_ROLL);}tapl=14;tapr=0;}
    if(hit&J_RIGHT){if(tapr){roll=1;rolldir=1;SFX(SFX_ROLL);}tapr=14;tapl=0;}
  }
  t=0;if(keys&J_RIGHT)t=40;else if(keys&J_LEFT)t=-40; if(roll)t=rolldir>0?44:-44; vx+=(t-vx)>>2;
  t=0;if(keys&J_DOWN)t=-30;else if(keys&J_UP)t=30; vy+=(t-vy)>>2;     /* pull back to climb */
  fxacc+=vx&15; t=(vx>>4); if(fxacc>15){fxacc-=16;t++;} plx+=t; if(plx<30)plx=30; if(plx>130)plx=130;
  yacc+=vy&15; t=(vy>>4); if(yacc>15){yacc-=16;t++;} ply+=t; if(ply<56)ply=56; if(ply>112)ply=112;
  if(!(keys&(J_UP|J_DOWN))&&!(frame&7)){if(ply<88)ply++;else if(ply>88)ply--;}
  /* throttle: hold SELECT for the burners */
  if((keys&J_SELECT)&&!burnlock&&!cleared&&gmode<2){if(spd<48)spd+=2;if(!(frame&3)){if(heat)heat--;else burnlock=1;}}
  else {if(cleared){if(spd<56)spd++;}else if(spd>cruise)spd--;else if(spd<cruise)spd++;if(!(frame&7)&&heat<48){heat++;if(heat>16)burnlock=0;}}
  phase+=spd;
  /* bank -8..8 eased, drives both the jet frame and the world tilt */
  t=0;if(keys&J_RIGHT)t=36;else if(keys&J_LEFT)t=-36; if(bank<t)bank+=2;else if(bank>t)bank-=2;
  d=bank<0?-bank:bank; wang=d>>3; if(d>=36)wang=4; wmir=bank<0;
  if(roll){roll++;if(roll>33){roll=0;rollcd=24;}else{
      static const uint8_t ra[17]={1,2,4,5,5,6,6,7,7,8,8,8,7,7,6,6,5}; d=roll>>1;
      if(d<17){wang=d<11?ra[d]:ra[21-d];wmir=(d<11)==(rolldir<0);} 
      d=(roll>>1)&15; plf=42+(rolldir>0?d:(16-d)&15);}}
  else{if(rollcd)rollcd--; d=3; if(bank>8)d=bank>28?6:bank>16?5:4;else if(bank<-8)d=bank<-28?0:bank<-16?1:2; if(vy<-12)d+=14;else if(vy<=12)d+=7; if(spd>40)d+=21; plf=d;}
  hy=44+((uint8_t)(ply-56)>>2)+(vy>>2); if(hy<40)hy=40; if(hy>70)hy=70; if(shake){shake--;hy+=(shake&2)?1:0;}
  /* reticle leads the nose */
  t=(int8_t)(plx-80); t=(t>>2)+(vx>>3); d=plx+t; rx+=(int8_t)(d-rx)>>1; d=ply-(cruise<32?24:34)+(vy>>3); if(d<14)d=14; ry+=(int8_t)(d-ry)>>1;
  if(inv)inv--; if(chaint&&!--chaint)chain=0;
}
/* rotate a horizon-relative offset with the world */
uint8_t qx,qy,qv;
FN void place(int8_t x,int8_t y){
#ifndef CGB   /* small tilts only: a vertical shear is indistinguishable and costs one multiply */
  uint8_t u=(uint8_t)(x+80),v;
  if(rv_on){ int16_t a=(int16_t)mul6(x,rv_c)+mul6(y,rv_s)+80,b=(int16_t)mul6(y,rv_c)-mul6(x,rv_s)+RHY; qv=(a>2&&a<158&&b>4&&b<132); qx=(uint8_t)a;qy=(uint8_t)b; return; }   /* full roll: the real thing */
  if(wang>1){ int8_t t=mul6(x,rs); y+=wmir?t:-t; }
  v=(uint8_t)(y+hy); qx=u;qy=v; qv=(u>2&&u<158&&v>4&&v<132);
#else
  int16_t a,b; int8_t s=rs;
  if(!wang){a=x;b=y;}
  else{ if(!wmir)s=-s; a=(int16_t)mul6(x,rc)-mul6(y,s); b=(int16_t)mul6(x,s)+mul6(y,rc); }
  a+=80; b+=hy; qv=(a>2&&a<158&&b>4&&b<132); qx=(uint8_t)a;qy=(uint8_t)b;
#endif
}
#ifdef CGB
#define HIDE do{e->vis=0;}while(0)
#else
#define HIDE do{e->vis=0;d->k=0;}while(0)
#endif
FN void enemies(void){
  uint8_t i,k,w; int8_t x,y; Enemy*e=en; int8_t cam=(int8_t)(80-plx)>>2;
#ifndef CGB
  DL*d=dl-1;
#endif
  for(i=0;i<NE;i++,e++){
#ifndef CGB
    d++;
#endif
    if(!e->on)continue;
#ifndef CGB
    if(EN_HALF&&(i^frame)&1)continue;               /* each fighter thinks and moves every other frame, two path steps at a time */
#endif
    if(e->t&0x8000){HIDE;continue;}
    if(e->px==127){lose(e,i);continue;}
    if(e->px==-128){HIDE;if(e->lock){e->lock=0;locks--;}continue;}
    k=e->fl&7; x=e->px; if(e->mir)x=-x;
#ifdef CGB
    { int16_t v=x+cam+((e->ox*(k+1))>>1); if(v>126||v<-126){HIDE;continue;} x=(int8_t)v; }
    y=e->py+((e->oy*(k+1))>>1);
#else
    if(e->lk!=k){ int8_t a=0,b=0; uint8_t j; e->lk=k; for(j=k+1;j;j--){a+=e->ox;b+=e->oy;} e->fx=a>>1;e->fy=b>>1; }   /* formation offset, redone only when the size step changes */
    { uint8_t v=(uint8_t)(x+128); int8_t o=cam+e->fx; uint8_t u=v+o; if(o<0?u>v:u<v){HIDE;continue;} x=(int8_t)(u-128); }
    y=e->py+e->fy;
#endif
    place(x,y); if(!qv){HIDE;continue;} e->vis=1; e->sx=qx;e->sy=qy; if(e->flash)e->flash--;
#ifndef CGB
    d->x=qx;d->y=qy;d->lock=e->lock;d->k=e->boss>1?6:(e->flash&1)?0:k>3?5:k+1; { uint8_t v=k>4?4:k; if(e->fl&8)v+=7; d->id=ID_EN+en_id[v]; }
#endif
    w=3+(k<<2);
    if(e->fl&64){
      uint8_t dx=ABS8(qx-rx),dy=ABS8(qy-ry);
      if(dx<w+9&&dy<w+6){ if(!e->lock&&locks<3){e->lock=1;locks++;SFX(SFX_LOCK);}
        if((keys&J_A)&&!(frame&2)&&dx<w+4&&dy<w+3){e->flash=3;if(!--e->hp){kill(e,i);continue;}} }
      if((e->boss||e->fired<2)&&!((frame+(i<<2))&14)&&!(over|cleared)&&e->t>40){ if(rnd()<(e->boss==1?60:e->boss?8:22)+(stage<<2)){ EShot*s=es; uint8_t j;
          for(j=0;j<3;j++,s++)if(!s->on){s->on=1;s->t=0;s->x0=(int8_t)(qx-80);s->y0=(int8_t)(qy-hy);s->sx=qx;s->sy=qy;s->tx=plx;s->ty=ply;fe=1;e->fired++;break;} if(j==2&&stage<2&&s->on)s->on=0; } }
    }
  }
}
static const uint8_t near_s[52]={0,1,1,2,2,3,3,4,4,5,5,6,7,7,8,9,10,10,11,12,13,14,15,16,17,18,19,20,22,23,24,26,27,29,31,32,34,36,38,41,43,45,48,51,54,57,60,64,68,74,82,92};
static const uint8_t far_s[26]={0,8,15,21,26,31,35,38,41,44,46,48,50,52,53,55,56,57,58,59,60,61,62,63,63,64};
FN void shots(void){
  uint8_t i,s,d; EShot*q=es; PShot*p=ps;
  warn=0;
  if(fe){ fe=0; for(i=0;i<3;i++,q++)if(q->on){ fe=1;
    if(q->t<34){q->tx+=(int8_t)(plx-q->tx)>>2;q->ty+=(int8_t)(ply-q->ty)>>2;}
    s=near_s[q->t]; if(q->t>warn)warn=q->t;
    q->sx=80+q->x0+mul6((int8_t)(q->tx-80-q->x0),s); q->sy=hy+q->y0+mul6((int8_t)(q->ty-hy-q->y0),s); q->sz=q->t<18?0:q->t<36?1:2;
    if(q->t==47){if(ABS8(q->sx-plx)<15&&ABS8(q->sy-ply)<11){if(!roll||roll>28){if(!over){hurt();q->on=0;boom(q->sx,q->sy,1);continue;}}else add_score(0,5);}}
    if(++q->t>50||q->sy>150)q->on=0;
  } }
  if(warn>4&&!(frame&15))SFX(SFX_WARN);
  if((hit&J_B)&&ammo&&!over){ for(i=0;i<2;i++)if(!ps[i].on){Enemy*e=en;uint8_t k; p=&ps[i];p->tgt=255;
        for(k=0;k<NE;k++,e++)if(e->on&&e->lock&&(!e->mis||e->boss)){p->tgt=k;e->mis=1;break;}
        p->on=1;fp=1;p->t=0;p->x0=plx+((ammo&1)?8:-8);p->y0=ply;p->tx=rx;p->ty=ry;ammo--;SFX(SFX_FIRE);break;} }
  if(fp){ fp=0; for(p=ps,i=0;i<2;i++,p++)if(p->on){ fp=1;
    if(p->tgt<NE){Enemy*e=&en[p->tgt];if(e->vis){p->tx=e->sx;p->ty=e->sy;}}
    if(++p->t>=20){p->on=0;if(p->tgt<NE){Enemy*e=&en[p->tgt];e->mis=0;if(e->on){d=e->boss?5:9;if(e->hp<=d)kill(e,p->tgt);else{e->hp-=d;e->flash=6;boom(e->sx,e->sy,0);SFX(SFX_BOOM);}}}}
  } }
  if((keys&J_A)&&!over){if(!(frame&3)){SFX(SFX_GUN);trt=0;trx0=plx+((frame&4)?6:-6);try0=ply-6;trx=(int8_t)(rx-trx0);try_=(int8_t)(ry-try0);}}
}
#ifndef CGB
#include "draw_dmg.h"
#else
#include "wreck.h"
FN void draw(void){
  uint8_t i,k,n,at,x,y,t_id; static uint8_t rotn;
  _shadow_OAM_base=0; op=(uint8_t*)shadow_OAM; obn=0;     /* no OAM DMA from a half-built list */
  if(!over&&gmode<2)half2(rx,ry,ID_RET,P_RET);
  if(over&&!gone)burning();
  if(over?!gone:(!(inv&4)||bot)){ /* the F-14: 6x2 objects from whichever half of the double buffer is ready */
    uint8_t t=plbuf?24:0; x=plx-16; y=ply;
#ifdef CGB
    const uint8_t*a=plat;
    for(k=0;k<12;k++){PUT(y,x,t,*a++);t+=2;x+=8;if(k==5){x=plx-16;y+=16;}}
#else
    (void)k; r_y=y;r_x=x;r_t=t;r_a=0;r_n=6;r_d=2;row(); r_y=y+16;r_x=x;r_t=t+12;row(); obn+=12;
#endif
  }
  if((keys&J_A)&&!over&&trt<3){static const uint8_t f[3]={20,40,54};one(trx0+mul6(trx,f[trt]),try0+mul6(try_,f[trt]),ID_TRC,P_FIRE);trt++;}
  if(six)one(plx+((six&8)?14:-14),(uint8_t)(ply+44-((~six&7)<<3)),ID_TRC,P_FIRE);
  for(i=0;i<3;i++){EShot*q=&es[i];if(!q->on||q->sx<4||q->sx>156)continue;
    if(q->sz==2)sym(q->sx,q->sy,ID_EMIS2,4,2,P_MIS);else if(q->sz)half2(q->sx,q->sy,ID_EMIS1,P_MIS);else one(q->sx,q->sy,ID_EMIS0,P_MIS);
    if(q->t>6){k=near_s[q->t-6];one(80+q->x0+mul6((int8_t)(q->tx-80-q->x0),k),hy+q->y0+mul6((int8_t)(q->ty-hy-q->y0),k),ID_SMK0,P_MIS);}}
  for(i=0;i<2;i++){PShot*p=&ps[i];if(!p->on)continue; k=far_s[p->t]; x=p->x0+mul6((int8_t)(p->tx-p->x0),k);y=p->y0+mul6((int8_t)(p->ty-p->y0),k);
#ifdef CGB
    if(p->t<6)half2(x,y,ID_PMIS1,P_MIS);else
#endif
    one(x,y,ID_PMIS0,P_MIS);
    if(p->t>3){k=far_s[p->t-3];one(p->x0+mul6((int8_t)(p->tx-p->x0),k),p->y0+mul6((int8_t)(p->ty-p->y0),k)+2,ID_SMK0,P_MIS);}}
  if(++rotn>=NE)rotn=0; k=rotn;
  n=NE; if(gone&&(frame&1)&&(uint8_t)(over-gone)<24)n=0;   /* the blast needs the room */
  for(;n;n--){Enemy*e=&en[k]; if(++k>=NE)k=0; if(!e->on||!e->vis)continue;
    uint8_t s=e->fl&7,v=(e->fl&8)?7:0,b=(e->fl>>4)&3,id; at=PAL_E(e); x=e->sx;y=e->sy;
#ifdef CGB
    if(e->flash)at=P_FIRE; id=(e->type?ID_EN+EN_OBJS:ID_EN);
    if(wang>2&&!b)b=wmir?2:1;
    if(e->boss>1); else if(b&&(s==2||s==3)){if((b==2)!=(e->mir!=0))at|=S_FLIPX;if(e->mir&&0)at^=S_FLIPX;full(x,y,id+en_id[v+3+s],s+1,at);}
    else
#else
    if(e->flash&1)continue; id=ID_EN;
#endif
    if(s==0)one(x,y,id+en_id[v],at);else if(s==1)half2(x,y,id+en_id[v+1],at);else if(s<4)sym(x,y,id+en_id[v+s],s+1,1,at);else sym(x,y,id+en_id[v+4],5,2,at);
    if(e->lock&&!((frame^n)&1))half2(x,y,ID_LOCK,P_RET);
  }
  for(i=0;i<4;i++){Boom*b=&bm[i];if(!b->t)continue;
#ifdef CGB
    if(b->big||b->t>8)sym(b->x,b->y,b->t<8?ID_BOOML0:b->t<16?ID_BOOML1:ID_BOOML2,4,2,P_FIRE);else half2(b->x,b->y,b->t<4?ID_BOOMS0:ID_BOOMS1,P_FIRE);
    if(++b->t>24)b->t=0;
#else
    if(b->big?b->t<14:b->t>5&&b->t<14)sym(b->x,b->y,ID_BOOML0,4,2,(b->t&4)?S_FLIPY:0);else half2(b->x,b->y,ID_BOOMS0,(b->t&2)?S_FLIPY:0);
    if(++b->t>18)b->t=0;
#endif
    b->y+=(b->y>hy)?1:0;}
  if(gone){ uint8_t*q=dby; k=(frame&4?S_FLIPX:0)|(frame&8?S_FLIPY:0); t_id=plbuf?12:0;
    for(i=0;i<12;i++,q++)if(*q)one(dbx[i],*q,t_id+i,plat[i]^k);
    wreck(); }
  i=obn; while(i<40){*op=0;op+=4;i++;}      /* a for loop here is miscompiled when the list is already full */
  if(!gmode)_shadow_OAM_base=(uint8_t)((uint16_t)shadow_OAM>>8);   /* otherwise mission_draw still has something to add */
}
#endif
uint16_t t_half; uint8_t tp[6],tpl[6]; /* raster line reached by each phase, for tools/bench_gb.py */
FN void hud_compose(void){
  uint8_t i; for(i=0;i<7;i++)hud[i]=score[i];
  for(i=0;i<4;i++)hud[8+i]=i<hull?39:40;
  hud[13]=41;{uint8_t a=ammo,t=0;while(a>9){a-=10;t++;}hud[14]=t;hud[15]=a;} if(chain>1){hud[16]=33;hud[17]=chain;}else hud[16]=hud[17]=38;
  hud[18]=heat>8?42:43;hud[19]=heat>32?42:43;
  if(mesgt){if(!--mesgt)hudrows=1;}
}
#define TP(i) tp[i]=LY_REG
/* one full game frame; returns with bank 1 mapped */
void game_frame(void){
  static uint8_t last;
  uint8_t v;
#ifdef CGB
  v=(uint8_t)sys_time; while((uint8_t)sys_time==v)pcm_idle(); v=(uint8_t)sys_time; /* a late frame waits for the next real VBlank */
  if((uint8_t)(v-last)!=1){late_frames++;t_vbl+=(uint8_t)(v-last);}else t_vbl++; last=v;
#else
  /* The interrupt owns the display, so a frame that ran long is made up straight away and the game never slows down */
  if(!t_frames)last=(uint8_t)sys_time;
  last++; while((uint8_t)sys_time==(uint8_t)(last-1)); v=(uint8_t)sys_time; t_vbl++;
  if(v!=last){ late_frames++; for(v=0;v<6;v++)tpl[v]=tp[v]; v=(uint8_t)sys_time; if((uint8_t)(v-last)>2){t_vbl+=(uint8_t)(v-last);last=v;} }
#endif
  t_frames++;
  plat_vbl();
  prevk=keys;keys=joypad();if(demo){hit=keys&~prevk;if(hit&(J_START|J_A)){demo=2;}}
  if(demo||bot){
#ifndef CGB
    if(frame&1)keys=prevk; else
#endif
    {keys=0;autopilot();}if(over|cleared)keys=0;if(bot&2)inv=9;} hit=keys&~prevk;
  frame++;
  if(over){if(over>40&&(hit&J_START)&&!demo)over=255;keys=hit=0;phase+=spd;}   /* fall() flies it now */
  else player();
  { extern int8_t r_c[9],r_s[9]; rc=r_c[wang]; rs=r_s[wang]; }
  TP(0);enemies(); TP(1);shots(); TP(2);draw();TP(3);
  if(flash)flash--;
#ifndef CGB
  if(!(frame&7)||mesgt)
#endif
  hud_compose();
  music_tick(); plat_plan();
  plat_sync(); path_fetch(); GO1(); TP(4);late();TP(5);
  v=LY_REG; if(v>=144)v-=144;else v+=10; if(v>t_worst)t_worst=v;
#ifndef CGB
  plat_roll();
  if(roll)EN_HALF=8;
  if(v>112||(uint8_t)sys_time!=last){EN_HALF=40;t_half++;}else if(EN_HALF)EN_HALF--;
#endif
}
int8_t r_c[9],r_s[9];
void bcopy(uint8_t b,const uint8_t*s,uint8_t*d,uint8_t n){SWITCH_ROM(b);while(n--)*d++=*s++;GO1();}
const uint8_t*path6;
void path_fetch(void){ Enemy*e=en; uint8_t i; SWITCH_ROM(PATHS_B);
  for(i=0;i<NE;i++,e++)if(e->on){
#ifndef CGB
    if(EN_HALF&&!((i^frame)&1))continue;
#endif
    if(!e->path)continue;
    if(e->gnd){ const uint8_t*p; uint8_t a=e->ga+spd; int8_t s;   /* targets come closer exactly as fast as the floor does */
#ifndef CGB
      if(EN_HALF)a+=spd;
#endif
      if(e->t&0x8000){e->t++;continue;}
      p=e->path; s=0; while(a>=16){a-=16;p+=3;if(*p==127){s=127;break;}} e->ga=a; e->path=p; if(s){e->px=127;continue;}
      e->px=mul6(e->ln,*p++); e->py=*p++; e->fl=*p|(e->gnd&8); e->t++; continue; }
    if(!(e->t&0x8000)){const uint8_t*p=e->path;e->px=*p++;e->py=*p++;e->fl=*p++;
      if(e->px!=127){
#ifndef CGB
        if(EN_HALF&&*p!=127)p+=3;
#endif
        e->path=p; if(e->boss&&*p==127)e->path=path6;}}
#ifndef CGB
    if(EN_HALF){e->t++; if(!e->t){e->t=0;continue;}}
#endif
    e->t++; } }
void main(void){
  plat_init(); GO1();
  { uint8_t i; for(i=0;i<9;i++){r_c[i]=rot_c[i];r_s[i]=rot_s[i];} }
  for(;;){
    flow_title();                                  /* sets demo and the first sector */
    for(;;){
      load_stage();
      while(cleared<150&&over!=255&&demo!=2&&!(demo&&t_frames>2400))game_frame();
      if(demo)break;
      if(over){ if(lives)lives--; else { game_over(); if(!lives)break; } hull=4; continue; }
      hull=4; retry=0; ++stage; if(stage==3||stage==6)mission(2); if(stage==4||stage==8)mission(3); retry=0; if(stage==8){ending();break;}
    }
  }
}

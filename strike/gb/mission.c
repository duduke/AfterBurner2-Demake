/* Large aircraft and the two stages between sectors: air refueling and the carrier landing. Bank 1, once per frame from late().
 * The big sprite is added behind everything draw() has already listed, so guns, missiles and blasts always show on top. */
#pragma bank 1
#include "game.h"
#ifdef CGB
#define PARTS 4
#define TOP obn
#define A_BIG 3
#define A_HIT 5
#define A_DOT 7
#define XB(id) ((id)&64?8:0)
#define STEP 1
#else
#define PARTS 3
#define TOP (ol>>2)
#define A_BIG 0
#define A_HIT 0x10
#define A_DOT 0
#define XB(id) 0
#define STEP 2
#endif
enum{LUN,BEAR=2,SWAN};
void puts_at(uint8_t p,const char*s); void say(const char*s);
static uint8_t which,size,dead,dying,done,left,linked,fuel,k5; static uint16_t mt; static int8_t bx,by,hx,hy_; static uint8_t dx_,dy_; static const char*word; static uint8_t osize; static int8_t pofs[8]; static uint8_t hpmax,atk,esc,hitf;
uint8_t*o_; static uint8_t no;
/* where each boss can be hurt, from its centre at full size */
static const int8_t part[4][8]={{-11,-12,11,-12,0,6,0,-9},{-13,1,13,1,0,4,0,-6},{-14,-3,14,-3,0,8,0,-6},{-8,9,8,9,0,-4,0,4}};
static const int8_t part4[4][8]={{-15,-12,15,-12,-6,-12,6,-12},{-21,1,21,1,-12,1,12,1},{-20,-2,20,-2,-10,-4,10,-4},{-7,9,7,9,-20,3,20,3}};
static const char*const bname[4]={"SEA MONSTER","IRON MULE","THE BEAR","WHITE SWAN"};
static int8_t sn(uint8_t a){return sint[a];}
static void ob(uint8_t x,uint8_t y,uint8_t id,uint8_t at){ if(no>39)return; *o_++=y+8;*o_++=x+4;*o_++=(uint8_t)(id<<1)&(XB(255)?0x7f:0xff);*o_++=at|XB(id);no++; }
/* pairs of mirrored columns, 60 cycles a pair: q_x and q_r walk towards each other, or apart when the steps are negative */
uint8_t q_y,q_x,q_r,q_t,q_a,q_n,q_s,q_u;
static void pairs(void) NAKED {
__asm
	ld	hl,#_q_x
	ld	a,(hl+)
	ld	c,a
	ld	a,(hl+)
	ld	e,a
	ld	d,(hl)
	ld	a,(_q_n)
	ld	b,a
	ld	hl,#_o_
	ld	a,(hl+)
	ld	h,(hl)
	ld	l,a
1$:	ld	a,(_q_y)
	ld	(hl+),a
	ld	a,c
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	ld	a,(_q_a)
	ld	(hl+),a
	ld	a,(_q_y)
	ld	(hl+),a
	ld	a,e
	ld	(hl+),a
	ld	a,d
	ld	(hl+),a
	ld	a,(_q_a)
	or	#0x20
	ld	(hl+),a
	ld	a,(_q_u)
	add	a,d
	ld	d,a
	ld	a,(_q_s)
	add	a,c
	ld	c,a
	ld	a,(_q_s)
	cpl
	inc	a
	add	a,e
	ld	e,a
	dec	b
	jr	nz,1$
	ld	a,l
	ld	(_o_),a
	ld	a,h
	ld	(_o_+1),a
	ret
__endasm;
}
/* symmetrical picture, columns taken from the outside in or the other way round: ten objects a line is all there is */
static void bigput(uint8_t x,uint8_t y,uint8_t id,uint8_t hc,uint8_t rows,uint8_t at,uint8_t in){
  uint8_t t=(uint8_t)((ID_EN+id)<<1),w=hc<<3,h=hc<<1; while(rows&&no+h*rows>40)rows--; if(!rows)return;
  q_y=y+16-(rows<<3); q_a=at; q_n=hc;
  if(in){t+=h-2;q_s=(uint8_t)-8;q_u=(uint8_t)-2;}else{q_s=8;q_u=2;}
  for(;rows;rows--){ q_t=t; if(in){q_x=x;q_r=x+8;}else{q_x=x+8-w;q_r=x+w;} pairs(); t+=h; q_y+=16; no+=h; }
}
static const uint8_t f0[4]={0,1,3,9},hc[4]={1,2,3,4},hr[4]={1,1,2,2};
static const uint8_t cf[4]={0,1,5,14},cr[4]={1,2,3,3};
static uint8_t clampx(int16_t v){return v<4?4:v>156?156:(uint8_t)v;}
void mission_draw(void){
  uint8_t i,x,y,at=A_BIG; no=TOP; o_=(uint8_t*)shadow_OAM+(no<<2);
  place(bx+((int8_t)(80-plx)>>2),by); x=qx;y=qy;
  if(gmode==1){ if(qv&&size!=255){
      if(hitf)at=A_HIT;
      i=frame&3; if(i<PARTS&&(dead&(1<<i))){const int8_t*p=(PARTS==4?part4:part)[which]+(i<<1);ob(x+p[0],y+p[1]-(((frame>>1)+(i<<2))&7),(frame&4)?ID_SMK0:ID_TRC,(frame&4)?A_DOT:A_HIT);}
      bigput(x,y,f0[size],hc[size],hr[size],at,frame&1); } }
  else if(gmode==2){
    if(mt>90){ dx_=x+hx; dy_=y+hy_; if(linked){dx_+=((int8_t)(plx-dx_)>>2)*3;dy_+=((int8_t)(ply-20-dy_)>>2)*3;}
      ob(dx_-4,dy_,ID_EN+17,A_BIG);ob(dx_+4,dy_,ID_EN+17,A_BIG|S_FLIPX);
      { int8_t ex=(int8_t)(dx_-x)>>2,ey=(int8_t)(dy_-y-8)>>2; uint8_t u=x,v=y+9; for(i=0;i<4;i++){ob(u,v,ID_EN+18,A_BIG);u+=ex;v+=ey;} } }
    if(qv)bigput(x,y,f0[size],hc[size],hr[size],A_BIG,frame&1); }
  else { /* the ship hangs from the horizon; its left edge column carries the approach light */
    if(!done||done<3){ int8_t e=(int8_t)(dy_-ply)>>1; e=e>17?17:e<-17?-17:e; ob(9,70-e,ID_TRC,A_DOT); ob(4,70,ID_EN+29,A_BIG);if(size<3)ob(14,70,ID_EN+29,A_BIG); }
    i=size; y=hy+3+(cr[i]<<3); dx_=x; if(i==2)ob(x+20,hy+9,ID_EN+26,A_BIG); if(i==3){ob(x+27,hy+3,ID_EN+27,A_BIG);ob(x+27,hy+19,ID_EN+28,A_BIG);}
    bigput(x,y,cf[i],i==0?1:i==1?2:i==2?3:4,cr[i],A_BIG,frame&1); }
  _shadow_OAM_base=(uint8_t)((uint16_t)shadow_OAM>>8);
}
static void bar(uint8_t p,uint8_t v,uint8_t n){uint8_t i;for(i=0;i<n;i++)hud[p+i]=i<v?42:38;}
void efire(uint8_t x,uint8_t y){ uint8_t j; EShot*s=es; for(j=0;j<3;j++,s++)if(!s->on){s->on=1;s->t=0;s->x0=(int8_t)(x-80);s->y0=(int8_t)(y-hy);s->sx=x;s->sy=y;s->tx=plx;s->ty=ply;fe=1;SFX(SFX_FIRE);return;} }
void boss_start(uint8_t kind){
  uint8_t i; Enemy*e; gmode=1; which=kind-10; size=0; dead=dying=atk=esc=0; osize=255; mt=0; bx=0;by=which?-8:6; left=PARTS; say(bname[which]); SFX(SFX_BIG); hpmax=18+(stage<<1);
  for(i=0,e=en;i<PARTS;i++,e++){ memset(e,0,sizeof(Enemy)); e->on=1; e->boss=2; e->kind=kind; e->hp=hpmax; e->px=-128;
#ifndef CGB
    e->lk=255;dl[i].k=0;
#endif
    alive++; }
}
static void boss_tick(void){
  uint8_t i,a; int8_t am; Enemy*e=en; uint16_t hp=0; mt++; a=(uint8_t)mt;
#ifndef CGB
  if((frame&1)&&!dying)return;      /* the flight path is worked out every other frame */
#endif
  if(dying){ if(++dying<90){ if(!(dying&7)){boom(clampx(qx+(int8_t)((rnd()&31)-16)),qy+(rnd()&7)-4,dying&8);SFX(SFX_BOOM);shake=6;} if(!(dying&3)){by++;if(size&&dying>50&&which)by++;} return; }
    boom(clampx(qx-14),qy,1);boom(clampx(qx+14),qy+4,1);boom(qx,qy-6,1); SFX(SFX_BIG);shake=24;flash=4;add_score(50,0);say("TARGET DOWN");gmode=0;hudrows=2; return; }
  if(mt<150)size=mt<50?0:mt<90?1:mt<130?2:3;
  else size=(which==SWAN||which==BEAR)&&sn(a)<-44?2:3;
  am=which==LUN?46:which==SWAN?58:40; if(mt<128)am=mul6(am,(int8_t)(mt>>1));
  bx=mul6(am,sn(which==SWAN?a+(a>>1&0):a))+(sn((uint8_t)(mt*3))>>4);
  if(which==SWAN)bx=mul6(am,sn((uint8_t)(mt+(mt>>1))));
  by=which==LUN?15+(sn((uint8_t)(mt<<1))>>4):-16+(sn((uint8_t)(mt+(mt>>2)+90))>>(which==SWAN?2:3));
  if(mt<128&&which)by=-8-(int8_t)(mt>>4);
  /* weak spots ride on the airframe */
  if(size!=osize){ const int8_t*p=(PARTS==4?part4:part)[which]; osize=size; for(i=0;i<PARTS*2;i++)pofs[i]=size==2?p[i]-(p[i]>>2):p[i]; }
  { uint8_t bit=1,dd=0,l=0,h=0; const int8_t*p=pofs;
    for(i=PARTS;i;i--,e++,bit+=bit){ if(!e->on){dd|=bit;p+=2;continue;} l=1; if(e->flash&2)h=1;
      { uint8_t*q=(uint8_t*)&e->px; if(size<2)*q=128;else{*q++=bx+*p++;*q++=by+*p++;*q=64|1;} } }
    dead=dd;hitf=h;left=l; }
  if(!(frame&7))for(e=en,i=PARTS;i;i--,e++)if(e->on)hp+=e->hp;
  if(!left){dying=1;hudrows=1;for(i=0;i<3;i++)es[i].on=0;return;}
  if(!mesgt){ if(hudrows!=2){hudrows=2;for(i=20;i<40;i++)hud[i]=38;puts_at(20,bname[which]);} if(!(frame&7))bar(32,(uint8_t)((hp*8+hpmax*PARTS-1)/(hpmax*PARTS)),8); }
  if(mt<150||over||!qv)return;
  /* attack: what each one fires, and how often */
  atk+=STEP; if(atk>=(which==LUN?200:which==1?170:which==BEAR?150:130))atk=0; i=atk; if(!i&&!ammo)ammo=2;
  if(which==LUN){if(i==0||i==14||i==28)efire(qx+(i>>1)-7,qy-10);}
  else if(which==SWAN){if(i==0||i==12||(stage==7&&i==24))efire(qx,qy+6);}
  else if(i==0||(which==BEAR&&i==20))efire(qx,qy+4);
#ifdef CGB
  if(which==1||which==BEAR)if(i==100&&(++esc&1)&&!en[4].on&&st[1]<10)spawn(1,0,st[1],1);
#endif
}
static void refuel_tick(void){
  int8_t ex,ey; uint8_t lim; mt++; spd=28;
  if(done){ if(done<100)done++; by=-14-(done>>1); if(!mesgt)hudrows=1; if(done>=100&&!cleared)cleared=1; hy_=30-(done>>1); return; }
  size=mt<40?0:mt<80?1:mt<120?2:3;
  bx=mul6(mt<128?(int8_t)(mt>>2):34,sn((uint8_t)mt))+(sn((uint8_t)(mt*3))>>4); by=-14+(sn((uint8_t)(mt+(mt>>1)))>>4);
  if(mt<130)return;
  hx=sn((uint8_t)(mt<<1))>>(fuel>120?3:4); hy_=30+(sn((uint8_t)(mt*3))>>4);
  gx=dx_;gy=dy_+20; ex=(int8_t)(dx_-plx);ey=(int8_t)(dy_+20-ply); lim=linked?12:7;
  if(ABS8(ex)<lim&&ABS8(ey)<lim){ if(!linked){linked=1;SFX(SFX_LOCK);say("CONTACT");mesgt=40;} if(!(mt&1))fuel++; if(!(mt&31))SFX(SFX_LOCK); word="HOLD "; }
  else { if(linked){linked=0;shake=6;SFX(SFX_HIT);} word=ey>6?"DIVE ":ey<-6?"CLIMB":ex>0?"RIGHT":"LEFT "; }
  if(!mesgt){ if(hudrows!=2){uint8_t i;hudrows=2;for(i=20;i<40;i++)hud[i]=38;puts_at(20,"FUEL");} bar(25,fuel>>4,10); puts_at(35,word); }
  if(fuel>=160){done=1;linked=0;say("TANKS FULL");add_score(50,0);ammo+=30;if(ammo>99)ammo=99;if(lives<4)lives++;SFX(SFX_START);music_play(MUS_CLEAR);}
  else if(mt>2400){done=1;linked=0;say("BREAK OFF");}
}
static void landing_tick(void){
  static uint16_t dist; static uint8_t tries; int8_t ex,ey; uint8_t a,b; mt++; spd=done?spd:26;
  if(mt==1){dist=640;tries=0;}
  if(done){ if(k5){spd=spd>5?spd-6:0;if(spd<2)spd=0;} if(done<90)done++;else if(!cleared)cleared=k5?149:1; return; }
  size=dist>430?0:dist>250?1:dist>100?2:3;
  bx=mul6(dist>127?30:(int8_t)(dist>>2),sn((uint8_t)mt))+(sn((uint8_t)(mt*3))>>4);            /* sway: settles as the ship gets close */
  dy_=86+(sn((uint8_t)(mt+(mt>>2)))>>(dist>127?2:3));                                          /* the glide path, as a height on screen */
  gx=dx_;gy=dy_; ex=(int8_t)(dx_-plx);ey=(int8_t)(dy_-ply); a=ABS8(ex);b=ABS8(ey);
  if(!mesgt){ if(hudrows!=2){uint8_t i;hudrows=2;for(i=20;i<40;i++)hud[i]=38;puts_at(20,"DECK");} bar(25,(uint8_t)(dist>>6),10); puts_at(35,ey>8?"HIGH ":ey<-8?"LOW  ":ex>8?"RIGHT":ex<-8?"LEFT ":"BALL "); }
  if(mt>60&&--dist==0){
    if(a<14&&b<13){ done=1; a+=b; k5=a<8?3:a<16?2:1; shake=20;flash=3;SFX(SFX_BIG);music_play(MUS_CLEAR);say(k5==3?"3 WIRE. PERFECT":k5==2?"2 WIRE. GOOD":"TRAPPED"); add_score(k5==3?100:k5==2?60:30,0); if(k5>1&&lives<4)lives++; }
    else if(!tries){tries=1;dist=460;say("BOLTER. GO AROUND");SFX(SFX_WARN);shake=8;}
    else{done=1;k5=0;say("DIVERTED");} }
}
void mission_tick(void){ if(gmode==1)boss_tick();else if(gmode==2)refuel_tick();else landing_tick(); }
void mission(uint8_t m){
  uint8_t keep=stage,b=bot; gmode=m; stage=m==2?6:0; mt=0;done=linked=fuel=k5=size=0;bx=0;by=m==2?-14:0;hx=0;hy_=30; if(b)bot&=3; load_stage(); bot=b;
  while(cleared<150)game_frame();
  gmode=0; stage=keep; if(m==3&&k5)deck_screen(k5==3?"PERFECT":k5==2?"GOOD TRAP":"TRAPPED");
}

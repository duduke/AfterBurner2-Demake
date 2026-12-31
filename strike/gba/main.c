/* REDLINE STRIKE - Game Boy Advance version.
 *
 * How the picture is made, every frame, at 60 fps:
 *  - the ground and sky are drawn in software into a mode 4 page as if the jet flew level (each row is one
 *    constant-depth texture span, so the inner loop is four loads per word), then the LCD hardware rotates and
 *    stretches that page. That gives a true tilting horizon, including full 360 degree barrel rolls.
 *  - everything else is a hardware-scaled sprite. All scenery shares the camera's rotation, so one matrix per
 *    scale step is enough and the 32 matrices never run out.
 *  - music is 31.5 kHz PCM fed straight from ROM by DMA; effects are mixed at 15.8 kHz on the second channel. */
#include "gba.h"
#include "assets.h"
#define ABS(x) ((x)<0?-(x):(x))
#define MAX(a,b) ((a)>(b)?(a):(b))
#define MIN(a,b) ((a)<(b)?(a):(b))
#define CLAMP(x,a,b) ((x)<(a)?(a):(x)>(b)?(b):(x))
#define N(a) (int)(sizeof(a)/sizeof(*a))
typedef struct{u16 a0,a1,a2;s16 m;}Obj;

void span7(u8*,const u8*,u32,u32,u32,int)__attribute__((long_call));void span7h(u8*,const u8*,u32,u32,u32,int)__attribute__((long_call));
void span6(u8*,const u8*,u32,u32,u32,int)__attribute__((long_call));void span5(u8*,const u8*,u32,u32,u32,int)__attribute__((long_call));
void span4(u8*,const u8*,u32,u32,u32,int)__attribute__((long_call));void span8(u8*,const u8*,u32,u32,u32,int)__attribute__((long_call));
void span8h(u8*,const u8*,u32,u32,u32,int)__attribute__((long_call));void fill32(u8*,u32,int)__attribute__((long_call));
extern void isr(void);
__attribute__((used)) const char savetype[]="SRAM_V113";

/* ---- telemetry read by tools/bench.py ---- */
volatile struct{u32 vbl,frames,late,busy,busymax,state,stage,kills,score,hull,sprites,objmax,tdraw,hist[8],bot;}T;   /* bot: tools/bench.py pokes 1 (fly) or 3 (fly, never hurt) */

/* ================= audio ================= */
#define SPF 264
static s8 mixbuf[2][SPF]; static volatile int mcur;
static struct{const s8*p;u32 pos,len,step;int vol;}ch[4];
static const s8*mus;static u32 muspos,muslen,musloop,musspf;static int musonce,musseat,engvol,engstep=256;
/* music directory: converter/core.js finds it by its tag and may repoint every slot, so keep the two in step (layout in converter/README.md).
 * spf = samples per frame; it must divide 280896 (the cycles in a frame) so that songs stay locked to VBlank. volatile: never fold it into the code. */
typedef struct{const s8*p;u32 len,loop;u16 spf,once;}Song; extern const u8 __music[];
static const volatile struct{char tag[8];u8 kind,slots;u16 size;const u8*pool;u32 spare;Song s[13];}music_dir={{'R','S','M','U','S','I','C','1'},0,13,sizeof(Song),__music,0,{
#define S(n,once) {m_##n,m_##n##_len,0,528,once}
  S(title,0),S(redline,0),S(nightglass,0),S(redline,0),S(nightglass,0),S(redline,0),S(nightglass,0),S(redline,0),S(nightglass,0),S(berkut,0),S(clear,1),S(over,1),S(title,0)}};
#undef S
enum{M_TITLE,M_SECTOR,M_BOSS=9,M_CLEAR,M_OVER,M_ENDING};
static const s8 silence[1056]={0};
static void music(int s){R16(0x208)=0;{const volatile Song*q=&music_dir.s[s];mus=q->p;muslen=q->len;musloop=q->loop;musspf=q->spf;musonce=q->once;}muspos=0;musseat=1;R16(0x208)=1;}
#define SFX(c,n,v) sfx(c,a_sfx_##n,a_sfx_##n##_len,v)
static void sfx(int c,const s8*p,u32 len,int vol){R16(0x208)=0;ch[c].p=p;ch[c].pos=0;ch[c].len=len<<8;ch[c].step=256;ch[c].vol=vol;R16(0x208)=1;}
IWRAM void vblank(void){
  T.vbl++;
  /* music: exactly musspf samples pass per frame, so the DMA pointer can be re-seated on the loop point */
  if(mus&&musseat){musseat=0;R16(0xc6)=0;R16(0x100)=65536-280896/musspf;R32(0xbc)=(u32)mus+muspos;R16(0xc6)=0xb640;}
  if(mus){muspos+=musspf;if(muspos>=muslen){muspos=musloop;musseat=1;if(musonce){mus=0;R16(0xc6)=0;R32(0xbc)=(u32)silence;}}}
  /* effects: two half buffers, DMA restarted every second frame */
  if(mcur==0){R16(0xd2)=0;R32(0xc8)=(u32)mixbuf[0];R16(0xd2)=0xb640;}
  s8*o=mixbuf[mcur^1];mcur^=1;
  static s32 acc[SPF];
  const s8*e=a_sfx_engine;static u32 ep;int v=engvol,st=engstep;u32 p=ep,el=a_sfx_engine_len<<8;
  for(int i=0;i<SPF;i++){acc[i]=e[p>>8]*v;p+=st;if(p>=el)p-=el;}ep=p;
  for(int c=0;c<4;c++)if(ch[c].p){const s8*s=ch[c].p;p=ch[c].pos;v=ch[c].vol;st=ch[c].step;el=ch[c].len;int n=(el-p+st-1)/st;if(n>SPF)n=SPF;
    s32*a=acc;for(int i=n;i>0;i--){*a+++=s[p>>8]*v;p+=st;}ch[c].pos=p;if(p>=el)ch[c].p=0;}
  for(int i=0;i<SPF;i++){int x=acc[i]>>8;if(x>127)x=127;if(x<-127)x=-127;o[i]=x;}
}
static void audio_init(void){
  R16(0x84)=0x80;R16(0x80)=0;
  /* A: timer 0, both sides, 100%; B: timer 1, both sides, 100% */
  R16(0x82)=0x0004|0x0008|0x0300|0x0800|0x3000|0x4000|0x8000;
  R32(0xc0)=0x040000a0;R32(0xcc)=0x040000a4;
  R16(0x100)=65536-532;R16(0x104)=65536-1064;
  T.vbl=0;R16(4)=8;*(vu32*)0x03007ffc=(u32)isr;R16(0x200)=1;
  while(R16(6)!=159);while(R16(6)!=160);R16(0x102)=0x80;R16(0x106)=0x80;R16(0x208)=1;
}

/* ================= maths ================= */
static const s16*const SIN=(const s16*)a_sin;
#define sn(a) (SIN[(a)&1023])
#define cs(a) (SIN[((a)+256)&1023])
EWRAM static u32 rec[2600];          /* 2^18/i */
static u32 seed=0x1234567;static int rnd(int n){seed=seed*1664525+1013904223;return (int)(((seed>>16)*(u32)n)>>16);}

/* ================= world renderer ================= */
static u8 tex[128*128+64*64+32*32+16*16];
EWRAM static u8 sky[2][48*256+4];
static int F=200,H=40*4,hor=-8*16,theta,kx,ky,ikx,iky;   /* focal px, camera height*4, horizon px*16, world tilt */
static u32 camx,camz,skyx;                                /* 24.8 world units */
static u16*page;static int heavy;
IWRAM static void draw_world(u8*dst){
  u32 hf=(H*F)>>2; int invf=131072/F; u32 cu=camx<<17; int full=(ikx==256)&&(iky==256);
  int yy=-80*iky,hz=heavy?9*16:full?34*16:20*16; /* rows nearer than this are drawn at half width; heavy frames trade that for speed */ const u8*t0=tex;
  for(int y=0;y<160;y++,yy+=iky,dst+=240){
    int d=(yy>>4)-hor;
    if(d<=12){
      if(d>-16){fill32(dst,0x78787878,60);continue;}
      int up=(-d-16)>>4;
      if(up<48){
        const u8*r=sky[0]+(up<<8);
        if(full){u32 o=(skyx-120)&255;const u8*q=(o&1)?sky[1]+(up<<8)+o-1:r+o;int n=256-(o&~1);if(n>240)n=240;
          R32(0xd4)=(u32)q;R32(0xd8)=(u32)dst;R32(0xdc)=0x80000000|(n>>1);
          if(n<240){R32(0xd4)=(u32)((o&1)?sky[1]+(up<<8):r);R32(0xd8)=(u32)(dst+n);R32(0xdc)=0x80000000|((240-n)>>1);}
        }else{u32 du=ikx<<16;span8h(dst,r,(skyx<<24)-du*120,du*2,0,60);}
      }else{int g=(up-48)*171>>9;if(g>31)g=31;g+=224;g|=g<<8;g|=g<<16;fill32(dst,g,60);}
    }else{
      u32 z8=(hf*rec[d>>2])>>8; u32 du=((z8*invf)>>8)*ikx; int z=z8>>8; u32 v=(z+(camz>>8))&127;
      int fg=(z-170)>>7;if(fg<0)fg=0;if(fg>7)fg=7;u32 fog=fg<<4;fog|=fog<<8;fog|=fog<<16;u32 u=cu-du*120;
      if(d>hz)span7h(dst,t0+(v<<7),u,du*2,fog,60);
      else if(du<(48u<<20))span7(dst,t0+(v<<7),u,du,fog,60);
      else if(du<(96u<<20))span6(dst,t0+16384+((v>>1)<<6),u,du,fog,60);
      else if(du<(192u<<20))span5(dst,t0+20480+((v>>2)<<5),u,du,fog,60);
      else span4(dst,t0+21504+((v>>3)<<4),u,du,fog,60);
    }
  }
}

/* ================= sprites ================= */
static Obj oam[128];static int no;
enum{T_PL=512,T_EN=576,T_ENS=704,T_BOOM=736,T_PROP=816,T_S1=848,T_S2=864,T_RET=880,T_LOCK=896,T_MIS=900,T_EMIS=904,T_SMK=908,T_TRC=916,T_FONT=920,
     I_HULL=T_FONT+43-1+0,T_SUN=968,T_RING=984,T_STREAK=988};
enum{P_PL=0,P_E0=1,P_FIRE=3,P_HUD=4,P_MIS=5,P_PR=6,P_WHITE=9,P_SUN=10,P_MOON=11};
#define LV 20
static u16 levscale[LV];static s16 levinv[LV];static u8 levof[320];
static void mati(int i,int c0,int s0,int inv){int c=(c0*inv)>>14,s=(s0*inv)>>14;oam[i*4].m=c;oam[i*4+1].m=s;oam[i*4+2].m=-s;oam[i*4+3].m=c;}
static void mat(int i,int ang,int s8){mati(i,cs(ang),sn(ang),s8<8?8192:65536/s8);}
typedef struct{s16 x,y;u16 a0,a1,a2;u8 next;}Cmd;
static Cmd cmd[90];static int nc;static u8 bucket[128];
static int sx,sy,sc; /* last projection */
static int ct,st_;
static inline void rotpt(int xr,int yr){sx=120+((ct*xr-st_*yr)>>14);sy=80+((st_*xr+ct*yr)>>14);}
/* x,y in units*16, z in units */
IWRAM static int proj(int x,int y,int z){
  if(z<12||z>1800)return 0;
  sc=(F*rec[z>>1])>>11;             /* px per unit, 8.8 */
  int xr=(x*sc)>>12,yr=(hor>>4)-((y*sc)>>12);
  if(xr>190||xr<-190||yr>190||yr<-190)return 0;
  sx=120+((ct*xr-st_*yr)>>14);sy=80+((st_*xr+ct*yr)>>14);return 1;
}
/* shape: OBJ shape/size bits already in a0/a1 position; w,h texture size; mx matrix; dbl double-size */
static void put(int z,int w,int h,int a0,int a1,int a2,int mx,int dbl){
  if(nc>=N(cmd))return;
  int hw=w>>1,hh=h>>1;if(dbl){hw=w;hh=h;a0|=0x300;}else a0|=0x100;
  int x=sx-hw,y=sy-hh;if(x>=240||y>=160||x<=-2*hw||y<=-2*hh)return;
  Cmd*c=&cmd[nc];c->a0=a0|(y&255);c->a1=a1|(x&511)|(mx<<9);c->a2=a2|0x400;int b=z>>4;if(b>127)b=127;c->next=bucket[b];bucket[b]=++nc;
}
static int level(int s8){return s8>=2560?LV-1:s8<256?levof[s8>>2]:levof[64+(s8>>3)>319?319:64+(s8>>3)];}
#define SQ32 0x8000
#define SQ16 0x4000
static void hudspr(int x,int y,int t,int pal){if(no>=128)return;Obj*o=&oam[no++];o->a0=y&255;o->a1=x&511;o->a2=t|pal<<12;}
static int chr(int c){return c>='0'&&c<='9'?c-'0':c>='A'&&c<='Z'?c-'A'+10:c=='-'?36:c=='.'?37:c=='!'?38:c==':'?39:c=='/'?40:c=='+'?41:-1;}
static void text(int x,int y,const char*s){for(;*s;s++,x+=7){int g=chr(*s);if(g>=0)hudspr(x,y,T_FONT+g,P_HUD);}}
static void num(int x,int y,u32 v,int d){char b[12];b[d]=0;while(d--){b[d]='0'+v%10;v/=10;}text(x,y,b);}
/* double-size banner text through matrix 31 */
static void big(int x,int y,const char*s){for(;*s;s++,x+=14){int g=chr(*s);if(g>=0&&no<128){Obj*o=&oam[no++];o->a0=(y&255)|0x300;o->a1=(x&511)|(31<<9);o->a2=(T_FONT+g)|P_HUD<<12;}}}
static int len(const char*s){int n=0;while(s[n])n++;return n;}
static void bigc(int y,const char*s){big(120-len(s)*7,y,s);}
static void textc(int y,const char*s){text(120-len(s)*7/2,y,s);}

/* ================= game state ================= */
/* x,y,z units*16. gnd: 1 ground target, 2 its wreck. boss: 1 ace, 2 large aircraft (shot down part by part), 3 tanker. part: 1+index of the aircraft this
 * engine or launcher belongs to; parts are the things that can be locked and hit, the aircraft itself cannot */
typedef struct{s32 x,y,z,bx,by;s16 t,ang,hp,hold;u8 on,type,pat,view,lock,mis,flash,fired,boss,side,gnd,kind,part;}Enemy;
typedef struct{s32 x,y,z;s16 t;u8 on,tgt;s16 vx,vy;}Shot;   /* incoming with tgt 1 = unguided gunfire */
typedef struct{s16 x,y,z;u8 t,k;}Fx;
typedef struct{s16 x,z,y;u8 k,ob;}Prop;
static Enemy en[11];static Shot pm[4],em[7];static Fx fx[26];static int fxn;EWRAM static Prop pr[30];static struct{s16 x,y,dx,dy;u8 t;}tr[6];
static int ox,oy,vx,vy,bank,pitchs,turn,roll,rolldir,spd,heat,burnlock,hull,lives,inv,ammo,score,hiscore,chain,chaint,kills,stage,wave,wt,left,shake,rx,ry,locks,warn,demo,frame,alive,bannert,flashw;
static int dead,droll;static u8 doom,gone;static struct{s16 x,y,z,vx,vy,a,w;}bit[4];EWRAM static u8 bitpic[2048];   /* losing the jet: see falling() */
static int rollcd;static const char*banner,*textline;static u16 keys,prev,hit;
static int shock,shocky,slalom,slalomn,obk,six,sixok,sixcool,storm;   /* set pieces: see set_pieces() */
typedef struct{s32 x,y,z;s16 vx,vy,t,ang;u8 on,type,view;}Wreck;static Wreck wk[2];static int tapt[2];static const u8*th;static u16 propcfg[8];static int prophh[3],propinv[3];static u8 st[2];   /* what sprite slots A and B hold */
static const char*const names[8]={"OPEN WATER","DUST DEVIL","GREENLINE","NEON GRID","WHITEOUT","FIRE RIDGE","ABOVE IT ALL","BLACK GATE"};
/* everything that can sit in a sprite slot. 0-9 fighters and medium aircraft, 10-14 large aircraft (left half only), 15-17 ground sets */
enum{MIG21,MIG29,SU27,SU47,MIG23,MIG31,SU25,SU57,AN26,TU22,LUN,IL76,TU95,TU160,KC135,GDESERT,GICE,GBASE,NONE=255};
static const u16 pts[15]={100,150,200,500,120,220,160,300,250,400,0,0,0,0,0};
static const u8 ehp[15]={2,3,4,6,2,4,4,5,7,9};
static const u8*const etiles[18]={a_en_mig21,a_en_mig29,a_en_su27,a_en_su47,a_en_mig23,a_en_mig31,a_en_su25,a_en_su57,a_en_an26,a_en_tu22m,a_big_lun,a_big_il76,a_big_tu95,a_big_tu160,a_big_kc135,a_gnd_desert,a_gnd_ice,a_gnd_base};
static const u16 espan[15]={16*16,23*16,28*16,34*16,26*16,28*16,28*16,30*16,44*16,50*16,72*16,78*16,78*16,84*16,60*16};  /* drawn larger than life so they read at range */
static int linked,mission,fuel,mt,mx_,my_,altb;static u8 grun,gtot,ghit;static s16 gnext;   /* mission: 0 combat, 1 refuel, 2 landing */

static void addfx(int x,int y,int z,int k){Fx*f=&fx[fxn];fxn=(fxn+1)%N(fx);f->x=x;f->y=y;f->z=z>>4;f->t=1;f->k=k;}
static void load_theme(int s){
  th=a_themes+s*(a_themes_len/8);const u8*p=th;dma3w(p,tex,sizeof(tex)/4);p+=sizeof(tex);
  dma3w(p,sky[0],48*64);for(int i=0;i<48*256;i++)sky[1][i]=p[(i&~255)|((i+1)&255)];p+=48*256;
  dma3(p,(void*)(0x06010000+T_PROP*32),1024);p+=2048;
  dma3(p,(void*)0x05000000,256);p+=512;dma3(p,(void*)(0x05000200+P_PR*32),48);p+=96;dma3(p,propcfg,8);for(int i=0;i<3;i++){int c=propcfg[i*2],w=propcfg[i*2+1];prophh[i]=((w&255)*2048)/c;propinv[i]=(1<<20)/c;}
  st[0]=st[1]=NONE;
}
static void load_slot(int i,int t){
  const u8*e=etiles[t];u8*v=(u8*)0x06010000+(T_EN+i*64)*32,*m=(u8*)0x06010000+(T_ENS+i*16)*32;st[i]=t;
  dma3(a_objpal+32*(t+4),(void*)(0x05000200+32*(P_E0+i)),16);
  if(t<LUN){dma3(e,v,512);dma3(e+1024,m,128);dma3(e+1280,v+1024,512);dma3(e+2304,m+256,128);}
  else{dma3(e,v,1024);if(t>=KC135)dma3(e+2048,m,t==KC135?272:256);}
}
static void gfx_init(void){
  u8*v=(u8*)0x06010000;
#define UP(t,a) dma3(a,v+(t)*32,a##_len/2)
  UP(T_BOOM,a_boom);UP(T_RET,a_reticle);UP(T_LOCK,a_lock);UP(T_MIS,a_missile);UP(T_SMK,a_smoke);UP(T_FONT,a_font);UP(T_SUN,a_glow);
  dma3(a_objpal,(void*)0x05000200,16);dma3(a_objpal+32,(void*)(0x05000200+32*P_FIRE),16);dma3(a_objpal+2*32,(void*)(0x05000200+32*P_HUD),16);dma3(a_objpal+3*32,(void*)(0x05000200+32*P_MIS),16);
  for(int i=1;i<16;i++)PAL[256+P_WHITE*16+i]=0x7fff;
  {static const u16 sun[8]={0,0x0422,0x0865,0x10c9,0x1d50,0x3218,0x4b3e,0x7fff},moon[8]={0,0x0c21,0x1462,0x20c4,0x3167,0x4a4e,0x6b5a,0x7fff};   /* added to the picture, so they start faint */
   for(int i=0;i<8;i++){PAL[256+P_SUN*16+i]=sun[i];PAL[256+P_MOON*16+i]=moon[i];}}
}
static int bright; /* -16 black .. 16 white */
static void set_bright(void){R16(0x52)=0x100c;if(bright>0){R16(0x50)=0x24bf;R16(0x54)=bright;}else if(bright<0){R16(0x50)=0x24ff;R16(0x54)=-bright;}else R16(0x50)=0x2400;}

/* ---- per-line distortion: HBlank DMA re-seats the affine origin on every line, so blasts send a shock ring through
 * the whole picture and hot sectors shimmer. Only runs while something is distorting. ---- */
EWRAM static s32 ltab[2][322];static int lcur,lon,lx0,ly0;
IWRAM static void warp(s32*t,int bx,int by,int pa,int pb,int pc,int pd,int haze,int fr){
  int r=shock*7,amp=shock?(30-shock):0;const s16*sine=(const s16*)a_sin;
  for(int y=0;y<160;y+=2){int d=0;
    if(shock){int q=(y>shocky?y-shocky:shocky-y)-r;if(q>-28&&q<28)d=(sine[((q+28)*18)&1023]*amp)>>10;}      /* 1/64 px */
    if(haze)d+=sine[((y*37)+fr*23)&1023]>>8;
    int ex=(pa*d)>>6,ey=(pc*d)>>6;t[0]=bx+ex;t[1]=by+ey;bx+=pb;by+=pd;t[2]=bx+ex;t[3]=by+ey;bx+=pb;by+=pd;t+=4;}
}
/* ================= frame end: wait for VBlank, flip, push sprites ================= */
static const u8*plframe=a_player;static int bgpa,bgpb,bgpc,bgpd,bgx,bgy;static u32 lastv;
static void wait_flip(int world){
  u32 v=R16(6);u32 lines=(T.vbl-lastv)*228+((v+228-160)%228);T.busy=lines;if(lines>T.busymax)T.busymax=lines;if(world)T.hist[lines>279?7:lines/40]++;
  if(T.vbl!=lastv)T.late++;
  T.sprites=no;if((u32)no>T.objmax)T.objmax=no;
  while(T.vbl==lastv);lastv=T.vbl;
  if(world){R16(0)=R16(0)^0x10;page=(u16*)((u32)page^0xa000);
    R16(0x20)=bgpa;R16(0x22)=bgpb;R16(0x24)=bgpc;R16(0x26)=bgpd;R16(0xba)=0;
    if(lon){s32*t=ltab[lcur];R32(0x28)=t[0];R32(0x2c)=t[1];R32(0xb0)=(u32)(t+2);R32(0xb4)=0x04000028;R32(0xb8)=0xa6600002;}
    else{R32(0x28)=bgx;R32(0x2c)=bgy;}}
  else{R16(0xba)=0;if(lon){R32(0x28)=bgx;R32(0x2c)=bgy;}}
  for(int i=no;i<128;i++)oam[i].a0=0x200;
  dma3w(oam,(void*)0x07000000,256);
  if(world)dma3(plframe,(void*)(0x06010000+T_PL*32),1024);
  set_bright();T.frames++;
}
static void readkeys(void){prev=keys;keys=~R16(0x130)&1023;hit=keys&~prev;}

/* ================= waves ================= */
enum{HEAD,OVER,CROSS,SPLIT,HELIX,DIVE,BOSS};
enum{GROUND=8,HEAVY};
/* per stage: pattern, count, type. GROUND: count targets go by; HEAVY: count 1, a large aircraft as sector boss */
#define END 255
static const u8 plan[8][40]={
 {HEAD,3,MIG21,OVER,2,MIG23,SPLIT,4,MIG21,CROSS,3,MIG23,OVER,3,MIG21,HEAD,5,MIG23,DIVE,3,MIG21,HEAVY,1,LUN,END},
 {OVER,3,SU25,GROUND,16,GDESERT,SPLIT,4,SU25,CROSS,4,MIG23,GROUND,20,GDESERT,HEAD,5,SU25,HELIX,4,MIG23,HEAVY,1,IL76,END},
 {SPLIT,4,MIG29,HELIX,4,MIG23,CROSS,3,AN26,OVER,4,MIG29,HEAD,6,MIG23,OVER,2,AN26,DIVE,4,MIG29,SPLIT,5,MIG23,HELIX,4,MIG29,END},
 {HEAD,6,MIG29,OVER,4,SU27,CROSS,5,MIG29,HELIX,4,SU27,DIVE,5,MIG29,SPLIT,6,SU27,OVER,5,MIG29,BOSS,1,SU47,END},
 {DIVE,4,MIG31,GROUND,20,GICE,OVER,5,MIG31,HEAD,6,SU25,GROUND,24,GICE,HELIX,5,MIG31,CROSS,3,TU22,SPLIT,6,MIG31,OVER,3,TU22,END},
 {HELIX,5,SU27,CROSS,6,MIG31,OVER,5,SU27,DIVE,5,MIG31,HEAD,6,SU27,SPLIT,6,MIG31,OVER,6,SU27,HELIX,6,MIG31,HEAVY,1,TU95,END},
 {OVER,6,SU57,HEAD,6,SU27,OVER,3,TU22,DIVE,6,SU57,HELIX,6,SU27,CROSS,4,TU22,SPLIT,6,SU57,OVER,6,SU27,HELIX,6,SU57,END},
 {SPLIT,6,SU57,GROUND,24,GBASE,OVER,6,SU57,HELIX,6,SU27,GROUND,28,GBASE,CROSS,6,SU57,HEAD,6,SU27,HEAVY,1,TU160,BOSS,2,SU47,END}};
static int slot_users(int i){int n=0;for(int k=0;k<N(en);k++)if(en[k].on&&en[k].type==i)n++;for(int k=0;k<N(wk);k++)if(wk[k].on&&wk[k].type==i)n++;return n;}
/* find or load a slot for this type; -1 while both are still in use. Large aircraft and ground sets always go in B */
static int slot_for(int t){
  if(t<LUN)for(int i=0;i<2;i++)if(st[i]==t)return i;
  if(t>=LUN){if(st[1]==t)return 1;if(slot_users(1))return -1;load_slot(1,t);return 1;}
  for(int i=0;i<2;i++)if(!slot_users(i)){load_slot(i,t);return i;}
  return -1;
}
static Enemy*fresh(void){for(int k=0;k<N(en);k++)if(!en[k].on){en[k]=(Enemy){0};en[k].on=1;alive++;return &en[k];}return 0;}
static void spawn(int pat,int i,int n,int slot){
  Enemy*e=fresh();if(!e)return;
  e->pat=pat;e->t=-i*(pat==HEAD?26:pat==CROSS?22:pat==DIVE?30:14);e->type=slot;
  e->hp=ehp[st[slot]];e->side=i&1;int s=i&1?-1:1,k=(i+1)/2;if(st[slot]==AN26||st[slot]==TU22)k=k*3/2;
  switch(pat){
    case HEAD:e->z=1300*16;e->bx=(rnd(140)-70)*16;e->by=(rnd(60)-22)*16;e->view=1;break;
    case OVER:e->z=20*16;e->bx=s*(30+k*22)*16;e->by=(10+rnd(30))*16;break;
    case CROSS:e->z=(280+i*30)*16;e->bx=(wave&2)?-1:1;e->by=(rnd(50)-10)*16;break;
    case SPLIT:e->z=(1250+k*60)*16;e->bx=s*k*26*16;e->by=(8+k*5)*16;e->view=1;break;
    case HELIX:e->z=24*16;e->bx=i*(1024/n);e->by=12*16;break;
    case DIVE:e->z=420*16;e->bx=(rnd(200)-100)*16;e->by=190*16;e->view=1;break;
    case BOSS:e->z=20*16;e->boss=1;e->hp=26+stage*2;e->bx=(n>1?s*50:0)*16;e->by=14*16;e->side=i;break;
  }
  e->x=e->bx;e->y=e->by;
}
/* ---- large aircraft: a body that cannot be hurt and four parts that can. offsets in 1/64 of the half span ---- */
static const s8 parts[4][4][2]={{{-32,30},{32,30},{-11,2},{11,2}},{{-16,4},{16,4},{-29,2},{29,2}},{{-15,16},{15,16},{-31,8},{31,8}},{{-11,-13},{11,-13},{-19,-13},{19,-13}}};
static u8 bigk,bigi,bigphase;static s16 bigdead,bighp,bigmax;
static void spawn_heavy(int t){
  Enemy*e=fresh();if(!e)return;bigk=t-LUN;bigi=e-en;bigdead=0;bigphase=0;e->boss=2;e->pat=HEAVY;e->type=1;e->z=1100*16;e->y=e->by=(bigk?18:-24)*16;e->hp=1;bigmax=0;
  for(int i=0;i<4;i++){Enemy*p=fresh();if(!p)break;p->part=bigi+1;p->kind=i;p->type=1;p->pat=HEAVY;p->z=e->z;p->hp=26+stage*3;bigmax+=p->hp;}
}
static void fire_at(Enemy*e){
  for(int i=0;i<N(em);i++)if(!em[i].on){em[i]=(Shot){e->x,e->y,e->z,0,1,0};e->fired++;return;}
}
static void unlock(Enemy*e){if(e->lock){e->lock=0;locks--;}e->mis=0;}
static void lose(Enemy*e){if(e->lock)locks--;e->on=0;alive--;for(int i=0;i<4;i++)if(pm[i].on&&pm[i].tgt==1+(e-en))pm[i].tgt=0;}
static int span_of(const Enemy*e){return e->part?15*16:e->gnd?26*16:espan[st[e->type]];}
static void ring(Enemy*e){shock=1;shocky=80+(hor>>4)-((e->y*((F*rec[(e->z>>4)>>1])>>11))>>12);}
static void kill(Enemy*e){
  chain=chaint?(chain<8?chain+1:8):1;chaint=110;int v=e->part?800:e->gnd?120+e->kind*30:e->boss?2500:pts[st[e->type]];score+=v*chain*(spd>14*256?2:1);kills++;T.kills++;
  addfx(e->x,e->y,e->z,1);addfx(e->x+90,e->y-60,e->z+100,1);
  if(e->gnd){ /* stays behind as a burning wreck; fuel takes its neighbours with it */
    unlock(e);e->gnd=2;ghit++;alive--;ring(e);SFX(2,bigboom,150);addfx(e->x,e->y+120,e->z,1);for(int i=0;i<4;i++)if(pm[i].on&&pm[i].tgt==1+(e-en))pm[i].tgt=0;
    if(e->kind==(st[1]==GICE?1:st[1]==GBASE?2:3))for(int i=0;i<N(en);i++){Enemy*q=&en[i];if(q->on&&q->gnd==1&&ABS(q->z-e->z)<170*16&&ABS(q->x-e->x)<70*16){score+=250;addfx(q->x,q->y,q->z,1);unlock(q);q->gnd=2;ghit++;alive--;}}
    return;}
  if(e->part){SFX(2,bigboom,200);shake=14;ring(e);bigphase|=1<<e->kind;ammo=MIN(ammo+6,99);int left=0;for(int i=0;i<N(en);i++)if(en[i].on&&en[i].part&&&en[i]!=e)left++;if(!left){bigdead=1;}lose(e);return;}
  if(e->boss){for(int i=0;i<6;i++)addfx(e->x+rnd(400)-200,e->y+rnd(200)-100,e->z-rnd(300),1);SFX(2,bigboom,230);shake=24;}else SFX(2,boom,e->z<300*16?230:170);
  if(!e->boss)for(int i=0;i<N(wk);i++)if(!wk[i].on){wk[i]=(Wreck){e->x,e->y,e->z,(e->x>ox?14:-14)+rnd(16)-8,10,0,e->ang,1,e->type,e->view};break;}
  if(e->boss||e->z<420*16)ring(e);
  lose(e);
}
static int difficulty(void){return stage;}
/* ground targets ride the terrain: same forward speed and same sideways slide as the floor */
static void ground(Enemy*e,int shots){
  e->z-=spd>>4;e->x-=(turn*(spd>>5))>>11;int z=e->z>>4;
  if(e->gnd==2){if((e->t&7)==0&&z>40&&z<700)addfx(e->x+rnd(60)-30,e->y+100+rnd(60),e->z-40,(e->t&31)==0);}
  else if(z<60){unlock(e);alive--;}
  if(z<34||(e->gnd==1&&z<60)){e->on=0;for(int i=0;i<4;i++)if(pm[i].on&&pm[i].tgt==1+(e-en))pm[i].tgt=0;return;}
  if(e->gnd==1&&z>260&&z<760&&shots<2+(stage>>2)){int k=st[1]==GBASE?(e->kind==0||e->kind==3):st[1]==GICE?e->kind>1:e->kind<2;
    if(k&&!e->fired&&rnd(70-stage*4)==0)fire_at(e);}
}
static int gnd_left(void){int n=0;for(int i=0;i<N(en);i++)n+=en[i].on&&en[i].gnd==1;return n;}
static void ground_run(void){ /* feeds a strike run and sends a fighter or two through it */
  if(!grun)return;
  if(--gnext<=0){static int lane;gnext=26-stage;lane=(lane*5+3+rnd(3))%7;int n=0;for(int i=0;i<N(en);i++)n+=en[i].on;
    if(n<N(en)-1){Enemy*e=fresh();e->gnd=1;e->type=1;e->kind=rnd(4);e->hp=e->kind==3?3:2;e->z=1150*16;e->x=ox/2+(lane-3)*34*16+(rnd(12)-6)*16;gtot++;grun--;}
    if((grun&7)==4&&st[0]<=SU57&&n<N(en)-2)spawn(DIVE,0,1,0);}
}
static void gunburst(Enemy*e,int dx,int dy){for(int i=0;i<N(em);i++)if(!em[i].on){int f=(e->z-65*16)/100;if(f<8)return;em[i]=(Shot){e->x+dx,e->y+dy,e->z,0,1,1,(ox+rnd(120)-60-e->x-dx)/f,(oy+rnd(90)-45-e->y-dy)/f};return;}}
/* bosses. 0 ground-effect ship: skims the sea and throws salvos off its back; 1 airlifter: flares break locks, fighters come out of it;
 * 2 turboprop bomber: tail guns; 3 supersonic bomber: rushes in and out of range with paired missiles */
static void heavy_ai(Enemy*e){
  int t=e->t,px=e->x;Enemy*p;
  if(bigdead){bigdead++;e->y-=bigdead*(bigk?3:1);e->z+=20;e->ang+=bigk?3:1;if(bigdead%7==0){addfx(e->x+rnd(600)-300,e->y+rnd(160)-80,e->z-60,1);SFX(2,boom,220);shake=8;}
    if(bigdead>100||e->y<-(H*4)){for(int i=0;i<8;i++)addfx(e->x+rnd(700)-350,e->y+rnd(300)-100,e->z-rnd(200),1);SFX(2,bigboom,256);ring(e);flashw=8;shake=30;score+=5000;bigdead=0;lose(e);}
    return;}
  static const u8 far[4]={112,118,120,130};
  int zt=far[bigk]+((sn(t*2)*(bigk==3?95:40))>>14);if(t<150)e->z+=(zt*16-e->z)>>5;else e->z+=(zt*16-e->z)>>4;
  e->x=((sn(t*(bigk==3?5:3))*(bigk==3?1100:bigk==0?800:700))>>14)+((sn(t*7+90)*160)>>14);
  if(bigk==0)e->y=-(H*4)+(17*16)+((sn(t*9)*30)>>14);else e->y=e->by+((sn(t*(bigk==3?7:4)+200)*(bigk==3?420:200))>>14);
  int b=CLAMP((e->x-px)*3,-70,70);e->ang+=(b-e->ang)>>4;
  if(bigphase&&t%9==0){int k=rnd(4);if(bigphase>>k&1){int hs=espan[st[1]]>>1;addfx(e->x+((parts[bigk][k][0]*hs)>>6),e->y+((parts[bigk][k][1]*hs)>>6)+30,e->z-30,(t&31)<9);}}   /* dead engines burn */
  if(t<120||hull<=0)return;
  switch(bigk){
    case 0:{int q=t%210;if(q<=40&&q%20==0){for(int i=0;i<N(em);i++)if(!em[i].on){em[i]=(Shot){e->x,e->y+90,e->z,0,1,0,0,60};SFX(3,fire,230);addfx(e->x,e->y+120,e->z-30,0);break;}}}break;
    case 1:if(t%260==0){for(int i=0;i<N(en);i++)unlock(&en[i]);for(int i=0;i<4;i++)pm[i].tgt=0;for(int i=0;i<5;i++)addfx(e->x+(i-2)*110,e->y-90-(i&1)*60,e->z-40,1);SFX(3,whoosh,220);}
      if(t%330==150&&st[0]<=SU57){spawn(OVER,0,2,0);spawn(OVER,1,2,0);}
      if(t%170==60)fire_at(e);break;
    case 2:if(t%150<48&&t%8==0){gunburst(e,0,30);SFX(1,gun,200);}if(t%240==200)fire_at(e);break;
    case 3:if(t%140==0||t%140==16)fire_at(e);if(e->z<130*16&&t%10==0){gunburst(e,0,0);SFX(1,gun,160);}break;
  }
}
/* parts are pinned to the airframe after it has moved */
static void pin_parts(void){
  bighp=0;for(int i=0;i<N(en);i++){Enemy*p=&en[i];if(!p->on||!p->part)continue;Enemy*b=&en[p->part-1];int hs=espan[st[1]]>>1,dx=(parts[bigk][p->kind][0]*hs)>>6,dy=(parts[bigk][p->kind][1]*hs)>>6;
    int c=cs(b->ang),s=sn(b->ang);p->x=b->x+((dx*c+dy*s)>>14);p->y=b->y+((dy*c-dx*s)>>14);p->z=b->z-4;bighp+=p->hp;}
}
static void enemies(void){
  int aliveshots=0;for(int i=0;i<N(em);i++)aliveshots+=em[i].on;
  for(int i=0;i<N(en);i++){Enemy*e=&en[i];if(!e->on)continue;
    if(e->flash)e->flash--;
    if(++e->t<0)continue;
    if(e->gnd){ground(e,aliveshots);continue;}
    if(e->boss==3)continue;
    if(e->pat==HEAVY){if(!e->part)heavy_ai(e);continue;}
    int px=e->x,t=e->t,z=e->z>>4,s=e->side?-1:1;
    switch(e->pat){
      case HEAD:e->z-=spd>>4<<4>>0?((spd*10)>>8)+20:0;e->x=e->bx+((sn(t*6+i*200)*40)>>10);e->y=e->by+((sn(t*9)*14)>>10);break;
      case OVER:
        if(t<70)e->z+=(70-t)*2+16;else if(t<330){e->z+=(sn(t*5)*18)>>14;}else e->z+=(t-330)*3;
        e->x=(e->bx*3>>2)+((sn(t*5+i*150)*50)>>10);e->y=e->by+((sn(t*7+i*99)*20)>>10);break;
      case CROSS:e->x=-e->bx*(230-t*2)*16;e->y=e->by+((sn(t*4)*26)>>10);if(t>235)e->z=0;break;
      case SPLIT:e->z-=((spd*8)>>8)+16;if(z<480){e->hold+=2;e->x+=s*(e->hold>>1);e->y+=e->hold>>2;}break;
      case HELIX:{int a=e->bx+t*7,r=t<90?t:90;if(t<80)e->z+=(80-t)+14;else if(t>330)e->z+=(t-330)*3;e->x=(cs(a)*r*5>>6)>>6;e->y=e->by+((sn(a)*r*3>>6)>>6);break;}
      case DIVE:if(t<90){e->y-=(90-t)*14*16/100/3;}e->z-=((spd*5)>>8)+(t>60?26:4);e->x-=(e->x-(ox))>>6;break;
      case BOSS:
        if(t<60)e->z+=(60-t)*2+22;else{int zt=(230+((sn(t*3)*90)>>14))*16;e->z+=(zt-e->z)>>5;}
        e->x=((sn(t*4+e->side*512)*85)>>10)+((sn(t*11)*18)>>10);e->y=e->by+((sn(t*6+300)*26)>>10);break;
    }
    e->x-=turn*3>>5;e->bx-=e->pat==CROSS||e->pat==HELIX?0:turn>>5;
    int b=(e->x-px)*5;if(e->view)b=-b;b=CLAMP(b,-170,170);e->ang+=(b-e->ang)>>3;
    z=e->z>>4;
    if(z<22&&t>10&&(e->view||e->pat==CROSS)){if(z>0&&e->pat!=CROSS)SFX(3,whoosh,190);lose(e);continue;}
    if(z>1500&&t>60){lose(e);continue;}
    /* fire control: more shooters and shorter gaps in later stages */
    if(!demo||1){int d=difficulty(),want=e->boss?1:(e->fired<1+(d>3));
      if(want&&t>50&&z>190&&z<620&&st[e->type]!=AN26&&aliveshots<2+(d>>1)&&rnd(e->boss?60-d*3:130-d*11)==0){fire_at(e);aliveshots++;}}
  }
}

/* ================= player ================= */
static void hurt(void){
  if(inv||hull<=0)return;hull--;inv=100;shake=20;flashw=6;chain=0;SFX(1,hit,256);
  if(hull<=0){SFX(2,bigboom,256);for(int i=0;i<3;i++)addfx(ox+rnd(200)-100,oy+rnd(120)-60,(62+i*3)*16,1);doom=1+((rnd(256)+T.vbl)&255)%3;dead=gone=droll=roll=bannert=0;rolldir=ox>0?-1:1;}else if(hull==1)SFX(0,v_down,256);
}
#define HOME (-8*16)
static u16 autopilot(void){
  u16 k=K_A;int bx=0,by=-40,bz=1<<30;
  for(int i=0;i<N(en);i++)if(en[i].on&&en[i].t>0&&(!en[i].lock||en[i].part)&&en[i].gnd!=2&&en[i].boss<2&&en[i].z<700*16&&en[i].z>90*16&&en[i].z<bz){bz=en[i].z;bx=en[i].x*(1000)/(en[i].z);by=en[i].y*1000/en[i].z;}
  int ax=ox*5/6,ay=(oy*5/6)+110;bx=CLAMP(bx,-420,420);by=CLAMP(by,-160,260);
  if(bz<1<<30){if(bx>ax+40)k|=K_RS;if(bx<ax-40)k|=K_LS;if(by>ay+40)k|=K_D;if(by<ay-40)k|=K_U;}
  for(int i=0;i<N(em);i++)if(em[i].on&&em[i].z<170*16&&!roll&&!rollcd&&ABS(em[i].x-ox)<220&&ABS(em[i].y-oy)<180){k&=~(K_RS|K_LS);k|=(frame&2)?(ox>0?K_LS:K_RS):0;}
  if(six&&six>20)k=(k&~K_R)|K_L;
  for(int i=0;i<N(pr);i++)if(pr[i].ob==1&&pr[i].z<420&&pr[i].z>60&&ABS(pr[i].x*16-ox)<20*16){k&=~(K_RS|K_LS);k|=pr[i].x*16>ox?K_LS:K_RS;break;}
  if(locks&&(frame%14)==0)k|=K_B;if((frame&1023)>620)k|=K_R;return k;
}
static void player(void){
  int dx=!!(keys&K_RS)-!!(keys&K_LS),dy=!!(keys&K_D)-!!(keys&K_U);
  /* double tap left/right = barrel roll */
  for(int i=0;i<2;i++){int kk=i?K_RS:K_LS;if(tapt[i])tapt[i]--;if(hit&kk){if(tapt[i]&&!roll&&!rollcd){roll=1;rolldir=i?1:-1;SFX(3,roll,220);}tapt[i]=15;}}
  vx+=(dx*30-vx)>>2;vy+=(dy*22-vy)>>2;if(roll)vx=rolldir*30;ox+=vx;oy+=vy;if(!dx)ox-=ox>>6;if(!dy)oy+=(HOME-oy)/48;
  ox=CLAMP(ox,-25*16,25*16);oy=CLAMP(oy,-20*16,8*16);
  int tb=dx*256+(vx<<1);tb=CLAMP(tb,-256,256);bank+=(tb-bank)>>3;turn+=((dx*256+ox/3)-turn)>>4;pitchs+=(dy*256-pitchs)>>3;
  if(roll){roll++;if(roll>36){roll=0;rollcd=26;}}else if(rollcd)rollcd--;
  /* throttle: R lights the burners and doubles score, L brakes */
  int burn=(keys&K_R)&&!burnlock,tg=burn?18*256:(keys&K_L)?7*256:11*256+128;
  if(burn){heat-=1;if(heat<=0){heat=0;burnlock=1;}}else if(heat<384){if(frame&1)heat++;if(heat>110||!(keys&K_R&&0))if(heat>96)burnlock=0;}
  spd+=(tg-spd)>>4;F+=((200-(spd>13*256?(spd-13*256)>>5:0))-F)/4;if(burn&&(frame&3)==0)shake|=1;
  engvol=60+(spd>>5);engstep=150+(spd>>5);
  if(inv)inv--;if(chaint&&--chaint==0)chain=0;
  if(mission==2){spd=(7*256);F=200;}
  /* reticle runs ahead of the nose */
  int tx=(ox*62>>8)+(turn>>4),ty=-(oy*52>>8)-34-(pitchs>>5)-(altb>>1);rx+=(tx-rx)/3;ry+=(ty-ry)/3;
}
static int fight; /* screen distance helpers */
static void weapons(void){
  int n=0;
  for(int i=0;i<N(en);i++){Enemy*e=&en[i];if(!e->on||e->t<0||e->gnd==2||e->boss>1)continue;int z=e->z>>4;if(z<80||z>900||(e->part&&(bigdead||en[e->part-1].t<100)))continue;
    int s=(F*rec[z>>1])>>11,x=(e->x*s)>>12,y=(hor>>4)-((e->y*s)>>12),r=(s*span_of(e))>>13;
    int dx=ABS(x-rx),dy=ABS(y-ry);
    if(!e->lock&&dx<20+r&&dy<16+r&&z<760&&locks<4){e->lock=1;locks++;SFX(0,lock,150);}
    if((keys&K_A)&&(frame&3)==0&&dx<9+r&&dy<8+r){e->flash=3;if(--e->hp<=0)kill(e);}
    n++;}
  fight=n;
  if((keys&K_A)&&(frame&3)==0){SFX(1,gun,120);for(int i=0;i<N(tr);i++)if(!tr[i].t){int s=(frame&4)?9:-9;tr[i].x=((ox*796)>>12)+s;tr[i].y=(hor>>4)-((oy*796)>>12)+2;tr[i].dx=(rx-tr[i].x)/7;tr[i].dy=(ry-tr[i].y)/7;tr[i].t=7;break;}}
  for(int i=0;i<N(tr);i++)if(tr[i].t){tr[i].t--;tr[i].x+=tr[i].dx;tr[i].y+=tr[i].dy;}
  if((hit&K_B)&&ammo){for(int i=0;i<4;i++)if(!pm[i].on){int tg=0;
      for(int k=0;k<N(en);k++)if(en[k].on&&en[k].lock&&!en[k].mis){tg=k+1;break;}
      if(!tg)for(int k=0;k<N(en);k++)if(en[k].on&&(en[k].boss||en[k].part)&&en[k].lock){tg=k+1;break;}
      if(tg)en[tg-1].mis=1;pm[i]=(Shot){ox+((ammo&1)?60:-60),oy-20,68*16,0,1,tg};ammo--;SFX(3,fire,200);if(tg&&rnd(5)==0)SFX(0,v_lock,220);break;}}
  for(int i=0;i<4;i++)if(pm[i].on){Shot*m=&pm[i];m->t++;int dz=(6+m->t/2)*16;if(dz>26*16)dz=26*16;
    if(m->tgt){Enemy*e=&en[m->tgt-1];int gap=e->z-m->z;if(gap<dz+80){m->on=0;e->flash=4;e->mis=0;e->hp-=e->boss||e->part?6:9;if(e->hp<=0)kill(e);else{addfx(e->x,e->y,e->z-60,1);SFX(2,boom,150);}continue;}
      int q=gap/dz+1;if(q>1){m->x+=(e->x-m->x)/q;m->y+=(e->y-m->y)/q;}m->y+=(m->t<8?-6:0);}
    else{int q=1000*16/dz;m->x+=(rx*5*16-m->x)/q;m->y+=(-(ry)*5*16-m->y)/q;}
    m->z+=dz;if(m->z>1100*16)m->on=0;if(m->t&1)addfx(m->x,m->y,m->z-60,0);}
  /* incoming */
  warn=0;
  for(int i=0;i<N(em);i++)if(em[i].on){Shot*m=&em[i];m->t++;int dz=(74+stage*4+(spd>>7));int gap=m->z-65*16;
    if(m->tgt){m->x+=m->vx;m->y+=m->vy;dz=100;}
    else{if(m->vy>0){m->y+=m->vy;m->vy-=4;dz=dz>>1;}else if(gap>50*16){m->x+=(ox-m->x)*dz/gap;m->y+=(oy-m->y)*dz/gap;}
      m->x-=turn>>5;if(gap>0&&gap<330*16)warn=1;if((m->t&1))addfx(m->x,m->y,m->z,0);}
    int o=m->z;m->z-=dz;
    if(o>65*16&&m->z<=65*16&&ABS(m->x-ox)<9*16&&ABS(m->y-oy)<6*16){if(!roll){hurt();m->on=0;addfx(m->x,m->y,m->z,1);}else{score+=50;}}
    if(m->z<14*16)m->on=0;}
  if(warn&&(frame%20)==0)SFX(0,warn,120);
}
static void respawn_prop(Prop*p,int z){p->ob=0;int k=rnd(8);p->k=k<3?0:k<6?1:2;p->x=(rnd(2)?1:-1)*(rnd(560)+(p->k?34:60))+0;p->z=z;p->y=0;}
static int sunon,sunx,suny;

/* ================= flying missions: tanker and carrier ================= */
static int dgx,dgy,dgz,ex_,ey_,dist,fuelshow;   /* drogue position; landing errors (+x carrier to the right, +y too high) and range */
/* ================= draw everything ================= */
static int camroll(int withroll){int a=(bank*56)>>8;if(withroll)a+=droll;if(withroll&&roll){int r=roll*1024/36;/* ease in-out */ int q=(r*r>>10)*(3072-2*r)>>10;a+=rolldir*q;}return -a;}
/* ================= losing the F-14 =================
 * The last hit ends in one of three ways, picked at random: 1 it burns for a moment and blows up in the air, 2 it goes down nose first trailing fire,
 * 3 it rolls all the way down. 2 and 3 end on the ground. The wreckage is the jet's own picture cut along ragged lines into four sprites. */
static void cutup(int y0){   /* a quarter of the picture per frame, so the blast itself costs nothing */
  static const u8 cx[4]={0,32,16,16},cy[4]={16,16,4,28};const u8*p=a_player+19*2048;
  if(!y0)for(int i=0;i<512;i++)((u32*)bitpic)[i]=0;
  for(int y=8+y0;y<20+y0;y++){int j=(y*5^y>>1)&3;for(int x=0;x<64;x++){int c=p[((y>>3)*8+(x>>3))*32+(y&7)*4+((x&7)>>1)];c=x&1?c>>4:c&15;if(!c)continue;
      int k=x<23+j?0:x>40-j?1:y<30+((x*3)&3)?2:3,u=x-cx[k],v=y-cy[k];if((unsigned)u<32&&(unsigned)v<32)bitpic[k*512+((v>>3)*4+(u>>3))*32+(v&7)*4+((u&7)>>1)]|=u&1?c<<4:c;}}
}
static void shatter(int up){
  static const s8 dx[4]={-22,22,0,0},dy[4]={0,0,8,-10};
  for(int i=0;i<4;i++){bit[i].x=ox+dx[i]*5;bit[i].y=oy+dy[i]*5;bit[i].z=62*16;bit[i].vx=dx[i]/2+rnd(12)-6;bit[i].vy=up+rnd(18)+(i==2?14:0);bit[i].a=0;bit[i].w=(i&1?-1:1)*(18+rnd(26));}
  plframe=bitpic;gone=1;for(int i=0;i<N(wk);i++)wk[i].on=0;
  for(int i=0;i<7;i++)addfx(ox+rnd(300)-150,oy+rnd(200)-80,(50+i*4)*16,1);
  shock=1;shocky=80+(hor>>4)-((oy*796)>>12);flashw=7;shake=26;engvol=0;SFX(2,bigboom,256);SFX(1,boom,256);
}
/* one frame of it; nonzero when it is time to move on */
static int falling(void){
  static int end;int s=rolldir;
  dead++;F+=(200-F)/4;keys=0;if(dead==1)end=0;if(dead<5)cutup(dead*12-12);
  if(dead>24&&(hit&K_START)){keys=K_START;return 1;}
  if(gone){spd+=(8*256-spd)>>5;bank-=bank>>3;turn-=turn>>4;pitchs-=pitchs>>4;droll-=droll>>3;if(dead<end-30&&(dead&7)==0)addfx(ox+rnd(260)-130,oy+rnd(140)-40,58*16,1);return dead>end;}
  engvol=150;engstep=170+dead*3;
  if((dead&1)==0)addfx(ox+rnd(80)-40,oy+rnd(40)+10,66*16,(dead&7)<3?2:3);
  if(dead%11==3){addfx(ox+rnd(180)-90,oy+rnd(60)-20,60*16,4);shake=MAX(shake,3);SFX(2,boom,110);}
  if(doom==1){
    bank+=((dead&8?150:-150)-bank)>>3;pitchs+=(200-pitchs)>>3;oy+=dead<14?4:-1;
    if(dead>8&&dead%5==0)addfx(ox+rnd(260)-130,oy+rnd(80)-30,58*16,4);
    if(dead==30){shatter(10);end=dead+74;}
    return 0;}
  vy=dead<14?6-dead/2:vy-(dead%5==0);if(vy<-5)vy=-5;oy+=vy;
  pitchs+=((dead<8?256:-256)-pitchs)>>3;spd+=(14*256-spd)>>5;
  if(doom==2){bank+=(s*(170+((dead&16)?70:-50))-bank)>>4;ox+=s*(dead>>4);ox=CLAMP(ox,-352,352);turn+=(s*200-turn)>>5;}
  else{bank+=(0-bank)>>3;int q=MIN(dead*23,1024);droll=dead<45?s*((q*q>>10)*(3072-2*q)>>10):(sn((dead-45)*14)*s*90)>>14;ox+=(sn(dead*24)*7)>>14;if(dead%21==1)SFX(1,roll,200);}
  if(oy<=-(H*4)+9*16||dead>150){oy=-(H*4)+11*16;shatter(22);end=dead+62;for(int i=0;i<5;i++)addfx(ox+(i-2)*130,oy-30,(56+rnd(20))*16,i&1?1:3);}
  return 0;
}
static void drawplane(void){
  if(hull<=0&&doom){if(gone)return;}else
  if(hull<=0||(inv&4&&!(T.bot&2)))return;
  int xr=(ox*796)>>12,yr=(hor>>4)-((oy*796)>>12);int th0=camroll(doom);int c=cs(th0),s=sn(th0);
  int x=120+((c*xr-s*yr)>>14),y=80+((s*xr+c*yr)>>14);int burn=spd>14*256,f;
  if(shake){x+=rnd(3)-1;y+=rnd(3)-1;}
  if(doom==3){int r=(dead*(dead<40?1:2)*24/30)%24;if(rolldir<0)r=(24-r)%24;f=78+24+r;}
  else if(roll){int r=(roll*24/36+(roll*3/36)*0)%24;if(rolldir<0)r=(24-r)%24;f=78+burn*24+r;}
  else{int b=(bank*6+(bank<0?-128:128))/256,p=pitchs>90?2:pitchs<-90?0:1;f=burn*39+p*13+b+6;}
  plframe=a_player+f*2048;
  if(no<128){Obj*o=&oam[no++];o->a0=(y-32)&255;o->a1=((x-32)&511)|0xc000;o->a2=T_PL|0x400|P_PL<<12;}
}
static void render(void){
  heavy=T.busy>198?6:heavy?heavy-1:0;
  frame++;theta=camroll(1);ct=cs(theta);st_=sn(theta);
  int ac=ABS(ct),as=ABS(st_);int W=(240*ac+160*as)>>14,Hh=(240*as+160*ac)>>14;
  if(as<200&&!shock){W=240;Hh=160;}else{W+=shock?8:3;Hh+=3;}
  ikx=W*256/240;iky=Hh*256/160;kx=65536/ikx;ky=65536/iky;
  int jx=0,jy=0;if(shake){shake--;jx=rnd(5)-2;jy=rnd(5)-2;}
  bgpa=(kx*ct)>>14;bgpb=(kx*st_)>>14;bgpc=-(ky*st_)>>14;bgpd=(ky*ct)>>14;
  if(W==240){bgpa=256;bgpb=bgpc=0;bgpd=256;}
  bgx=(120<<8)-bgpa*120-bgpb*80;bgy=(80<<8)-bgpc*120-bgpd*80;if(W!=240){bgx+=jx<<7;bgy+=jy<<7;}
  if(shock&&++shock>29)shock=0;
  {int haze=stage==5||stage==1;lon=shock||(haze&&!heavy);if(lon){lcur^=1;warp(ltab[lcur],bgx,bgy,bgpa,bgpb,bgpc,bgpd,haze,frame);}}
  hor=(-10*16)+(pitchs>>1)-(oy>>2)+jy*8;altb+=((doom>1?-24:grun||gtot?-48:0)-altb)>>4;if(mission!=2)H=(40*4)+(oy>>3)+(oy>>4)+altb;else{H=(18*16+dist*18/16+ey_)>>2;if(H<14*4)H=14*4;}
  camz+=spd;camx+=(turn*(spd>>5))>>7;skyx+=0;{static int sf;sf+=turn;skyx+=sf>>9;sf&=511;}
  /* matrices: 0..19 shared scale steps, 20..26 enemies, 31 banner */
  no=0;nc=0;for(int i=0;i<128;i++)bucket[i]=0;
  for(int i=0;i<LV;i++)mati(i,ct,st_,levinv[i]);
  mat(31,0,512);
  int turnx=(turn*(spd>>5))>>11; /* same lateral slide as the ground */
  static int tacc;tacc+=(turn*(spd>>5))>>7;turnx=tacc>>8;tacc&=255;
  int mvz=spd>>8;static int zacc;zacc+=spd&255;if(zacc>255){zacc-=256;mvz++;}
  for(int i=0;i<N(pr);i++){Prop*p=&pr[i];p->z-=mvz;p->x-=turnx;
    if(p->ob){int gap=65-p->z;if(gap>=0&&p->ob==1){p->ob=2;int k=p->k,hw=((propcfg[k*2+1]>>8)*(prophh[k]>>4))/(propcfg[k*2+1]&255);hw=hw*3/5+7;int d=ABS(p->x*16-ox);
        if(d<hw*16){if(!roll||roll>30)hurt();}else if(d<(hw+13)*16){score+=300;SFX(0,lock,220);}}
      if(p->z<14&&slalomn>0){slalomn--;}}
    if(mission==2)continue;
    if(p->z<14)respawn_prop(p,p->z+1500);if(p->x>640)p->x-=1280;if(p->x<-640)p->x+=1280;
    int cfg=propcfg[p->k*2],wh=propcfg[p->k*2+1];if(!cfg)continue;int hh=prophh[p->k]; /* half height, units*16 */
    if(!proj(p->x*16,-(H*4)+hh,p->z))continue;
    int s=(sc*propinv[p->k])>>12;if(s>512)proj(p->x*16,-(H*4)+hh*512/s,p->z);   /* sprites stop growing at 2x: keep the foot on the ground */
    int l=level(s),fogp=p->z>900?2:p->z>520?1:0,w=wh>>8,h=wh&255;
    int a0=w>h?0x4000:w<h?0x8000:0,a1=w==h?SQ32:0xc000,t=p->k==0?T_PROP:p->k==1?T_S1:T_S2;
    put(p->z,w,h,a0,a1,t|(P_PR+fogp)<<12,l,levscale[l]>180);}
  int mi=20;if(bigk<4)pin_parts();
  for(int i=0;i<N(en);i++){Enemy*e=&en[i];if(!e->on||e->t<0)continue;int z=e->z>>4;if(!proj(e->x,e->y,z))continue;
    int lk=e->lock;
    if(e->part){if(e->flash&2){int l=level(sc/2+20);put(z-10,32,32,0,SQ32,(T_BOOM+16)|P_FIRE<<12,l,levscale[l]>180);}}
    else if(e->gnd){int s=(sc*(28*256/32))>>8;e->y=-(H*4)+14*16;proj(e->x,e->y,z);if(s>512)proj(e->x,-(H*4)+14*16*512/s,z);
      int l=level(s);put(z,32,32,0,SQ32,(e->gnd==2?T_ENS+16:T_EN+64+e->kind*16)|(e->flash?P_WHITE:P_E0+1)<<12,l,levscale[l]>180);}
    else if(e->boss>=2){ /* two mirrored halves around the centre line */
      if(mi>25)continue;int s=(sc*espan[st[1]]/16*2)/244;if(s>511)s=511;int a=theta+e->ang,c=cs(a),q=sn(a),inv=s<8?8192:65536/s,hx=(c*s)>>17,hy_=(q*s)>>17,cx=sx,cy=sy;if(s<20)hx=(c*s)>>17;
      int m=mi;mi+=2;mati(m,c,q,inv);mati(m+1,c,q,inv);oam[(m+1)*4].m=-oam[m*4].m;oam[(m+1)*4+1].m=-oam[m*4+1].m;
      sx=cx-hx;sy=cy-hy_;put(z,64,64,0,0xc000,(T_EN+64)|(P_E0+1)<<12,m,s>180);sx=cx+hx;sy=cy+hy_;put(z,64,64,0,0xc000,(T_EN+64)|(P_E0+1)<<12,m+1,s>180);}
    else{int s=(sc*espan[st[e->type]]/16*4)/244;          /* 64px texture shows ~61px of span */
      if(mi>26)continue;int m=mi++;mat(m,theta+e->ang,s<110?s*2:s);int p=e->flash?P_WHITE:P_E0+e->type;
      if(s<110)put(z,32,16,0x4000,SQ32,(T_ENS+e->type*16+e->view*8)|p<<12,m,s*2>180);
      else put(z,64,32,0x4000,0xc000,(T_EN+e->type*64+e->view*32)|p<<12,m,s>180);}
    if(lk&&no<120){Obj*o=&oam[no++];o->a0=(sy-8)&255;o->a1=((sx-8)&511)|SQ16;o->a2=T_LOCK|P_HUD<<12;}}
  if(mission==1&&dgz){ /* hose and basket */
    Enemy*k=&en[bigi];int hx=k->x,hy_=k->y-60,hz=k->z>>4;
    for(int i=1;i<9;i++){int sag=(i*(9-i))*6;if(proj(hx+(dgx-hx)*i/9,hy_+(dgy-hy_)*i/9-sag,hz+(dgz-hz)*i/9)&&no<120){Obj*o=&oam[no++];o->a0=(sy-4)&255;o->a1=(sx-4)&511;o->a2=(T_ENS+32)|0x400|(P_E0+1)<<12;}}
    if(proj(dgx,dgy,dgz)){int l=level(sc/6+20);put(dgz,32,32,0,SQ32,(T_ENS+16)|(P_E0+1)<<12,l,levscale[l]>180);}}
  if(mission==2&&dist<1790){int s0,cx,cy;if(proj(ex_+ox,-(H*4)+52*16,dist)){s0=(sc*110)>>7;if(s0>511)s0=511;if(s0>=512-1){proj(ex_+ox,-(H*4)+52*16*3/4,dist);}cx=sx;cy=sy;
      int c=ct,q=st_,inv=s0<8?8192:65536/s0;mati(20,c,q,inv);
      for(int i=0;i<4;i++){int u=(i&1?32:-32)*s0>>8,v=(i&2?32:-32)*s0>>8;sx=cx+((c*u-q*v)>>14);sy=cy+((q*u+c*v)>>14);put(400,64,64,0,0xc000,(T_EN+i*64)|P_E0<<12,20,s0>180);}}}
  for(int i=0;i<4;i++)if(pm[i].on&&proj(pm[i].x,pm[i].y,pm[i].z>>4)){int l=level(sc*3/8*1);put(pm[i].z>>4,16,16,0,SQ16,T_MIS|P_MIS<<12,l,levscale[l]>180);}
  for(int i=0;i<N(em);i++)if(em[i].on&&proj(em[i].x,em[i].y,em[i].z>>4)){if(em[i].tgt){int l=level(sc/2+60);put(em[i].z>>4,16,16,0,SQ16,T_TRC|P_FIRE<<12,l,levscale[l]>180);continue;}int l=level(sc+24);put(em[i].z>>4,16,16,0,SQ16,T_EMIS|P_MIS<<12,l,levscale[l]>180);}
  for(int i=0;i<N(fx);i++){Fx*f=&fx[i];if(!f->t)continue;f->z-=f->k>1?1:f->k?3:5;if(f->k>1)f->y+=f->k==3?9:6;if(++f->t>(f->k==2?14:f->k==4?19:f->k?25:20)||f->z<14){f->t=0;continue;}
    if(heavy&&!f->k&&((i^frame)&1))continue;   /* crowded: smoke puffs flicker at half rate */
    if(!proj(f->x,f->y,f->z))continue;
    if(f->k==2||f->k==4){int l=level(sc/4+20);put(f->k==2?68:50,32,32,0,SQ32,(T_BOOM+(f->t>>2)*16)|P_FIRE<<12,l,levscale[l]>180);}   /* burning jet: flames */
    else if(f->k==3){int l=level(((sc*(6+f->t))>>7)*5/4+10);put(69,32,32,0,SQ32,(T_BOOM+64)|P_FIRE<<12,l,levscale[l]>180);}   /* and black smoke */
    else if(f->k){int l=level(sc*7/8+30);put(f->z,32,32,0,SQ32,(T_BOOM+(f->t/5>4?4:f->t/5)*16)|P_FIRE<<12,l,levscale[l]>180);}
    else{int l=level((sc*(4+f->t/3)>>5)+20);put(f->z+4,16,16,0x400,SQ16,(T_SMK+(f->t>9?4:0))|P_FIRE<<12,l,levscale[l]>180);}}
  for(int i=0;i<N(wk);i++){Wreck*w=&wk[i];if(!w->on)continue;w->t++;w->vy-=2;w->x+=w->vx;w->y+=w->vy;w->z-=(spd>>5)+20;w->ang+=26+i*9;int z=w->z>>4;
    if((w->t&3)==1)addfx(w->x,w->y+20,w->z,(w->t&15)==1);
    if(w->y<-(H*4)||z<20||w->t>90){if(z>=20){addfx(w->x,w->y+80,w->z,1);SFX(2,boom,120);}w->on=0;continue;}
    if(!proj(w->x,w->y,z))continue;int ty=st[w->type];if(ty>=LUN){w->on=0;continue;}int s=(sc*espan[ty]/16*4)/244;mat(27+i,theta+w->ang,s<110?s*2:s);
    if(s<110)put(z,32,16,0x4000,SQ32,(T_ENS+w->type*16+w->view*8)|(P_E0+w->type)<<12,27+i,s*2>180);else put(z,64,32,0x4000,0xc000,(T_EN+w->type*64+w->view*32)|(P_E0+w->type)<<12,27+i,s>180);}
  if(gone)for(int i=0;i<4;i++){if(!bit[i].z)continue;bit[i].x+=bit[i].vx;bit[i].y+=bit[i].vy;bit[i].vy-=2;bit[i].a+=bit[i].w;bit[i].z-=i&1?5:-6;
    if(bit[i].y<-(H*4)+40){bit[i].y=-(H*4)+40;if(bit[i].vy<-20){bit[i].vy=-bit[i].vy/2;bit[i].w=-bit[i].w;addfx(bit[i].x,bit[i].y,bit[i].z-60,3);}else{bit[i].z=0;addfx(bit[i].x,bit[i].y,60*16,2);continue;}}
    if(((frame+i)&3)==0)addfx(bit[i].x,bit[i].y,bit[i].z+20,(frame&4)?2:3);
    if(!proj(bit[i].x,bit[i].y,bit[i].z>>4)){bit[i].z=0;continue;}int q=sc*80/256;mat(27+i,theta+bit[i].a,q);put(bit[i].z>>4,32,32,0,SQ32,(T_PL+i*16)|P_PL<<12,27+i,1);}
  /* weather, by sector: rain, snow, embers */
  if(!gone)if(stage==2||stage==4||stage==5){static s16 qx[9],qy[9],qz[9];mat(29,theta+110,150);mat(30,theta-110,150);
    for(int i=0;i<(heavy?5:9);i++){qz[i]-=mvz+(mvz>>1);qx[i]-=turnx*8;if(stage!=5)qy[i]-=stage==2?40:12;else qy[i]+=14;
      if(qz[i]<24){qz[i]+=330;qx[i]=(rnd(200)-100)*16;qy[i]=(rnd(110)-(stage==5?70:30))*16;}
      if(!proj(qx[i],qy[i],qz[i]))continue;
      if(stage==2)put(qz[i],16,16,0x400,SQ16,T_STREAK|P_FIRE<<12,sx<96?29:sx>144?30:qz[i]<130?LV-1:LV-3,1);
      else{int l=level(stage==4?sc*3/5+16:sc/3+10);put(qz[i],16,16,stage==4?0:0x400,SQ16,(stage==4?T_SMK:T_TRC)|P_FIRE<<12,l,levscale[l]>180);}}}
  /* air streaks: rushing wisps that sell the speed when the burners are lit */
  for(int i=0;i<(heavy?2:spd>13*256?7:3);i++){static s16 wz[7],wx[7],wy[7];wz[i]-=mvz*2;if(wz[i]<30){wz[i]+=600+rnd(80);wx[i]=(rnd(260)-130)*16;wy[i]=(rnd(120)-30)*16;}
    if(proj(wx[i],wy[i],wz[i])){int l=level(sc>>1);put(wz[i],16,16,0x400,SQ16,T_SMK|P_FIRE<<12,l,levscale[l]>180);}}
  /* HUD first in OAM so it is always on top */
  {EWRAM static Obj hc[48];static int hn;   /* the console has no divide, so the read-outs are rebuilt every fourth frame and copied in between */
   if((frame&3)==1||!hn){int n0=no;
  num(4,3,score,7);
  if(chain>1){text(60,3,"+");num(67,3,chain,1);}
  if(demo)textc(80,frame&32?"PRESS START":"");else{text(168,3,"HI");num(185,3,hiscore,7);}
  for(int i=0;i<hull;i++)hudspr(4+i*9,150,T_FONT+42,P_HUD);
  for(int i=0;i<lives;i++)hudspr(4+i*7,140,T_FONT+44,P_HUD);
  hudspr(208,149,T_FONT+44,P_HUD);num(217,150,ammo,2);
  for(int i=0;i<8;i++)hudspr(88+i*8,151,T_FONT+(heat>i*48+20?45:46),P_HUD);
    hn=no-n0;if(hn>48)hn=48;for(int i=0;i<hn;i++)hc[i]=oam[n0+i];}
   else for(int i=0;i<hn&&no<128;i++,no++){oam[no].a0=hc[i].a0;oam[no].a1=hc[i].a1;oam[no].a2=hc[i].a2;}}
  {int b=0;for(int i=0;i<N(en);i++)if(en[i].on&&en[i].boss==2)b=1;if(b&&!bigdead)for(int i=0;i<10;i++)hudspr(80+i*8,14,T_FONT+(bighp*10>i*bigmax?45:46),P_HUD);}
  if(burnlock&&(frame&16))textc(142,"REHEAT");
  if(textline&&(frame&16||mission==2||linked))textc(30,textline);
  if(mission==1){text(60,14,"FUEL");for(int i=0;i<10;i++)hudspr(92+i*8,14,T_FONT+(fuel*10>i*fuelshow?45:46),P_HUD);}
  if(mission==2){ /* the landing light: ball against the datum bars */
    int b=CLAMP(ey_/14,-34,34);for(int i=0;i<2;i++){hudspr(8+i*18,76,T_FONT+36,P_HUD);hudspr(2+i*30,76,T_FONT+36,P_HUD);}hudspr(17,76-b,T_FONT+42,P_HUD);
    num(200,14,dist,4);text(200,24,"RANGE");}
  if(warn&&(frame&8))textc(24,"BREAK! MISSILE");
  if(bannert&&banner){bannert--;bigc(44,banner);if(bannert>30&&wave<=0&&stage<8)textc(66,names[stage]);}
  for(int i=0;i<N(tr);i++)if(tr[i].t&&no<128){Obj*o=&oam[no++];int c=cs(camroll(0)),s=sn(camroll(0));int x=120+((c*tr[i].x-s*tr[i].y)>>14),y=80+((s*tr[i].x+c*tr[i].y)>>14);o->a0=(y-8)&255;o->a1=((x-8)&511)|SQ16;o->a2=T_TRC|P_FIRE<<12;}
  if(hull>0&&!mission){int c=cs(camroll(0)),s=sn(camroll(0));int x=120+((c*rx-s*ry)>>14),y=80+((s*rx+c*ry)>>14);Obj*o=&oam[no++];o->a0=(y-16)&255;o->a1=((x-16)&511)|SQ32;o->a2=T_RET|P_HUD<<12;}
  /* the sun (or moon) hangs in the sky strip and throws lens ghosts through the middle of the picture */
  {static const s16 sun[8][2]={{40,74},{214,66},{0,0},{150,78},{70,58},{0,0},{128,40},{0,0}};
   if(sun[stage][1]){int xr=(((sun[stage][0]-(int)skyx+128)&255)-128),yr=(hor>>4)-sun[stage][1];
     if(ABS(xr)<126){rotpt(xr,yr);int px=sx-120,py=sy-80;sunx=px;suny=py;sunon=px>-128&&px<128&&py>-88&&py<88;}else sunon=0;}else sunon=0;
   if(sunon&&no<120&&!heavy&&mission!=2&&hull>0){static const s16 g[4]={-90,-50,60,-150};
     for(int i=0;i<3;i++){Obj*o=&oam[no++];o->a0=((80+((suny*g[i])>>7)-(i==2?8:16))&255)|0x400|(i==2?0:0x300);o->a1=((120+((sunx*g[i])>>7)-(i==2?8:16))&511)|SQ16|(i==2?0:31<<9);o->a2=T_RING|(stage==3?P_MOON:P_SUN)<<12;}}}
  /* depth order: buckets hold the nearest things first; the jet sits at z=65 */
  int done=0;
  for(int b=0;b<128;b++){if(b==4){drawplane();done=1;}for(int k=bucket[b];k;k=cmd[k-1].next){if(no>=128)break;Cmd*c=&cmd[k-1];oam[no].a0=c->a0;oam[no].a1=c->a1;oam[no].a2=c->a2;no++;}}
  (void)done;
  /* four mirrored quarters: half the per-line sprite time of one double-size affine sprite, so crowded lines don't cut it off */
  if(sunon&&no<=124)for(int i=0;i<4;i++){int x=88+sunx+(i&1)*32,y=48+suny+(i>>1)*32;if(x<=-32||x>=240||y<=-32||y>=160)continue;
    Obj*o=&oam[no++];o->a0=(y&255)|0x400;o->a1=(x&511)|SQ32|(i&1)<<12|(i>>1)<<13;o->a2=T_SUN|0x400|(stage==3?P_MOON:P_SUN)<<12;}
  if(flashw){flashw--;bright=flashw*2;}
  u32 v0=T.vbl*228+((R16(6)+68)%228);draw_world((u8*)page);T.tdraw=T.vbl*228+((R16(6)+68)%228)-v0;
}

/* ================= set pieces between waves =================
 * LOW PASS : a run of rock, tree or tower obstacles planted in the flight path. Weave or roll through; close shaves pay.
 * CHECK SIX: a fighter drops in behind and opens up. Brake hard or roll and it overshoots, already locked. */
static int plant(int z,int side){Prop*b=0;for(int i=0;i<N(pr);i++)if(!pr[i].ob&&(!b||pr[i].z>b->z))b=&pr[i];if(!b)return 0;b->k=obk;b->ob=1;b->z=z;b->x=(ox>>4)*(side?0:1)+(side?(side>0?13:-13):0);return 1;}
static void set_pieces(void){
  if(slalom){if(--slalom%30==0&&slalom>=60){static int sd;sd=rnd(4)==0?sd:sd>0?-1:1;plant(900,rnd(3)?sd:0);}}
  if(sixcool)sixcool--;
  if(six){six++;
    if((six%7)==0)for(int i=0;i<N(tr);i++)if(!tr[i].t){int x=((ox*796)>>12)+rnd(50)-25;tr[i].x=x+(x>>1);tr[i].y=84;tr[i].dx=(rx/2-tr[i].x)/8;tr[i].dy=-(84-ry)/9;tr[i].t=8;break;}
    if((six%14)==0)SFX(1,gun,150);if((six%24)==0)SFX(0,warn,150);
    if(roll||spd<9*256)sixok++;
    if(sixok>14){six=0;sixcool=900;score+=1000;banner="OVERSHOOT!";bannert=70;SFX(3,whoosh,256);
      for(int k=0;k<N(en);k++)if(!en[k].on){spawn(OVER,1+rnd(2),1,st[0]<LUN?0:1);en[k].t=20;en[k].z=70*16;en[k].bx=ox;en[k].by=oy+240;en[k].fired=9;en[k].lock=1;locks++;break;}}
    else if(six==90||six==150){hurt();if(six==150){six=0;sixcool=900;}}
  }
}
/* ================= flow ================= */
static void clear_all(void){for(int i=0;i<N(en);i++)en[i].on=0;for(int i=0;i<4;i++)pm[i].on=0;for(int i=0;i<N(em);i++)em[i].on=0;for(int i=0;i<N(fx);i++)fx[i].t=0;for(int i=0;i<N(tr);i++)tr[i].t=0;alive=locks=warn=0;grun=gtot=gnext=0;bigdead=0;altb=0;}
static void show_picture(const u8*p){R16(0xba)=0;lon=0;R16(0xc)=2;R16(0)=0x1444;bright=-16;set_bright();dma3(p,VRAM,19200);dma3(p+38400,(void*)0x05000000,256);R16(0x20)=256;R16(0x22)=0;R16(0x24)=0;R16(0x26)=256;R32(0x28)=0;R32(0x2c)=0;}
static void world_on(void){R16(0xc)=2;R16(0)=0x1444;page=(u16*)0x0600a000;}
static void save(void){vu16*w=(vu16*)0;(void)w;volatile u8*s=(volatile u8*)0x0e000000;s[0]='R';s[1]='S';for(int i=0;i<4;i++)s[2+i]=hiscore>>(8*i);}
static void loadhi(void){volatile u8*s=(volatile u8*)0x0e000000;hiscore=20000;if(s[0]=='R'&&s[1]=='S'){hiscore=s[2]|s[3]<<8|s[4]<<16|s[5]<<24;if(hiscore<0||hiscore>9999999)hiscore=20000;}}
static void fade(int from,int to){for(int b=from;b!=to;b+=to>from?1:-1){bright=b;wait_flip(0);}bright=to;}

/* returns 0 if the player pressed START in a demo. Nothing here can cost a life: do it well for ammunition, a spare jet and points */
static void mission_begin(int m,int th_){
  T.state=2+m;clear_all();stage=th_;bright=16;set_bright();load_theme(th_);world_on();mission=m;music(M_SECTOR+th_);
  heat=384;burnlock=0;inv=0;six=slalom=shock=0;ox=0;oy=HOME;vx=vy=bank=turn=roll=pitchs=0;for(int i=0;i<N(pr);i++)respawn_prop(&pr[i],40+i*50);for(int i=0;i<N(wk);i++)wk[i].on=0;
  for(int i=0;i<N(tr);i++)tr[i].t=0;lastv=T.vbl;frame=0;
}
static int step(void){
  readkeys();if(T.bot){prev=keys;keys=0;}
  if(hit&K_START&&!T.bot){engvol=0;for(;;){no=0;bigc(60,"PAUSED");wait_flip(0);readkeys();if(hit&K_START)break;}}
  if(bright>0&&!flashw)bright--;return 0;
}
static void steer(int dx,int dy){if(dx>40)keys|=K_RS;if(dx<-40)keys|=K_LS;if(dy>40)keys|=K_D;if(dy<-40)keys|=K_U;}
static void run_refuel(void){
  int keep=stage;mission_begin(1,6);load_slot(1,KC135);spd=11*256;fuel=0;fuelshow=420;linked=0;dgz=0;banner="REFUEL";bannert=120;SFX(0,v_tank,256);
  Enemy*e=fresh();bigi=e-en;bigk=9;e->boss=3;e->type=1;e->z=1200*16;int ph=rnd(1000),done=0,said=0;
  for(int t=0;;t++){
    step();int sw=60+fuel/3,tx=((sn(t*4+ph)*(26*16))>>14)+((sn(t*9)*(6*16))>>14),ty=10*16+((sn(t*5+ph*3)*(9*16))>>14);
    e->z+=(96*16-e->z)>>6;if(done)e->z+=done*10;if(done)e->y+=done*3;e->x+=(tx-e->x)>>4;if(!done)e->y+=(ty+16*16-e->y)>>4;e->t=1;e->ang=((tx-e->x)>>2);
    if(t>150){dgz=72;int gx=e->x+((sn(t*13)*sw)>>14),gy=e->y-24*16+((sn(t*17+99)*sw)>>14);if(linked){gx+=(ox-gx)*3/4;gy+=(oy+7*16-gy)*3/4;}dgx=t==151?gx:dgx+((gx-dgx)>>2);dgy=t==151?gy:dgy+((gy-dgy)>>2);}
    int rx_=e->x-ox,ry_=e->y-24*16-oy-7*16; /* how far the tanker has drifted from us */
    if(T.bot&&!done)steer(rx_-vx*4,ry_-vy*4);
    player();spd=11*256;F=200;roll=0;
    if(!done&&t>170){
      int lim=linked?10*16:5*16+8;
      if(ABS(rx_)<lim&&ABS(ry_)<lim){if(!linked){linked=1;SFX(1,lock,256);if(!said){SFX(0,v_contact,256);said=1;}}fuel++;if((frame&31)==0)SFX(1,lock,60);}
      else if(linked){linked=0;SFX(1,hit,120);shake=4;}
      if(fuel>=fuelshow){done=1;linked=0;score+=5000+MAX(0,(1800-t))*4;ammo=99;if(lives<5)lives++;banner="TANKS FULL";bannert=150;SFX(0,v_full,256);}
      else if(t>2700){done=1;linked=0;banner="BREAK OFF";bannert=150;}
      if(!done&&bannert==0){if(linked)textline="CONTACT. HOLD STEADY";else textline=ry_>lim?"CLIMB":ry_<-lim?"DESCEND":rx_>0?"RIGHT":"LEFT";}else textline=0;
    }
    if(done){textline=0;dgy+=done*2;if(++done>130){bright=(done-130)/2;if(done>162)break;}}
    T.score=score;render();wait_flip(1);
  }
  mission=0;clear_all();stage=keep;
}
static void run_landing(void){
  int keep=stage;mission_begin(2,0);dma3(a_carrier,(void*)(0x06010000+T_EN*32),4096);dma3(a_objpal+22*32,(void*)(0x05000200+32*P_E0),16);banner="LANDING";bannert=120;SFX(0,v_ball,256);
  int tries=0,done=0,grade=0,d16=1780*16,say=0;ex_=(rnd(2)?50:-50)*16;ey_=26*16;
  for(int t=0;;t++){
    step();if(T.bot&&!done)steer(ex_/2-vx*3,-ey_/2-vy*3);
    player();roll=0;
    if(!done){
      int near_=dist<500?1:2;ex_-=(vx*3)>>3;ey_+=(vy*3)>>3;ex_+=((sn(t*5)*7)>>14)+((sn(t*13+200)*4)>>14);ey_+=((sn(t*7+400)*5)>>14)-1;(void)near_;
      ex_=CLAMP(ex_,-90*16,90*16);ey_=CLAMP(ey_,-30*16,60*16);
      d16-=d16>400*16?44:34;dist=d16>>4;
      if(say)say--;if(!say&&t>150&&dist>160){if(ey_>14*16){SFX(0,v_high,256);say=150;}else if(ey_<-10*16){SFX(0,v_low,256);say=120;}}
      textline=dist>120&&bannert==0?(ey_>9*16?"HIGH. EASE DOWN":ey_<-8*16?"LOW. PULL UP":ABS(ex_)>14*16?(ex_>0?"COME RIGHT":"COME LEFT"):"ON THE BALL"):0;
      if(dist<=78){int ax=ABS(ex_),ay=ABS(ey_);textline=0;
        if(ax<16*16&&ay<12*16){int g=ax+ay;done=1;grade=g<8*16?3:g<16*16?2:1;shake=26;flashw=3;SFX(2,hit,256);SFX(0,v_trap,256);SFX(3,whoosh,256);banner=g<8*16?"3 WIRE. PERFECT":g<16*16?"2 WIRE. GOOD":"TRAPPED";score+=g<8*16?10000:g<16*16?6000:3000;if(g<16*16&&lives<5)lives++;bannert=200;}
        else if(tries++<1){banner="BOLTER. GO AROUND";bannert=110;SFX(0,v_bolter,256);d16=1300*16;ex_=(rnd(2)?40:-40)*16;ey_=24*16;bright=12;}
        else{done=60;banner="DIVERTED";bannert=150;}}}
    else{spd=spd>400?spd-400:0;if(done<60)spd=MAX(0,7*256-done*90);engvol=60;if(++done>140){bright=(done-140)/2;if(done>172)break;}}
    T.score=score;render();if(done){H=H;}wait_flip(1);
  }
  mission=0;clear_all();
  if(grade){static const char*const g[3]={"TRAPPED","GOOD TRAP","PERFECT TRAP"};
    show_picture(a_deck);engvol=0;for(int i=-16;i<0;i++){bright=i;no=0;wait_flip(0);}bright=0;
    for(int t=0;t<260;t++){readkeys();no=0;bigc(8,g[grade-1]);text(70,146,"SCORE");num(120,146,score,7);wait_flip(0);if(t>40&&hit&&!T.bot)break;}
    fade(0,-16);}
  stage=keep;gfx_init();
}
static int sector;
static int run_title(void){
  T.state=0;engvol=0;no=0;show_picture(a_title);music(M_TITLE);wait_flip(0);
  for(int i=-16;i<0;i++){bright=i;wait_flip(0);}bright=0;
  for(int t=0;t<1100;t++){readkeys();no=0;seed+=T.vbl;
    {int c=!!(hit&(K_U|K_RS))-!!(hit&(K_D|K_LS));if(c){sector=(sector+c)&7;t=0;SFX(0,lock,150);}}
    text(166,72,"SECTOR");num(214,72,sector+1,1);
    if(t&32)textc(140,"PRESS START");textc(150,"A GUNS  B MISSILES  L/R THROTTLE");
    if(t>240&&(t/240)&1){no=0;text(166,72,"SECTOR");num(214,72,sector+1,1);if(t&32)textc(140,"PRESS START");textc(150,"DOUBLE TAP LEFT/RIGHT TO ROLL");}
    wait_flip(0);if(hit&(K_START|K_A))return 1;}
  return 0;
}
/* returns 1 when the stage was cleared */
static int run_stage(void){
  T.state=1;T.stage=stage;clear_all();bright=16;set_bright();load_theme(stage);world_on();
  music(M_SECTOR+stage);
  wave=-1;wt=130;static char bn[]="STAGE 1";bn[6]='1'+stage;banner=bn;bannert=130;ammo=ammo<50?50:ammo;heat=384;spd=16*256;inv=60;
  for(int i=0;i<N(pr);i++)respawn_prop(&pr[i],40+i*50);
  doom=gone=dead=droll=0;SFX(0,v_go,230);lastv=T.vbl;T.busymax=0;int out=0,boss=0,lastset=-1;slalom=six=shock=0;sixcool=0;for(int i=0;i<N(wk);i++)wk[i].on=0;
  obk=0;for(int i=1;i<3;i++)if(stage==0?i==1:(propcfg[i*2+1]&255)>=(propcfg[i*2+1]>>8)&&prophh[i]>prophh[obk])obk=i;
  for(;;){
    readkeys();if(demo){if(hit&(K_START|K_A))return -1;keys=autopilot();hit=keys&~prev;}
    else if(T.bot){prev=keys;keys=autopilot();hit=keys&~prev;if(T.bot&2)inv=9;}
    if(!demo&&hull>0&&(hit&K_START)){engvol=0;for(;;){no=0;bigc(60,"PAUSED");wait_flip(0);readkeys();if(hit&K_START)break;}}
    if(bright>0&&!flashw&&!out)bright--;
    if(hull>0){player();weapons();}else if(falling()){engvol=0;return 0;}
    enemies();if(hull>0&&!out)set_pieces();
    if((stage==2||stage==7)&&!out&&rnd(420)==0&&!bright){bright=11;SFX(2,bigboom,110);}
    /* wave director */
    if(wave==-1&&T.bot>>2)wave=(T.bot>>2)-2;   /* test hook: start at a later wave */
    if(wt>0)wt--;
    if(!out&&hull>0){ground_run();if(!grun&&gtot&&!gnd_left()){int pc=ghit*100/gtot;score+=ghit*50;if(pc>=75){score+=2000;ammo=MIN(ammo+15,99);banner="TARGETS DOWN";}else banner="RUN COMPLETE";bannert=90;gtot=0;}}
    if(!out&&hull>0&&wt==0&&!grun&&!gtot&&(alive==0||(!boss&&wave>=0&&alive<=1))){
      wave++;const u8*p=&plan[stage][wave*3];int slot=0;
      if(*p==END){if(alive){wave--;}else{out=1;boss=0;banner="CLEAR!";bannert=170;music(M_CLEAR);SFX(0,v_clear,230);score+=1000*(stage+1)+ammo*20;}}
      else{
        int big=*p==BOSS||*p==HEAVY;
        if(big&&alive){wave--;goto nospawn;}
        if(!boss&&wave>0&&wave!=lastset&&!big&&*p!=GROUND){
          if(stage!=6&&wave%4==2){lastset=wave--;slalom=330;wt=400;banner="LOW PASS";bannert=90;SFX(0,warn,200);goto nospawn;}
          if(wave%4==0&&!sixcool&&!six){lastset=wave;six=1;sixok=0;banner="CHECK SIX!";bannert=80;SFX(0,v_break,256);}}
        slot=slot_for(p[2]);if(slot<0){wave--;goto nospawn;}
        if(*p==GROUND){grun=p[1];gnext=60;gtot=ghit=0;banner="STRIKE RUN";bannert=100;SFX(0,v_ground,256);wt=60;goto nospawn;}
        if(big&&!boss){boss=1;music(M_BOSS);}
        if(big){static const char*const bn[4]={"SEA MONSTER","IRON MULE","THE BEAR","WHITE SWAN"};if(*p==BOSS)SFX(0,v_boss,240);else SFX(0,v_heavy,256);banner=*p==BOSS?"ENEMY ACE":bn[p[2]-LUN];bannert=110;}
        if(*p==HEAVY)spawn_heavy(p[2]);else for(int i=0;i<p[1];i++)spawn(p[0],i,p[1],slot);wt=boss?60:150;}
      nospawn:;
    }
    if(out){if(inv<9)inv=9;keys|=K_R;out++;spd+=(20*256-spd)>>5;if(out>150){bright=(out-150)/2;if(out>182)return 1;}}
    T.score=score;T.hull=hull;
    if(demo&&frame>60*70)return -1;
    render();wait_flip(1);
  }
}
int main(void){
  R16(0x204)=0x4317;R16(0)=0x80;
  for(int i=1;i<2600;i++)rec[i]=262144/i;rec[0]=262144;
  { /* scale steps at 2^(1/3) apart from 0.025x to 2x */ static const u16 t3[3]={256,203,161};for(int i=0;i<LV;i++){int k=LV-1-i;int s=(t3[k%3]*2)>>(k/3);levscale[i]=s<4?4:s;levinv[i]=65536/levscale[i];}
    for(int i=0;i<320;i++){int s=i<64?i*4+2:(i-64)*8+4,b=0;for(int l=0;l<LV;l++)if(levscale[l]*9<=s*10)b=l;levof[i]=b;}}
  gfx_init();audio_init();loadhi();lastv=T.vbl;
  for(;;){
    demo=!run_title();
    if(!demo)SFX(1,start,220);
    fade(0,16);
    static int dstage;stage=sector;if(demo){stage=dstage;dstage=(dstage+3)&7;}
    score=0;lives=2;hull=4;ammo=50;kills=0;chain=0;frame=0;ox=0;oy=HOME;vx=vy=bank=turn=roll=pitchs=rx=ry=0;
    for(;;){
      int r=run_stage();
      if(r<0)break;
      if(score>hiscore&&!demo)hiscore=score;
      if(r){hull=4;if(!demo){if(stage==2||stage==5)run_refuel();if(stage==3||stage==7)run_landing();}
        stage++;if(stage==8){
          show_picture(a_ending);music(M_ENDING);engvol=0;save();for(int i=-16;i<0;i++){bright=i;no=0;wait_flip(0);}bright=0;
          for(int t=0;t<1500;t++){readkeys();no=0;bigc(8,"SKIES CLEAR");textc(30,"THE GATE IS DOWN. COME HOME.");text(70,140,"SCORE");num(120,140,score,7);wait_flip(0);if(t>120&&hit)break;}
          fade(0,-16);break;}
        continue;}
      if(demo)break;
      if(lives-->0){for(int i=0;i<16;i++){bright=i;no=0;render();wait_flip(1);}hull=4;ox=0;oy=HOME;vx=vy=bank=turn=pitchs=0;continue;}
      music(M_OVER);save();clear_all();T.state=2;lives=0;banner="GAME OVER";bannert=9999;wave=1;inv=0;bright=0;
      {int cont=0;for(int t=0;t<600;t++){readkeys();spd=8*256;render();textc(110,"START  CONTINUE");num(116,122,9-t/60,1);wait_flip(1);if(hit&K_START){cont=1;break;}}
        bannert=0;if(cont){score=0;lives=2;hull=4;ammo=50;continue;}}
      break;
    }
    clear_all();
  }
}

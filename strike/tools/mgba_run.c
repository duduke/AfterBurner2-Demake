/* Headless GBA/GB runner on libmgba.
 * usage: mgba_run rom frames outprefix [events]
 * events: comma list of  frame:KEYS (hold set from that frame), frame!shot, frame?addr[/len] (hex memory dump)
 * KEYS letters: A B s(elect) S(tart) > < ^ v R L ; "-" = none
 * env WAV=path writes audio, FRAMES=dir + EVERY=n dumps raw rgb frames to stdout-less file */
#include <mgba/core/core.h>
#include <mgba/core/log.h>
#include <mgba/core/blip_buf.h>
#include <mgba-util/vfs.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void nolog(struct mLogger*l,int c,enum mLogLevel lv,const char*f,va_list a){(void)l;(void)c;if(lv&(mLOG_FATAL|mLOG_ERROR)){vfprintf(stderr,f,a);fputc('\n',stderr);}}
static struct mLogger lg={.log=nolog};
static int keyof(char c){const char*k="ABsS><^vRL";const char*p=strchr(k,c);return p&&c?1<<(p-k):0;}
int main(int n,char**v){
  if(n<4)return 1; mLogSetDefaultLogger(&lg);
  struct mCore*c=mCoreFind(v[1]); if(!c)return 2; c->init(c); mCoreInitConfig(c,0);
  unsigned w,h; c->desiredVideoDimensions(c,&w,&h);
  color_t*b=calloc(256*256,4); c->setVideoBuffer(c,b,256); mCoreLoadFile(c,v[1]);
  c->setAudioBufferSize(c,4096); c->reset(c); c->desiredVideoDimensions(c,&w,&h);
  int N=atoi(v[2]); char*ev=n>4?v[4]:""; FILE*wav=0,*raw=0; long smp=0; int every=getenv("EVERY")?atoi(getenv("EVERY")):1,from=getenv("FROM")?atoi(getenv("FROM")):0;
  if(getenv("WAV")){wav=fopen(getenv("WAV"),"wb");}
  if(getenv("RAW")){raw=fopen(getenv("RAW"),"wb");}
  blip_t*L=c->getAudioChannel(c,0),*R=c->getAudioChannel(c,1); int rate=c->frequency(c);
  blip_set_rates(L,rate,32768);blip_set_rates(R,rate,32768);
  for(int f=0;f<N;f++){
    while(*ev&&atoi(ev)<=f){ char*p=ev;while(*p>='0'&&*p<='9')p++; char t=*p++; char*e=strchr(p,',');int len=e?e-p:(int)strlen(p);
      if(t==':'){unsigned k=0;for(int i=0;i<len;i++)k|=keyof(p[i]);c->setKeys(c,k);}
      if(t=='!'){char nm[300];snprintf(nm,300,"%s%05d.ppm",v[3],f);FILE*o=fopen(nm,"wb");fprintf(o,"P6 %u %u 255\n",w,h);for(unsigned y=0;y<h;y++)for(unsigned x=0;x<w;x++){color_t q=b[y*256+x];fputc(q&255,o);fputc(q>>8&255,o);fputc(q>>16&255,o);}fclose(o);}
      if(t=='?'){char*q;unsigned a=strtoul(p,&q,16);int l=*q=='/'?atoi(q+1):4;printf("%d %08x:",f,a);for(int i=0;i<l;i++)printf(" %02x",c->busRead8(c,a+i));puts("");}
      if(t=='='){char*q;unsigned a=strtoul(p,&q,16);c->busWrite8(c,a,strtoul(q+1,0,16));}
      ev=e?e+1:p+len; }
    c->runFrame(c);
    short s[8192];int a=blip_samples_avail(L);if(a>4096)a=4096;blip_read_samples(L,s,a,1);blip_read_samples(R,s+1,a,1);if(wav){fwrite(s,4,a,wav);smp+=a;}
    if(raw&&f>=from&&f%every==0)for(unsigned y=0;y<h;y++)for(unsigned x=0;x<w;x++){color_t q=b[y*256+x];fputc(q&255,raw);fputc(q>>8&255,raw);fputc(q>>16&255,raw);}
  }
  if(wav)fclose(wav); /* raw s16le stereo 32768 Hz */
  return 0;}

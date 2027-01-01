/* Headless SameBoy runner, same event syntax as mgba_run.c (GB / GBC). Model comes from the extension: .gbc = CGB-E, .gb = DMG-B.
 * env BOOT = boot rom directory, WAV = raw s16le stereo 32768 Hz output, RAW/FROM/EVERY = raw rgb frames */
#include "gb.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint32_t px[256*224]; static FILE*wav; static int vb;
static uint32_t enc(GB_gameboy_t*g,uint8_t r,uint8_t gr,uint8_t b){return r|gr<<8|b<<16;}
static void smp(GB_gameboy_t*g,GB_sample_t*s){if(wav)fwrite(s,4,1,wav);}
static void vbl(GB_gameboy_t*g,GB_vblank_type_t t){vb=1;}
int main(int n,char**v){
  int cgb=strstr(v[1],".gbc")!=0; GB_gameboy_t*g=GB_init(GB_alloc(),cgb?GB_MODEL_CGB_E:GB_MODEL_DMG_B); char p[300];
  snprintf(p,300,"%s/%s_boot.bin",getenv("BOOT")?getenv("BOOT"):"/opt/kit/SameBoy/build/bin/BootROMs",cgb?"cgb":"dmg"); if(GB_load_boot_rom(g,p))return 2;
  if(GB_load_rom(g,v[1]))return 3; GB_set_rgb_encode_callback(g,enc);GB_set_pixels_output(g,px);GB_set_vblank_callback(g,vbl);GB_debugger_set_disabled(g,true);
  GB_set_turbo_mode(g,true,true); GB_set_color_correction_mode(g,GB_COLOR_CORRECTION_DISABLED);
  if(getenv("WAV")){wav=fopen(getenv("WAV"),"wb");GB_set_sample_rate(g,32768);GB_apu_set_sample_callback(g,smp);}
  FILE*raw=getenv("RAW")?fopen(getenv("RAW"),"wb"):0; int every=getenv("EVERY")?atoi(getenv("EVERY")):1,from=getenv("FROM")?atoi(getenv("FROM")):0;
  static unsigned long pr[65536]; const char*prof=getenv("PROF"); /* PROF=file: cycles spent at each address from frame FROM on */
  int N=atoi(v[2]); char*ev=n>4?v[4]:"";
  /* skip the boot animation so frame numbers match the other runner */
  for(int i=0;i<1500&&!(GB_safe_read_memory(g,0xff50)&1);i++)GB_run_frame(g);
  for(int f=0;f<N;f++){
    while(*ev&&atoi(ev)<=f){ char*q=ev;while(*q>='0'&&*q<='9')q++; char t=*q++; char*e=strchr(q,',');int len=e?e-q:(int)strlen(q);
      if(t==':'){static const char K[]="><^vABsS";for(int k=0;k<8;k++)GB_set_key_state(g,k,memchr(q,K[k],len)!=0);}
      if(t=='!'){char nm[300];snprintf(nm,300,"%s%05d.ppm",v[3],f);FILE*o=fopen(nm,"wb");fprintf(o,"P6 160 144 255\n");for(int i=0;i<160*144;i++){fputc(px[i]&255,o);fputc(px[i]>>8&255,o);fputc(px[i]>>16&255,o);}fclose(o);}
      if(t=='?'){char*z;unsigned a=strtoul(q,&z,16);int l=*z=='/'?atoi(z+1):4;printf("%d %08x:",f,a);for(int i=0;i<l;i++)printf(" %02x",GB_safe_read_memory(g,a+i));puts("");}
      if(t=='='){char*z;unsigned a=strtoul(q,&z,16);GB_write_memory(g,a,strtoul(z+1,0,16));}
      ev=e?e+1:q+len; }
    vb=0; if(prof&&f>=from){while(!vb){unsigned pc=GB_get_registers(g)->pc;pr[pc]+=GB_run(g);}} else while(!vb)GB_run(g);
    if(raw&&f>=from&&f%every==0)for(int i=0;i<160*144;i++){fputc(px[i]&255,raw);fputc(px[i]>>8&255,raw);fputc(px[i]>>16&255,raw);}
  }
  if(prof){FILE*o=fopen(prof,"w");for(int i=0;i<65536;i++)if(pr[i])fprintf(o,"%x %lu\n",i,pr[i]);fclose(o);}
  if(wav)fclose(wav); return 0;}

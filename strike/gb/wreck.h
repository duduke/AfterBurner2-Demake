/* flames and smoke on a jet that is going down, and on the pieces of it */
#ifdef CGB
#define A_FIRE P_FIRE
#else
#define A_FIRE 0
#endif
static void burning(void){
  uint8_t f=frame&7;
  half2(plx-4+(frame&8),(uint8_t)(ply-9)-f,ID_BOOMS0,(frame&2?S_FLIPY:0)|A_FIRE);
  one(plx-8+((uint8_t)(frame+(frame<<2))&15),(uint8_t)(ply-20)-(f<<1),ID_SMK0,A_FIRE);
  one(plx+6-((uint8_t)(frame+(frame<<1))&15),(uint8_t)(ply-28)-f,ID_SMK0,A_FIRE);
}
static void wreck(void){   /* three of the twelve pieces burn */
  uint8_t k=frame&3; if(k==3)return; k=k==0?0:k==1?5:8; if(!dby[k])return;
  half2(dbx[k],dby[k]-6,ID_BOOMS0,A_FIRE);
}

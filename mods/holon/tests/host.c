/* A fake host for holon.c: one Pokemon in the party (an Oshawott whose
 * record is shuffled), Kyurem's level-up moves as a little table, and the
 * port's own record checks (sdk/mod_export.c) on what the mod builds. */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "eidos_wasm.h"
int bw_mod_mon_unpack(const void *buf, uint32_t size, void *record);
int bw_mod_mon_record_ok(const void *record);
static const uint8_t ord[24][4]={{0,1,2,3},{0,1,3,2},{0,2,1,3},{0,3,1,2},{0,2,3,1},{0,3,2,1},{1,0,2,3},{1,0,3,2},{2,0,1,3},{3,0,1,2},{2,0,3,1},{3,0,2,1},{1,2,0,3},{1,3,0,2},{2,1,0,3},{3,1,0,2},{2,3,0,1},{3,2,0,1},{1,2,3,0},{1,3,2,0},{2,1,3,0},{3,1,2,0},{2,3,1,0},{3,2,1,0}};
static void xr(uint8_t*d,uint32_t n,uint32_t s){for(uint32_t i=0;i+1<n;i+=2){s=s*0x41C64E6Du+0x6073u;uint32_t v=s>>16;d[i]^=v;d[i+1]^=v>>8;}}
static uint8_t tmpl[16+0xDC];
static uint32_t OTID=0x1234ABCDu;
static uint8_t imported[16+0xDC]; static int n_import;
static void make_template(void){
  uint8_t plain[128]={0}, rec[0xDC]={0}; uint32_t pid=0x000A0000u|0x1357; /* sv = 5 */
  plain[0]=501&255; plain[1]=501>>8; memcpy(plain+4,&OTID,4); plain[0x0F]=2; /* English */
  const char *ot="TORCHIC"; for(int i=0;i<7;i++){plain[0x60+2*i]=ot[i];} plain[0x60+14]=0xFF; plain[0x60+15]=0xFF;
  plain[0x73]=26; plain[0x74]=11; plain[0x75]=30; plain[0x78]=0x10; plain[0x7C]=0x80|5; plain[0x57]=21;
  uint32_t sv=((pid&0x3E000)>>13)%24; uint8_t *b=rec+8;
  for(int i=0;i<4;i++) memcpy(b+ord[sv][i]*32, plain+i*32, 32);   /* the game's way: plain i at stored ord[sv][i] */
  uint16_t sum=0; for(int i=0;i<128;i+=2) sum+=b[i]|(b[i+1]<<8);
  memcpy(rec,&pid,4); rec[6]=sum; rec[7]=sum>>8; xr(b,128,sum); xr(rec+0x88,0xDC-0x88,pid);
  memcpy(tmpl+16,rec,0xDC);
}
void eidos_log(const char*t,uint32_t n){printf("log: %.*s\n",(int)n,t);}
int32_t eidos_on(uint32_t k,uint32_t h){(void)k;(void)h;return 0;}
void eidos_on_frame(uint32_t f){(void)f;}
uint64_t eidos_ticks_ms(void){return 12345;}
static uint64_t st; void eidos_rand_seed(uint64_t s){st=s;}
uint32_t eidos_rand_next(void){st+=0x9E3779B97F4A7C15ull;uint64_t z=st;z=(z^(z>>30))*0xBF58476D1CE4E5B9ull;z=(z^(z>>27))*0x94D049BB133111EBull;return (uint32_t)((z^(z>>31))>>32);}
static int have_old; static uint32_t old_species=646; static int g_dex, g_dex_sets;
int32_t eidos_dex_caught(uint32_t sp){ return sp==715 ? g_dex : 0; }
uint32_t eidos_party_count(void){return 1+have_old+n_import;}
int32_t eidos_battle_ref(uint32_t a,uint32_t b,EidosMonRef*o){(void)a;(void)b;(void)o;return -1;}
int32_t eidos_party_ref(uint32_t s,EidosMonRef*o){memset(o,0,sizeof *o);o->slot=s;return s<1+have_old+n_import?0:-1;}
int32_t eidos_party_get(uint32_t h,uint32_t p,uint32_t si,uint32_t bx,uint32_t sl,uint32_t f,uint32_t*o){(void)h;(void)p;(void)si;(void)bx;
  if(sl==0){ if(f==EIDOS_MON_FIELD_SPECIES){*o=501;return 0;} if(f==EIDOS_MON_FIELD_OT_ID){*o=OTID;return 0;} if(f==EIDOS_MON_FIELD_FATEFUL){*o=0;return 0;} }
  if(sl==1&&have_old){ if(f==EIDOS_MON_FIELD_SPECIES){*o=old_species;return 0;} if(f==EIDOS_MON_FIELD_OT_ID){*o=OTID;return 0;} if(f==EIDOS_MON_FIELD_FATEFUL){*o=1;return 0;} }
  if(f==EIDOS_MON_FIELD_MAX_HP){*o=300;return 0;} *o=0; return 0;}
int32_t eidos_party_set(uint32_t h,uint32_t p,uint32_t si,uint32_t bx,uint32_t sl,uint32_t f,uint32_t v){(void)h;(void)p;(void)si;(void)bx;(void)sl;printf("party_set slot %u field %u = %u\n",sl,f,v); if(f==EIDOS_MON_FIELD_SPECIES){ if(sl==1) old_species=v; if(v==715){ g_dex=1; g_dex_sets++; } } return 0;}
uint32_t eidos_box_count(void){return 0;}
int32_t eidos_box_ref(uint32_t b,uint32_t s,EidosMonRef*o){(void)b;(void)s;(void)o;return -1;}
int32_t eidos_box_get(uint32_t h,uint32_t p,uint32_t si,uint32_t bx,uint32_t sl,uint32_t f,uint32_t*o){(void)h;(void)p;(void)si;(void)bx;(void)sl;(void)f;(void)o;return -1;}
int32_t eidos_mon_from_box(uint32_t b,uint32_t s){(void)b;(void)s;return 0;}
int32_t eidos_mon_to_box_n(uint32_t h,uint32_t p,uint32_t si,uint32_t bx,uint32_t sl,uint32_t b){(void)h;(void)p;(void)si;(void)bx;(void)sl;(void)b;return 0;}
int32_t eidos_mon_export(uint32_t h,uint32_t p,uint32_t si,uint32_t bx,uint32_t sl,void*buf,uint32_t n){(void)h;(void)p;(void)si;(void)bx;(void)sl;memcpy(tmpl,"BWPM",4);memcpy(buf,tmpl,n<sizeof tmpl?n:sizeof tmpl);return sizeof tmpl;}
/* Kyurem's level-up table, a stand-in: (move, level) */
static const int lv[][2]={{196,1},{82,1},{423,8},{246,15},{225,22},{58,29},{355,36},{326,43},{406,50},{558,57},{559,64},{549,71},{59,78},{551,85},{550,92}};
int32_t eidos_species_learns(uint32_t sp,uint32_t f,uint32_t m,uint32_t L){(void)f;if(sp!=715)return -1;for(unsigned i=0;i<sizeof lv/sizeof lv[0];i++)if(lv[i][0]==(int)m&&lv[i][1]<=(int)L)return 1;return 0;}
int32_t eidos_species_value(uint32_t sp,uint32_t f,uint32_t*o){(void)sp;if(f==23){*o=5;return 0;}if(f==20){*o=255;return 0;}if(f==26){*o=163;return 0;}return -1;}
int32_t eidos_move_value(uint32_t m,uint32_t f,uint32_t*o){(void)f;*o=m%2?10:5;return 0;}
int32_t eidos_mon_import(const void*buf,uint32_t n,EidosMonRef*o){memcpy(imported,buf,n);n_import=1;memset(o,0,sizeof *o);o->place=EIDOS_MON_PARTY;o->slot=1;return 0;}
int32_t eidos_mon_recalc(uint32_t h,uint32_t p,uint32_t si,uint32_t bx,uint32_t sl){(void)h;(void)p;(void)si;(void)bx;(void)sl;return 0;}
void eidos_message(const char*t){printf("message: %s\n",t);}
int32_t eidos_battle_wild(void){return -1;}
int32_t eidos_popup(const char*a,const char*b,uint32_t i){printf("popup[%u]: %s: %s\n",i,a,b);return 0;}
void frame_for_test(void);
void flags_test(void);
int main(int argc,char**argv){ if(argc>1&&argv[1][0]=='f'){flags_test();return 0;}
  have_old=argc>1; if(argc>1&&argv[1][0]=='h') old_species=715;
  make_template(); eidos_mod_start();
  /* save.load, then frames */
  for(int k=0;k<31;k++) frame_for_test(); frame_for_test();
  if(!n_import){printf("dex caught %d (species writes %d)\n",g_dex,g_dex_sets);printf(have_old?"no import (old one upgraded, species now %u)\n":"FAIL nothing imported\n",old_species);return have_old?0:1;}
  uint8_t rec[0xDC]; int u=bw_mod_mon_unpack(imported,sizeof imported,rec);
  printf("port unpack: %d, port record check: %d\n",u,bw_mod_mon_record_ok(rec));
  uint32_t pid; memcpy(&pid,rec,4); uint16_t sum=rec[6]|(rec[7]<<8); uint8_t *b=rec+8; xr(b,128,sum); xr(rec+0x88,0xDC-0x88,pid);
  printf("sv %u  species %u  otid %08X  exp %u  ability %u  lang %u\n",((pid&0x3E000)>>13)%24,b[0]|(b[1]<<8),b[4]|(b[5]<<8)|(b[6]<<16)|(b[7]<<24),b[8]|(b[9]<<8)|(b[10]<<16)|(b[11]<<24),b[0x0D],b[0x0F]);
  printf("moves"); for(int i=0;i<4;i++) printf(" %u(pp %u)",b[0x20+2*i]|(b[0x21+2*i]<<8),b[0x28+i]); printf("\n");
  printf("fateful/gender %u nature %u  ivs %08X\n",b[0x38],b[0x39],b[0x30]|(b[0x31]<<8)|(b[0x32]<<16)|(b[0x33]<<24));
  printf("name "); for(int i=0;i<11;i++){uint16_t c=b[0x40+2*i]|(b[0x41+2*i]<<8); if(c==0xFFFF)break; putchar(c);} printf("  OT "); for(int i=0;i<8;i++){uint16_t c=b[0x60+2*i]|(b[0x61+2*i]<<8); if(c==0xFFFF)break; putchar(c);}
  printf("  met %u-%u-%u loc %u ball %u metlv %u otfemale %u origin %u party lv %u\n",b[0x73],b[0x74],b[0x75],b[0x78]|(b[0x79]<<8),b[0x7B],b[0x7C]&0x7F,b[0x7C]>>7,b[0x57],rec[0x88+4]);
  uint32_t x=(OTID&0xFFFF)^(OTID>>16)^(pid&0xFFFF)^(pid>>16); printf("shiny value %u (shiny below 8)\n",x);
  return 0;}

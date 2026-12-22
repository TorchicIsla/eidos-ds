#include <stdio.h>
#include <stdint.h>
#include <string.h>
static uint8_t F[0x1000];
int32_t eidos_flag(uint32_t f, uint32_t *o){ *o=F[f]; return 0; }
int32_t eidos_flag_set(uint32_t f, uint32_t v){ F[f]=v!=0; return 0; }
int32_t t_route(uint32_t z); int32_t t_cleared(void);
#ifndef DEBUGB
#define DEBUGB 1
#endif
void flags_test(void){
  int ok=1;
#define CHK(c,msg) do{ printf("%-60s %s\n",msg,(c)?"ok":"FAIL"); ok&=!!(c);}while(0)
#define HIDE F[0x3F0]
#define BATTLE_KO() (F[0x3F2]=1, HIDE=1)            /* what the script does */
  memset(F,0,sizeof F);
  t_route(317); CHK(HIDE==1,"gate closed (lesson not done): hidden");
  F[0x203]=1; t_route(317); CHK(HIDE==0,"gate open: there, first time (release too)");
  BATTLE_KO(); t_route(318); CHK(HIDE==1,"knocked out, other zone: untouched");
  t_route(317); CHK(HIDE==(DEBUGB?0:1), DEBUGB?"knocked out, back on the route (debug): back":"knocked out, back on the route (release): still gone");
  BATTLE_KO(); t_cleared(); t_route(317); CHK(HIDE==0,"knocked out, Hall of Fame, back on the route: back");
  F[0x3F2]=1; F[0x3F1]=1; HIDE=1; t_cleared(); t_route(317); CHK(HIDE==1,"caught: stays gone, Hall of Fame or not");
  printf(ok?"ALL OK\n":"FAILED\n");
}

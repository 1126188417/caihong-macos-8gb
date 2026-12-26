/* Fixed-size host demonstration. No memory addresses, firmware transport or resets. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static void le(uint8_t *p,uint64_t x,int n){
  for(int i=0;i<n;i++,x>>=8)p[i]=(uint8_t)x;
}
static void emit(uint64_t attempt,uint16_t seq,uint8_t id,uint8_t error){
  uint8_t b[20]={'C','H','1','0'};
  le(b+4,attempt,8);le(b+12,seq,2);b[14]=id;b[15]=error;
  uint32_t c=UINT32_MAX;
  for(int i=0;i<16;i++){
    c^=b[i];
    for(int k=0;k<8;k++)c=(c>>1)^((c&1)?0xedb88320u:0u);
  }
  le(b+16,~c,4);fwrite(b,1,sizeof b,stdout);
}
int main(int argc,char **argv){
  if(argc!=2)return 2;
  uint64_t session=0x1234;
  int end=7,code=0;
  if(!strcmp(argv[1],"timeout")){end=5;code=1;}
  else if(!strcmp(argv[1],"failed")){end=4;code=2;}
  else if(!strcmp(argv[1],"old"))session--;
  else if(strcmp(argv[1],"normal"))return 2;
  for(int i=1;i<=end;i++)emit(session,i,i,i==end?code:0);
  return fflush(stdout)!=0 || ferror(stdout);
}

// Only in-process mocks. No EFI services, storage, clock or device I/O.
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define VOID void
#define STATIC static
#define CONST const
#define IN
#define OUT
#define OPTIONAL
#define TRUE 1
#define FALSE 0
#define EFI_ERROR(x) ((x)!=0)
#define DEBUG(x) ((void)0)
#define REPORT_STATUS_CODE(...) ((void)0)
#define ASSERT_EFI_ERROR(x) assert(!(x))
#define ASSERT(x) assert(x)
#define EFI_TIMER_PERIOD_SECONDS(x) ((x)*10000000ULL)
#define PcdGet16(p) 3
enum {PcdConInConnectOnDemand,PcdSupportInfiniteBootRetries};
static int lazy=1,stop_stall,stop_input,read_count;
#define PcdGetBool(p) ((p)==PcdConInConnectOnDemand && lazy)
#define PlatformBootManagerProcessBootCompletion(p) ((void)0)
#define CopyMem memcpy
#define AllocateZeroPool(n) calloc(1,n)
#define GetDevicePathSize(p) sizeof(*(p))
#define LOAD_OPTION_ACTIVE 1u
#define LOAD_OPTION_CATEGORY 0x1f00u
#define LOAD_OPTION_CATEGORY_BOOT 0u
typedef uint8_t UINT8;
typedef uint16_t UINT16, CHAR16;
typedef uint32_t UINT32;
typedef uint64_t UINT64;
typedef size_t UINTN;
typedef int EFI_STATUS, BOOLEAN;
typedef void *EFI_EVENT;
typedef struct { UINT8 bytes[8]; } EFI_DEVICE_PATH_PROTOCOL;
typedef struct { UINT32 Attributes; EFI_STATUS Status; } EFI_BOOT_MANAGER_LOAD_OPTION;
enum { EFI_SUCCESS, EFI_TIMEOUT, EVT_TIMER, TimerRelative, Aborted };
static void WriteUnaligned16(UINT16 *p, UINT16 x){memcpy(p,&x,sizeof x);}
static void WriteUnaligned32(UINT32 *p, UINT32 x){memcpy(p,&x,sizeof x);}
static int hot,timer,fail_arm,armed,stalls,waits,closes,callbacks,attempts;
static int create(int f,int tpl,void *fn,void *ctx,EFI_EVENT *p){
  assert(f==EVT_TIMER && !armed); *p=&timer; return 0;
}
static int arm(EFI_EVENT e,int type,UINT64 delta){
  assert(e==&timer && type==TimerRelative && delta==10000000);
  armed=!fail_arm; return fail_arm;
}
static int wait_event(UINTN n,EFI_EVENT *p,UINTN *i){
  assert(n==2 && p[0]==&hot && p[1]==&timer);
  if(!armed)_Exit(87); // strict negative: never fake a returning EFI error
  ++waits; *i=hot?0:1; return 0;
}
static int close_event(EFI_EVENT e){assert(e==&timer);armed=0;closes++;return 0;}
static int stall(UINTN us){
  assert(us==1000000);stalls++;
  if(stop_stall){assert(!read_count && stalls==1 && callbacks==1);_Exit(88);}
  return 0;
}
typedef int EFI_INPUT_KEY;
static int read_one(void *self,EFI_INPUT_KEY *key){
  assert(!lazy);read_count++;
  if(stop_input){assert(!stalls && !waits && callbacks==1);_Exit(89);}
  return 1;
}
static struct input {__typeof__(&read_one) ReadKeyStroke;} con={read_one};
static struct {struct input *ConIn;} st={&con},*gST=&st;
static struct {
  __typeof__(&create) CreateEvent;
  __typeof__(&arm) SetTimer;
  __typeof__(&wait_event) WaitForEvent;
  __typeof__(&close_event) CloseEvent;
  __typeof__(&stall) Stall;
} bs={create,arm,wait_event,close_event,stall}, *gBS=&bs;
static void PlatformBootManagerWaitCallback(UINT16 left){assert(left==3-callbacks);callbacks++;}
static EFI_BOOT_MANAGER_LOAD_OPTION *expected[3];
static void EfiBootManagerBoot(EFI_BOOT_MANAGER_LOAD_OPTION *p){
  assert(attempts<3 && p==expected[attempts]); attempts++;
}
#include "bds.inc"
int main(int argc,char **argv){
  if(argc==2){
    if(!strcmp(argv[1],"stall-stop")){stop_stall=1;BdsWait(NULL);}
    else if(!strcmp(argv[1],"input-stop")){lazy=0;stop_input=1;BdsWait(&hot);}
    else if(!strcmp(argv[1],"arm-fail")){lazy=0;fail_arm=1;BdsWait(&hot);}
    return 1;
  }
  BdsWait(NULL);
  assert(stalls==3 && callbacks==4 && !waits && !closes);
  assert(!read_count);lazy=0;callbacks=0; BdsWait(&hot);
  assert(stalls==3 && callbacks==4 && waits==3 && closes==3);
  hot=1;callbacks=0;BdsWait(&hot);
  assert(callbacks==1 && waits==4 && closes==4 && !armed && read_count==4);
  // Real serializer, synthetic path (opaque node + end), no LoadImage.
  EFI_DEVICE_PATH_PROTOCOL path={{1,1,4,0,0x7f,0xff,4,0}};
  UINTN n; UINT8 *raw=BuildLoadOption(&path,&n);
  UINT32 attr; UINT16 len;
  assert(raw && n==6+sizeof(L"UniXNU")+sizeof(path)+sizeof(L"unixnu:firmware"));
  memcpy(&attr,raw,4); memcpy(&len,raw+4,2);
  assert(attr==LOAD_OPTION_ACTIVE && len==sizeof(path));
  assert(!memcmp(raw+6,L"UniXNU",sizeof(L"UniXNU")));
  assert(!memcmp(raw+6+sizeof(L"UniXNU"),&path,len));
  assert(!memcmp(raw+n-sizeof(L"unixnu:firmware"),L"unixnu:firmware",sizeof(L"unixnu:firmware")));
  free(raw);
  EFI_BOOT_MANAGER_LOAD_OPTION opts[]={{0,0},{0x101,0},{attr,Aborted},{attr,0}},menu={1,0};
  // Inactive and APP-category options are skipped. An aborted option falls through.
  expected[0]=&opts[2];expected[1]=&opts[3];expected[2]=&menu;
  assert(!BootBootOptions(opts,2,NULL) && attempts==0);
  assert(!BootBootOptions(opts,4,NULL) && attempts==2);
  attempts=0;
  assert(BootBootOptions(opts,4,&menu) && attempts==3);
  puts("BDS mock OK");
}

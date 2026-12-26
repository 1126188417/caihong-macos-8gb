// Host only. Model the menu event queue, never reset, access USB or use real time.
#include "types.inc"
#include <string.h>
#include <stdlib.h>
#ifndef STRICT
#define STRICT 0
#endif
#define EFI_ABORTED 21
#define VOID void
#define IN
#define BOOLEAN int
#define TRUE 1
#define FALSE 0
#define MIN(a,b) ((a)<(b)?(a):(b))
#define UniXNULog(...) ((void)0)
#define UniXNUUiDrawStatus(...) ((void)0)
#define UniXNUUiDrawEntry(...) ((void)0)
#define DrawCountdown(...) ((void)0)
#define EFI_TIMER_PERIOD_MILLISECONDS(n) (10000ULL*(n))
typedef long long INTN;
typedef void *EFI_EVENT;
typedef struct { unsigned ScanCode,UnicodeChar; } EFI_INPUT_KEY;
enum {SCAN_UP=1,SCAN_DOWN,SCAN_HOME,SCAN_END,SCAN_RIGHT,SCAN_SUSPEND,
      CHAR_CARRIAGE_RETURN=13,CHAR_LINEFEED=10};
enum {UniXNUUiHeadless,UniXNUUiText,UniXNUUiGraphics,TimerPeriodic,TimerCancel,EVT_TIMER,TPL_CALLBACK};
typedef struct {int Mode; UINTN Width, Height; EFI_GRAPHICS_OUTPUT_PROTOCOL *Gop; int Notice[1];} UNIXNU_UI;
typedef struct { UINTN EntryCount, DefaultIndex, RotateSeconds, FallbackTimeout; INTN Timeout; } UNIXNU_CONFIG;
enum {Normal,CreateFail,ArmFail,WaitFail,KeyPress,LostGop,BadStride,BltFail,WaitAfterKey};
static int fault,armed,ticks,done,started,clears,draws,keys,reads,waits,creates,arms,cancels;
static int create(int flags,int tpl,void *a,void *b,EFI_EVENT *out){
  assert(++creates==1);
  if(fault==CreateFail)return 1;
  *out=&armed;return 0;
}
static int timer(EFI_EVENT e,int type,UINTN period){
  assert(e==&armed);
  if(type==TimerCancel){assert(++cancels==1);armed=0;return 0;}
  assert(++arms==1);
  if(fault==ArmFail)return 1;
  assert(period==1000000);armed=1;return 0;
}
static int close_event(EFI_EVENT e){assert(e==&armed && !armed);assert(++done==1);return 0;}
static int wait_event(UINTN n,EFI_EVENT *events,UINTN *which){
  assert(events[0]==&armed && n>=1);
  ++waits;
  // Strict comparison: terminate the process at the illegal call. Never
  // supply a synthetic EFI error to let the firmware escape this wait.
  if(STRICT && !armed)_Exit(86);
  if(!armed || fault==WaitFail || (fault==WaitAfterKey && reads))return 1; // legacy or injected error
  assert(++ticks<=1000);
  *which=(keys && (ticks==10 || ticks==160))?1:0;
  return 0;
}
static int read_key(void *self,EFI_INPUT_KEY *k){
  k->ScanCode=0;k->UnicodeChar=(++reads==1)?'k':13;return 0;
}
typedef struct {EFI_EVENT WaitForKey; __typeof__(&read_key) ReadKeyStroke;} INPUT;
static INPUT input={&keys,read_key};
static struct {INPUT *ConIn;} st={NULL},*gST=&st;
static struct {
  __typeof__(&create) CreateEvent;
  __typeof__(&timer) SetTimer;
  __typeof__(&wait_event) WaitForEvent;
  __typeof__(&close_event) CloseEvent;
} bs={create,timer,wait_event,close_event},*gBS=&bs;
static int CountInputDevices(void){return keys;}
static EFI_GRAPHICS_OUTPUT_BLT_PIXEL mBackground;
static uint8_t pixels[2120][3000];
static int blt(struct GOP *g,EFI_GRAPHICS_OUTPUT_BLT_PIXEL *p,int op,UINTN sx,UINTN sy,
               UINTN x,UINTN y,UINTN w,UINTN h,UINTN delta){
  assert(op==EfiBltVideoFill && x+w<=3000 && y+h<=2120 && !sx && !sy && !delta);
  int color=(p->Blue?1:0)|(p->Green?2:0)|(p->Red?4:0);
  if(!color)clears++;
  else if(started){draws++;if(fault==BltFail)return 1;}
  for(UINTN i=y;i<y+h;i++)memset(&pixels[i][x],color,w);
  return 0;
}
#include "fill.inc"
static void UniXNUUiDrawFrame(UNIXNU_UI *Ui,UNIXNU_CONFIG *Config){
  if(Ui->Mode!=UniXNUUiGraphics)return;
  // Only the full-screen background call is replayed. Not a compositor model.
  if(fault==LostGop){Ui->Gop=NULL;return;}
  FillRect(Ui,0,0,Ui->Width,Ui->Height,mBackground);
}
#include "loop.inc"
#if STRICT == 1
#include "guards.inc"
#endif
int main(void){
  int cases=0;
  for(int mode=0;mode<=2;mode++)for(int duration=12;duration<=36;duration+=24)
  for(fault=Normal;fault<=(STRICT ? WaitAfterKey : BltFail);fault++){
    EFI_GRAPHICS_OUTPUT_MODE_INFORMATION i={3000,2120,3000,PixelBlueGreenRedReserved8BitPerColor};
    MODE m={&i,sizeof(i),0xd5100000,25440000};
    struct GOP g={&m,blt};
    UNIXNU_UI ui={mode,3000,2120,mode==2?&g:NULL,{0}};
    UNIXNU_CONFIG config={2,0,0,duration,duration};
    ticks=done=started=armed=clears=draws=reads=0;
    waits=creates=arms=cancels=0;
    keys=fault==KeyPress || fault==WaitAfterKey;st.ConIn=keys?&input:NULL;
    memset(pixels,0,sizeof(pixels));
    assert(CaihongEarlyMark(&g,0)==0 && pixels[1000][950]==3);
    started=1;
    if(fault==BadStride)i.PixelsPerScanLine=3008;
    UINTN selected=UniXNUMenuRun(&ui,&config,TRUE);
    assert(creates==1 && !armed && done==(fault!=CreateFail));
    assert(arms==done && cancels==(done && !(STRICT && fault==ArmFail)));
    if(STRICT==1){
      int failed=(fault>=CreateFail && fault<=WaitFail) || fault==WaitAfterKey;
      assert((selected==config.EntryCount)==failed);
#if STRICT == 1
      assert(main_guard(config,selected)==(failed ? EFI_ABORTED : EFI_SUCCESS));
      assert(tools_guard(config,selected)==(failed ? EFI_ABORTED : EFI_SUCCESS));
#endif
      assert(waits==ticks+(fault==WaitFail || fault==WaitAfterKey));
      if(fault==WaitAfterKey)assert(ticks==10 && reads==1);
    }
    if(fault==KeyPress)assert(ticks==160 && reads==2 && selected==1);
    else if(fault>=CreateFail && fault<=WaitFail)assert(ticks==0);
    else if(fault!=WaitAfterKey)assert(selected==0 && ticks==duration*10);
    if(mode==2 && fault!=LostGop){
      assert(clears==1 && !pixels[1000][950]);
      if(!MARKED || fault==BadStride || fault==BltFail){
        assert(draws==(MARKED && fault==BltFail) && !pixels[55][110]);
      } else {
        assert(draws==3 && pixels[55][110]==3 && pixels[55][220]==5 && pixels[55][340]==6);
      }
    }else assert(!clears && !draws);
    cases++;
  }
  printf("menu variant=%d cases=%d\n",MARKED,cases);
}

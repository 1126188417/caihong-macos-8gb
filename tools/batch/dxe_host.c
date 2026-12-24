/* Host test only. Model the subset of EFI services used by the pinned C code.
 * No EFI ABI, hardware, storage, reset or MMIO operations are available here. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "geometry.inc"
#ifdef NDEBUG
#error Tests require assertions
#endif
#define STATIC static
#define IN
#define OUT
#define EFIAPI
#define DEBUG(args) ((void)0)
#define EFI_ERROR(s) ((s)!=0)
#define FixedPcdGet32(x) (x)
typedef void VOID, EFI_TIMER_ARCH_PROTOCOL, EFI_SYSTEM_TABLE;
typedef void *EFI_HANDLE, *EFI_EVENT;
typedef int EFI_STATUS;
typedef uint32_t UINT32;
typedef uint64_t EFI_PHYSICAL_ADDRESS;
typedef struct { uint64_t Arg0; } ARM_SMC_ARGS;
typedef struct { uint64_t Address; } EFI_MEMORY_REGION_DESCRIPTOR;
typedef struct {
    UINT32 Version, HorizontalResolution, VerticalResolution, PixelsPerScanLine, PixelFormat;
    struct { UINT32 RedMask, GreenMask, BlueMask, ReservedMask; } PixelInformation;
} EFI_GRAPHICS_OUTPUT_MODE_INFORMATION;
typedef struct {
    UINT32 MaxMode, Mode;
    uint64_t SizeOfInfo, FrameBufferBase, FrameBufferSize;
    EFI_GRAPHICS_OUTPUT_MODE_INFORMATION *Info;
} HostMode;
typedef struct { HostMode *Mode; } EFI_GRAPHICS_OUTPUT_PROTOCOL;
static EFI_GRAPHICS_OUTPUT_MODE_INFORMATION info;
static HostMode mode = {.Info=&info};
static EFI_GRAPHICS_OUTPUT_PROTOCOL mFrameBuffer = {&mode};
enum { EFI_SUCCESS=0, EFI_NOT_FOUND, EFI_UNSUPPORTED, EfiResetCold, TimerCancel,
       TimerRelative, EVT_TIMER, EVT_NOTIFY_SIGNAL, TPL_CALLBACK, TPL_NOTIFY,
       ARM_SMC_ID_PSCI_SYSTEM_RESET, PixelBlueGreenRedReserved8BitPerColor, PixelBitMask };
static int gEfiTimerArchProtocolGuid, gEfiGraphicsOutputProtocolGuid;
static int gEfiEventExitBootServicesGuid, gEfiEventReadyToBootGuid;
typedef void (*Notify)(EFI_EVENT,void *);
enum { OK, NO_TIMER, NO_EVENT, NO_EXIT, NO_ARM, NO_READY, NO_GOP, EXIT, NO_MODE, NO_INFO };
static int fault, smc, cold, closed, lookup;
static uint64_t ticks;
static Notify deadline, ready, leave;
static void LocateMemoryRegionByName(const char *name, EFI_MEMORY_REGION_DESCRIPTOR *p) {
    p->Address = !strcmp(name,"Display_Reserved") ? DISPLAY_BASE : 0;
}
static void ArmCallSmc(ARM_SMC_ARGS *a) {
    assert(a->Arg0==ARM_SMC_ID_PSCI_SYSTEM_RESET);
    ++smc; /* deliberately return so the fallback is exercised */
}
static void reset(int kind,int status,int bytes,void *data) {
    assert(kind==EfiResetCold && !status && !bytes && !data);
    ++cold;
}
static int locate(int *key, void *unused, void **p) {
    if(key==&gEfiTimerArchProtocolGuid) { *p=key; return fault==NO_TIMER; }
    assert(key==&gEfiGraphicsOutputProtocolGuid);
    ++lookup;
    *p=&mFrameBuffer;
    return fault==NO_GOP;
}
static int event(int mask,int tpl, Notify cb,void *ctx, EFI_EVENT *ev) {
    if(fault==NO_EVENT) return 1;
    deadline=cb; *ev=&deadline; return 0;
}
static int event_ex(int mask,int tpl, Notify cb,void *ctx,int *group,EFI_EVENT *ev) {
    if(group==&gEfiEventReadyToBootGuid) {
        if(fault==NO_READY) return 1;
        ready=cb; *ev=&ready;
    } else {
        assert(group==&gEfiEventExitBootServicesGuid);
        if(fault==NO_EXIT) return 1;
        leave=cb; *ev=&leave;
    }
    return 0;
}
static int close_event(EFI_EVENT ev) {
    if(ev==&deadline) deadline=NULL;
    else { assert(ev==&leave); leave=NULL; }
    closed++; return 0;
}
static int timer(EFI_EVENT ev,int type,uint64_t n) {
    assert(ev==&deadline && (type==TimerRelative || (type==TimerCancel && n==0)));
    if(fault==NO_ARM) return 1;
    ticks=n; return 0;
}
static struct {
    __typeof__(&locate) LocateProtocol;
    __typeof__(&event) CreateEvent;
    __typeof__(&event_ex) CreateEventEx;
    __typeof__(&close_event) CloseEvent;
    __typeof__(&timer) SetTimer;
} bs={locate,event,event_ex,close_event,timer}, *gBS=&bs;
static struct { __typeof__(&reset) ResetSystem; } rt={reset}, *gRT=&rt;
#include "reviewed.inc"

int main(void) {
    uint64_t base=0;
    UINT32 w=0,h=0,bpp=0;
    assert(!GetFrameBufferInfos(&base,&w,&h,&bpp));
    assert(!SetFrameBufferModeDetails(base,w,h,bpp));
    assert(mode.FrameBufferBase==DISPLAY_BASE && mode.FrameBufferSize==25440000);
    assert(info.HorizontalResolution==3000 && info.VerticalResolution==2120);
    assert(info.PixelsPerScanLine==3000 && info.PixelFormat==PixelBlueGreenRedReserved8BitPerColor);
    assert(SetFrameBufferModeDetails(base,w,h,12)==EFI_UNSUPPORTED);
    assert(!SetFrameBufferModeDetails(base,w,h,bpp));
    for(fault=OK;fault<=NO_INFO;fault++){
        smc=cold=closed=lookup=ticks=0;
        deadline=ready=leave=NULL; mDeadline=NULL;
        mFrameBuffer.Mode=fault==NO_MODE?NULL:&mode;
        mode.Info=fault==NO_INFO?NULL:&info;
        int status=PadProbeResetEntry(NULL,NULL);
        if(fault>=NO_TIMER && fault<=NO_ARM) {
            assert(status && !ticks && !deadline && !leave && !ready);
            assert(closed==(fault==NO_ARM?2:fault==NO_EXIT?1:0));
            continue;
        }
        assert(!status && ticks==900000000ULL && deadline && leave);
        assert((ready!=NULL)==(fault!=NO_READY));
        if(ready) ready(NULL,NULL);
        assert(lookup==(fault!=NO_READY) && !smc && !cold);
        if(fault==EXIT) {
            leave(NULL,NULL);
            assert(!deadline && !mDeadline && !ticks && closed==1 && !cold && !smc);
        } else {
            deadline(NULL,NULL);
            assert(smc==1 && cold==1);
        }
    }
    puts("10 probe scenarios; 90 s timer; GOP BGRX 3000 x 2120, 12000 B/row");
    return 0;
}

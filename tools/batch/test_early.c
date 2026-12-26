// Host-only GOP mock. No hardware address is dereferenced.
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#define STATIC static
#define EFI_ERROR(s) ((s)!=0)
typedef unsigned long long UINTN;
typedef int EFI_STATUS;
enum {EFI_SUCCESS,EFI_UNSUPPORTED,PixelBlueGreenRedReserved8BitPerColor,EfiBltVideoFill};
typedef struct { uint8_t Blue, Green, Red, Reserved; } EFI_GRAPHICS_OUTPUT_BLT_PIXEL;
typedef struct { UINTN HorizontalResolution,VerticalResolution,PixelsPerScanLine,PixelFormat; }
  EFI_GRAPHICS_OUTPUT_MODE_INFORMATION;
typedef struct { EFI_GRAPHICS_OUTPUT_MODE_INFORMATION *Info;
  UINTN SizeOfInfo,FrameBufferBase,FrameBufferSize; } MODE;
typedef struct GOP EFI_GRAPHICS_OUTPUT_PROTOCOL;
typedef int (*Fill)(struct GOP *,EFI_GRAPHICS_OUTPUT_BLT_PIXEL *,int,UINTN,UINTN,UINTN,UINTN,UINTN,UINTN,UINTN);
struct GOP { MODE *Mode; Fill Blt; };
#include "early_gop.inc"
static int calls,fail_at;
static int fill(struct GOP *g,EFI_GRAPHICS_OUTPUT_BLT_PIXEL *p,int op,UINTN sx,UINTN sy,
                UINTN x,UINTN y,UINTN w,UINTN h,UINTN delta) {
    assert(g && op==EfiBltVideoFill && !sx && !sy && !delta && calls<3);
    assert(x==900u+400u*calls && y==920 && w==400 && h==280);
    assert(x+w<=3000 && y+h<=2120 && ((y+h-1)*3000+x+w)*4<=25440000);
    assert(!p->Reserved && p->Red==(calls==0?0:255) &&
           p->Green==(calls==1?0:255) && p->Blue==(calls==2?0:255));
    return ++calls==fail_at ? 9 : 0;
}
int main(void) {
    EFI_GRAPHICS_OUTPUT_MODE_INFORMATION info={3000,2120,3000,PixelBlueGreenRedReserved8BitPerColor};
    MODE m={&info,sizeof(info),0xd5100000,25440000};
    struct GOP g={&m,fill};
    assert(CaihongEarlyMark(&g,7)==7 && !calls);
    assert(CaihongEarlyMark(NULL,0)==EFI_UNSUPPORTED && !calls);
#define BAD(field,val) do { __typeof__(field) saved=field; field=val; \
    assert(CaihongEarlyMark(&g,0)==EFI_UNSUPPORTED && !calls); field=saved; } while(0)
    BAD(g.Mode,NULL); BAD(g.Blt,NULL); BAD(m.Info,NULL); BAD(m.SizeOfInfo,0);
    BAD(m.FrameBufferBase,0); BAD(m.FrameBufferSize,25439999); BAD(m.FrameBufferSize,25507840);
    BAD(info.HorizontalResolution,2999); BAD(info.VerticalResolution,2121);
    BAD(info.PixelsPerScanLine,3008); BAD(info.PixelFormat,0);
    for(fail_at=1;fail_at<=3;fail_at++){
        calls=0;
        assert(CaihongEarlyMark(&g,0)==9 && calls==fail_at);
    }
    calls=fail_at=0;
    assert(CaihongEarlyMark(&g,0)==0 && calls==3);
    puts("17 GOP cases: 13 no-draw, 3 stop-on-error, 1 three-color mark");
}

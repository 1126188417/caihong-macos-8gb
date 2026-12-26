"""Run six host registration scenarios using the pinned SimpleFb.c passed as input.
Does not run the driver binary. ASSERT_EFI_ERROR is nonfatal in this model.
"""
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/batch"))
from early import HERE, mark_source
from subprocess import run
if len(sys.argv)!=2:
    raise SystemExit("Usage: python3 -I -B tests/check_gop_registration.py /path/to/SimpleFb.c")
original=Path(sys.argv[1]).read_bytes()
text=mark_source(original)
wrapper=text[text.index("EFI_STATUS\nEFIAPI\nRegisterFrameBuffer ("):]
mock=(HERE/"test_early.c").read_text().split("int main(void)")[0]
mock+="""
#define IN
#define EFIAPI
#define EFI_HANDLE void*
#define EFI_SYSTEM_TABLE void
#define EFI_PHYSICAL_ADDRESS uint64_t
#define UINT32 uint32_t
#define VOID void
#define DEBUG(x) ((void)0)
#define ASSERT_EFI_ERROR(x) ((void)0)
static int phase,fail,installations,freed;
static EFI_GRAPHICS_OUTPUT_MODE_INFORMATION info={3000,2120,3000,PixelBlueGreenRedReserved8BitPerColor};
static MODE m={&info,sizeof(info),0xd5100000,25440000};
static struct GOP mFrameBuffer={&m,fill};
static int next(void){ return ++phase==fail ? 11 : 0; }
static int GetFrameBufferInfos(uint64_t *b,uint32_t *w,uint32_t *h,uint32_t *d){
 *b=m.FrameBufferBase;*w=3000;*h=2120;*d=32;return next();
}
static int AllocateGopMemory(void){return next();}
static int SetFrameBufferModeDetails(uint64_t b,uint32_t w,uint32_t h,uint32_t d){return next();}
static int CreateFrameBufferConfig(uint64_t b){return next();}
static int install(void **h,...){installations++;return next();}
static struct {__typeof__(&install) InstallMultipleProtocolInterfaces;} bs={install},*gBS=&bs;
static int gEfiDevicePathProtocolGuid, DisplayDevicePath, gEfiGraphicsOutputProtocolGuid;
static void FreeMemoryBuffers(void){freed++;}
"""
test="""
int main(void){
 for(fail=0;fail<=5;++fail){
   phase=installations=freed=calls=0;
   int status=RegisterFrameBuffer(NULL,NULL);
   assert(phase==(fail?fail:5));
   assert(freed==(fail>=2 && fail<=4));
   assert(installations==(fail==0||fail==5));
   assert(calls==(fail==0?3:0));
   assert(status==(fail>=1 && fail<=4?11:0));
 }
 puts("6 registration paths passed. Injected install error: driver returns success, 0 draws.");
}
"""
with tempfile.TemporaryDirectory() as td:
    out=Path(td)
    (out/"reg.c").write_text(mock+wrapper+test)
    run(["gcc","-Wall","-Werror","-I",str(HERE),str(out/"reg.c"),"-o",str(out/"reg")],check=True)
    run([str(out/"reg")],check=True)

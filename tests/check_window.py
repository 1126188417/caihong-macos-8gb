"""Host test for caihong 8GB. Never reads a device or builds boot media.

Use a local copy of UniXNU at 429d337ca53c8f88759710c4daf35bd6ff502f5f.
Its drivers/DarwinBoot submodule must be at 5243c68ec332a227fe3680cd5da6d5a0e127035c.
Run python3 tests/check_window.py PATH_TO_UNIXNU PREFIX USED
where PREFIX and USED are the decimal numbers on the 6 GiB with exclusions
line of the Caihong 8GB loader fit run. The 208 MiB stress line works too.
The input is the unmodified exclusion logic, with host DT reads and a scratch
table standing in for early VM services. No firmware or kernel entry runs.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

HOST = r"""
#include <stdint.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
#include <stdbool.h>
#include <stdio.h>
#include <setjmp.h>
typedef uint8_t UINT8;
typedef uint32_t UINT32;
typedef uint64_t UINT64, pmap_paddr_t;
typedef size_t UINTN;
typedef int BOOLEAN, DTEntry;
typedef struct { uint64_t topOfKernelData; } boot_args;
typedef struct {
    UINT32 Type;
    UINT64 PhysicalStart, VirtualStart, NumberOfPages, Attribute;
} EFI_MEMORY_DESCRIPTOR;
enum { EfiReservedMemoryType,EfiLoaderCode,EfiLoaderData,EfiBootServicesCode,
       EfiBootServicesData,EfiRuntimeServicesCode,EfiRuntimeServicesData,EfiConventionalMemory };
#define EFI_PAGE_SIZE 4096
#define STATIC static
#define CONST const
#define VOID void
#define TRUE 1
#define FALSE 0
#define MAX_UINT64 UINT64_MAX
#define PAGE_MASK 16383U
#define MAX(x,y) ((x)>(y)?(x):(y))
#define MIN(x,y) ((x)<(y)?(x):(y))
#define SECURITY_READ_ONLY_LATE(t) t
#define kSuccess 0
#define MiB (1ULL<<20)
static const uint64_t gPhysBase=0x880000000ULL, mem_size=6144*MiB;
static uint64_t avail_start;
// One-byte skew forces the reader to handle unaligned records.
static uint8_t records[1025];
static jmp_buf stop;
#define panic(...) longjmp(stop,1)
static UINT64 ReadUnaligned64(const void *p){UINT64 x; memcpy(&x,p,8);return x;}
static void WriteUnaligned64(void *p,UINT64 x){memcpy(p,&x,8);}
static int SecureDTLookupEntry(void *root,const char *name,DTEntry *out){
    *out=1;
    return root!=NULL || strcmp(name,"/chosen");
}
static int SecureDTGetProperty(DTEntry d,const char *name,void const **out,unsigned *size){
    *out=records+1;
    *size=1024;
    return d!=1 || strcmp(name,"darwinboot-memory-excluded");
}
static void *phystokv(uint64_t pa);
"""
TEST = r"""
static arm_vm_excluded_range_t scratch[64];
static void *phystokv(uint64_t pa){
    if(pa!=avail_start) abort();
    return scratch;
}
#define CHECK(c) do { if(!(c)){fprintf(stderr,"check failed on line %d: %s\n",__LINE__,#c);exit(1);} } while(0)
static int accepts(uint64_t top){
    avail_start=top;
    boot_args args={top};
    if(setjmp(stop)) return 0;
    arm_vm_excluded_count=0;
    arm_vm_excluded_size=0;
    arm_vm_excluded_init(&args);
    return 1;
}
int main(int argc,char **argv){
    CHECK(argc==3);
    uint64_t prefix=strtoull(argv[1],NULL,10), used=strtoull(argv[2],NULL,10);
    uint64_t reserve=ARM_VM_EXCLUDED_RESERVE(mem_size);
    CHECK(reserve==96*MiB && reserve==DARWIN_WINDOW_RESERVE(mem_size));
    CHECK(prefix<32*MiB && used>0 && used<=759*MiB && !((prefix+used)&PAGE_MASK));
    uint64_t head=prefix+used+reserve;
    EFI_MEMORY_DESCRIPTOR map[]={
        {7,0x880000000ULL,0,759*MiB/4096,0},
        {7,0x8b0000000ULL,0,95*MiB/4096,0},
        {7,0x8c0000000ULL,0,5120*MiB/4096,0}
    };
    uint64_t usable=0,excluded=0,ext=0;
    uint8_t outside[1024];
    uint64_t start=DarwinWindowStart(map,sizeof(map),sizeof(map[0]),32*MiB,0,head,mem_size,UINT64_MAX,0,&usable);
    CHECK(start==gPhysBase && start+mem_size==0xa00000000ULL);
    CHECK(DarwinOutsideRanges(map,sizeof(map),sizeof(map[0]),start,mem_size,16384,16384,outside,64,&ext)==0 && !ext);
    CHECK(DarwinWindowExclusions(map,sizeof(map),sizeof(map[0]),start,mem_size,records+1,64,&excluded)==2);
    CHECK(usable==5974*MiB && excluded==170*MiB);
    CHECK(accepts(start+prefix+used));
    CHECK(arm_vm_excluded_count==2 && arm_vm_excluded_size==excluded);
    CHECK(arm_vm_excluded_table_pa==start+prefix+used);
    CHECK(scratch[0].base==0x8af700000ULL && scratch[0].end==0x8b0000000ULL);
    CHECK(scratch[1].base==0x8b5f00000ULL && scratch[1].end==0x8c0000000ULL);
    CHECK(arm_vm_excluded_bytes(start,start+head)==0);
    CHECK(accepts(start+759*MiB-reserve));
    CHECK(!accepts(start+759*MiB-reserve+16384));
    // A 4 KiB firmware reservation on the last 16 KiB boot page must also fail.
    WriteUnaligned64(records+1+32,start+head-4096);
    WriteUnaligned64(records+1+40,4096);
    CHECK(!accepts(start+prefix+used));
    printf("PASS modeled high banks only, head %llu bytes, remaining %llu bytes, two unsafe cases rejected\n",
           (unsigned long long)head,(unsigned long long)(759*MiB-head));
}
"""


def checked(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"source changed: {path.name}")
    return data.decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("unixnu", type=Path)
    parser.add_argument("prefix", type=int)
    parser.add_argument("used", type=int)
    args = parser.parse_args()
    if not (0 <= args.prefix < 32 << 20 and 0 < args.used <= 759 << 20):
        parser.error("invalid layout size")
    patch = checked(args.unixnu / "profiles/os/macos-27.3-26C5035r/patches/xnu-12377/window-memory-excluded-ranges.patch",
                    "a53fdc0d23cdac9d8764e81e64a37cbfa8cb46967ea1151ca7eedd20467fb9e0")
    header = checked(args.unixnu / "drivers/DarwinBoot/DarwinBootPkg/Driver/MemoryWindow.h",
                     "833d60623dfe9c4ecd09fcb2653a7b68c64b4787f0a45e2a6b9526ce2b5046da")
    # Only the added range declarations and functions in the digest-pinned patch.
    lines = patch.splitlines()
    body = "\n".join(s[1:] for s in lines[181:313] if s.startswith("+"))
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "test.c"
        binary = Path(tmp) / "test"
        source.write_text("\n".join([HOST, header, body, TEST]))
        subprocess.run(["cc", "-std=c11", "-O2", "-Wall", "-Werror", source, "-o", binary], check=True)
        result = subprocess.run([binary, str(args.prefix), str(args.used)])
        if result.returncode:
            raise SystemExit("model rejected the supplied geometry")


if __name__ == "__main__":
    main()

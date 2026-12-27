// Host-only service doubles. Only the raw two-sector control may read data.
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
#define VOID void
#define STATIC static
#define CONST const
#define ZeroMem(p,n) memset(p,0,n)
#define CompareMem memcmp
#define MAX_UINT64 UINT64_MAX
#define ALIGN_VALUE(n,s) (((n)+(s)-1)&~((UINT64)(s)-1))
#define EFI_ERROR(n) ((n)!=0)
#define DARWIN_INPUT_COUNT 2
#define DARWIN_INPUT_PAYLOAD_DISK 0
#define DARWIN_INPUT_INITRD 1
#define DARWIN_INPUT_LOCATED 1
#define DARWIN_INPUT_VERIFIED 2
typedef uint64_t UINT64;
typedef uint8_t UINT8;
typedef size_t UINTN;
typedef struct {void *Ramdisk;UINT64 RamdiskSize;void *Volume;} UNIXNU_LOADER_BOOT_REQUEST;
typedef struct {UINT64 Base,Size,State;} DARWIN_LOADER_INPUT;
typedef struct {unsigned LogicalPartition,MediaPresent,BlockSize,MediaId;UINT64 LastBlock;} MEDIA;
typedef struct block {
 MEDIA *Media;
 int (*ReadBlocks)(struct block *,unsigned,UINT64,UINTN,void *);
} EFI_BLOCK_IO_PROTOCOL;
static unsigned reads;
static UINT8 raw[1024];
static UINT64 bytes;
static int read_sector(struct block *b,unsigned id,UINT64 lba,UINTN n,void *buf){
 assert(bytes==sizeof raw && n==512 && lba<2);
 memcpy(buf,raw+lba*512,512);reads++;return 0;
}
static MEDIA media={0,1,512,1,1};
static EFI_BLOCK_IO_PROTOCOL device={&media,read_sector};
static int protocol(void *v,int *g,void **out){*out=&device;return 0;}
static struct {__typeof__(&protocol) HandleProtocol;} bs={protocol},*gBS=&bs;
static int gEfiBlockIoProtocolGuid;
#define EfiGetSystemConfigurationTable(g,p) (*(p)=raw,0)
#define DarwinHobListSize(a,b,c) sizeof raw
#define DarwinHobValue(a,b,c,d) (*(d)=(UINTN)raw,1)
#define DarwinFdtInitrd(a,b,c) (*(b)=(UINTN)raw,*(c)=*(b)+bytes,1)
#include "locate.inc"
static void test(UINT64 n,UINT64 last,unsigned state,unsigned count){
 UNIXNU_LOADER_BOOT_REQUEST request={0};
 DARWIN_LOADER_INPUT inputs[2];
 bytes=n;media.LastBlock=last;reads=0;
 LocateInputs(&request,inputs);
 assert(inputs[0].State==state && reads==count && inputs[1].State==0);
}
int main(void){
 test(1024,1,3,2);
 test(39609000,524287,1,0);
 test(1024,2,1,0);
 media.LogicalPartition=1;
 test(1024,1,1,0);
 puts("raw verified / packed located only / no release inferred");
}

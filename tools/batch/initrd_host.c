// Host process only; no MMIO, allocation at physical addresses or real protocol installation.
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <libfdt.h>
#define STATIC static
#define CONST const
#define VOID void
#define EFIAPI
#define IN
#define OUT
#define TRUE 1
#define FALSE 0
#define DEBUG(x) ((void)0)
#define EFI_ERROR(x) ((x)!=EFI_SUCCESS)
#define SIZE_1MB (1u<<20)
#define SIZE_1GB (1u<<30)
#define MIN(a,b) ((a)<(b)?(a):(b))
#define EFI_SIZE_TO_PAGES(n) (((n)+4095)/4096)
#define EFI_PAGES_TO_SIZE(n) ((n)*4096)
#define ALIGN_VALUE(x,n) (((x)+(n)-1)&~((UINTN)(n)-1))
#define Fdt32ToCpu fdt32_to_cpu
#define Fdt64ToCpu fdt64_to_cpu
#define CpuToFdt32 cpu_to_fdt32
#define CpuToFdt64 cpu_to_fdt64
#define FdtSetProp fdt_setprop
#define FdtCheckHeader fdt_check_header
#define FdtPathOffset fdt_path_offset
#define FdtGetProp fdt_getprop
#define FdtTotalSize fdt_totalsize
#define CompareMem memcmp
#define CopyMem memcpy
#define FreePool free
#define AllocatePool malloc
#define GET_GUID_HOB_DATA_SIZE(h) sizeof(*(h))
#define GET_GUID_HOB_DATA(h) (h)
#define GetFirstGuidHob(g) (&hob)
#define RAM_BLOCK_SIZE 512
#define RD (16u<<20)
#define GAP (15u<<20)
typedef char CHAR8;
typedef uint8_t UINT8;
typedef uint32_t UINT32;
typedef uint64_t UINT64, EFI_LBA, EFI_HOB_GUID_TYPE;
typedef int32_t INT32;
typedef size_t UINTN;
typedef void *EFI_HANDLE;
typedef int EFI_SYSTEM_TABLE,EFI_STATUS,EFI_BLOCK_IO_PROTOCOL;
enum {EFI_SUCCESS,EFI_COMPROMISED_DATA,EFI_NOT_FOUND,EFI_INVALID_PARAMETER,EFI_BAD_BUFFER_SIZE,EFI_MEDIA_CHANGED,EFI_WRITE_PROTECTED,EFI_OUT_OF_RESOURCES};
#ifdef PACKED_HOST
#include "packed_codec.h"
#else
typedef int EFI_DECOMPRESS_PROTOCOL;
#endif
typedef struct {UINTN Address,Length;} EFI_MEMORY_REGION_DESCRIPTOR;
typedef struct {int MediaId,RemovableMedia,MediaPresent,LogicalPartition,ReadOnly,WriteCaching,BlockSize,IoAlign; EFI_LBA LastBlock;} EFI_BLOCK_IO_MEDIA;
static UINT64 hob;
static UINT8 *mem;
static int published;
static UINTN region_length=RD+512;
static UINT32 ReadUnaligned32(const void *p){UINT32 x;memcpy(&x,p,4);return x;}
static UINT64 ReadUnaligned64(const void *p){UINT64 x;memcpy(&x,p,8);return x;}
static void WriteUnaligned64(void *p,UINT64 x){memcpy(p,&x,8);}
static void *AllocateCopyPool(UINTN n,const void *p){void *q=malloc(n);assert(q);return memcpy(q,p,n);}
static int LocateMemoryRegionByName(const char *s,EFI_MEMORY_REGION_DESCRIPTOR *v){
  assert(!strcmp(s,"Kernel"));v->Address=(UINTN)mem;v->Length=region_length;return 0;
}
static int install(void **h,...){assert(!*h);published++;return 0;}
#ifndef PACKED_HOST
static int locate(void *g,void *r,void **p){return EFI_NOT_FOUND;}
#endif
static struct {__typeof__(&install) InstallMultipleProtocolInterfaces;__typeof__(&locate) LocateProtocol;}
   bs={install,locate},*gBS=&bs;
static int gEfiDecompressProtocolGuid,gEfiDevicePathProtocolGuid,gEfiBlockIoProtocolGuid,mDevicePath,mBlockIo;
#ifndef PACKED_HOST
static int ReadPackedChunk(UINT32 index){abort();} // no real decompressor or kernel
#endif
#include "pad.inc"
#include "shared.inc"
#ifdef PACKED_HOST
#include "packed_checks.h"
#else
static void exercise(UINT8 *tree,int pad_expected,int installed){
  published=0;hob=(UINTN)tree;
  assert(PadInitrdEntry(NULL,NULL)==pad_expected);
  assert(hob==(UINTN)tree); // no packed payload to trim
  assert(UniXNURamDiskDxeEntry(NULL,NULL)==EFI_SUCCESS);
  assert(published==installed);
}
int main(int argc,char **argv){
  assert(argc==2);
  FILE *file=fopen(argv[1],"rb");assert(file);
  UINT8 *base=malloc(200000),*tree=malloc(200000);mem=calloc(1,RD+512);
  assert(base && tree && mem);
  assert(fread(base,1,200000,file)==146707);fclose(file);
  assert(fdt_check_header(base)==0 && fdt_totalsize(base)==146707);
  assert(!fdt_open_into(base,tree,200000));
  int node=fdt_path_offset(tree,"/chosen");assert(node>=0);
  assert(!fdt_getprop(tree,node,"linux,initrd-start",NULL));
  exercise(tree,EFI_NOT_FOUND,0);
  assert(!fdt_setprop_u64(tree,node,"linux,initrd-start",(UINTN)mem));
  assert(!fdt_setprop_u64(tree,node,"linux,initrd-end",(UINTN)mem));
  exercise(tree,EFI_COMPROMISED_DATA,0);
  assert(!fdt_setprop_u64(tree,node,"linux,initrd-end",(UINTN)mem+RD));
  assert(!fdt_pack(tree));
  UINTN count=fread(mem,1,RD+1,stdin);assert(count==RD && !ferror(stdin));
  exercise(tree,EFI_NOT_FOUND,1);
  UINT8 sector[512];assert(mMedia.ReadOnly && mMedia.LastBlock==RD/512-1);
  assert(!RamBlockRead(NULL,1,0,512,sector) && !memcmp(sector,mem,512));
  assert(RamBlockWrite(NULL,1,0,512,sector)==EFI_WRITE_PROTECTED);
  assert(RamBlockRead(NULL,1,RD/512,512,sector)==EFI_INVALID_PARAMETER);
  // FDT last: the block device exposes the overlapped tree bytes, not the original zeros.
  UINTN size=fdt_totalsize(tree);assert(size<RD-GAP);
  memcpy(mem+GAP,tree,size);exercise(mem+GAP,EFI_NOT_FOUND,1);
  assert(!RamBlockRead(NULL,1,GAP/512,512,sector) && !memcmp(sector,tree,512));
  // Initrd last: erase just the modelled overlap, not a physical byte.
  memset(mem+GAP,0,size);exercise(mem+GAP,EFI_COMPROMISED_DATA,0);
  // Prepending 512 bytes of synthetic vendor prefix to raw media: no stripping.
  memmove(mem+512,mem,RD);memset(mem,0,512);
  assert(!fdt_setprop_inplace_u64(tree,node,"linux,initrd-end",(UINTN)mem+RD+512));
  exercise(tree,EFI_NOT_FOUND,1);
  assert(!RamBlockRead(NULL,1,0,512,sector) && !memcmp(sector,mem,512));
  assert(!RamBlockRead(NULL,1,1,512,sector) && !memcmp(sector,mem+512,512));
  assert(mem[512+510]==0x55 && mem[512+511]==0xaa && !mem[510]);
  free(mem);free(base);free(tree);
  puts("raw initrd: independent=1 tree-last=1 media-last=0 prefix-preserved=1");
}
#endif

// SPDX-License-Identifier: BSD-2-Clause-Patent
// Host-only ABI adapters. All variables and handles are process-local. No EFI calls.
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define VOID void
#define CONST const
#define STATIC static
#define EFIAPI
#define GLOBAL_REMOVE_IF_UNREFERENCED static
#define IN
#define OUT
#define OPTIONAL
#define TRUE 1
#define FALSE 0
#define EFI_ERROR(s) ((s)!=0)
#define ASSERT assert
#define ASSERT_EFI_ERROR(x) assert(!(x))
#define DEBUG(x) ((void)0)
#define REPORT_STATUS_CODE(...) ((void)0)
#define REPORT_STATUS_CODE_EX(...) ((void)ReportStatusCodeData)
#define PlatformBootManagerProcessBootCompletion(p) ((void)0)
#define PcdGetBool(p) 0
#define PcdGetPtr(p) (&target)
#define EFI_VARIABLE_NON_VOLATILE 1
#define EFI_VARIABLE_BOOTSERVICE_ACCESS 2
#define EFI_VARIABLE_RUNTIME_ACCESS 4
#define EFI_BOOT_ORDER_VARIABLE_NAME L"BootOrder"
#define EFI_DRIVER_ORDER_VARIABLE_NAME L"DriverOrder"
#define EFI_SYS_PREP_ORDER_VARIABLE_NAME L"SysPrepOrder"
#define LOAD_OPTION_ACTIVE 1u
#define LOAD_OPTION_CATEGORY 0x1f00u
#define LOAD_OPTION_CATEGORY_BOOT 0u
#define BM_OPTION_NAME_LEN 32
#define BIT0 1
#define ARRAY_SIZE(a) (sizeof(a)/sizeof(*(a)))
#define CopyMem memmove
#define CompareMem memcmp
#define CopyGuid(d,s) memcpy(d,s,sizeof(EFI_GUID))
#define ZeroMem(d,n) memset(d,0,n)
#define AllocatePool malloc
#define AllocateZeroPool(n) calloc(1,n)
#define FreePool free
#define ReallocatePool(old,n,p) realloc(p,(n)!=0?(n):1)
typedef uint8_t UINT8;
typedef uint16_t UINT16, CHAR16;
typedef uint32_t UINT32;
typedef size_t UINTN;
typedef void *EFI_HANDLE;
typedef int EFI_STATUS,BOOLEAN,EFI_SYSTEM_TABLE,EFI_FV_FILETYPE,EFI_FV_FILE_ATTRIBUTES;
typedef struct {UINT8 b[16];} EFI_GUID;
enum { EFI_SUCCESS,EFI_NOT_FOUND,EFI_OUT_OF_RESOURCES,EFI_INVALID_PARAMETER,
       EFI_WRITE_PROTECTED,EFI_ABORTED,ByProtocol,LoadOptionNumberMax=65536 };
typedef enum {LoadOptionTypeDriver,LoadOptionTypeSysPrep,LoadOptionTypeBoot,
              LoadOptionTypePlatformRecovery,LoadOptionTypeMax} EFI_BOOT_MANAGER_LOAD_OPTION_TYPE;
static EFI_GUID gEfiGlobalVariableGuid,gEfiLoadedImageProtocolGuid,gEfiFirmwareVolume2ProtocolGuid;
static EFI_HANDLE gImageHandle=&gImageHandle;
static const EFI_GUID target={{
#include "target.inc"
}};
static UINT8 image[4194304];
static UINTN image_size;
static UINTN StrLen(const CHAR16 *s){UINTN n=0;while(s[n])n++;return n;}
#define StrSize(s) ((StrLen(s)+1)*2)
#define StrnCmp(a,b,n) memcmp(a,b,(n)*2)
static void *AllocateCopyPool(UINTN n,const void *p){void *q=malloc(n);assert(q);return memcpy(q,p,n);}
#define UNALIGNED(N) static UINT##N ReadUnaligned##N(const UINT##N *p){UINT##N v;memcpy(&v,p,sizeof v);return v;} \
 static void WriteUnaligned##N(UINT##N *p,UINT##N v){memcpy(p,&v,sizeof v);}
UNALIGNED(16)
UNALIGNED(32)

// A typed FV volume node, FV file node and end node. Two simulated FV2 handles.
typedef struct {UINT8 type,sub,lo,hi;} EFI_DEVICE_PATH_PROTOCOL;
typedef struct {EFI_DEVICE_PATH_PROTOCOL hdr; EFI_GUID id;} MEDIA_FW_VOL_FILEPATH_DEVICE_PATH;
typedef struct {MEDIA_FW_VOL_FILEPATH_DEVICE_PATH volume,file; EFI_DEVICE_PATH_PROTOCOL end;} Route;
_Static_assert(sizeof(Route)==44 && sizeof(L"A")==4,"host ABI");
#define DevicePathNodeLength(p) ((p)->lo+256u*(p)->hi)
#define NextDevicePathNode(p) ((EFI_DEVICE_PATH_PROTOCOL*)((UINT8*)(p)+DevicePathNodeLength(p)))
#define IsDevicePathEnd(p) ((p)->type==127 && (p)->sub==255)
#define DevicePathType(p) ((p)->type)
#define BBS_DEVICE_PATH 5
#define GetDevicePathSize(p) sizeof(Route)
#ifdef MU_FV
#define DuplicateDevicePath(p) AllocateCopyPool(DevicePathNodeLength((const EFI_DEVICE_PATH_PROTOCOL*)(p))+24,p)
static int section_reads,file_reads,no_section,no_file;
#else
#define DuplicateDevicePath(p) AllocateCopyPool(sizeof(Route),p)
#endif
typedef struct {EFI_HANDLE DeviceHandle;} EFI_LOADED_IMAGE_PROTOCOL;
typedef struct volume EFI_FIRMWARE_VOLUME2_PROTOCOL;
struct volume {
  int (*ReadFile)(struct volume*,const EFI_GUID*,void*,UINTN*,int*,int*,UINT32*);
#ifdef MU_FV
  int (*ReadSection)(struct volume*,const EFI_GUID*,int,UINTN,void**,UINTN*,UINT32*);
#endif
  int present,path,queries;
  Route route;
};
static unsigned enumerations,attempts,loads;
static int return_first;
static int query(struct volume *v,const EFI_GUID *id,void *buf,UINTN *n,int *type,int *flags,UINT32 *auth){
#ifdef MU_FV
  if(buf){
    file_reads++;
    if(no_file || !v->present || memcmp(id,&target,16))return EFI_NOT_FOUND;
    *(void**)buf=AllocateCopyPool(image_size,image);*n=image_size;*auth=0;*type=9;*flags=0;
    return EFI_SUCCESS;
  }
#endif
  assert(!buf && !memcmp(id,&target,sizeof target));v->queries++;
  *n=image_size;*type=9;*flags=0;*auth=0;
  return v->present?EFI_SUCCESS:EFI_NOT_FOUND;
}
#ifdef MU_FV
static int read_section(struct volume *v,const EFI_GUID *id,int type,UINTN idx,void **buf,UINTN *n,UINT32 *auth){
  section_reads++;assert(type==16 && !idx && !*buf);
  if(no_section || !v->present || memcmp(id,&target,16))return EFI_NOT_FOUND;
  *buf=AllocateCopyPool(image_size,image);*n=image_size;*auth=0;return EFI_SUCCESS;
}
#endif
static struct volume volumes[2]={{.ReadFile=query},{.ReadFile=query}};
static EFI_LOADED_IMAGE_PROTOCOL loaded={&volumes[0]};
static int handle(EFI_HANDLE h,EFI_GUID *g,void **p){
  if(g==&gEfiLoadedImageProtocolGuid){assert(h==gImageHandle);*p=&loaded;}
  else {assert(g==&gEfiFirmwareVolume2ProtocolGuid && (h==volumes || h==volumes+1));*p=h;}
  return EFI_SUCCESS;
}
static int enumerate(int by,EFI_GUID *g,void *key,UINTN *n,EFI_HANDLE **out){
  assert(by==ByProtocol && g==&gEfiFirmwareVolume2ProtocolGuid && !key);
  EFI_HANDLE both[]={volumes,volumes+1}; *n=2;*out=AllocateCopyPool(sizeof both,both);enumerations++;return 0;
}
static EFI_DEVICE_PATH_PROTOCOL *DevicePathFromHandle(struct volume *v){
  v->route.volume=(MEDIA_FW_VOL_FILEPATH_DEVICE_PATH){{4,7,20,0},{{(UINT8)(1+(v-volumes))}}};
  return v->path?&v->route.volume.hdr:NULL;
}
static void EfiInitializeFwVolDevicepathNode(MEDIA_FW_VOL_FILEPATH_DEVICE_PATH *node,const EFI_GUID *id){
  *node=(MEDIA_FW_VOL_FILEPATH_DEVICE_PATH){{4,6,20,0},*id};
}
static EFI_DEVICE_PATH_PROTOCOL *AppendDevicePathNode(EFI_DEVICE_PATH_PROTOCOL *v,EFI_DEVICE_PATH_PROTOCOL *f){
  if(!v)return NULL;
  Route route={.end={127,255,4,0}};
  memcpy(&route.volume,v,20);memcpy(&route.file,f,20);return DuplicateDevicePath(&route);
}

// Use UTF-16 variable names for the real name parser. Never alias a writer's memory.
enum { ORDER=16 };
static struct variable {UINTN n; UINT8 bytes[256];} vars[ORDER+1];
static int fail_write,writes,order_writes,reads;
static void format_name(CHAR16 *out,UINTN size,UINTN x){
  assert(size>=18 && x<ORDER);memcpy(out,L"Boot0000",18);out[7]=L"0123456789ABCDEF"[x];
}
#define LAST_1(x) (x)
#define LAST_2(prefix,x) (x)
#define PICK(a,b,fn,...) fn
#define UnicodeSPrint(buf,n,fmt,...) format_name(buf,n,PICK(__VA_ARGS__,LAST_2,LAST_1)(__VA_ARGS__))
static int slot(const CHAR16 *name){
  if(StrSize(name)==sizeof(L"BootOrder") && !memcmp(name,L"BootOrder",sizeof(L"BootOrder")))return ORDER;
  assert(StrLen(name)==8 && !memcmp(name,L"Boot000",14));
  for(int i=0;i<ORDER;i++)if(name[7]==L"0123456789ABCDEF"[i])return i;
  abort();
}
static EFI_STATUS GetVariable2(CHAR16 *name,EFI_GUID *g,void **p,UINTN *n){
  assert(g==&gEfiGlobalVariableGuid);struct variable *v=vars+slot(name);reads++;
  *n=v->n;*p=v->n?AllocateCopyPool(v->n,v->bytes):NULL;return *p?0:EFI_NOT_FOUND;
}
#define GetEfiGlobalVariable2(s,p,n) GetVariable2(s,&gEfiGlobalVariableGuid,p,n)
static int store(CHAR16 *name,EFI_GUID *g,UINT32 attrs,UINTN n,void *p){
  int k=slot(name);struct variable *v=vars+k;
  assert(g==&gEfiGlobalVariableGuid && n<=sizeof v->bytes && (!n || attrs==7));
  if(k==ORDER)order_writes++;else writes++;
  if(k==fail_write)return EFI_WRITE_PROTECTED;
  v->n=n;if(n)memcpy(v->bytes,p,n);return 0;
}
static struct {__typeof__(&store) SetVariable;} rt={store},*gRT=&rt;

// Fixed PE header fields read by the pinned Mu predicate. Payload is data only.
#define EFI_IMAGE_DOS_SIGNATURE 0x5a4d
#define EFI_IMAGE_NT_SIGNATURE 0x4550
#define EFI_IMAGE_NT_OPTIONAL_HDR32_MAGIC 0x10b
#define EFI_IMAGE_NT_OPTIONAL_HDR64_MAGIC 0x20b
#define EFI_IMAGE_SUBSYSTEM_EFI_APPLICATION 10
#define EFI_IMAGE_SUBSYSTEM_EFI_BOOT_SERVICE_DRIVER 11
#define EFI_IMAGE_SUBSYSTEM_EFI_RUNTIME_DRIVER 12
typedef struct {UINT16 e_magic; UINT8 pad[58]; UINT32 e_lfanew;} EFI_IMAGE_DOS_HEADER;
typedef struct {UINT16 Magic;UINT8 pad[66];UINT16 Subsystem;} EFI_IMAGE_OPTIONAL_HEADER32;
typedef union {
  struct {UINT32 Signature;UINT8 file[20];EFI_IMAGE_OPTIONAL_HEADER32 OptionalHeader;} Pe32;
  UINT8 bytes[264];
} EFI_IMAGE_OPTIONAL_HEADER_UNION;
_Static_assert(offsetof(EFI_IMAGE_OPTIONAL_HEADER_UNION,Pe32.OptionalHeader.Subsystem)==92,"PE subsystem");
typedef struct {
  UINTN OptionNumber; EFI_BOOT_MANAGER_LOAD_OPTION_TYPE OptionType;
  UINT32 Attributes,OptionalDataSize; CHAR16 *Description; EFI_DEVICE_PATH_PROTOCOL *FilePath;
  UINT8 *OptionalData; EFI_GUID VendorGuid; EFI_STATUS Status;
} EFI_BOOT_MANAGER_LOAD_OPTION;
#define BmPrintDp(p) ((void)0)
#define BmForEachVariable(...) abort()
#define BmGetRamDiskDevicePath(p) NULL
#define BmDestroyRamDisk(p) abort()
#define EfiBootManagerConnectDevicePath(p,x) ((void)0)
#ifndef MU_FV
static EFI_DEVICE_PATH_PROTOCOL *BmGetNextLoadOptionDevicePath(EFI_DEVICE_PATH_PROTOCOL *p,EFI_DEVICE_PATH_PROTOCOL *prev){
  return prev?NULL:DuplicateDevicePath(p);
}
static void *GetFileBufferByFilePath(int boot,EFI_DEVICE_PATH_PROTOCOL *p,UINTN *n,UINT32 *auth){
  Route route;memcpy(&route,p,sizeof route);
  assert(boot && !memcmp(&route.end,(UINT8[]){127,255,4,0},4));
  assert(!memcmp(&route.file.hdr,(UINT8[]){4,6,20,0},4));
  if(memcmp(&route.file.id,&target,16))return NULL;
  for(int i=0;i<2;i++)if(volumes[i].present && volumes[i].path &&
      !memcmp(&route.volume,&volumes[i].route.volume,20)){
    *auth=0;*n=image_size;return AllocateCopyPool(image_size,image);
  }
  return NULL;
}
#endif
static int load(int policy,EFI_HANDLE parent,EFI_DEVICE_PATH_PROTOCOL *path,void *buffer,UINTN n,EFI_HANDLE *out){
  assert(policy && parent==gImageHandle && path && !*out);
  assert(n==image_size && !memcmp(buffer,image,n));
  if(return_first){
    // Parent captures the first request on a private pipe. Never emit to a log.
    assert(fwrite(buffer,1,n,stdout)==n);
    return_first=0;
  }
  loads++;return EFI_ABORTED; // No firmware loader and no StartImage.
}
static struct {
  __typeof__(&handle) HandleProtocol;
  __typeof__(&enumerate) LocateHandleBuffer;
  __typeof__(&load) LoadImage;
#ifdef MU_FV
  int (*LocateDevicePath)(EFI_GUID*,EFI_DEVICE_PATH_PROTOCOL**,EFI_HANDLE*);
#endif
} bs={.HandleProtocol=handle,.LocateHandleBuffer=enumerate,.LoadImage=load},*gBS=&bs;
#ifdef MU_FV
#include "fv_host.inc"
#endif
#include "route.inc"
static void EfiBootManagerBoot(EFI_BOOT_MANAGER_LOAD_OPTION *BootOption){
  attempts++;
  assert(BootOption->OptionType==LoadOptionTypeBoot && BootOption->OptionNumber<ORDER);
  assert(BootOption->OptionalDataSize==sizeof(L"unixnu:firmware"));
  assert(!memcmp(BootOption->OptionalData,L"unixnu:firmware",sizeof(L"unixnu:firmware")));
  assert(!memcmp(BootOption->Description,L"UniXNU",sizeof(L"UniXNU")));
  UINTN FileSize,OptionNumber=BootOption->OptionNumber,ReportStatusCodeData[2];
  EFI_DEVICE_PATH_PROTOCOL *FilePath,*RamDiskDevicePath;
  EFI_HANDLE ImageHandle;
  void *FileBuffer;
  EFI_STATUS Status=EFI_NOT_FOUND;
  #include "load.inc"
  assert(!RamDiskDevicePath && !ImageHandle);
  BootOption->Status=Status;
}
#include "selection.inc"
#include "route_cases.inc"

// Host-only EFI protocol edges around the pinned Mu FV functions.
#define HARDWARE_DEVICE_PATH 1
#define HW_MEMMAP_DP 3
#define MEDIA_DEVICE_PATH 4
#define MEDIA_PIWG_FW_FILE_DP 6
#define EFI_SECTION_PE32 0x10
#define DevicePathSubType(p) ((p)->sub)
typedef int EFI_SECTION_TYPE;
static int locate_path(EFI_GUID *g,EFI_DEVICE_PATH_PROTOCOL **node,EFI_HANDLE *h){
  assert(g==&gEfiFirmwareVolume2ProtocolGuid);
  for(int i=0;i<2;i++){
    EFI_DEVICE_PATH_PROTOCOL *prefix=DevicePathFromHandle(volumes+i);
    if(prefix && !memcmp(*node,prefix,20)){
      *h=volumes+i; *node=NextDevicePathNode(*node); return EFI_SUCCESS;
    }
  }
  return EFI_NOT_FOUND;
}
static EFI_GUID *EfiGetNameGuidFromFwVolDevicePathNode(const MEDIA_FW_VOL_FILEPATH_DEVICE_PATH *p){
  return p->hdr.type==4 && p->hdr.sub==6 && DevicePathNodeLength(&p->hdr)==20 ? (EFI_GUID*)&p->id:NULL;
}
static void as_memmap(void){
  // Replace only the synthetic prefix with a correctly sized MEMMAP node.
  // Neither endpoint denotes device memory. No dereference or mapping occurs.
  struct variable *v=vars;
  UINTN off=6+sizeof(L"UniXNU");
  assert(v->n==off+44+sizeof(L"unixnu:firmware"));
  memmove(v->bytes+off+24,v->bytes+off+20,v->n-off-20);
  memcpy(v->bytes+off,(UINT8[24]){1,3,24,0},24);
  v->n+=4;WriteUnaligned16((UINT16*)(v->bytes+4),48);
}
#include "mu-fv.inc"

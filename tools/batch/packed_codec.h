// Only the EFI service boundary is mocked. BaseTools supplies the UEFI decoder.
#define MAX_UINT32 UINT32_MAX
extern UINTN EfiGetInfo(void *,UINT32,UINT32 *,UINT32 *);
extern UINTN EfiDecompress(void *,UINT32,void *,UINT32,void *,UINT32);
typedef struct {
  int (*GetInfo)(void *,void *,UINT32,UINT32 *,UINT32 *);
  int (*Decompress)(void *,void *,UINT32,void *,UINT32,void *,UINT32);
} EFI_DECOMPRESS_PROTOCOL;
static int calls, absent;
static int info(void *self,void *p,UINT32 n,UINT32 *out,UINT32 *tmp){
  return EfiGetInfo(p,n,out,tmp) ? EFI_COMPROMISED_DATA : EFI_SUCCESS;
}
static int decode(void *self,void *p,UINT32 n,void *out,UINT32 size,void *tmp,UINT32 bytes){
  ++calls;
  return EfiDecompress(p,n,out,size,tmp,bytes) ? EFI_COMPROMISED_DATA : EFI_SUCCESS;
}
static EFI_DECOMPRESS_PROTOCOL codec={info,decode};
static int locate(void *g,void *r,void **p){
  if(absent)return EFI_NOT_FOUND;
  *p=&codec;
  return EFI_SUCCESS;
}

/* These expectations are independent of the producer and consumer fragments. */
static void start(void){
  memset(vars,0,sizeof vars);
  attempts=loads=enumerations=0;
#ifdef MU_FV
  section_reads=file_reads=no_section=no_file=0;
  volumes[0].ReadSection=volumes[1].ReadSection=read_section;
  bs.LocateDevicePath=locate_path;
#endif
  fail_write=-1; writes=order_writes=reads=0;
  volumes[0].present=volumes[1].present=1;
  volumes[0].path=volumes[1].path=1;
  volumes[0].queries=volumes[1].queries=0;
}
static int register_app(void){return UniXNUDxeEntry(gImageHandle,NULL);}
static void select_boot(unsigned count,unsigned selected,unsigned requested){
  UINTN n=0;
  int before=reads;
  EFI_BOOT_MANAGER_LOAD_OPTION *opts=EfiBootManagerGetLoadOptions(&n,LoadOptionTypeBoot);
  assert(reads>before && n==count);
  if(opts){
    assert(!BootBootOptions(opts,n,NULL));
    assert(EfiBootManagerFreeLoadOptions(opts,n)==EFI_SUCCESS);
  }
  assert(attempts==selected && loads==requested);
}
static void check_order(UINT16 number){
  assert(vars[ORDER].n==2 && ReadUnaligned16((UINT16*)vars[ORDER].bytes)==number);
}
int main(int argc,char **argv){
  assert(argc==1 || (argc==2 && !strcmp(argv[1],"--pipe")));
  return_first=argc==2;
  image_size=fread(image,1,sizeof image,stdin);
  assert(image_size>=328 && image_size<sizeof image && !ferror(stdin));
  assert(BmIsLoadOptionPeHeaderValid(LoadOptionTypeBoot,image,image_size));
  start();
  assert(register_app()==EFI_SUCCESS && !enumerations && writes==1 && order_writes==1);
  check_order(0);
  assert(vars[0].n==6+sizeof(L"UniXNU")+sizeof(Route)+sizeof(L"unixnu:firmware"));
  select_boot(1,1,1);
  puts("direct");

  start();volumes[0].present=0;
  assert(register_app()==EFI_SUCCESS && enumerations==1 && volumes[1].queries==1);
  assert(vars[0].bytes[6+sizeof(L"UniXNU")+4]==2);
  select_boot(1,1,1);puts("fallback");

  start();volumes[0].present=volumes[1].present=0;
  assert(register_app()==EFI_NOT_FOUND && enumerations==1 && volumes[1].queries==1);
  assert(!writes && !order_writes);select_boot(0,0,0);puts("missing-file");

  start();volumes[0].path=0;
  assert(volumes[1].present && volumes[1].path);
#ifdef PATH_FIX
  assert(register_app()==EFI_SUCCESS && enumerations==1 && volumes[1].queries==1);
  assert(vars[0].bytes[6+sizeof(L"UniXNU")+4]==2);
  select_boot(1,1,1);puts("skip-pathless");
#else
  assert(register_app()==EFI_NOT_FOUND && !enumerations && !volumes[1].queries);
  assert(!writes && !order_writes);select_boot(0,0,0);puts("first-hit-no-path");
#endif

  start();fail_write=0;
  assert(register_app()==EFI_WRITE_PROTECTED && !vars[0].n && !order_writes);
  select_boot(0,0,0);puts("option-write");

  start();fail_write=ORDER;
  assert(register_app()==EFI_WRITE_PROTECTED && vars[0].n && !vars[ORDER].n);
  select_boot(0,0,0);puts("order-write");
  // Retry against the SAME store. An orphan not listed in BootOrder is not reused.
  fail_write=-1;
  assert(register_app()==EFI_SUCCESS && writes==2 && order_writes==2);
  check_order(1);
  assert(vars[0].n==vars[1].n && !memcmp(vars[0].bytes,vars[1].bytes,vars[1].n));
  select_boot(1,1,1);puts("orphan-retry");

  start();assert(register_app()==EFI_SUCCESS);
  vars[ORDER].n=4; // 0000,0000
  assert(register_app()==EFI_SUCCESS && writes==1 && order_writes==2);
  check_order(0);select_boot(1,1,1);puts("reuse");

  start();assert(register_app()==EFI_SUCCESS);
  WriteUnaligned32((UINT32*)vars[0].bytes,0);
  select_boot(1,0,0);puts("inactive");
  WriteUnaligned32((UINT32*)vars[0].bytes,0x101);
  select_boot(1,0,0);puts("app-category");

  start();assert(register_app()==EFI_SUCCESS);
  WriteUnaligned16((UINT16*)(vars[0].bytes+4),0);
  select_boot(0,0,0);assert(!vars[0].n && !vars[ORDER].n);
  puts("zero-path-length");

  start();assert(register_app()==EFI_SUCCESS);
  vars[0].bytes[6+sizeof(L"UniXNU")+offsetof(Route,file.id)]^=1;
  select_boot(1,1,0);puts("wrong-fv-file");

  start();assert(register_app()==EFI_SUCCESS);
  UINT32 off=ReadUnaligned32((UINT32*)(image+60));
  assert((UINTN)off+94<=image_size);
  WriteUnaligned16((UINT16*)(image+off+92),EFI_IMAGE_SUBSYSTEM_EFI_BOOT_SERVICE_DRIVER);
  select_boot(1,1,0);puts("reject-driver");
  WriteUnaligned16((UINT16*)(image+off+92),EFI_IMAGE_SUBSYSTEM_EFI_APPLICATION);
#ifdef MU_FV
#include "fv_cases.inc"
#endif
}

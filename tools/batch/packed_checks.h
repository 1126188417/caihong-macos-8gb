// One process per fixture, so driver globals have the initial firmware values.
int main(int argc,char **argv){
  assert(argc==5);
  UINTN prefix=strtoul(argv[2],NULL,10), tail=strtoul(argv[3],NULL,10);
  const char *mode=argv[4];
  FILE *file=fopen(argv[1],"rb");assert(file);
  UINT8 base[200000],tree[200000];
  assert(fread(base,1,sizeof base,file)==146707);fclose(file);
  assert(!fdt_open_into(base,tree,sizeof tree));
  int node=fdt_path_offset(tree,"/chosen");assert(node>=0);
  UINTN length;
  assert(fread(&length,sizeof length,1,stdin)==1 && length>24 && length<(64u<<20));
  region_length=prefix+length+tail;
  mem=calloc(1,region_length);assert(mem);
  assert(fread(mem+prefix,1,length,stdin)==length);
  assert(!fdt_setprop_u64(tree,node,"linux,initrd-start",(UINTN)mem));
  assert(!fdt_setprop_u64(tree,node,"linux,initrd-end",(UINTN)mem+region_length));
  assert(!fdt_pack(tree));
  hob=(UINTN)tree;
  int status=PadInitrdEntry(NULL,NULL);
  if(!strcmp(mode,"reject")){
    assert(status==EFI_NOT_FOUND && hob==(UINTN)tree && !published);
    puts("pad-rejected");return 0;
  }
  assert(status==EFI_SUCCESS && (hob!=(UINTN)tree)==!!(prefix||tail));
  absent=!strcmp(mode,"absent");
  assert(UniXNURamDiskDxeEntry(NULL,NULL)==EFI_SUCCESS);
  assert(mRamBase==mem+prefix && mSourceBytes==length);
  if(absent || !strcmp(mode,"size")){
    assert(!published && !calls);puts("not-published");return 0;
  }
  assert(published==1 && calls==1 && mMedia.ReadOnly && mScratchBytes);
  assert(mChunkCount==256 || mChunkCount==3);
  assert(mLogicalBytes==(mChunkCount==256 ? 256u*SIZE_1MB : 2u*SIZE_1MB+512));
  UINT8 *buf=malloc(SIZE_1MB);assert(buf);
  assert(!RamBlockRead(NULL,1,0,512,buf) && calls==1);
  assert(RamBlockWrite(NULL,1,0,512,buf)==EFI_WRITE_PROTECTED);
  assert(RamBlockRead(NULL,1,0,513,buf)==EFI_BAD_BUFFER_SIZE);
  assert(RamBlockRead(NULL,1,mMedia.LastBlock+1,512,buf)==EFI_INVALID_PARAMETER);
  assert(RamBlockRead(NULL,1,mMedia.LastBlock,1024,buf)==EFI_INVALID_PARAMETER);
  assert(RamBlockRead(NULL,2,0,512,buf)==EFI_MEDIA_CHANGED);
  assert(!RamBlockRead(NULL,1,2047,1024,buf) && calls==2);
  for(int i=0;i<1024;i++)assert(buf[i]==i/512);
  // Reverse traversal forces reloading of evicted chunks.
  for(int k=(int)mChunkCount-1;k>=0;--k){
    UINTN bytes=MIN(SIZE_1MB,mLogicalBytes-(UINTN)k*SIZE_1MB);
    assert(!RamBlockRead(NULL,1,(EFI_LBA)k*2048,bytes,buf));
    for(UINTN i=0;i<bytes;i++)assert(buf[i]==(UINT8)(k%4));
  }
  assert(ReadPackedChunk(mChunkCount)==EFI_INVALID_PARAMETER);
  printf("decoded %u %u %d\n",mChunkCount,mScratchBytes,calls);
  free(buf);free(mem);free(mScratch);free(mChunkCache);
  if(hob!=(UINTN)tree)free((void *)(UINTN)hob);
  return 0;
}

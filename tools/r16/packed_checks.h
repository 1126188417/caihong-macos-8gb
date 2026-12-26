// Host only. Use ordinary process buffers. No firmware execution.
int main(int argc,char **argv){
  assert(argc==4);
  FILE *packed=fopen(argv[1],"rb"), *fat=fopen(argv[2],"rb"), *copy=fopen(argv[3],"wbx");
  assert(packed && fat && copy);
  assert(!fseek(packed,0,SEEK_END));
  long n=ftell(packed);
  assert(n>24 && n<(256L<<20)-18460672-4096);
  rewind(packed);
  const UINTN pre=513;
  region_length=pre+n+17;
  mem=calloc(1,region_length);
  assert(mem && fread(mem+pre,1,n,packed)==(UINTN)n);
  fclose(packed);
  UINT64 tree[1024];
  assert(!fdt_create_empty_tree(tree,sizeof tree));
  int node=fdt_add_subnode(tree,0,"chosen");assert(node>=0);
  assert(!fdt_setprop_u64(tree,node,"linux,initrd-start",(UINTN)mem));
  assert(!fdt_setprop_u64(tree,node,"linux,initrd-end",(UINTN)mem+region_length));
  assert(!fdt_pack(tree));
  hob=(UINTN)tree;
  assert(PadInitrdEntry(NULL,NULL)==EFI_SUCCESS && hob!=(UINTN)tree);
  assert(UniXNURamDiskDxeEntry(NULL,NULL)==EFI_SUCCESS && published==1);
  assert(mRamBase==mem+pre && mSourceBytes==(UINTN)n && mLogicalBytes==256*SIZE_1MB);
  assert(mMedia.ReadOnly && mMedia.LastBlock==524287 && mChunkCount==256 && calls==1);
  UINT8 *a=malloc(SIZE_1MB), *b=malloc(SIZE_1MB);assert(a && b);
  for(UINTN k=0;k<256;k++){
    if(RamBlockRead(NULL,1,k*2048,SIZE_1MB,a)!=EFI_SUCCESS ||
       fread(b,1,SIZE_1MB,fat)!=SIZE_1MB || memcmp(a,b,SIZE_1MB)!=0){
      fprintf(stderr,"R16 mismatch at logical chunk %zu\n",k);return 1;
    }
    assert(fwrite(a,1,SIZE_1MB,copy)==SIZE_1MB);
  }
  assert(calls==256 && fgetc(fat)==EOF && !ferror(fat) && !fclose(copy));
  for(UINTN k=255;k>0;k--){
    assert(!fseek(fat,(long)(k*SIZE_1MB-512),SEEK_SET));
    assert(!RamBlockRead(NULL,1,k*2048-1,1024,a));
    assert(fread(b,1,1024,fat)==1024 && !memcmp(a,b,1024));
  }
  assert(RamBlockWrite(NULL,1,0,512,a)==EFI_WRITE_PROTECTED);
  assert(RamBlockRead(NULL,1,524287,1024,a)==EFI_INVALID_PARAMETER);
  printf("%u %u %d\n",mChunkCount,mScratchBytes,calls);
  fclose(fat);free(a);free(b);free(mem);free(mChunkCache);free(mScratch);free((void *)(UINTN)hob);
  return 0;
}

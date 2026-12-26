// No access to EFI variables. Only mock numeric names and one-byte option data.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
#define EFIAPI
#define IN
#define VOID void
#define TRUE 1
#define FALSE 0
#define EFI_ERROR(x) ((x)!=0)
#define DEBUG(x) ((void)0)
#define EFI_BOOT_ORDER_VARIABLE_NAME order_name
#define OPTION_ATTRIBUTES 1
#define CompareMem memcmp
#define UnicodeSPrint(name,size,format,number) ((name)[0]=(number))
typedef uint16_t CHAR16,UINT16;
typedef size_t UINTN;
typedef int EFI_STATUS,BOOLEAN,EFI_SYSTEM_TABLE,EFI_DEVICE_PATH_PROTOCOL,EFI_HANDLE;
enum {EFI_SUCCESS, EFI_NOT_FOUND, EFI_OUT_OF_RESOURCES, WRITE_ERROR};
enum {Fresh, Reuse, NoPath, NoOption, BootFail, OrderFail, BothNew, NoOrderBuffer};
static int scenario,boots,orders,gEfiGlobalVariableGuid;
static CHAR16 order_name[1];
_Alignas(UINT16) static unsigned char pool[10][16];
static int used;
static void *object(void){assert(used<10);return pool[used++];}
static void *FindApplication(int h){return scenario==NoPath?NULL:object();}
static void *BuildLoadOption(void *path,UINTN *n){
  *n=1;
  return scenario==NoOption?NULL:memset(object(),42,1);
}
static void FreePool(void *p){assert(p);}
static void *AllocatePool(UINTN n){
  assert(n<=16);
  return scenario==NoOrderBuffer?NULL:object();
}
static int GetEfiGlobalVariable2(CHAR16 *name,void **p,UINTN *size){
  if(name==order_name){
    if(scenario!=Reuse && scenario!=BothNew)return EFI_NOT_FOUND;
    UINT16 old[]={1,2};
    *size=sizeof(old);*p=memcpy(object(),old,*size);return 0;
  }
  if(scenario==Reuse && name[0]==2){
    *p=memset(object(),42,1);*size=1;return 0;
  }
  return EFI_NOT_FOUND;
}
static int write_mock(CHAR16 *name,int *guid,int flags,UINTN n,void *value){
  if(name==order_name){
    orders++;
    UINT16 *o=value;
    if(scenario==Reuse)assert(n==4 && o[0]==2 && o[1]==1);
    else if(scenario==BothNew)assert(n==6 && !o[0] && o[1]==1 && o[2]==2);
    else assert(n==2 && !o[0]);
    return scenario==OrderFail?WRITE_ERROR:0;
  }
  boots++;
  assert(!name[0] && n==1 && *(unsigned char*)value==42);
  return scenario==BootFail?WRITE_ERROR:0;
}
static struct {__typeof__(&write_mock) SetVariable;} runtime={write_mock},*gRT=&runtime;
#include "entry.inc"
int main(void){
  // expected status, option requests, order requests
  const int expected[][3]={{0,1,1},{0,0,1},{EFI_NOT_FOUND,0,0},{EFI_OUT_OF_RESOURCES,0,0},
    {WRITE_ERROR,1,0},{WRITE_ERROR,1,1},{0,1,1},{EFI_OUT_OF_RESOURCES,1,0}};
  for(scenario=0;scenario<=NoOrderBuffer;scenario++){
    boots=orders=used=0;
    int rc=UniXNUDxeEntry(0,NULL);
    assert(rc==expected[scenario][0] && boots==expected[scenario][1] && orders==expected[scenario][2]);
  }
  puts("PASS 8 registration paths, simulated EFI services only");
}

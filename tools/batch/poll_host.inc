enum {EFI_NOT_READY=2, EFI_DEVICE_ERROR=3, EFI_TIMEOUT=4};
enum {Regular, Silent, LateLoss, CheckError, DelayError, Boundary, KeyOnly, AfterKeyLoss, KeyError};
static int scenario, delays, key_sent, event_checks;
static int check_event(EFI_EVENT e){
  assert(armed && ++event_checks<=200000);
  if(e==&keys){
    if(scenario==KeyError)return EFI_DEVICE_ERROR;
    if(!key_sent && delays==7){key_sent=1;return EFI_SUCCESS;}
    if(scenario==KeyOnly && delays==16)return EFI_SUCCESS;
    return EFI_NOT_READY;
  }
  assert(e==&armed);
  if(scenario==CheckError)return EFI_DEVICE_ERROR;
  int interval=scenario==Boundary?199:20;
  if((scenario==Regular || scenario==Boundary || (scenario==LateLoss && ticks<3)) &&
     delays==(ticks+1)*interval){ticks++;return EFI_SUCCESS;}
  return EFI_NOT_READY;
}
static int delay(UINTN us){
  assert(us==5000 && armed);
  delays++;
  return scenario==DelayError?EFI_DEVICE_ERROR:EFI_SUCCESS;
}

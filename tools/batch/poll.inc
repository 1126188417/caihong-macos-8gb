// Offline candidate. A budget per wait, conditional on both firmware calls returning.
STATIC
EFI_STATUS
CaihongPoll (
  UINTN      Count,
  EFI_EVENT  *Events,
  UINTN      *Which
  )
{
  UINTN       Attempt;
  UINTN       I;
  EFI_STATUS  Status;

  for (Attempt = 0; Attempt < 200; Attempt++) {
    for (I = 0; I < Count; I++) {
      Status = gBS->CheckEvent (Events[I]);
      if (Status == EFI_SUCCESS) {
        *Which = I;
        return EFI_SUCCESS;
      }
      if (Status != EFI_NOT_READY) {
        return EFI_DEVICE_ERROR;
      }
    }
    Status = gBS->Stall (5000);
    if (EFI_ERROR (Status)) {
      return Status;
    }
  }
  return EFI_TIMEOUT;
}

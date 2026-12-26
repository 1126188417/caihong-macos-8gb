// Offline diagnostic variant only. Use GOP, never a raw framebuffer pointer.
STATIC
EFI_STATUS
CaihongEarlyMark (EFI_GRAPHICS_OUTPUT_PROTOCOL *Gop, EFI_STATUS Registration)
{
  EFI_GRAPHICS_OUTPUT_MODE_INFORMATION *Info;
  EFI_GRAPHICS_OUTPUT_BLT_PIXEL Colors[3] = {
    { 255, 255, 0, 0 }, { 255, 0, 255, 0 }, { 0, 255, 255, 0 }
  };
  UINTN Index;
  EFI_STATUS Result;

  if (EFI_ERROR (Registration)) {
    return Registration;
  }
  if (Gop == NULL || Gop->Blt == NULL || Gop->Mode == NULL ||
      Gop->Mode->Info == NULL || Gop->Mode->SizeOfInfo < sizeof (*Info)) {
    return EFI_UNSUPPORTED;
  }
  Info = Gop->Mode->Info;
  if (Info->HorizontalResolution != 3000 || Info->VerticalResolution != 2120 ||
      Info->PixelsPerScanLine != 3000 ||
      Info->PixelFormat != PixelBlueGreenRedReserved8BitPerColor ||
      Gop->Mode->FrameBufferBase != 0xd5100000ULL ||
      Gop->Mode->FrameBufferSize != 25440000ULL) {
    return EFI_UNSUPPORTED;
  }
  for (Index = 0; Index < 3; ++Index) {
    Result = Gop->Blt (Gop, &Colors[Index], EfiBltVideoFill, 0, 0,
                       900 + Index * 400, 920, 400, 280, 0);
    if (EFI_ERROR (Result)) {
      return Result;
    }
  }
  return EFI_SUCCESS;
}

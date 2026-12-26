  start();assert(register_app()==EFI_SUCCESS);
  assert(section_reads==0 && file_reads==0);
  select_boot(1,1,1);
  assert(section_reads==1 && file_reads==0);puts("pe-section");

  start();assert(register_app()==EFI_SUCCESS);no_section=1;
  select_boot(1,1,1);
  assert(section_reads==1 && file_reads==1);puts("raw-fallback");

  start();assert(register_app()==EFI_SUCCESS);no_section=no_file=1;
  select_boot(1,1,0);
  assert(section_reads==1 && file_reads==1);puts("both-read-errors");

  start();assert(register_app()==EFI_SUCCESS);
  volumes[0].path=0; // stale media volume prefix. No MEMMAP recovery for this form.
  select_boot(1,1,0);
  assert(!section_reads && !file_reads);puts("stale-media");

  start();assert(register_app()==EFI_SUCCESS);
  volumes[0].present=0; // prefix still resolves but file disappeared
  select_boot(1,1,0);
  assert(section_reads==1 && file_reads==1 && volumes[1].queries==0);
  puts("resolved-missing-file");

  start();assert(register_app()==EFI_SUCCESS);
  as_memmap();select_boot(1,1,1);
  assert(section_reads==1 && !file_reads);puts("stale-memmap");

  start();assert(register_app()==EFI_SUCCESS);
  as_memmap();volumes[0].present=0;
  select_boot(1,1,0);
  assert(section_reads==1 && file_reads==1);puts("adjusted-missing-file");

  start();volumes[0].path=0;volumes[1].present=0;
  assert(register_app()==EFI_NOT_FOUND && !writes && !order_writes);
  select_boot(0,0,0);puts("no-usable-volume");

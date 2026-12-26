int main(void){
  int cases=0;
  for(int mode=0;mode<3;mode++)for(int countdown=0;countdown<=1;countdown++)
  for(scenario=Regular;scenario<=KeyError;scenario++){
    EFI_GRAPHICS_OUTPUT_MODE_INFORMATION i={3000,2120,3000,PixelBlueGreenRedReserved8BitPerColor};
    MODE m={&i,sizeof(i),0xd5100000,25440000};
    struct GOP g={&m,blt};
    UNIXNU_UI ui={mode,3000,2120,mode==2?&g:NULL,{0}};
    UNIXNU_CONFIG config={2,0,0,2,2};
    fault=Normal;
    assert(CaihongEarlyMark(&g,0)==EFI_SUCCESS);
    ticks=done=started=armed=clears=draws=reads=waits=creates=arms=cancels=0;
    delays=key_sent=event_checks=0;
    keys=scenario>=KeyOnly;
    st.ConIn=keys?&input:NULL;
    UINTN selected=UniXNUMenuRun(&ui,&config,countdown);
    assert(!waits && creates==1 && arms==1 && cancels==1 && done==1 && !armed);
    if(scenario==Regular || scenario==Boundary){
      assert(selected==0 && ticks==20 && delays==(scenario==Regular?400:3980));
    }else if(scenario==KeyOnly){
      assert(selected==1 && reads==2 && delays==16);
    }else{
      assert(selected==config.EntryCount);
      if(scenario==Silent)assert(delays==200 && ticks==0);
      if(scenario==LateLoss)assert(delays==260 && ticks==3);
      if(scenario==AfterKeyLoss)assert(delays==207 && reads==1);
      if(scenario==CheckError || scenario==KeyError)assert(!delays);
      if(scenario==DelayError)assert(delays==1);
    }
    cases++;
  }
  printf("poll %d\n",cases);
}

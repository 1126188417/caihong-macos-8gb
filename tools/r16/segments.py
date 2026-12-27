"""Instrument only the H3 host wrapper. Do not alter driver or loader sources."""
def instrument(body):
    def change(old,new):
        nonlocal body
        assert body.count(old)==1,old
        body=body.replace(old,new)
    change('r=(u*139)()', 'r=(u*462)()')
    change('  memcpy(out+11,holes,sizeof(holes));','''  memcpy(out+11,holes,sizeof(holes));
  if(k.Count>64) return 15;
  out[139]=k.Base;out[140]=k.Entry;out[141]=l.Args;
  for(UINTN i=0;i<k.Count;i++){
    out[142+i*5]=k.Segments[i].Address;
    out[143+i*5]=k.Segments[i].Size;
    out[144+i*5]=k.Segments[i].FileOffset;
    out[145+i*5]=k.Segments[i].FileSize;
    out[146+i*5]=k.Segments[i].Protection;
  }''')
    target='            return head,actual,segs'
    change(target,'''            r17_check(kernel,r,extra,deny,late==full and not extra and not deny,note)
'''+target)
    change("def loader_test(trees,output):",CHECK+"\ndef loader_test(trees,output):")
    return body

CHECK=r'''
def r17_check(data,r,extra,deny,emit,note):
    addr,win,head=r[1:4]
    prefix,used,count,treeoff=r[7:11]
    base,entry,args=r[139:142]
    n,size=struct.unpack_from('<II',data,16)
    cursor=32
    segments=[]
    for _ in range(n):
        kind,length=struct.unpack_from('<II',data,cursor)
        assert 8<=length<=32+size-cursor
        if kind==25:
            assert length>=72
            va,vm,off,fs,_,prot=struct.unpack_from('<QQQQII',data,cursor+24)
            if vm:
                segments.append((va,vm,off,fs,prot))
        cursor+=length
    assert cursor==32+size and len(segments)==count==10
    assert base==min(s[0] for s in segments)
    assert prefix==base%(32<<20)
    assert 0x880000000<=addr and addr+head<=addr+win<=0xa00000000
    assert addr>=0xb8000000 and head==prefix+used+win//64
    rows=[]
    for i,row in enumerate(segments):
        assert tuple(r[142+5*i:147+5*i])==row
        va,vm,off,fs,prot=row
        a=addr+prefix+va-base
        assert 0<=fs<=vm and off+fs<=len(data) and addr<=a<a+vm<=args
        assert all(a+vm<=x or y<=a for x,y in rows)
        rows.append((a,a+vm))
        if emit:
            note(f'R17 seg={i} rel={a-addr} vm={vm} file={fs} zero={vm-fs} prot={prot}')
    assert any(v<=entry<v+fs and prot&4 for v,m,o,fs,prot in segments)
    assert args==(max(y for x,y in rows)+16383)&~16383
    assert args<=addr+treeoff<addr+head
    if emit:
        note(f'R17 high={hex(addr)} head={head} prefix={prefix} used={used} reserve={win//64} args_rel={args-addr} tree_rel={treeoff} vm_total={sum(y-x for x,y in rows)}')
'''

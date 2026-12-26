"""Half-open file and memory hypotheses for the pinned v2 layout, not a packer."""
BASE=0xa7100000
FD=0x400000
SHIM=112
INITRD=16<<20
PAGE=4096


def span(start,size):
    if type(start) is not int or type(size) is not int or start<0 or size<=0 or start+size>1<<64:
        raise ValueError('invalid byte interval')
    return start,start+size


def collision(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0]))


def offsets(kernel_size,tree_size):
    def align(x):return (x+PAGE-1)//PAGE*PAGE
    gz=span(PAGE,kernel_size-tree_size)
    appended=span(gz[1],tree_size)
    ramdisk=span(align(appended[1]),INITRD)
    dtb=span(align(ramdisk[1]),tree_size)
    return dict(gz=gz,appended=appended,ramdisk=ramdisk,dtb=dtb,file_bytes=align(dtb[1]))


def copy_model(pc):
    # 16-byte post-increment ldp/stp. Entry exits via br at +104, not the dead loop.
    src=span(pc+SHIM,FD)
    dst=span(BASE,FD)
    window=span(pc,SHIM+FD)
    live=span(pc+84,24)
    skip=src==dst
    overlap=collision(src,dst)
    first=last=None
    if not skip and collision(live,dst):
        first=(max(live[0],BASE)-BASE)//16+1
        last=(min(live[1],dst[1])-1-BASE)//16+1
    return dict(source=src,destination=dst,skip_copy=skip,
                shim_plus_fd_in_reserved=collision(window,span(BASE+FD,0x100000)),
                copy_source_destination_overlap=overlap,
                forward_copy_clobbers_unread_source=bool(overlap and src[0]<BASE),
                first_live_code_store=first,last_live_code_store=last)


def model(pc,initrd,dtb,dtb_size):
    rd=span(initrd,INITRD)
    tree=span(dtb,dtb_size)
    return dict(initrd=rd,dtb=tree,dtb_in_ramdisk=collision(rd,tree),
                tags_in_ramdisk=rd[0]<=0xa8f00000<rd[1],**copy_model(pc))


def archive_evidence(kernel_size,ka,ra,da,raw,rd,tree,shim,fd):
    """Only called for the existing byte-pinned archive, never a device."""
    import struct
    from ram_review import read_menu
    pos=offsets(kernel_size,len(tree))
    assert pos['file_bytes']==len(raw)
    assert raw[slice(*pos['appended'])]==tree==raw[slice(*pos['dtb'])]
    assert raw[slice(*pos['ramdisk'])]==rd
    assert struct.unpack_from('<I',raw,24)[0]==0 and struct.unpack_from('<I',raw,1632)[0]==0
    assert struct.unpack_from('<I',raw,1644)[0]==1660
    row=model(ka,ra,da,len(tree))
    assert row['first_live_code_store']==2054 and row['last_live_code_store']==2055
    assert len(fd)==FD and len(shim)==SHIM and len(rd)==INITRD
    changed=[]
    for k in (2054,2055):
        offset=(k-1)*16
        start=BASE+offset-ka
        assert fd[offset:offset+16]!=shim[start:start+16]
        changed.append(k)
    # Both FAT copies must describe the entire projected intersection as free.
    assert rd[512:128*512]==rd[128*512:255*512]
    start=da-ra
    end=start+len(tree)
    assert 0<=start<end<=len(rd) and not any(rd[start:end])
    first,last=[x//512-287+2 for x in (start,end-1)]
    assert 2<=first<=last and not any(rd[512+2*first:512+2*(last+1)])
    tree_last=bytearray(rd)
    tree_last[start:end]=tree
    assert read_menu(bytes(tree_last))==read_menu(rd)
    assert tree_last[start:end]==tree
    assert rd[start:start+4]!=tree[:4]
    return dict(offsets=pos,model=row,changed_stores=changed,free_clusters=[first,last],
                menu_readable_tree_last=True,media_last_preserves_magic=False,actual_order='UNKNOWN')

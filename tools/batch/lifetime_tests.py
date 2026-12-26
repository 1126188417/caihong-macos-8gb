"""No board accesses. Keep the observed Linux sample separate from header hypotheses."""
from pathlib import Path
import hashlib
import struct

import lifetimes as lt
from ram_review import DTB


def check(root,out):
    dt=(root/'stage.dtb').read_bytes()
    shim=(out/'offline-shim.bin').read_bytes()
    assert hashlib.sha256(dt).hexdigest()==DTB
    assert hashlib.sha256(shim).hexdigest()=='edf849b076d3ead454dd98e692cc6fb1e17c478ebe15dc131ce10fc8528d0f36'
    assert struct.unpack_from('<QQ',shim,8)==(lt.BASE,lt.FD+len(shim))
    assert struct.unpack_from('<IIII',shim,84)==(0xa8c10c82,0xa8810ca2,0xf10040c6,0x54ffffa1)
    assert lt.span(5,3)==(5,8)
    assert lt.collision((5,8),(8,10))==0 and lt.collision((5,9),(8,10))==1
    assert lt.collision((2,15),(5,9))==4
    for bad in [(0,0),(-1,1),(0,-1),((1<<64)-1,2)]:
        try:lt.span(*bad)
        except ValueError:continue
        raise AssertionError('invalid span accepted')
    for size,end in [(643612,647708),(644096,648192)]:
        row=lt.offsets(size,len(dt))
        assert row['gz']==(4096,end-len(dt)) and row['appended']==(end-len(dt),end)
        assert row['ramdisk']==(651264,17428480) and row['dtb']==(17428480,17575187)
        assert row['file_bytes']==17575936
    assert lt.offsets(647168,len(dt))['ramdisk'][0]==651264
    assert lt.offsets(647169,len(dt))['ramdisk'][0]==655360
    default=lt.model(0xa7108000,0xa8100000,0xa9000000,len(dt))
    assert default['dtb_in_ramdisk']==len(dt) and default['tags_in_ramdisk']
    assert default['shim_plus_fd_in_reserved']==32880
    assert default['copy_source_destination_overlap']==0x3f7f90
    assert not default['forward_copy_clobbers_unread_source']
    assert default['first_live_code_store']==2054 and default['last_live_code_store']==2055
    assert lt.model(0xa7108000,0xb6fff000,0xa9000000,len(dt))['dtb_in_ramdisk']==0
    for pos,n in [(0xa9100000,0),(0xa90fffff,1),(0xa8100000-len(dt),0),
                  (0xa8100001-len(dt),1)]:
        assert lt.model(0xa7108000,0xa8100000,pos,len(dt))['dtb_in_ramdisk']==n
    aligned=lt.copy_model(lt.BASE-112)
    assert aligned['skip_copy'] and not aligned['first_live_code_store']
    assert lt.copy_model(lt.BASE-128)['forward_copy_clobbers_unread_source']
    assert not lt.copy_model(lt.BASE-lt.FD-112)['forward_copy_clobbers_unread_source']
    assert lt.copy_model(lt.BASE+lt.FD)['first_live_code_store'] is None
    assert lt.copy_model(lt.BASE-80)['first_live_code_store']==1
    return 'v2 hypothesis: live loop intersects stores 2054-2055; placement UNKNOWN',dict(
        header_model=default, linux_initrd_reference_only=True,physical_pc_known=False,
        copied_at_runtime=False,boot_ready=False)

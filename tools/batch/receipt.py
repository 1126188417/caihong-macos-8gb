"""Decode only bounded, same-attempt host diagnostic records. CRC is not authentication."""
import json
import struct
import sys
import zlib

RECORD=struct.Struct('<4sQHBBI')
STAGES=('transport','shim','sec','dxe','bds','application','menu','xnu')


def decode(raw,attempt):
    if not 0 < attempt < 2**64:
        raise ValueError('nonzero 64-bit attempt required')
    last=None
    state='silent'
    def result(status):
        return dict(last=last,status=status,hardware_verified=False)
    for i,pos in enumerate(range(0,len(raw),RECORD.size)):
        if state in ('timeout','error'):
            return result('trailing')
        chunk=raw[pos:pos+RECORD.size]
        if len(chunk)!=RECORD.size:
            return result('truncated')
        tag,session,seq,stage,err,crc=RECORD.unpack(chunk)
        if tag!=b'CH10' or zlib.crc32(chunk[:-4])!=crc or err>2:
            return result('corrupt')
        if session!=attempt:
            return result('stale')
        if seq!=i+1 or stage!=seq or not 1<=stage<=len(STAGES):
            return result('sequence')
        last=STAGES[stage-1]
        state=('partial','timeout','error')[err]
    if state=='partial' and last in ('menu','xnu'):
        state='complete'
    return result(state)


def assess(raw,attempt,target):
    """Report the contiguous prefix only. A target is not a claim of hardware origin."""
    if target not in STAGES:
        raise ValueError('unknown target')
    row=decode(raw,attempt)
    state=row['status']
    count=STAGES.index(row['last'])+1 if row['last'] else 0
    if state in ('timeout','error'):
        verdict='reported-'+state
    elif state=='silent':
        verdict='no-evidence'
    elif state not in ('complete','partial'):
        verdict='invalid-tail' if count else 'invalid-input'
    elif count>=STAGES.index(target)+1:
        verdict='target-recorded'
    else:
        verdict='prefix-only'
    return dict(**row,target=target,verdict=verdict,valid_records=count,device_proof=False)


if __name__=='__main__':
    if len(sys.argv) not in (3,4):
        raise SystemExit('receipt.py FILE EXPECTED_ATTEMPT_INTEGER [TARGET_STAGE]')
    with open(sys.argv[1],'rb') as stream:
        raw=stream.read(9*RECORD.size)
    attempt=int(sys.argv[2],0)
    if len(sys.argv)==4:
        row=assess(raw,attempt,sys.argv[3])
        ok=row['verdict']=='target-recorded'
    else:  # preserve R10 CLI and distinguish its "complete" from reaching XNU
        row=decode(raw,attempt)
        ok=row['status']=='complete'
    print(json.dumps(row))
    sys.exit(0 if ok else 1)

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


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('receipt.py FILE EXPECTED_ATTEMPT_INTEGER')
    with open(sys.argv[1],'rb') as stream:
        row=decode(stream.read(9*RECORD.size),int(sys.argv[2],0))
    print(json.dumps(row))
    sys.exit(0 if row['status']=='complete' else 1)

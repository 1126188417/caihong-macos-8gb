"""C producer, independent Python receiver. Fixtures stay in memory."""
import subprocess
from pathlib import Path
from receipt import decode, RECORD


def check(out,execute):
    exe=str(out/'trace-host')
    execute(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
             str(Path(__file__).with_name('trace_host.c')),'-o',exe],timeout=20)
    def raw(case):
        return subprocess.run([exe,case],check=True,capture_output=True,timeout=3).stdout
    good=raw('normal');n=RECORD.size
    assert len(good)==n*7
    def expect(buf,last,status):
        got=decode(buf,0x1234)
        assert (got['last'],got['status'])==(last,status),got
    expect(good,'menu','complete')
    expect(good[:-1],'application','truncated')
    expect(good[:3*n],'sec','partial')
    expect(b'',None,'silent')
    expect(raw('timeout'),'bds','timeout')
    expect(raw('failed'),'dxe','error')
    expect(raw('old'),None,'stale')
    expect(good[:n]+raw('old')[n:],'transport','stale')
    expect(good[:n]+good[2*n:],'transport','sequence')
    expect(good[:2*n]+good[n:],'shim','sequence')
    changed=bytearray(good); changed[3*n+8]^=1
    expect(changed,'sec','corrupt')
    expect(raw('timeout')+good,'bds','trailing')
    assert decode(good,0x1234)['hardware_verified'] is False
    return 'Host-only stage packets / reject stale, corrupt, gaps and truncation',dict(
        bytes_per_record=n,device_backend=False,physical_recovery=False)

"""Pre-menu checks against the already fetched, locked trees. Host only."""
import hashlib
import re
import subprocess
import sys

import boot_tests
from evidence import guid
import fv_checks as fv
from diagnostics import PKG
from early import HERE
from sources import ROOT, section


DXE = 'unixnu/package/UniXNUPkg/Driver/UniXNUDxe/UniXNUDxe.c'
BDS = 'MdeModulePkg/Universal/BdsDxe/BdsEntry.c'
SIL = 'Silicon/Silicium/SiliciumPkg'


def registration(root, execute):
    stdout = execute([sys.executable, '-IB', str(ROOT/'tests/check_registration.py'), str(root/DXE)],
                     capture=True, timeout=30)
    assert stdout.strip() == 'PASS 8 registration paths, simulated EFI services only'
    return '8 registration paths / mock variables only', dict(cases=8, real_variables=False)


def vendor(execute):
    stdout = execute([sys.executable, '-IB', str(ROOT/'tests/check_vendor_display.py')],
                     capture=True, timeout=60)
    assert stdout.strip() == 'PASS mock vendor ZIP, wrong hash, reserved memory, 4 overlays and privacy'
    return 'Synthetic vendor archive / 4 overlays / wrong hash rejected', dict(
        synthetic=True, actual_selection_known=False)


def bds(root, out, execute):
    def function(src, start):
        return section(src, start, '\n}\n') + '\n}\n'

    out.mkdir()
    reg = (root/DXE).read_text()
    core = root/'mu/Mu_Basecore'
    code = (core/BDS).read_text()
    for src, pin in [(reg, '963f11e21e5cd467217d216b64c3097875e4464a8245fc46508bb6540f66923d'),
                     (code, '359b9e20ecbb0c309989696cd18f1f46732a3030ee898e6113b967c89bce6fb1')]:
        assert hashlib.sha256(src.encode()).hexdigest() == pin, 'host fragment source drift'
    spec = (core/'MdePkg/Include/Uefi/UefiSpec.h').read_text()
    for name, value in [('ACTIVE',1), ('CATEGORY',0x1f00), ('CATEGORY_BOOT',0)]:
        assert int(re.search(r'#define\s+LOAD_OPTION_'+name+r'\s+(0x\w+)', spec)[1], 16) == value
    body = section(reg,'STATIC CONST CHAR16  mFirmwareMarker','STATIC\nBOOLEAN\nFvHasFile')
    body += function(reg,'STATIC\nVOID *\nBuildLoadOption (')
    for start in ('EFI_STATUS\nBdsWaitForSingleEvent (','VOID\nBdsReadKeys (','VOID\nBdsWait (','BOOLEAN\nBootBootOptions ('):
        body += function(code,start)
    (out/'bds.inc').write_text(body)
    exe = str(out/'bds-host')
    execute(['gcc','-std=c11','-O2','-Wall','-Werror','-fshort-wchar','-I',str(out),
             str(HERE/'bds_host.c'),'-o',exe], timeout=30)
    assert execute([exe],capture=True,timeout=5).strip() == 'BDS mock OK'
    try:
        execute([exe,'arm-fail'],timeout=5)
    except subprocess.CalledProcessError as exc:
        if exc.returncode != 87:
            raise
    else:
        raise AssertionError('missing hotkey unarmed-wait control')
    for case, trap in [('stall-stop',88),('input-stop',89)]:
        try:
            execute([exe,case],timeout=5)
        except subprocess.CalledProcessError as exc:
            if exc.returncode != trap:
                raise
        else:
            raise AssertionError('missing BDS trap: '+case)
    return 'Serializer + BDS filters / 3 Stall requests / wait, Stall and input traps', dict(
        stall_trap=88,input_trap=89,
        mock=True, stall_requests=3, alternate_arm_trap=87, image_started=False)


def sources(root):
    ws = root/'mu'
    core = ws/'Mu_Basecore'
    base = core/'MdeModulePkg/Universal'
    pkg = root/'unixnu/package/UniXNUPkg'
    roles = dict(registrar=pkg/'Driver/UniXNUDxe/UniXNUDxe.inf',
                 application=pkg/'Application/UniXNU/UniXNU.inf', bds=base/'BdsDxe/BdsDxe.inf',
                 variables=base/'Variable/RuntimeDxe/VariableRuntimeDxe.inf')
    for role, path in roles.items():
        src = path.read_text()
        assert re.search(r'FILE_GUID\s*=\s*([\w-]+)',src)[1].lower() == fv.BOOT_FILES[role], role
        if role == 'registrar':
            assert 'gEfiVariableArchProtocolGuid AND gEfiVariableWriteArchProtocolGuid' in src
        if role in ('bds','variables'):
            assert re.search(r'\[Depex\]\s+TRUE\s',src)
    for role, path in [('pcd','PCD/Dxe/Pcd.inf'), ('hii','HiiDatabaseDxe/HiiDatabaseDxe.inf')]:
        assert re.search(r'FILE_GUID\s*=\s*([\w-]+)',(base/path).read_text())[1].lower() == fv.PROVIDERS[role]
    dec = (core/'MdePkg/MdePkg.dec').read_text()
    module = (core/'MdeModulePkg/MdeModulePkg.dec').read_text()
    assert {guid(dec,'gEfi'+name+'ArchProtocolGuid'): name for name in fv.ARCH.values()} == fv.ARCH
    assert guid(dec,'gEfiPcdProtocolGuid') == fv.PCD
    expected = {guid(dec,'gEfiHii'+name+'ProtocolGuid') for name in ('String','Database','ConfigRouting')}
    assert expected | {fv.PCD, guid(module,'gEdkiiVariablePolicyProtocolGuid')} == fv.BDS_DEPS
    assert 'gEfiPcdProtocolGuid' in (core/'MdePkg/Library/DxePcdLib/DxePcdLib.inf').read_text().split('[Depex')[1]
    app = fv.BOOT_FILES['application']
    assert f'PcdUniXNUApplicationFile|{{ GUID("{app.upper()}") }}' in (pkg/'UniXNUPkg.dec').read_text()
    var = (base/'Variable/RuntimeDxe/VariableDxe.c').read_text()
    assert var.index('if (!PcdGetBool (PcdEmuVariableNvModeEnable))') < var.rindex(
        'VariableWriteServiceInitializeDxe ();') < var.index('&gEfiVariableArchProtocolGuid,')
    assert '&gEfiVariableWriteArchProtocolGuid,' in var
    src = (core/BDS).read_text()
    path = ['PlatformBootManagerBeforeConsole ();','EfiBootManagerStartHotkeyService (&HotkeyTriggered)',
            'PlatformBootManagerAfterConsole ();','BdsWait (HotkeyTriggered);',
            'PlatformBootManagerPriorityBoot (&BootNext)',
            'EfiBootManagerGetLoadOptions (&LoadOptionCount, LoadOptionTypeBoot)',
            'BootSuccess = BootBootOptions (']
    offsets = [src.index(x) for x in path]
    assert offsets == sorted(offsets)
    board = (ws/PKG/'caihong.dsc').read_text()
    assert 'DeviceBootManagerLib|caihongPkg/Library/PadRamDiskBootManagerLib/' in board
    assert 'gBS->StartImage (' in (core/'MdeModulePkg/Library/UefiBootManagerLib/BmBoot.c').read_text()
    assert 'Status = UniXNURun (ImageHandle, Host);' in (pkg/'Application/UniXNU/UniXNU.c').read_text()
    assert 'UniXNUMenuRun (&Ui, &Config, Countdown)' in (pkg/'Library/UniXNULib/Main.c').read_text()
    boot_tests.depex_cases()
    boot_tests.fv_cases()
    return '4 INF GUIDs / emulated write path / BDS sequence / FV negative controls', dict(
        guids=fv.BOOT_FILES, variables_installed='UNKNOWN', boot_order_readback='UNKNOWN')


def signals(ws):
    sil = ws/SIL
    core = ws/'Mu_Basecore'
    src = (sil/'SiliciumPkg.dsc.inc').read_text()
    for field in ('PcdPlatformBootTimeOut|3','PcdConInConnectOnDemand|TRUE',
                  'PcdEmuVariableNvModeEnable|TRUE','PcdReportStatusCodePropertyMask|0x00',
                  'SerialPortLib|MdePkg/Library/BaseSerialPortLibNull/BaseSerialPortLibNull.inf',
                  'TimerLib|ArmPkg/Library/ArmArchTimerLib/ArmArchTimerLib.inf'):
        assert field in src, field
    bds = (core/BDS).read_text()
    assert 'if (!PcdGetBool (PcdConInConnectOnDemand))' in bds and 'gBS->Stall (1000000);' in bds
    assert 'gMetronome->WaitForTick' in (core/'MdeModulePkg/Core/Dxe/Misc/Stall.c').read_text()
    assert 'MicroSecondDelay (' in (core/'EmbeddedPkg/MetronomeDxe/Metronome.c').read_text()
    for file in ('ArmPkg/Library/ArmArchTimerLib/ArmArchTimerLib.c','ArmPkg/Drivers/TimerDxe/TimerDxe.c'):
        assert 'ArmGenericTimerGetSystemCount ()' in (core/file).read_text()
    serial = (core/'EmbeddedPkg/SimpleTextInOutSerial/SimpleTextInOut.c').read_text()
    assert 'SerialPortWrite (' in serial and '&gEfiSerialIoProtocolGuid' not in serial
    return 'RELEASE SerialPortLibNull / BDS Stall shares counter / independent signal UNKNOWN', dict(
        independent_channel='UNKNOWN', hardware=False, lazy_input_config=True, timeout_pcd=3)


def inventory(results, names):
    assert len(set(names)) == len(names) == 10
    rows = {}
    for name in names:
        audit = results[name]['details']['audit']
        fv.validate_boot(audit['boot'],audit['menu_pe'])
        assert not audit['usb']['export_driver'] and not audit['usb']['guid_files']
        rows[name] = audit['boot']
        providers = audit['providers']
        assert (providers['pcd']['index'] < rows[name]['variables']['index']
                < providers['hii']['index'] < rows[name]['bds']['index']), name
    for role in ('variables','bds','registrar'):
        assert len({row[role]['pe'] for row in rows.values()}) == 1, role
    return '10 inner FVs / registrar requires PCD + both variable protocols / application is not a driver', dict(
        profiles=len(rows), dispatch_observed=False, menu_reached='UNKNOWN')

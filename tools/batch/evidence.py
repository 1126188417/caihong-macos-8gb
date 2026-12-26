"""Static source and interval checks. No driver execution or physical access."""
import json
import re
import uuid

from diagnostics import EVIDENCE, FB, PKG, overlap, read_map, span
from early import mark_source

USB = "d9d9ce48-44b8-4f49-8e3e-2a3b927dc6c1"
LOGGER = "434f695c-ef26-4a12-9eba-ddef0097497c"


def frame(base, width, height, bpp, pitch):
    """Return base, exclusive allocation end, exclusive last visible end."""
    if min(width, height, bpp) <= 0 or pitch < width*bpp:
        raise ValueError("invalid row")
    return base, base + pitch*height, base + pitch*(height-1) + width*bpp


def layout(first, second, bounds):
    return dict(intersection=overlap(first, second),
                tail_free=bounds[1]-max(first[1], second[1]))


def display(root):
    from evidence_tests import geometry
    geometry()
    ws = root / "mu"
    pkg = ws / PKG
    dsc = (pkg / "caihong.dsc").read_text()
    fb = (ws / FB).read_bytes()
    mark_source(fb)  # original byte pin; do not apply the marker here
    for token in (b'LocateMemoryRegionByName ("Display_Reserved"',
                  b'FrameBufferSize = Width * Height * (ColorDepth / 8)',
                  b'PixelsPerScanLine    = Width;', b'PixelBlueGreenRedReserved8BitPerColor'):
        assert token in fb
    dims = dict(re.findall(r'PcdFrameBuffer(Width|Height|ColorDepth)\|(\d+)', dsc))
    code = (root / "board/package/PadDpuScanout.inc").read_text()
    base, offset = (int(x, 16) for x in re.search(
        r'padBase = (0x\w+), padTail = padBase \+ (0x\w+);', code).groups())
    w, h, pitch = map(int, re.search(
        r'padWidth = (\d+), padHeight = (\d+), padPitch = (\d+);', code).groups())
    assert (w, h, pitch) == (3000, 2120, 9024) and 'interleaved RGB888' in code
    assert dims == dict(Width=str(w), Height=str(h), ColorDepth='32')
    table = read_map(pkg / 'Library/MemoryMapLib/MemoryMapLib.c')
    bounds = table['Display_Reserved']
    archive = json.loads(EVIDENCE.read_text())
    for name in ('Display_Reserved', 'PadReserved10', 'PadReserved09'):
        assert table[name] == span(archive['ddr'][name])
    assert bounds == (base, base+0x2b00000) and 'PadRam06' not in table
    second = frame(base+offset, w, h, 3, pitch)
    rows = {}
    for stride in (12000, 12032):
        first = frame(base, w, h, 4, stride)
        row = layout(first, second, bounds)
        adjacent = {k: [overlap(first, v), overlap(second, v)] for k, v in table.items()
                    if k != 'Display_Reserved'}
        assert all(pair == [0, 0] for pair in adjacent.values())
        assert row['tail_free'] == 513536 and first[0] <= second[0]
        row.update(first=first, signed_gap=second[0]-first[1], bytes=first[1]-base,
                   adjacent={k: adjacent[k] for k in ('PadReserved10', 'PadReserved09')})
        rows[stride] = row
    delta = rows[12032]['bytes'] - rows[12000]['bytes']
    assert rows[12000]['signed_gap'] == 4352 and rows[12000]['intersection'] == 0
    assert delta == 67840 and rows[12032]['intersection'] == delta-4352 == 63488
    return "12032: +67840 B vs GOP, 63488 B into DPU tail; early stride UNKNOWN", dict(
        display=bounds, frames=rows, second=second, frame_order="base,end,visible_end (exclusive)",
        second_bytes=second[1]-second[0], hardware=False)


def guid(text, name):
    line, = re.findall(r'(?m)^\s*' + re.escape(name) + r'\s*=\s*(\{[^\n]+\})', text)
    a, b, c, *tail = (int(x, 16) for x in re.findall(r'0x[0-9a-fA-F]+', line))
    return str(uuid.UUID(bytes=a.to_bytes(4, 'big') + b.to_bytes(2, 'big') +
                          c.to_bytes(2, 'big') + bytes(tail)))


def dependencies(ws):
    from evidence_tests import protocols
    protocols()
    pkg = ws / PKG
    log = pkg / 'Drivers/PadUsbLogDxe'
    inf = (log / 'PadUsbLogDxe.inf').read_text()
    src = (log / 'PadUsbLogDxe.c').read_text()
    dsc = (pkg / 'caihong.dsc').read_text()
    adv = ws / 'Common/Mu/AdvLoggerPkg'
    qcom = ws / 'Silicon/Qualcomm/QcomPkg/QcomPkg.dec'
    assert guid(qcom.read_text(), 'gEfiUsbDeviceProtocolGuid') == USB
    assert guid((adv / 'AdvLoggerPkg.dec').read_text(), 'gAdvancedLoggerProtocolGuid') == LOGGER
    assert 'f86fd647-df69-478a-a487-f8460245a673' in inf.lower()
    assert inf.split('[Depex]')[1].strip() == 'gAdvancedLoggerProtocolGuid AND gEfiUsbDeviceProtocolGuid'
    assert 'LocateProtocol (&gEfiUsbDeviceProtocolGuid' in src and 'InstallProtocol' not in src
    assert all(s in src for s in ('SnapshotLog (Log)', 'Usb->Send', 'ARM_SMC_ID_PSCI_SYSTEM_RESET'))
    assert re.search(r'DEFINE\s+PAD_PROBE_USB_LOG\s*=\s*0\s*$', dsc, re.M)
    for text in (dsc, (pkg / 'caihong.fdf').read_text()):
        assert text.count('PadUsbLogDxe.inf') == 1
        assert re.search(r'!if \$\(PAD_PROBE_USB_LOG\) == 1\s+(?:INF )?'
                         r'caihongPkg/Drivers/PadUsbLogDxe/PadUsbLogDxe\.inf\s+!endif', text)
    assert 'AdvancedLoggerLib|AdvLoggerPkg/Library/AdvancedLoggerLib/DxeCore/' in dsc
    provider = (adv / 'Library/AdvancedLoggerLib/DxeCore/AdvancedLoggerLib.c').read_text()
    assert re.search(r'InstallProtocolInterface \(\s*&ImageHandle,\s*&gAdvancedLoggerProtocolGuid,', provider)
    return "USB consumer gated off / AdvancedLogger DXE Core install site / runtime UNKNOWN", dict(
        usb_guid=USB, logger_guid=LOGGER, usb_provider="UNKNOWN", logger_installed="UNKNOWN",
        usb_export_enabled=False, enumeration="UNKNOWN")


def inventory(results, names):
    rows = {k: results[k]['details']['audit']['usb'] for k in names}
    for name, row in rows.items():
        assert not row['export_driver'] and not row['guid_files'], name
        assert row['logger_files'] and row['logger_in_core'] and row['menu_plugin'], name
    return f"{len(rows)} FVs / logger GUID in DXE core, menu plugin present / no USB GUID", rows

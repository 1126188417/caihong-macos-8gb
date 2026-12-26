"""Boundary and negative controls, run against the existing pinned workspace."""
import evidence as ev


def geometry():
    assert ev.frame(10, 2, 2, 4, 8) == (10, 26, 26)
    assert ev.frame(10, 2, 2, 3, 8) == (10, 26, 24)
    for bpp in (3, 4):
        try:
            ev.frame(10, 2, 2, bpp, 2*bpp-1)
        except ValueError:
            continue
        raise AssertionError("undersized row accepted")
    bounds = (10, 50)
    for end, expected in [(26, 0), (27, 1), (46, 12)]:
        got = ev.layout((10, end, end), (26, 38, 36), bounds)
        assert got["intersection"] == expected and got["tail_free"] == 50-max(end, 38)
    assert ev.layout((10, 22, 22), (26, 51, 49), bounds)["tail_free"] == -1


def protocols():
    declaration = "gTest = { 0xd9d9ce48, 0x44b8, 0x4f49, {0x8e, 0x3e, 0x2a, 0x3b, 0x92, 0x7d, 0xc6, 0xc1 }}"
    assert ev.guid(declaration, "gTest") == ev.USB
    assert ev.guid(declaration.replace("0xc1", "0xc0"), "gTest") != ev.USB
    try:
        ev.guid(declaration + "\n" + declaration, "gTest")
    except ValueError:
        return
    raise AssertionError("duplicate GUID accepted")

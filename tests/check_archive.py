"""Offline cross-check of the 2026-12-21 snapshot. Standard library only.
Read two local JSON files. Never read a device, boot a payload, or use the network.
"""
import json
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parents[1] / "docs" / "evidence"
src = json.loads((DATA / "inputs.json").read_text(encoding="utf-8"))
out = json.loads((DATA / "h6-results.json").read_text(encoding="utf-8"))
GIB = 1 << 30


def region(pair):
    start, length = (int(x, 16) for x in pair)
    return start, start + length


def overlap(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def size(span):
    return span[1] - span[0]


def covered(span, regions):
    return sum(overlap(span, r) for r in regions)


def total(regions):
    return sum(map(size, regions))


class Archive(unittest.TestCase):
    def test_memory(self):
        mem = out["memory"]
        ram = sorted(map(region, src["arch_ram"]))
        fixed = list(map(region, src["arch_fixed"]))
        cma = region(src["arch_cma"])
        self.assertEqual((len(ram), len(fixed)), (13, 32))
        self.assertEqual(mem["fixed_count"], len(fixed))
        self.assertEqual(mem["dynamic_bytes"], size(cma))
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(ram, ram[1:])))
        ddr = {k: region(v) for k, v in src["ddr"].items()}
        self.assertEqual(len(ddr), 53)
        for key, exclude in [("upstream", set()), ("candidate", {"PadRam06", "PadRam12"})]:
            table = {k: v for k, v in ddr.items() if k not in exclude}
            spans = sorted(table.values())
            self.assertTrue(all(size(v) > 0 for v in spans))
            self.assertTrue(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])))
            dynamic, hits, raw_missing = {}, {}, {}
            for k, v in table.items():
                if not k.startswith("PadRam"):
                    continue
                missing = size(v) - covered(v, ram)
                if missing:
                    raw_missing[k] = missing
                if overlap(v, cma):
                    dynamic[k] = {"gunyah-cma": overlap(v, cma)}
                for r in fixed:
                    if overlap(v, r):
                        self.assertEqual(r, (0xd7c00000, 0xd8000000))
                        hits[k] = {"rmtfs": overlap(v, r)}
            # Preserve BOTH observations. The H6 receipt lists the fixed rmtfs
            # conflict separately, whereas raw RAM coverage also misses PadRam06.
            if key == "upstream":
                self.assertEqual(raw_missing, {"PadRam06": 4 << 20, "PadRam12": 8 << 30})
            else:
                self.assertEqual(raw_missing, {})
            outside = dict(raw_missing)
            if hits.get("PadRam06", {}).get("rmtfs") == 4 << 20:
                del outside["PadRam06"]
            self.assertEqual(mem[key], dict(count=len(table), dynamic=dynamic, fixed=hits,
                geometry_ok=not (hits or outside), outside=outside, overlaps=[], ownership="unknown"))
        upper = [v for v in ram if v[0] >= 1 << 32]
        model = [ddr["PadRam" + k] for k in ("09", "10", "11")]
        start, end = upper[0][0], upper[-1][1]
        self.assertEqual(mem["high"], dict(arch_bytes=total(upper), model_bytes=total(model),
            covered=all(covered(v, upper) == size(v) for v in model),
            start=start, end=end, span=end-start,
            holes=[b[0]-a[1] for a, b in zip(model, model[1:])]))
        fb = ddr["Display_Reserved"]
        self.assertEqual(covered(fb, fixed), 0)
        self.assertEqual(mem["display"], dict(arch_ram_bytes=covered(fb, ram),
            arch_fixed={}, size=size(fb), ownership="unknown"))

    def test_display(self):
        offset, height = 0x1844000, 2120
        space = size(region(src["ddr"]["Display_Reserved"]))
        self.assertEqual(space, 43 << 20)
        self.assertEqual([d["first_pitch"] for d in out["display"]], [12000, 12032])
        for d in out["display"]:
            pitch = d["first_pitch"]
            first, second = pitch * height, 9024 * height
            gap, tail = offset - first, space - offset - second
            self.assertEqual(d, dict(first_pitch=pitch, second_pitch=9024,
                end_offsets=[first, offset+second], spans=[first, second],
                gap=max(0, gap), overlap=max(0, -gap), row_width_ok=pitch >= 3000*4,
                fits=min(gap, tail) >= 0 and pitch >= 3000*4,
                max_first_pitch=offset//height, tail_room=tail))
        self.assertEqual((offset - 12002*height, offset - 12003*height), (112, -2008))

    def test_storage(self):
        block, target_last = 4096, 123785983
        count = 251108786176 // block
        parts = [(start, start+n) for start, n in src["partitions"]]
        self.assertEqual(len(parts), 14)
        gaps = [b[0]-a[1] for a, b in zip(parts, parts[1:])]
        self.assertGreaterEqual(min(gaps), 0)
        need = (1 + 17 + 82) * GIB
        excess = target_last - (count - 1)
        high = out["memory"]["high"]["span"]
        # For this snapshot the required end is physically unreachable.
        # That alone rejects every possible triple in the old geometry.
        self.assertGreater(excess, 0)
        self.assertLessEqual(parts[-1][1], count)
        endpoint_ok = target_last < count
        at_target = any(part[1] == target_last + 1 for part in parts)
        self.assertEqual(out["storage"], dict(
            alternate_total_ok=count*block >= 300*GIB, block_count_matches=count == 123786240,
            block_matches=block == 4096, edge_blocks_excluded=[parts[0][0], count-parts[-1][1]],
            endpoint_excess_blocks=excess, endpoint_excess_bytes=excess*block,
            existing_triple=at_target and endpoint_ok,
            high_span_bytes=high, high_span_ok=high == 14*GIB,
            internal_gap_bytes=sum(gaps)*block, largest_internal_gap_bytes=max(gaps)*block,
            last_lba=count-1, original_geometry_ok=endpoint_ok and count == 123786240, required_bytes=need,
            total_ok=count*block >= need, unallocated_ok=max(gaps)*block >= need))


if __name__ == "__main__":
    unittest.main(verbosity=2)

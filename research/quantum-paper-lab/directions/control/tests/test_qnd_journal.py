import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qnd_journal as q


def chart():
    ink = {(x, 426) for x in (185, 282, 410, 510, 605, 733, 830)}
    ink.update((172, y) for y in (12, 62, 129, 180, 230, 297, 347))
    ink.update((x, y) for x in range(278, 309) for y in (40, 80, 310))
    ink.update((x, y) for x in range(650, 690) for y in (145, 320))
    for x, y, direction in [(400, 40, 1), (480, 190, 1), (540, 220, -1), (570, 155, -1)]:
        ink.update((x+direction*(i//2), y+i) for i in range(10))
    return ink


def save_chart(path):
    raster = bytearray(107*505)
    for x, y in chart():
        raster[y*107+x//8] |= 128 >> (x % 8)
    path.write_bytes(b"P4\n# synthetic\n850 505\n"+raster)


class TestJournal(unittest.TestCase):
    def test_pixel_ruler(self):
        records = list(q.extract(chart()))
        self.assertEqual(sum(r[0] == 0 for r in records), 40)
        scale = q.ruler(records)
        self.assertEqual(scale["x"]["ticks"][1], dict(pixel=510, residual=2.5))
        self.assertEqual(scale["y"]["ticks"][1]["pixel"], 180)
        self.assertEqual(q.convert(scale["x"], 507.5, .5, 1)[0], 1)
        self.assertEqual(q.convert(scale["y"], 12, .5, -1)[0], 10)
        self.assertEqual({r[0] for r in records if 0 <= r[0] < 10}, set(range(6)))

    def test_frame_is_not_tick(self):
        ink = chart()
        ink.update((x, y) for x in (169, 846) for y in range(12, 431))
        ink.remove((510, 426))
        scale = q.ruler(list(q.axes(ink)))
        self.assertEqual(scale["x"]["end"], 830)
        self.assertEqual(scale["y"]["start"], 12)
        self.assertEqual(scale["x"]["missing"], [1])
        self.assertGreaterEqual(scale["x"]["uncertainty_px"], 7.5)
        ink.remove((185, 426))
        with self.assertRaises(ValueError):
            list(q.axes(ink))

    def test_reject_clutter_and_overlap(self):
        ink = chart()
        ink.update((415+i//2, 40+i) for i in range(10))
        ink.update((380, y) for y in range(18, 90))
        ink.update((x, 72) for x in range(381, 397))
        ink.update((299, y) for y in range(40, 81))
        records = list(q.extract(ink))
        self.assertFalse(any(code == 0 and row < 96 for code, _, row, *_ in records))
        self.assertTrue(any(r[0] == -1 for r in records))
        self.assertTrue(any(r[0] == -7 and r[1] == 299 for r in records))
        with self.assertRaises(ValueError):
            list(q.extract(set()))

    def test_quadratures_and_error_intervals(self):
        for row in q.read(q.SOURCE):
            x, name = float(row["x"]), row["curve"]
            self.assertAlmostEqual(q.amplitude(x, name)/float(row["gwinc"]), 1, places=9)
            lo, hi = q.bounds(name, x*.98, x*1.02)
            for i in range(-10, 11):
                self.assertTrue(lo <= q.amplitude(x*(1+i*.002), name) <= hi)
        self.assertAlmostEqual(q.amplitude(1, "fixed"), .1**.5)
        self.assertAlmostEqual(q.interpolate([(1, 1), (4, 9)], 2), 3)

    def test_journal_ticks_and_curves(self):
        records = [(int(r["code"]), *(float(r[k]) for k in q.FIELDS[1:]))
                   for r in q.read(q.REFERENCE)]
        axes = q.ruler(records)
        self.assertEqual([axes[k]["ticks"][1]["pixel"] for k in "xy"], [507.5, 179.5])
        for key in "xy":
            self.assertFalse(axes[key]["missing"])
            self.assertEqual(axes[key]["uncertainty_px"], 1.5)
        points = list(q.compare(records))
        self.assertEqual(len(points), 280)
        self.assertTrue(all(r["eps_compatible"] for r in points))
        for r in points:
            self.assertLessEqual(r["relative_low"], r["relative"])
            self.assertGreaterEqual(r["relative_high"], r["relative"])
        fixed = [r for r in points if r["curve"] == "fixed"]
        self.assertEqual(sum(r["passed"] for r in fixed), 1)
        self.assertEqual(sum(r["reliable_fail"] for r in points), 84)
        for left, count, failed in [(True, 104, 59), (False, 48, 25)]:
            part = [r for r in fixed if (r["x"] < 1) == left]
            self.assertEqual(len(part), count)
            self.assertEqual(sum(r["relative_low"] > .03 for r in part), failed)

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            pbm = folder/"fig-000.pbm"
            save_chart(pbm)
            self.assertEqual(q.bitmap(pbm), chart())
            out = folder/"metrics.json"
            q.run(out, pbm)
            report = json.loads(out.read_text())
            self.assertEqual(report["archive"]["eps_fixed"]["passed"], 16)
            self.assertEqual(report["archive"]["4_fixed"]["passed"], 14)
            for key in ("10", "12", "13", "14", "II_mu", "II_p"):
                group = report["archive"][key]
                self.assertEqual(group["passed"], group["total"])
            self.assertGreater(report["journal"]["fixed"]["reliable_fail"], 0)
            q.run(folder/"copy"/out.name, reference=folder/"reference.csv")
            for name in ("metrics.json", "comparison.csv"):
                data = (folder/name).read_bytes()
                self.assertNotIn(b"\r", data)
                self.assertNotIn(str(folder).encode(), data)
                self.assertEqual(data, (folder/"copy"/name).read_bytes())
            pbm.write_bytes(pbm.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                q.bitmap(pbm)

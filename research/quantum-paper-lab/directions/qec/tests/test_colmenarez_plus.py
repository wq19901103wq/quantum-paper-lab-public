"""Pure-stdlib tests for the Colmenarez plus-state comparison (colmenarez_plus.py).

The isolated environment has no Stim/PyMatching/NumPy and no archive, so these
tests exercise the pairing and metric logic with synthetic data and verify that
importing the module does not pull in any scientific dependency.
"""

import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import colmenarez_plus as cp


def synthetic_points():
    """450 deterministic points matching the archive grid and Table 1 structure."""
    rows = []
    for n, key in enumerate(sorted(cp.GRID)):
        layout, scheme, d, index = key
        shots = cp.expected_shots(index)
        base = 0.0005 + 0.0005 * index
        scale = {"ME": 1.0, "UE": 0.3, "UEA": 1.5}[scheme]
        errors = int(round(base * scale * (d / 3.0) * shots))
        pL = errors / shots
        cx, depth, _ = cp.table1(layout, scheme, d)
        checks = 1 if scheme == "ME" else 0
        rows.append(
            dict(
                layout=layout,
                scheme=scheme,
                d=d,
                index=index,
                p=cp.expected_p(index),
                seed=cp.SEED_BASE + n,
                shots=shots,
                errors=errors,
                pL=pL,
                wilson95=[max(0.0, pL - 1e-6), min(1.0, pL + 1e-6)],
                cx=cx,
                depth=depth,
                checks=checks,
                checks_mx=d * d,
                checks_mz=checks,
                late_reset=(layout == "rotated" and scheme == "UEA"),
            )
        )
    return rows


def write_reference(path, refs):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=cp.REFERENCE_HEADER, lineterminator="\n")
        writer.writeheader()
        for (layout, scheme, d, index), (q, h) in sorted(refs.items()):
            writer.writerow(
                dict(
                    layout=layout, scheme=scheme, d=d, index=index, figure=q, half_bar=h
                )
            )


def sample_reference(points):
    """Mostly-read reference matching pL exactly; one forced outlier."""
    refs = {}
    for row in points:
        key = cp.keyof(row)
        if key[1] != "ME" and key[3] % 5 == 0:
            continue
        refs[key] = (row["pL"], 1e-6)
    key = next(k for k in refs if k[1] == "UEA" and k[2] == 3)
    q, h = refs[key]
    limit = cp.tolerance(q, h, cp.expected_shots(key[3]))
    refs[key] = (q + 2 * limit, h)
    return refs, key


class DelayedImportTest(unittest.TestCase):
    def test_module_needs_no_science_deps(self):
        self.assertFalse(hasattr(cp, "stim"))
        self.assertFalse(hasattr(cp, "numpy"))
        self.assertFalse(hasattr(cp, "pymatching"))
        for name in ("run_sampling", "sample_plus"):
            self.assertTrue(callable(getattr(cp, name)))


class PureHelperTest(unittest.TestCase):
    def test_measurement_targets(self):
        ops = [
            ("MX", 4),
            ("M", 3),
            ("MR", 2),
            ("MZ", 1),
            ("MY", 2),
            ("MRZ", 1),
            ("DEPOLARIZE2", 2),
            ("R", 1),
        ]
        self.assertEqual(cp.measurement_targets(ops), (4, 7))

    def test_tolerance_formula(self):
        self.assertAlmostEqual(cp.tolerance(0.01, 1e-5, 1_000_000), 0.00032)
        self.assertAlmostEqual(
            cp.tolerance(0.01, 1e-5, 1_000_000),
            3 * math.sqrt(1e-10 + 0.01 * 0.99 / 1_000_000) + 0.002 * 0.01,
        )

    def test_table1(self):
        self.assertEqual(cp.table1("rotated", "ME", 5), (40, 4, True))
        self.assertEqual(cp.table1("rotated", "UE", 5), (28, 12, False))
        self.assertEqual(cp.table1("rotated", "UEA", 5), (52, 20, False))
        self.assertEqual(cp.table1("unrotated", "UE", 5), (52, 12, False))
        self.assertEqual(cp.table1("unrotated", "ME", 11), (420, 4, True))

    def test_grid_size_and_budget(self):
        self.assertEqual(len(cp.GRID), 450)
        self.assertEqual(cp.expected_shots(7), 5_000_000)
        self.assertEqual(cp.expected_shots(8), 1_000_000)
        self.assertAlmostEqual(cp.expected_p(0), 0.001)
        self.assertAlmostEqual(cp.expected_p(7), 0.01)


class PairingTest(unittest.TestCase):
    def setUp(self):
        self.points = synthetic_points()
        self.refs, self.outlier = sample_reference(self.points)
        self.rows = cp.pair(self.points, self.refs)
        self.row_by_key = {cp.keyof(r): r for r in self.rows}

    def test_all_450_points_kept(self):
        self.assertEqual(len(self.rows), 450)
        self.assertEqual({cp.keyof(r) for r in self.rows}, cp.GRID)

    def test_readable_and_unreadable(self):
        readable = sum("figure" in r for r in self.rows)
        self.assertEqual(readable, len(self.refs))
        self.assertEqual(sum("figure" not in r for r in self.rows), 450 - readable)

    def test_tolerance_and_outside_are_consistent(self):
        checked = 0
        for r in self.rows:
            if "figure" not in r:
                continue
            q, h, N = r["figure"], r["half_bar"], r["shots"]
            self.assertAlmostEqual(r["limit"], cp.tolerance(q, h, N))
            self.assertAlmostEqual(r["delta"], r["pL"] - q)
            self.assertEqual(r["outside"], int(abs(r["delta"]) > r["limit"]))
            checked += 1
        self.assertEqual(checked, len(self.refs))

    def test_outlier_detected(self):
        row = self.row_by_key[self.outlier]
        self.assertEqual(row["outside"], 1)
        self.assertEqual(sum(r.get("outside", 0) == 1 for r in self.rows), 1)

    def test_unreadable_rows_have_no_comparison_fields(self):
        for r in self.rows:
            if "figure" not in r:
                self.assertNotIn("half_bar", r)
                self.assertNotIn("delta", r)
                self.assertNotIn("limit", r)
                self.assertNotIn("outside", r)

    def test_lower_upper_95_extracted(self):
        for r in self.rows:
            self.assertEqual(r["lower95"], r["wilson95"][0])
            self.assertEqual(r["upper95"], r["wilson95"][1])
            self.assertLessEqual(r["lower95"], r["pL"])
            self.assertGreaterEqual(r["upper95"], r["pL"])

    def test_missing_reference_point_raises(self):
        subset = [r for r in self.points if cp.keyof(r) != self.outlier]
        with self.assertRaises(ValueError):
            cp.pair(subset, self.refs)

    def test_verify_designs_passes(self):
        designs = cp.verify_designs(self.rows)
        self.assertEqual(len(designs), 30)
        for d in designs:
            self.assertEqual(d["delta_cx"], 0)
            self.assertEqual(d["delta_depth"], 0)
            self.assertEqual(d["local_measurement"], d["paper_measurement"])
            self.assertEqual(d["paper_measurement"], d["scheme"] == "ME")
            self.assertGreater(
                d["checks_mx"], 0
            )  # final X-basis readout in every scheme
            if d["scheme"] == "ME":
                self.assertEqual(d["checks_z"], 1)
            else:
                self.assertEqual(d["checks_z"], 0)


class LoadSampledTest(unittest.TestCase):
    def test_full_grid_passes(self):
        data = dict(points=synthetic_points())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sampled.json"
            cp.write_json(path, data)
            loaded, points = cp.load_sampled(path)
            self.assertEqual(len(points), 450)

    def test_duplicate_raises(self):
        rows = synthetic_points()
        rows.append(dict(rows[0]))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sampled.json"
            cp.write_json(path, dict(points=rows))
            with self.assertRaises(ValueError):
                cp.load_sampled(path)

    def test_missing_point_raises(self):
        rows = synthetic_points()[:-1]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sampled.json"
            cp.write_json(path, dict(points=rows))
            with self.assertRaises(ValueError):
                cp.load_sampled(path)

    def test_physical_range_checks(self):
        rows = synthetic_points()
        rows[0]["errors"] = rows[0]["shots"] + 1
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sampled.json"
            cp.write_json(path, dict(points=rows))
            with self.assertRaises(ValueError):
                cp.load_sampled(path)
        rows = synthetic_points()
        rows[10]["pL"] = 1.5
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sampled.json"
            cp.write_json(path, dict(points=rows))
            with self.assertRaises(ValueError):
                cp.load_sampled(path)
        rows = synthetic_points()
        rows[20]["shots"] = 999
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sampled.json"
            cp.write_json(path, dict(points=rows))
            with self.assertRaises(ValueError):
                cp.load_sampled(path)

    def test_missing_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                cp.load_sampled(Path(tmp) / "sampled.json")


class LoadReferenceTest(unittest.TestCase):
    def _write(self, refs):
        tmp = tempfile.TemporaryDirectory()
        path = Path(tmp.name) / "reference.csv"
        write_reference(path, refs)
        return tmp, path

    def test_roundtrip(self):
        points = synthetic_points()
        refs, _ = sample_reference(points)
        tmp, path = self._write(refs)
        with tmp:
            loaded = cp.load_reference(path)
            self.assertEqual(loaded, refs)

    def test_bad_header_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.csv"
            path.write_text("a,b,c\n1,2,3\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                cp.load_reference(path)

    def test_duplicate_raises(self):
        points = synthetic_points()
        refs, _ = sample_reference(points)
        key = next(iter(refs))
        q, h = refs[key]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.csv"
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(cp.REFERENCE_HEADER)
                writer.writerow([key[0], key[1], key[2], key[3], q, h])
                writer.writerow([key[0], key[1], key[2], key[3], q, h])
            with self.assertRaises(ValueError):
                cp.load_reference(path)

    def test_out_of_grid_and_ranges(self):
        points = synthetic_points()
        refs, _ = sample_reference(points)
        good = next(iter(refs))
        q, h = refs[good]
        cases = [
            dict(
                layout="diagonal",
                scheme=good[1],
                d=good[2],
                index=good[3],
                figure=q,
                half_bar=h,
            ),
            dict(
                layout=good[0],
                scheme="XX",
                d=good[2],
                index=good[3],
                figure=q,
                half_bar=h,
            ),
            dict(
                layout=good[0], scheme=good[1], d=4, index=good[3], figure=q, half_bar=h
            ),
            dict(
                layout=good[0],
                scheme=good[1],
                d=good[2],
                index=99,
                figure=q,
                half_bar=h,
            ),
            dict(
                layout=good[0],
                scheme=good[1],
                d=good[2],
                index=good[3],
                figure=1.5,
                half_bar=h,
            ),
            dict(
                layout=good[0],
                scheme=good[1],
                d=good[2],
                index=good[3],
                figure=-0.1,
                half_bar=h,
            ),
            dict(
                layout=good[0],
                scheme=good[1],
                d=good[2],
                index=good[3],
                figure=q,
                half_bar=-1e-5,
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reference.csv"
            with path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, lineterminator="\n")
                writer.writerow(cp.REFERENCE_HEADER)
                for row in cases:
                    writer.writerow(
                        [
                            row["layout"],
                            row["scheme"],
                            row["d"],
                            row["index"],
                            row["figure"],
                            row["half_bar"],
                        ]
                    )
            with self.assertRaises(ValueError):
                cp.load_reference(path)


class FullFlowTest(unittest.TestCase):
    def test_archive(self):
        sampled, points = cp.load_sampled(cp.DEFAULT_SOURCE / "sampled.json")
        ref = cp.load_reference(cp.DEFAULT_SOURCE / "reference.csv")
        rows = cp.pair(points, ref)
        m = cp.build_metrics(sampled, rows, ref, cp.verify_designs(rows))
        self.assertEqual(len(m["designs"]), 30)
        self.assertEqual(m["shots"], 1_410_000_000)
        self.assertEqual((m["in_tolerance"], m["unreadable_points"]), (360, 88))
        self.assertEqual({cp.keyof(r) for r in rows if r.get("outside")},
                         {("rotated", "ME", 11, 5), ("rotated", "UE", 3, 5)})
        self.assertEqual([p["paired"] for p in m["panels"]], [64, 61, 56, 53])
        self.assertEqual([p["local_me_lower"] for p in m["panels"]], [64, 61, 0, 0])
        self.assertTrue(all(p["same_direction"] == p["paired"] for p in m["panels"]))
        self.assertFalse(m["paper_reproduced"])

    def test_panel_ties_and_reversals(self):
        rows = [dict(layout="rotated", scheme=s, d=3, index=j, figure=q, pL=v)
                for j in (1, 2)
                for s, q, v in [("ME", .1, .2), ("UEA", .2, .1*j)]]
        panel = cp.panel_trends(rows)[0]
        self.assertEqual((panel["opposite"], panel["tied"]), (1, 1))


    def test_default_mode_end_to_end(self):
        rows = synthetic_points()
        refs, _ = sample_reference(rows)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            cp.write_json(
                source / "sampled.json",
                dict(
                    points=rows,
                    archive_sha256=cp.SHA,
                    batch=cp.BATCH,
                    seed_base=cp.SEED_BASE,
                    workers=7,
                    shots=sum(r["shots"] for r in rows),
                ),
            )
            write_reference(source / "reference.csv", refs)
            out = source / "metrics.json"
            cp.main([str(source), "--output", str(out)])
            metrics = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(len(metrics["points"]), 450)
            self.assertEqual(metrics["reference_points"], len(refs))
            self.assertEqual(metrics["readable_points"], len(refs))
            self.assertEqual(metrics["unreadable_points"], 450 - len(refs))
            self.assertEqual(metrics["outside_tolerance"], 1)
            self.assertEqual(len(metrics["designs"]), 30)
            self.assertEqual(metrics["seed_base"], cp.SEED_BASE)
            self.assertNotIn("elapsed_seconds", metrics)
            self.assertNotIn("machine", metrics)
            csv_path = source / "comparison.csv"
            raw = csv_path.read_bytes()
            self.assertTrue(raw.endswith(b"\n"))
            self.assertNotIn(b"\r\n", raw)
            with csv_path.open(newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames, list(cp.CSV_FIELDS))
                rows_csv = list(reader)
            self.assertEqual(len(rows_csv), 450)
            example = next(r for r in rows_csv if r["figure"])
            self.assertTrue(math.isfinite(float(example["lower95"])))
            self.assertTrue(math.isfinite(float(example["upper95"])))
            self.assertTrue(math.isfinite(float(example["limit"])))

    def test_save_runs_reject_existing_sample(self):
        # --sample must refuse to overwrite an existing sampled.json.
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            (source / "sampled.json").write_text("{}", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                cp.main(
                    [str(source), "--output", str(source / "metrics.json"), "--sample"]
                )


if __name__ == "__main__":
    unittest.main()

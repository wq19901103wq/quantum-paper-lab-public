import csv, importlib.util, itertools, json, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    sp = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


iv, sch = load("qrm_inverse"), load("qrm_schedule")


class InverseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = iv.compute()

    def test_frames_bound(self):
        d = self.d
        self.assertEqual((d["split_mismatch"], d["flip_mismatch"]), (0, 0))
        self.assertEqual(
            [d["frames"][k]["counts"] for k in ("Split", "Flip", "Move1", "Move2")],
            [[10, 8, 9, 8], [10, 8, 9, 8], [11, 8, 9, 8], [11, 8, 9, 8]],
        )
        self.assertEqual(d["conservation_lower_bound_total"], [2, 0, 0, 0])
        self.assertTrue(d["summary"]["TL_selected_reaches_lower_bound"])
        self.assertTrue(d["other_three_exact"]["all_exact_without_TL"])

    def test_pipeline_handover_and_conservation(self):
        for bits in range(16):
            row = format(bits, "04b")
            for en in (0, 1):
                pre = int(row[-1])
                cmd = en & (1 - pre)
                out = pre | (en & int(row[-2]))
                rem = "0" + row[:-2] if cmd else row[:-1]
                st = iv.pack(tuple(int(x) for x in row))
                new = iv.stage(st, "H", 3, 15 if en else 0)
                newrow = "".join(str(iv.bit(new, 0, c)) for c in range(4))
                self.assertEqual(newrow, "0" + row[:3] if en and not pre else row)
                self.assertEqual(newrow[3], str(out))
                self.assertEqual(newrow[:3], rem)
        for st in (0, 1, 0xFFFF, 0xA5A5, iv.pack(sch.parse("1100/0010/0000/0001"))):
            for ax, slot, mask in itertools.product(("H", "V"), range(4), (1, 5, 15)):
                self.assertEqual(
                    iv.stage(st, ax, slot, mask).bit_count(), st.bit_count()
                )

    def test_sweep_dp_matches_enumeration(self):
        start = iv.pack(sch.parse(sch.RAW["Flip"].split()[0]))
        order, slots = "HV", (3, 2)
        ref, total = {}, 0
        for masks in itertools.product(range(16), repeat=4):
            st = start
            for (ax, slot), mask in zip(iv.stages(order, slots), masks):
                st = iv.stage(st, ax, slot, mask)
            total += 1
            if st not in ref:
                ref[st] = [1, masks]
            else:
                ref[st][0] += 1
                ref[st][1] = min(ref[st][1], masks)
        got = iv.sweep_map(start, order, slots)
        self.assertEqual(total, 65536)
        self.assertEqual(
            {k: v[0] for k, v in got.items()}, {k: v[0] for k, v in ref.items()}
        )
        self.assertEqual(
            {k: v[1] for k, v in got.items()}, {k: tuple(v[1]) for k, v in ref.items()}
        )
        self.assertEqual(sum(v[0] for v in got.values()), 65536)

    def test_all_witness_replays(self):
        for name in iv.NAMES:
            fl = iv.pack(
                sch.parse(self.d["frames"]["Flip"]["quadrants"][iv.NAMES.index(name)])
            )
            for model, slots in iv.SLOTS.items():
                for o1, o2 in iv.ORDER_PAIRS:
                    row = self.d["results"][name][model][o1 + "-" + o2]
                    w = row["witness"]
                    mid, _ = iv.replay(fl, o1, slots, w["step1_masks"])
                    end, _ = iv.replay(mid, o2, slots, w["step2_masks"])
                    self.assertTrue(w["replay_ok"])
                    self.assertEqual(
                        (iv.encode(mid), iv.encode(end)), (w["midpoint"], w["endpoint"])
                    )
                    self.assertEqual(
                        (mid.bit_count(), end.bit_count()), (fl.bit_count(),) * 2
                    )
                    self.assertEqual(
                        len(w["mismatch_cells"]), row["minimum_total_mismatch"]
                    )
                    self.assertGreaterEqual(row["optimal_command_pairs"], 1)

    def test_exact_scope_cells(self):
        d = self.d
        self.assertTrue(
            d["results"]["TR"]["target"]["HV-HV"]["minimum_total_mismatch"] == 0
        )
        self.assertTrue(
            d["results"]["BL"]["target"]["HV-HV"]["witness"]["mismatch_cells"] == []
        )
        self.assertEqual(
            [
                d["results"]["BR"]["target"][k]["minimum_total_mismatch"]
                for k in ("HV-HV", "HV-VH", "VH-HV", "VH-VH")
            ],
            [4, 4, 2, 2],
        )
        self.assertTrue(
            d["results"]["BR"]["extended"]["HV-HV"]["minimum_total_mismatch"] == 0
        )
        tl = d["selected"]["TL"]
        self.assertEqual(
            (tl["minimum_total_mismatch"], tl["move1_mismatch"], tl["move2_mismatch"]),
            (2, 1, 1),
        )
        self.assertEqual(
            [
                (c["frame"], c["cell"], c["paper"], c["local"])
                for c in tl["witness"]["mismatch_cells"]
            ],
            [("Move1", [0, 3], 1, 0), ("Move2", [0, 3], 1, 0)],
        )

    def test_outputs_deterministic(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "metrics.json"
            iv.write_outputs(out, self.d)
            first, table = (
                out.read_bytes(),
                out.with_name("comparison.csv").read_bytes(),
            )
            iv.write_outputs(out, iv.compute())
            self.assertEqual(first, out.read_bytes())
            self.assertEqual(table, out.with_name("comparison.csv").read_bytes())
            self.assertNotIn(b"\r", first + table)
            self.assertTrue(first.endswith(b"\n") and table.endswith(b"\n"))
            self.assertEqual(json.loads(first), self.d)
            self.assertEqual(
                sorted(p.name for p in Path(folder).iterdir()),
                ["comparison.csv", "metrics.json"],
            )
            rows = list(
                csv.reader(out.with_name("comparison.csv").read_text().splitlines())
            )
            self.assertEqual((len(rows), rows[0][0]), (99, "scope"))

    def test_invalid_replay(self):
        with self.assertRaises(AssertionError):
            iv.replay(0, "HV", (3, 2), (0,))
        self.assertEqual(iv.stage(0, "H", 0, 15), 0)
        self.assertEqual(iv.stage(0xF000, "H", 3, 15), 0xF000)


if __name__ == "__main__":
    unittest.main()

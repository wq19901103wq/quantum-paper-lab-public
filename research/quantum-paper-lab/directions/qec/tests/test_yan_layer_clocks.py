import importlib.util, json, unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/yan_layer_clocks.py"
spec = importlib.util.spec_from_file_location("yan_layer_clocks", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def layer(n, retained, protected=False):
    return {"name": n, "retained": retained, "protected": protected}


class LayerClockTests(unittest.TestCase):
    def test_layerwise_ceiling_before_sum(self):
        self.assertEqual(mod.cycle_count([3, 3], 4), 2.2)
        self.assertNotEqual(mod.cycle_count([3, 1], 4), 1.1 * mod.ceildiv(4, 4))

    def test_protected_output_has_one_use(self):
        self.assertEqual(
            mod.layer_macs([layer("body", 7), layer("out", 2, True)], 10), [70, 2]
        )

    def test_mac_window_and_fixed_mask_joint_diagnostic(self):
        ls = [layer(str(i), 1) for i in range(7)] + [layer("out", 1, True)]
        row = mod.row_for({"d": 3, "layers": ls}, "synthetic", 1)
        self.assertEqual(row["mac_window_integer_S"], list(range(140357, 140500)))
        self.assertEqual(row["joint_integer_S"], [])

    def test_archived_shapes(self):
        data = json.loads(
            (
                SCRIPT.parents[1] / "results/yan-resources-20261215/layers.json"
            ).read_text()
        )
        for item, options in zip(
            data["rows"], ([48], [178, 179, 180], [448], [720]), strict=True
        ):
            rows = mod.compare(item)
            self.assertEqual(len(rows), 2)
            for r in rows:
                self.assertEqual(r["mac_window_integer_S"], options)
                self.assertEqual(r["joint_integer_S"], [])
                for platform in mod.PE:
                    self.assertEqual(r[platform + "_per_layer"][-1], 1)
                    self.assertGreaterEqual(
                        r[platform + "_cycles"], r[platform + "_merged_cycles"]
                    )


if __name__ == "__main__":
    unittest.main()

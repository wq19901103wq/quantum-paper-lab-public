import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import kitaev_majorana_wire as km


class KitaevMajoranaWire(unittest.TestCase):
    def test_zero_modes_topological_vs_trivial(self):
        en_top = km.single_particle_energies(16, 1.0, 0.5, 0.8)
        self.assertLess(en_top[0], 1e-6)
        en_triv = km.single_particle_energies(16, 1.0, 3.0, 0.8)
        self.assertGreater(en_triv[0], 0.5)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = km.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertGreater(res["topological_point"]["zero_mode_profile_overlap"], 0.999999)


if __name__ == "__main__":
    unittest.main()

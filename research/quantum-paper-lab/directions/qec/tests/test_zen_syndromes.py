"""Cross-check with full 64-qubit Pauli propagation, independent of packed gate errors."""
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import zen_syndromes as s


class SyndromeTests(unittest.TestCase):
    def test_collision(self):
        gates = s.z.build_gates()
        def history(faults):
            x, z, phase = 0, 0, 0
            for i, (op, q) in enumerate(gates, 1):
                x, z, phase = s.z.conj((x, z, phase), op, q)
                if i in faults:
                    self.assertEqual(op, 'CX')
                    if faults[i] == 'XI':
                        x ^= 1 << q[0]
                    else:
                        z ^= 1 << q[1]
            self.assertEqual(z, 0)
            return s.signature(x)
        a = history({6:'IZ', 162:'XI', 165:'XI', 201:'XI'})
        b = history({18:'XI', 19:'XI', 27:'XI', 60:'XI'})
        self.assertEqual((a, b), (0xa05000f, 0x5000e))
        self.assertEqual(a >> 28, b >> 28)
        self.assertEqual(((a ^ b) >> 1) & ((1 << 24)-1), 0)
        self.assertEqual((a ^ b) & 1, 1)
        self.assertNotEqual(a >> 25, b >> 25)

    def test_accepted_patterns(self):
        results = s.summarize(s.singles(s.z.build_gates()))
        self.assertEqual(results['data_only'], dict(observations=1467579, ambiguous=37536))
        self.assertEqual(results['with_alarm_checks'], dict(observations=2558179, ambiguous=0))

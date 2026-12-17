import itertools
from decimal import Decimal as D, localcontext
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import fern_frames as ff
import fern_dominant as dom


class FernFrames(unittest.TestCase):
    def test_axis_orders_are_xyz_permutations(self):
        self.assertEqual(len(ff.AXES), 6)
        self.assertEqual(set(ff.AXES), set(itertools.permutations((1, 2, 3))))

    def test_identity_frames_preserve_b_distribution_and_information(self):
        with localcontext() as ctx:
            ctx.prec = 52
            p = D('0.496')
            base = dom.inner_rows(p, 'B')
            framed = ff.framed_rows(p, ((1, 2, 3),) * 3)
            self.assertEqual(base, framed)
            self.assertEqual(dom.information(base), dom.information(framed))

    def test_complementary_axis_permutation_preserves_weight(self):
        with localcontext() as ctx:
            ctx.prec = 52
            rows = ff.framed_rows(D('0.496'), ((3, 2, 1), (2, 1, 3), (1, 3, 2)))
            for original, changed in zip(dom.inner_rows(D('0.496'), 'B'), rows, strict=True):
                self.assertEqual(sum(original), sum(changed))
            self.assertEqual(sum(map(sum, rows)), 1)

    def test_identity_against_dominant(self):
        frames = ((1, 2, 3),) * 3
        with localcontext() as ctx:
            ctx.prec = 52
            for outer in 'BPF':
                p = ff.POINTS[1]
                expected = dom.rate('B' + outer, p)
                self.assertLess(abs(ff.value(p, frames, outer) - expected), D('1e-48'))
                self.assertAlmostEqual(ff.fast_value(float(p), frames, outer),
                                       float(expected), delta=1e-15)

    def test_duality_all_frames(self):
        for frames in itertools.product(ff.AXES, repeat=3):
            dual = tuple(row[::-1] for row in frames)
            for p in ff.POINTS[::2]:
                self.assertAlmostEqual(ff.fast_value(float(p), frames, 'B'),
                                       ff.fast_value(float(p), dual, 'P'), delta=1e-15)

    def test_second_level(self):
        data = ff.calculate()
        self.assertEqual(data['tested'], 648)
        self.assertEqual(data['target_percent'], '49.66961385')
        scans = data['scan']
        self.assertEqual([scans[o]['compatible'] for o in 'BPF'], [8, 8, 0])
        partners = {h['frames']: h for h in scans['P']['hits']}
        for hit in scans['B']['hits']:
            dual = '|'.join(row[::-1] for row in hit['frames'].split('|'))
            other = partners.pop(dual)
            for key in ('lower_nats', 'upper_nats'):
                self.assertLess(abs(D(hit[key]) - D(other[key])), D('1e-48'))
        self.assertFalse(partners)
        for outer in 'BP':
            hit = scans[outer]['hits'][0]
            self.assertLess(D('49.669613845'), D(hit['root_percent']))
            self.assertLess(D(hit['root_percent']), ff.TARGET)
            self.assertLess(abs(D(hit['residual_nats'])), D('1e-34'))


if __name__ == '__main__':
    unittest.main()

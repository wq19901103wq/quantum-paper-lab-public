from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))


class Figure3Geometry(unittest.TestCase):
    def test_crossings_on_both_axes(self):
        from fern_geometry import SEGMENTS, intersections
        rows = intersections(11.00278644, 11.21074102, 11.27458434)
        self.assertEqual([r['within'] for r in rows], [True]*5+[False]*3+[True, False])
        for row, segment in zip(rows, SEGMENTS['ind'] + SEGMENTS['inds']):
            x0, start, scale = (1140, 0, 50) if row['panel']=='ind' else (1260, 10, 3)
            x, y, u, v = segment
            px = x0+(6860-x0)*(row['paper_pct']-start)/scale
            py = 800+4000*(row['paper_pct']-start)/scale
            self.assertAlmostEqual((px-x)/(u-x), (py-y)/(v-y), places=10)
            # Independent cross product for these ten interior projections.
            ax = x0+(6860-x0)*(row['local_pct']-start)/scale
            ay = 800+4000*(row['local_pct']-start)/scale
            dist = abs((ay-y)*(u-x) - (ax-x)*(v-y))/((u-x)**2+(v-y)**2)**0.5
            self.assertAlmostEqual(dist, row['distance_eps'], places=9)

    def test_reconstructed_chords(self):
        import math
        from fern_geometry import right_panel_chords
        rows = right_panel_chords()
        h = lambda p: -p*math.log2(p)-(1-p)*math.log2(1-p)
        for endpoint in rows[0]['endpoints']:
            self.assertAlmostEqual(h(endpoint['fixed'])+h(endpoint['calculated']), 1, places=12)
            self.assertLess(endpoint['delta_eps'], -5)
        self.assertAlmostEqual(rows[0]['interpolated_pct'], 11.00391294, places=7)
        for r in rows[1:3]:
            self.assertEqual([e['n1'] for e in r['endpoints']], [5, 7])
        for r in rows[3:]:
            self.assertEqual([(e['n1'],e['n2']) for e in r['endpoints']], [(5,77),(7,211)])

    def test_scope_and_figure_counts(self):
        from fern_geometry import calculate
        result = calculate()
        self.assertFalse(result['paper_reproduced'])
        self.assertFalse(result['diagonal_search_repeated'])
        figure = result['figure_geometry']
        self.assertEqual((figure['passed'], figure['total']), (6, 10))
        for r, c in zip(figure['points'][5:], figure['diagnostic_chords']):
            self.assertAlmostEqual(c['interpolation_pp']+c['unexplained_pp'], -r['delta_pp'])
            for endpoint in c['endpoints']:
                self.assertGreaterEqual(endpoint['calculated']+1e-12, endpoint['reference_boundary'])

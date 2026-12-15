from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import atommovr_rounds as sim


class PlanningRounds(unittest.TestCase):
    def test_fixed_and_cycle(self):
        def seq(values):
            return ' '.join(map(str,values))
        r = dict(states=seq([1]*60),empty=seq([1]*60),wrong=seq([0]*60),
                 pairs=seq([2]*60),paths=seq([0]*60),moves=seq([0]*60))
        self.assertEqual(sim.classify(r,(1,0)), ('no_path',1,1,[]))
        r['states'] = seq([1,0]*30)
        self.assertEqual(sim.classify(r,(1,0)), ('cycle',0,2,[]))
        r['states'] = seq([1]*59+[2])
        with self.assertRaises(ValueError):
            sim.classify(r,(1,0))

    def test_boundary(self):
        seq = lambda a: ' '.join(map(str,a))
        r = dict(states=seq(list(range(1,32))+[31]*29),
                 empty=seq([1]*30+[0]*30),wrong=seq([0]*60),
                 pairs=seq([1]*31+[0]*29),paths=seq([1]*31+[0]*29),
                 moves=seq([1]*31+[0]*29))
        self.assertEqual(sim.classify(r,(1,0))[3], list(range(31,61)))
        with self.assertRaises(ValueError):
            sim.classify(r,(0,1))

    def test_rounds(self):
        result = sim.analyze()
        rows = result['by_size']
        self.assertEqual(result['simulation_count'],2076)
        self.assertEqual(result['first_repeat_periods'],{1:2076})
        self.assertEqual(result['larger_size_recoveries'],dict(no_path=250,no_pair=1))
        self.assertEqual(sum(r['no_path'] for r in rows),2057)
        self.assertEqual([r['round60_success'] for r in rows],[0,0,0,1,2,16])

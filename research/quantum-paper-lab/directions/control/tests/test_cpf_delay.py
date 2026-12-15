"""Independent limits and finite-difference checks for the delay diagnostic."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import cpf_delay as delay
from cpf_modes import solve


class DelayTests(unittest.TestCase):
    def test_ideal_and_loss_filter(self):
        ideal=[(0.,1.,-1.+0j,1.+0j)]
        row=delay.evaluate(ideal,3.,True)
        self.assertAlmostEqual(row['F_branch'],1.)
        self.assertAlmostEqual(row['F_cond'],1.)
        filtered=delay.evaluate([(0.,1.,-1.+0j,.5+0j)],0.)
        self.assertAlmostEqual(filtered['survival'],.8125)
        self.assertAlmostEqual(filtered['F_branch'],1.)
        self.assertAlmostEqual(filtered['F_unconditional'],3.5**2/16)
        self.assertAlmostEqual(filtered['F_cond']*filtered['survival'],
                               filtered['F_unconditional'])

    def test_zero_delay_time_domain(self):
        row=delay.evaluate(delay.kernel(.25,100),0.,True)
        time=solve(.25,100,3,h=.025)
        for name in ('F_branch','F_cond','F_unconditional','Ps'):
            self.assertAlmostEqual(row[name],time[name],delta=2e-7)
        matrix=row['survival_block']
        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(matrix[i][j][0],
                                       time['survival_block'][i][j],delta=2e-7)
                self.assertAlmostEqual(matrix[i][j][1],-matrix[j][i][1],delta=1e-12)

    def test_delay_sign_coherence_and_derivatives(self):
        data=delay.kernel(.25,100)
        row=delay.evaluate(data,2.,True)
        self.assertGreater(row['F_branch'],delay.evaluate(data,-2.)['F_branch'])
        h=1e-3
        plus,minus=delay.evaluate(data,2+h),delay.evaluate(data,2-h)
        bounds=delay.derivative_bounds(.24,.26)
        for metric in ('branch','cond'):
            self.assertAlmostEqual((plus['F_'+metric]-minus['F_'+metric])/(2*h),
                                   row['d_'+metric],delta=1e-9)
            second=(plus['F_'+metric]-2*row['F_'+metric]+minus['F_'+metric])/h**2
            self.assertLess(abs(second),bounds['dd_'+metric])
            aplus=delay.evaluate(delay.kernel(.25+h,100),2.)
            aminus=delay.evaluate(delay.kernel(.25-h,100),2.)
            self.assertLess(abs(aplus['F_'+metric]-aminus['F_'+metric])/(2*h),
                            bounds['a_'+metric])
        # Both v branches are identical, including cross-branch coherence.
        block=row['survival_block']
        self.assertAlmostEqual(block[1][3][0],.25,delta=1e-8)
        self.assertAlmostEqual(sum(block[i][i][0] for i in range(4)),row['survival'])

    def test_continuous_exclusion(self):
        intervals=delay.loss_intervals()
        result=delay.cover(intervals['a_lo'],intervals['a_hi'])
        for row in result['metrics'].values():
            self.assertTrue(row['excluded'])
            self.assertEqual(row['unresolved_cells'],0)
            self.assertGreater(row['margin_above_window'],.002)
        self.assertTrue(all(r['strictly'] for r in delay.monotone_proof(.3)))


if __name__=='__main__':
    unittest.main()

"""三个手算场景覆盖途中阻挡、同步端点接力和静止选中原子，不依赖上游。"""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from tetris_transport import analyze_transport


def case(selected, surplus, target, move_source=None, move_target=None):
    """构造一个批次的手算输入；没有模拟或复制 Tetris 规划器。"""
    return dict(source_sites=selected + surplus, target_sites=target,
        tetris_plan=dict(selected_source_sites=selected, ignored_source_sites=surplus,
            moves=[dict(kind='row', source_sites=selected if move_source is None else move_source,
                        target_sites=target if move_target is None else move_target)]))


class TetrisTransportTests(unittest.TestCase):
    def test_midpath_surplus_and_clearance_boundary(self):
        """0→2 的端点无冲突，但会穿过格点 1 的多余原子；清除假设须明确记录。"""
        measured, detail = analyze_transport(case([[0, 0]], [[0, 1]], [[0, 2]]))
        self.assertTrue(measured['precleared_geometry_ok'])
        self.assertFalse(measured['retained_surplus_geometry_ok'])
        self.assertEqual(measured['surplus_minimum_clearance_grid'], 0.)
        self.assertEqual(detail['contact_surplus_atom_ids'], [1])
        self.assertIsNone(detail['preclear_operation']['duration_us'])
        self.assertEqual(measured['travel_only_us'], 60.)
        adjacent, _ = analyze_transport(case([[0, 0]], [[1, 1]], [[0, 2]]))
        self.assertTrue(adjacent['retained_surplus_geometry_ok'])
        self.assertEqual(adjacent['surplus_minimum_clearance_grid'], 1.)

    def test_identity_simultaneous_handoff_and_swap(self):
        """同向接力始终相距 1 格；相反方向交换则途中相撞，身份不能随坐标排序。"""
        measured, detail = analyze_transport(case([[0, 0], [0, 1]], [], [[0, 1], [0, 2]]))
        self.assertTrue(measured['precleared_geometry_ok'])
        self.assertEqual(measured['selected_minimum_clearance_grid'], 1.)
        self.assertEqual(detail['batches'][0]['addressed_atom_ids'], [0, 1])
        swapped, _ = analyze_transport(case([[0, 0], [0, 1]], [], [[0, 1], [0, 0]]))
        self.assertTrue(swapped['selected_zero_clearance'])
        self.assertFalse(swapped['precleared_geometry_ok'])

    def test_stationary_selected_and_zero_move(self):
        """没有参加当前批次的选中原子也会阻挡；零位移批次不增加运动时间。"""
        blocked, _ = analyze_transport(case([[0, 0], [0, 1]], [], [[0, 2], [0, 1]],
                                           [[0, 0]], [[0, 2]]))
        self.assertTrue(blocked['selected_zero_clearance'])
        self.assertFalse(blocked['precleared_geometry_ok'])
        still, _ = analyze_transport(case([[0, 0]], [], [[0, 0]]))
        self.assertEqual(still['travel_only_us'], 0.)
        self.assertIsNone(still['selected_minimum_clearance_grid'])


if __name__ == '__main__':
    unittest.main()

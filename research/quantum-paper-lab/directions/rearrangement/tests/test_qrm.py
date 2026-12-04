import itertools
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from qrm import QUADRANTS, global_site, plan, replay, shift_prefix, transform


class QRMTests(unittest.TestCase):
    def test_vacancy_single_step_and_enable(self):
        row = np.array([10, -1, 12, -1, 14])
        moved, commands = shift_prefix(row, 3)
        np.testing.assert_array_equal(moved, [-1, 10, -1, 12, 14])
        self.assertEqual(commands, [[10, 0, 1], [12, 2, 3]])
        np.testing.assert_array_equal(shift_prefix(row, 3, False)[0], row)
        self.assertEqual(shift_prefix(row, 4)[1], [])

    def test_reflections_and_global_coordinates(self):
        full = np.arange(64).reshape(8, 8)
        for quadrant, (r, c) in zip(QUADRANTS, ((0, 0), (0, 4), (4, 0), (4, 4))):
            part = full[r:r+4, c:c+4]
            normalized = transform(part, quadrant)
            np.testing.assert_array_equal(transform(normalized, quadrant), part)
            for x, y in itertools.product(range(4), repeat=2):
                self.assertEqual(normalized[x,y], full[tuple(global_site([x,y], quadrant, 8))])

    def test_256_patterns_replay_conservation(self):
        # Exhaustive 2x4 half-arrays mirrored into 256 symmetric 4x4 arrays.
        # This does not enumerate all 65,536 distinct 4x4 occupancies.
        for number in range(256):
            half = np.array([(number >> bit) & 1 for bit in range(8)]).reshape(2, 4)
            occupancy = np.vstack([half, half[::-1, ::-1]])
            result = plan(occupancy, 2)
            np.testing.assert_array_equal(replay(result['initial'], result['batches']), result['final'])
            self.assertEqual(sorted(result['initial'][result['initial'] >= 0]),
                             sorted(result['final'][result['final'] >= 0]))
            filled = [p['filled'] for p in result['progress']]
            self.assertEqual(filled, sorted(filled))

    def test_one_atom_per_quadrant_known_solution(self):
        occupancy = np.zeros((4, 4), dtype=int)
        occupancy[::3, ::3] = 1
        result = plan(occupancy, 2)
        self.assertEqual(result['progress'][-1]['filled'], 4)
        self.assertTrue((result['final'][1:3, 1:3] >= 0).all())
        self.assertEqual(len(result['batches']), 4)

    def test_cartesian_aod_selection_does_not_pick_stationary_atoms(self):
        for seed in range(20):
            result = plan(np.random.default_rng(seed).random((8, 8)) < .5, 4)
            state = result['initial'].copy()
            for batch in result['batches']:
                sources = {tuple(move[1]) for move in batch['moves']}
                rows = {r for r, _ in sources}
                columns = {c for _, c in sources}
                picked = {(r, c) for r in rows for c in columns if state[r, c] >= 0}
                self.assertEqual(picked, sources)
                state = replay(state, [batch])

    def test_replay_rejects_stationary_collision_and_mixed_direction(self):
        initial = np.array([[0, 1], [2, -1]])
        with self.assertRaisesRegex(ValueError, 'collision'):
            replay(initial, [dict(moves=[[0, [0, 0], [0, 1]]])])
        with self.assertRaisesRegex(ValueError, 'single unit'):
            replay(initial, [dict(moves=[[0, [0, 0], [0, 1]], [2, [1, 0], [0, 0]]])])


if __name__ == '__main__':
    unittest.main()

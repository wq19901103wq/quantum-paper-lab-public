"""Physical reference, post-selection, and interruption tests for the Wu run."""
import argparse
import json
import pickle

import numpy as np
from numpy.testing import assert_allclose

from measurement_bayes import analytic_reference, bhm_operators, propagate, run, summarize


def test_noninteracting_reference_and_zero_control():
    for particles in (3, 4):
        basis, _, h, _, feedback = bhm_operators(particles, interaction=0.)
        values, vectors = np.linalg.eigh(h)
        assert_allclose(values[0], -2 * particles * np.cos(np.pi / 5), atol=1e-12)
        target = vectors[:, 0]
        theta = np.array(analytic_reference(basis, feedback, target, .1, 0.)['theta'])
        jump = np.sqrt(.1) * np.diag(basis @ theta[:4]) - 1j * np.einsum('a,aij->ij', theta[4:], feedback)
        assert abs(theta[4]) < 1e-12
        assert np.linalg.norm(jump @ target) < 1e-12
        arrays, error = propagate(basis, h, feedback, target, np.zeros(6),
                                 count=8, seed=42, dt=.1, strength=.1, steps=10)
        # No measurement or feedback leaves all energy expectations unchanged.
        assert_allclose(arrays['energy'], np.zeros((11, 8)), atol=1e-12)
        assert error < 1e-12


def test_postselection_keeps_energy_fidelity_pairing():
    arrays = dict(energy=np.array([[4., 1., 3., 2.]]),
                  fidelity=np.array([[.4, .1, .3, .2]]))
    result = summarize(arrays)
    assert result['selected_indices'] == [1, 3]
    assert result['lowest_half_energy_mean'] == 1.5
    assert_allclose(result['lowest_half_fidelity_mean'], .15)


def test_resume_matches_uninterrupted(tmp_path):
    options = dict(particles=[3], interactions=[0.], repetitions=1, initial_points=2,
                   iterations=1, steps=2, seed=119, resume=False, max_new_evaluations=0)
    full, split = tmp_path / 'full', tmp_path / 'split'
    run(argparse.Namespace(output=full, **options))
    run(argparse.Namespace(output=split, **dict(options, max_new_evaluations=2)))
    assert json.loads((split / 'run.json').read_text())['status'] == 'incomplete'
    run(argparse.Namespace(output=split, **dict(options, resume=True)))
    case = 'N3-U0-rep00'
    a = pickle.loads((full / case / 'checkpoint.pkl').read_bytes())['rows']
    b = pickle.loads((split / case / 'checkpoint.pkl').read_bytes())['rows']
    for left, right in zip(a, b):
        for key in ('theta', 'final_energies', 'final_fidelities', 'training_energy'):
            assert_allclose(left[key], right[key], rtol=0, atol=1e-12)
    assert json.loads((full / case / 'metrics.json').read_text()) == json.loads(
        (split / case / 'metrics.json').read_text())

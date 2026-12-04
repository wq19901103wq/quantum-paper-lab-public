"""Physical distribution and causal message tests for the finite loss probe."""
import sys
from pathlib import Path

import numpy as np
import pytest
from clifft import noncomp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from delayed_loss import (HISTORIES, ND, PRIORS, circuits, decision,
                          joint_distribution, make_tables, replay)


@pytest.fixture(scope="module")
def models():
    joints = np.array([joint_distribution(circuits(h)[1]) for h in HISTORIES])
    return joints, make_tables(joints)


@pytest.mark.parametrize("history", HISTORIES)
def test_clifft_and_conditional_stim_joint_distribution(history, models):
    """Independent simulator samples must match the whole detector/label law."""
    model = noncomp.Model(classifier=noncomp.Classifier(
        [[1, 0, 0, 0, 0], [0, 1, 0, 0, 0], [0, 0, 1, 1, 1]]))
    n = 10000
    result = noncomp.sample(circuits(history)[0], model, shots=n, seed=900+history)
    packed = result.detectors @ (1 << np.arange(ND)) + (result.observables[:, 0].astype(int) << ND)
    actual = np.bincount(packed, minlength=1 << (ND+1))/n
    expected = models[0][HISTORIES.index(history)].T.flatten()
    # Whole-distribution distance includes high-order detector/logical correlations.
    assert np.abs(actual-expected).sum()/2 < 0.07
    # Each sufficiently occupied cell stays within a conservative sampling bound.
    assert np.all(np.abs(actual-expected) < 6*np.sqrt(expected*(1-expected)/n) + 6/n)
    assert np.all(result.heralds[:, 9] == (history != 0))


def test_loss_flag_marginalizes_time_and_future_detectors(models):
    joints, tables = models
    # A positive flag must NOT select one true loss time.
    joint = PRIORS[1]*joints[1] + PRIORS[2]*joints[2]
    for seen in (0, 2, 4, 6, 8, 10):
        for prefix in range(1 << seen):
            summed = joint[np.arange(1 << ND) % (1 << seen) == prefix].sum(0)
            if summed.sum():
                assert tables[1, seen][prefix] == pytest.approx(summed[1]/summed.sum())


def test_no_future_or_unarrived_herald_access(models):
    _, tables = models
    a = np.zeros(ND, dtype=np.uint8)
    b = a.copy()
    b[6:] = 1  # only packets at t=4 differ
    _, first = replay(a, 0, 2, tables, trace=True)
    _, second = replay(b, 1, 2, tables, trace=True)
    assert first[:3] == second[:3]
    _, unheralded = replay(a, 1, 2, tables, trace=True)
    assert first[:5] == unheralded[:5]  # flag cannot act before t=6


def test_deadlines_and_committed_output_survive_revision(models):
    _, tables = models
    revised = 0
    for encoded in range(1 << ND):
        bits = ((encoded >> np.arange(ND)) & 1).astype(np.uint8)
        for flag in (0, 1):
            blind = bool(decision(tables[None, ND][encoded]))
            informed = bool(decision(tables[flag, ND][encoded]))
            commits, _ = replay(bits, flag, 2, tables)
            assert commits == [blind, blind, informed]
            immediate, _ = replay(bits, flag, 0, tables)
            assert immediate == [informed]*3
            revised += blind != informed
    assert revised > 0  # exercise a real changed decision, not only equal cases

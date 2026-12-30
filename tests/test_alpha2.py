from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.spatial.distance import cdist

from touchguard.alpha2 import RequestRule, learn, metric_transform, predict
from touchguard.alpha2_audit import audit, independent_curve


def test_whitened_distance_matches_explicit_mahalanobis():
    x = np.array([[0., 2], [3, 1], [2, -1], [0, 1], [3, 3], [3, -2]])
    frame = pd.DataFrame(dict(split="train", label=list("aaabbb"), material_id=list("112334")))
    a, b, _, _, weights = metric_transform(frame, x, x)
    np.testing.assert_allclose(a, b)
    np.testing.assert_allclose(weights, [.75, .75, 1.5, .75, .75, 1.5])
    z = (x - x.mean(0)) / x.std(0)
    centers = np.stack([np.average(s, axis=0, weights=[1, 1, 2]) for s in (z[:3], z[3:])])
    r = z - centers.repeat(3, axis=0)
    cov = r.T @ np.diag(weights) @ r / 6
    inverse = np.linalg.inv(.5 * cov + np.trace(cov) * np.eye(2) / 4)
    factor = np.diag(z @ inverse @ z.T).mean()
    np.testing.assert_allclose(cdist(a, b) ** 2,
                               cdist(z, z, "mahalanobis", VI=inverse) ** 2 / factor)
    with pytest.raises(RuntimeError):
        metric_transform(frame.assign(split="val"), x, x)
    with pytest.raises(ValueError, match="Overlapping"):
        predict(frame, frame, {})


def test_pooling_matches_independent_estimator():
    data = pd.DataFrame(dict(split="train", gap=np.arange(100),
                             change=np.repeat([1, -1, 1, 0, 1, 0, 0, -1, 0, -1], 10)))
    gate = learn(data)
    edges, gains, _ = independent_curve(data)
    np.testing.assert_allclose(gate.gains, gains)
    np.testing.assert_allclose(gate.boundaries, edges)
    assert np.all(np.diff(gate.gains) <= 0)
    with pytest.raises(RuntimeError):
        learn(data.assign(split="val"))


def test_single_contact_without_second_score():
    gate = RequestRule([1.0], [.1, 0], [10, 10])
    assert gate.request(.9, .05)
    assert not gate.request(.9, .1)
    assert not gate.request(1., .05)
    with pytest.raises(ValueError):
        gate.request(np.nan, .05)
    with pytest.raises(ValueError):
        gate.request(.1, -.01)


def test_replay_artifacts():
    audit(Path("reports/v2-alpha2-evidence"))

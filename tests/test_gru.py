"""S4: the NumPy GRU actually learns and round-trips its weights.

These tests pin the behaviours the P2 harness relies on, not an accuracy target:
finite forward output, a real loss decrease under Adam, and bit-identical
inference after a save/load cycle.
"""

from __future__ import annotations

import numpy as np

from src.forecast.gru import (
    GRUConfig,
    forward,
    init_params,
    load,
    save,
    train,
)


def test_forward_shape_and_finite():
    config = GRUConfig(input_dim=5, hidden_dim=8, seed=7)
    params = init_params(config)
    x = np.random.default_rng(0).normal(size=(4, 6, 5))

    output, _ = forward(params, x)

    assert output.shape == (4, 1)
    assert np.isfinite(output).all()


def _sine_problem(samples: int = 64, steps: int = 6) -> tuple[np.ndarray, np.ndarray]:
    grid = np.arange(0, steps * samples).reshape(samples, steps)
    x = np.sin(0.3 * grid)[..., None]
    y = np.sin(0.3 * (grid[:, -1] + 1))[:, None]
    return x, y


def test_loss_decreases_over_ten_optimizer_steps():
    x, y = _sine_problem()
    # batch_size == len(x) gives exactly one Adam step per epoch.
    config = GRUConfig(
        input_dim=1,
        hidden_dim=16,
        seed=20261209,
        epochs=10,
        batch_size=len(x),
        learning_rate=0.01,
    )

    _, history = train(x, y, config)
    losses = [entry["train_mse"] for entry in history]

    assert len(losses) == 10
    assert all(later < earlier for earlier, later in zip(losses, losses[1:]))
    assert losses[9] < losses[0] * 0.95


def test_save_reload_is_deterministic(tmp_path):
    config = GRUConfig(input_dim=5, hidden_dim=8, seed=11)
    params = init_params(config)
    x = np.random.default_rng(3).normal(size=(3, 6, 5))
    before, _ = forward(params, x)

    path = tmp_path / "gru.npz"
    save(path, params, {"seed": 11})
    reloaded, meta = load(path)
    after, _ = forward(reloaded, x)

    assert meta == {"seed": 11}
    np.testing.assert_array_equal(before, after)

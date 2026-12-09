"""A small deterministic GRU implemented directly in NumPy.

PyTorch is not installed and P2 forbids adding a heavyweight dependency.  This is
a real single-layer GRU (reset/update gates, BPTT, Adam) rather than a renamed
MLP; it is deliberately small so a full training run is reproducible on a
laptop.  The weights are persisted as a plain ``.npz`` file.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

PARAM_NAMES = (
    "Wz",
    "Wr",
    "Wn",
    "Uz",
    "Ur",
    "Un",
    "bz",
    "br",
    "bn",
    "Wy",
    "by",
)


def _sigmoid(value: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(value, -30.0, 30.0)))


@dataclass(frozen=True)
class GRUConfig:
    input_dim: int
    hidden_dim: int = 32
    seed: int = 20261208
    epochs: int = 12
    batch_size: int = 64
    learning_rate: float = 0.01
    clip_norm: float = 5.0


def init_params(config: GRUConfig) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(config.seed)
    d, h = config.input_dim, config.hidden_dim
    scale = 1.0 / np.sqrt(h)

    def normal(*shape: int) -> np.ndarray:
        return rng.normal(0.0, scale, size=shape).astype(np.float64)

    params: dict[str, np.ndarray] = {
        "Wz": normal(h, d),
        "Wr": normal(h, d),
        "Wn": normal(h, d),
        "Uz": normal(h, h),
        "Ur": normal(h, h),
        "Un": normal(h, h),
        "bz": np.zeros(h, dtype=np.float64),
        "br": np.zeros(h, dtype=np.float64),
        "bn": np.zeros(h, dtype=np.float64),
        "Wy": rng.normal(0.0, scale, size=(1, h)).astype(np.float64),
        "by": np.zeros(1, dtype=np.float64),
    }
    return params


def forward(
    params: dict[str, np.ndarray], x: np.ndarray
) -> tuple[np.ndarray, list[dict[str, np.ndarray]]]:
    """Run the GRU over ``x`` of shape ``(batch, steps, input_dim)``."""

    batch, steps, _ = x.shape
    h = np.zeros((batch, params["Wz"].shape[0]), dtype=np.float64)
    caches: list[dict[str, np.ndarray]] = []
    for t in range(steps):
        xt = x[:, t, :]
        z = _sigmoid(xt @ params["Wz"].T + h @ params["Uz"].T + params["bz"])
        r = _sigmoid(xt @ params["Wr"].T + h @ params["Ur"].T + params["br"])
        candidate = np.tanh(
            xt @ params["Wn"].T + (r * h) @ params["Un"].T + params["bn"]
        )
        new_h = (1.0 - z) * candidate + z * h
        caches.append({"x": xt, "h": h, "z": z, "r": r, "n": candidate})
        h = new_h
    y = h @ params["Wy"].T + params["by"]
    return y, caches


def backward(
    params: dict[str, np.ndarray],
    caches: list[dict[str, np.ndarray]],
    h_last: np.ndarray,
    dy: np.ndarray,
) -> dict[str, np.ndarray]:
    grads = {name: np.zeros_like(value) for name, value in params.items()}
    grads["Wy"] = dy.T @ h_last
    grads["by"] = dy.sum(axis=0)
    dh = dy @ params["Wy"]

    for cache in reversed(caches):
        x = cache["x"]
        h_prev = cache["h"]
        z = cache["z"]
        r = cache["r"]
        n = cache["n"]

        dh_prev = dh * z
        dz = dh * (h_prev - n)
        dn = dh * (1.0 - z)

        da_n = dn * (1.0 - n * n)
        grads["Wn"] += da_n.T @ x
        grads["Un"] += da_n.T @ (r * h_prev)
        grads["bn"] += da_n.sum(axis=0)
        drh = da_n @ params["Un"]
        dh_prev += drh * r

        dr = drh * h_prev
        da_r = dr * r * (1.0 - r)
        grads["Wr"] += da_r.T @ x
        grads["Ur"] += da_r.T @ h_prev
        grads["br"] += da_r.sum(axis=0)
        dh_prev += da_r @ params["Ur"]

        da_z = dz * z * (1.0 - z)
        grads["Wz"] += da_z.T @ x
        grads["Uz"] += da_z.T @ h_prev
        grads["bz"] += da_z.sum(axis=0)
        dh_prev += da_z @ params["Uz"]

        dh = dh_prev

    return grads


def mse_loss(pred: np.ndarray, target: np.ndarray) -> float:
    return float(np.mean((pred - target) ** 2))


def train(
    x: np.ndarray,
    y: np.ndarray,
    config: GRUConfig,
    *,
    x_val: np.ndarray | None = None,
    y_val: np.ndarray | None = None,
) -> tuple[dict[str, np.ndarray], list[dict[str, float]]]:
    """Train a GRU with Adam.  ``y`` is ``(batch, 1)`` and already scaled."""

    params = init_params(config)
    rng = np.random.default_rng(config.seed)
    moments = {name: np.zeros_like(value) for name, value in params.items()}
    velocities = {name: np.zeros_like(value) for name, value in params.items()}
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    step = 0
    history: list[dict[str, float]] = []

    for epoch in range(config.epochs):
        order = rng.permutation(len(x))
        epoch_loss = 0.0
        batches = 0
        for start in range(0, len(order), config.batch_size):
            indices = order[start : start + config.batch_size]
            xb = x[indices]
            yb = y[indices]
            pred, caches = forward(params, xb)
            loss = mse_loss(pred, yb)
            epoch_loss += loss
            batches += 1
            dy = 2.0 * (pred - yb) / len(indices)
            h_last = caches[-1]["h"] if caches else np.zeros((len(indices), config.hidden_dim))
            # Recompute the final hidden state from the last cache.
            last = caches[-1]
            h_last = (1.0 - last["z"]) * last["n"] + last["z"] * last["h"]
            grads = backward(params, caches, h_last, dy)

            norm = np.sqrt(sum(float(np.sum(g * g)) for g in grads.values()))
            clip = config.clip_norm / (norm + 1e-12)
            if clip < 1.0:
                grads = {name: g * clip for name, g in grads.items()}

            step += 1
            lr = config.learning_rate * np.sqrt(1.0 - beta2**step) / (
                1.0 - beta1**step
            )
            for name in PARAM_NAMES:
                moments[name] = beta1 * moments[name] + (1.0 - beta1) * grads[name]
                velocities[name] = beta2 * velocities[name] + (
                    1.0 - beta2
                ) * (grads[name] ** 2)
                params[name] -= lr * moments[name] / (
                    np.sqrt(velocities[name]) + eps
                )

        entry = {"epoch": float(epoch + 1), "train_mse": epoch_loss / max(batches, 1)}
        if x_val is not None and y_val is not None and len(x_val):
            val_pred = predict(params, x_val)
            entry["val_mse"] = mse_loss(val_pred, y_val)
        history.append(entry)

    return params, history


def predict(params: dict[str, np.ndarray], x: np.ndarray) -> np.ndarray:
    if len(x) == 0:
        return np.zeros((0, 1))
    outputs: list[np.ndarray] = []
    for start in range(0, len(x), 256):
        batch = x[start : start + 256]
        pred, _ = forward(params, batch)
        outputs.append(pred)
    return np.concatenate(outputs, axis=0)


def save(path: str | Path, params: dict[str, np.ndarray], meta: dict[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    arrays = {name: params[name] for name in PARAM_NAMES}
    arrays["meta_json"] = np.asarray(json.dumps(meta, sort_keys=True))
    np.savez_compressed(target, **arrays)
    return target


def load(path: str | Path) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    with np.load(Path(path), allow_pickle=False) as bundle:
        params = {name: bundle[name] for name in PARAM_NAMES}
        meta = json.loads(str(bundle["meta_json"]))
    return params, meta


__all__ = [
    "GRUConfig",
    "PARAM_NAMES",
    "backward",
    "forward",
    "init_params",
    "load",
    "mse_loss",
    "predict",
    "save",
    "train",
]

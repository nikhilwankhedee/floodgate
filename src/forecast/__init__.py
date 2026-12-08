"""Forecast package.  P1 contains features only; there is no model.

The frozen architecture's GRU lives behind this package in P2.  P1 must not
import torch/sklearn/xgboost and must not train anything.
"""

__all__: list[str] = []

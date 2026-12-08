"""Arm 0 fail-safe hard rule.

This package is deliberately dependency-free with respect to ``src.forecast``.
T-FAILSAFE-01 injects ``sys.modules['src.forecast'] = None`` and imports this
package; nothing here may touch the forecast/module path.
"""

from __future__ import annotations

from .rule import HardRuleResult, evaluate_hard_rule

__all__ = ["HardRuleResult", "evaluate_hard_rule"]

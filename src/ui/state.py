"""Write the P1 UI stub state: boot state, last alert, Arm 0 decision.

The page is a single static HTML file plus a JSON state document and a 1x1 PNG
map placeholder.  It is deliberately not a SPA and has no map tiles.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

# 1x1 transparent PNG.
_PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+A8AAQUBAScY42YAAAAASUVORK5CYII="
)

_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>FloodGate - P1 Arm 0 stub</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #15202b; }}
    .banner {{ padding: 0.75rem 1rem; border-radius: 6px; margin-bottom: 1rem;
               background: #fff3cd; border: 1px solid #e0c36a; }}
    .ready {{ background: #e6f4ea; border-color: #8bc99a; }}
    .uncertain {{ background: #fdecea; border-color: #e6a6a1; }}
    table {{ border-collapse: collapse; margin-top: 1rem; }}
    td, th {{ border: 1px solid #c9d1d9; padding: 0.4rem 0.7rem; text-align: left; }}
    code {{ background: #f3f4f6; padding: 0.1rem 0.3rem; border-radius: 4px; }}
    .muted {{ color: #5b6573; }}
  </style>
</head>
<body>
  <h1>FloodGate - Arm 0 threshold baseline</h1>
  <div class="banner {boot_class}" id="boot-banner">
    Boot state: <strong>{boot_state}</strong>
    <span class="muted">(P1 stub; fail-safe rule is active)</span>
  </div>
  <h2>Arm 0 decision (last cycle)</h2>
  <table id="decision-table">
    <tr><th>event_time</th><td>{event_time}</td></tr>
    <tr><th>stage_m</th><td>{stage_m}</td></tr>
    <tr><th>rate_of_rise_m_per_h</th><td>{rate}</td></tr>
    <tr><th>action</th><td><code>{action}</code></td></tr>
    <tr><th>reason</th><td><code>{reason}</code></td></tr>
    <tr><th>hard_rule_fired</th><td>{hard_rule_fired}</td></tr>
  </table>
  <h2>Last alert</h2>
  <pre id="last-alert">{last_alert}</pre>
  <h2>Map (static placeholder)</h2>
  <img src="map_stub.png" alt="static map placeholder" width="320" height="180">
  <p class="muted">No map tiles in P1. Boot state, last alert, and Arm 0 decision only.</p>
  <p class="muted">Cycles: {alert_count}; hard-rule triggers: {hard_rule_triggers}</p>
</body>
</html>
"""


def write_ui_state(
    ui_dir: str | Path,
    *,
    boot_state: str,
    arm0_decision: dict[str, Any] | None,
    last_alert: dict[str, Any] | None,
    alert_count: int,
    hard_rule_triggers: int,
    device_id: str | None,
    thresholds: dict[str, Any],
) -> Path:
    directory = Path(ui_dir)
    directory.mkdir(parents=True, exist_ok=True)

    decision = arm0_decision or {}
    payload = {
        "schema_version": "floodgate.ui.v1",
        "boot_state": boot_state,
        "device_id": device_id,
        "arm0_decision": decision,
        "last_alert": last_alert,
        "alert_count": alert_count,
        "hard_rule_triggers": hard_rule_triggers,
        "thresholds": thresholds,
    }
    state_path = directory / "ui_state.json"
    state_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (directory / "map_stub.png").write_bytes(_PNG_1X1)

    html = _HTML.format(
        boot_state=boot_state,
        boot_class="ready" if boot_state == "READY" else "uncertain",
        event_time=decision.get("event_time", "n/a"),
        stage_m=decision.get("stage_m", "n/a"),
        rate=decision.get("rate_of_rise_m_per_h", "n/a"),
        action=decision.get("action", "n/a"),
        reason=decision.get("reason", "n/a"),
        hard_rule_fired=decision.get("hard_rule_fired", "n/a"),
        last_alert=json.dumps(last_alert, indent=2, sort_keys=True)
        if last_alert
        else "none",
        alert_count=alert_count,
        hard_rule_triggers=hard_rule_triggers,
    )
    (directory / "index.html").write_text(html, encoding="utf-8")
    return state_path


__all__ = ["write_ui_state"]

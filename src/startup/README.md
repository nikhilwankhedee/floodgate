# src/startup

**Single responsibility:** decide the boot state and never trust a stale
`READY`.

- `state.py` — boot state file (`UNCERTAIN` default) and the durable
  `alert_in_progress.marker` / pending-alert files.
- `supervisor.py` — checksum verification, fresh-observation gate, and the rule
  that a crash marker outranks any prior `READY`. P1 treats model weights as
  `CHECKSUM_SKIPPED` (not yet present); P2 will make them required.
- `crash_harness.py` — test support for T-RESTART-01; writes a marker and blocks
  until killed.

**P1 status:** implemented. Boot banner/log are local files only.

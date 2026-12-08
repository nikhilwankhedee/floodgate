# src/ui

**Single responsibility:** one local, static UI stub.

- `state.py` — writes `ui_state.json`, `index.html` and a 1x1 static PNG map
  placeholder. No map tiles, no JS framework, no outbound I/O.
- `app.py` — optional FastAPI wrapper bound to loopback (`127.0.0.1`). Importing
  it does not require FastAPI; `create_app` raises a clear install message if
  FastAPI is absent.

**P1 status:** stub only. It shows boot state, the last alert and the last Arm 0
decision. It does not decide anything.

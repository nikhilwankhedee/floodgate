"""FastAPI UI stub for P1.

Serves one HTML page, the JSON state and a static PNG placeholder.  Bind to
loopback only.  Importing this module does not start a server and does not
require FastAPI until ``create_app`` is called.

Run manually:
    python -m src.ui.app --ui-dir results/latest/ui --port 8000
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any


def create_app(ui_dir: str | Path) -> Any:
    try:
        from fastapi import FastAPI, HTTPException
        from fastapi.responses import FileResponse, HTMLResponse
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise ImportError(
            "The P1 UI stub needs fastapi + uvicorn. Install them locally "
            "(pip install fastapi uvicorn) or use the static files in ui_dir."
        ) from exc

    directory = Path(ui_dir).resolve()
    app = FastAPI(title="FloodGate P1 UI stub")

    @app.get("/", response_class=HTMLResponse)
    def index() -> Any:
        page = directory / "index.html"
        if not page.exists():
            raise HTTPException(status_code=404, detail="ui state not generated yet")
        return HTMLResponse(page.read_text(encoding="utf-8"))

    @app.get("/ui_state.json")
    def state() -> Any:
        path = directory / "ui_state.json"
        if not path.exists():
            raise HTTPException(status_code=404, detail="ui state not generated yet")
        return FileResponse(path, media_type="application/json")

    @app.get("/map_stub.png")
    def map_stub() -> Any:
        path = directory / "map_stub.png"
        if not path.exists():
            raise HTTPException(status_code=404, detail="map stub not generated yet")
        return FileResponse(path, media_type="image/png")

    return app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ui-dir", default="results/latest/ui")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    import uvicorn

    uvicorn.run(create_app(args.ui_dir), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Serve the built React app, with SPA fallback."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from . import config

router = APIRouter()


@router.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path.startswith("api/"):
        raise HTTPException(404, "Unknown API route")
    index = config.WEB_DIR / "index.html"
    if not index.exists():
        return HTMLResponse("<p>Web app not built. Run <code>npm run build</code> in frontend/.</p>", 503)
    target = (config.WEB_DIR / path).resolve()
    if path and target.is_relative_to(config.WEB_DIR) and target.is_file():
        return FileResponse(target)
    return FileResponse(index, headers={"Cache-Control": "no-cache"})

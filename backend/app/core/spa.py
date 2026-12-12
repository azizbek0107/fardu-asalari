"""Serve the built web app from the API process (single-service hosting such as Render).

Behind nginx (docker-compose) this is not used: STATIC_DIR stays unset.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

# Section photos load from their original hosts (frontend/src/lib/photos.js).
PHOTO_HOSTS = "https://encrypted-tbn0.gstatic.com https://www.spot.uz"
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    f"img-src 'self' blob: data: {PHOTO_HOSTS}; font-src 'self' data:; "
    f"connect-src 'self' {PHOTO_HOSTS}; object-src 'none'; "
    "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)
PAGE_HEADERS = {
    "Content-Security-Policy": CSP,
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Strict-Transport-Security": "max-age=31536000",
    "Cache-Control": "no-cache",
}
ASSET_HEADERS = {"Cache-Control": "public, max-age=31536000, immutable"}


def mount_spa(app: FastAPI, root: Path) -> None:
    root = root.resolve()
    index = root / "index.html"
    if not index.is_file():
        raise RuntimeError(f"STATIC_DIR has no index.html: {root}")

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def spa(path: str) -> FileResponse:
        if path.startswith(("api/", "health")):
            raise HTTPException(404)
        target = (root / path).resolve()
        if path and target.is_file() and target.is_relative_to(root):
            headers = ASSET_HEADERS if path.startswith("assets/") else {"Cache-Control": "no-cache"}
            return FileResponse(target, headers=headers)
        if path.startswith("assets/"):
            raise HTTPException(404)
        return FileResponse(index, headers=PAGE_HEADERS)

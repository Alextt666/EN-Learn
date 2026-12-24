from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import api
from .config import APP_PASSWORD, FRONTEND_DIST
from .content import sync_content_file
from .db import init_db
from .seed import seed_if_empty, seed_missing_chunks


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    # content.json (exported locally) is the source of truth when present;
    # otherwise fall back to the built-in seed data.
    if not sync_content_file():
        seed_if_empty()
        seed_missing_chunks()
    if APP_PASSWORD == "changeme":
        print("WARNING: APP_PASSWORD 仍是默认值 changeme，请在环境变量中设置强密码")
    yield


app = FastAPI(title="Speak10 · 每日英语", lifespan=lifespan)
app.include_router(api.public, prefix="/api")
app.include_router(api.protected, prefix="/api")


@app.get("/health")
def health():
    return {"ok": True}


if FRONTEND_DIST.exists():
    assets = FRONTEND_DIST / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    dist_root = FRONTEND_DIST.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404)
        if full_path:
            candidate = (dist_root / full_path).resolve()
            if candidate.is_file() and dist_root in candidate.parents:
                return FileResponse(candidate)
        return FileResponse(dist_root / "index.html")

"""Start the standalone Work to Home dispatch website."""
import argparse
import asyncio
from contextlib import asynccontextmanager
import os
import secrets
import time
from pathlib import Path
import sqlite3
import sys
from types import SimpleNamespace
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
import uvicorn

PAGES_ORIGIN = "https://funjohn7.github.io"

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "lylo-autoentry"))

from autoentry import morpheus
import work_home
import driver_contacts
from map_capture import RouteCaptures


def create_app(root, sessions, headless=True):
    @asynccontextmanager
    async def lifespan(app):
        root.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(root / "dispatch.sqlite3")
        driver_contacts.install(db)
        db.execute("CREATE TABLE IF NOT EXISTS map_keys (kind TEXT PRIMARY KEY, value TEXT NOT NULL)")
        tool = morpheus.Morpheus(sessions, headless, db)
        db.execute("CREATE TABLE IF NOT EXISTS driver_route_sends (id TEXT PRIMARY KEY, state TEXT)")
        with db:
            db.execute("UPDATE driver_route_sends SET state='unknown' WHERE state='sending'")
        app.state.workspace = SimpleNamespace(morpheus=tool, db=db, work_home={}, work_home_job=False, confirmations={}, captures=RouteCaptures(),
                                              whatsapp_task=None, whatsapp_auth="", whatsapp_problem="",
                                              pages_token="", pages_expiry=0)
        try:
            yield
        finally:
            task = app.state.workspace.whatsapp_task
            if task and not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            await app.state.workspace.captures.close()
            await tool.close()
            db.close()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    work_home.install(app)

    @app.middleware("http")
    async def local_only(request, call_next):
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")
        if urlsplit("//" + host).hostname not in ("127.0.0.1", "localhost"):
            return JSONResponse({"error":"Forbidden"}, status_code=403)
        path = request.url.path
        if origin == PAGES_ORIGIN:
            workspace = request.app.state.workspace
            token = request.headers.get("X-Work-Home-Pair", "")
            if (not path.startswith("/api/work-home/") or path == "/api/work-home/pages-token"
                    or not token or not token.isascii() or time.monotonic() >= workspace.pages_expiry
                    or not secrets.compare_digest(token, workspace.pages_token)):
                return JSONResponse({"error":"本机连接已失效，请重新连接 / Local connection expired. Reconnect."},
                                    status_code=403)
        elif origin and origin != "http://" + host:
            return JSONResponse({"error":"Forbidden"}, status_code=403)
        if path.startswith("/api/") and request.headers.get("x-work-home") != "1":
            return JSONResponse({"error":"Forbidden"}, status_code=403)
        try:
            response = await call_next(request)
        except ValueError as exc:
            response = JSONResponse({"error":str(exc)}, status_code=400)
        except (ValidationError, KeyError, TypeError):
            response = JSONResponse({"error":"请求无效 / Invalid request"}, status_code=400)
        response.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
                                 "Referrer-Policy":"strict-origin-when-cross-origin",
                                 "Content-Security-Policy":"default-src 'self'; img-src 'self' blob:; "
                                                           "frame-ancestors 'none'; object-src 'none'; base-uri 'none'"})
        return response

    app.add_middleware(CORSMiddleware, allow_origins=[PAGES_ORIGIN],
                       allow_methods=["GET","POST"],
                       allow_headers=["Content-Type","X-Work-Home","X-Work-Home-Pair"])

    @app.post("/api/work-home/pages-token")
    async def pages_token(request: Request):
        if request.headers.get("origin") != "http://" + request.headers.get("host", ""):
            return JSONResponse({"error":"Forbidden"}, status_code=403)
        workspace = request.app.state.workspace
        workspace.pages_token = secrets.token_urlsafe(32)
        workspace.pages_expiry = time.monotonic() + 8 * 3600
        return {"token":workspace.pages_token}

    @app.get("/")
    async def home():
        return FileResponse(ROOT / "static" / "index.html")

    app.mount("/static", StaticFiles(directory=ROOT / "static"))
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--data", type=Path, default=Path.home() / ".lylo-work-home")
    parser.add_argument("--sessions", type=Path, default=Path.home() / ".lylo-autoentry")
    parser.add_argument("--authorize", choices=("morpheus",))
    args = parser.parse_args()
    os.umask(0o077)
    if args.authorize:
        async def authorize():
            url = work_home.BOARD
            browser = morpheus.Browser(args.sessions / args.authorize, headless=False)
            try:
                await browser.open(url, "chrome")
                await asyncio.to_thread(input, "完成登录或扫码后按 Enter / Press Enter after signing in: ")
            finally:
                await browser.close()
        asyncio.run(authorize())
    else:
        uvicorn.run(create_app(args.data, args.sessions), host="127.0.0.1", port=args.port, access_log=False)

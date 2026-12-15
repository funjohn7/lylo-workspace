"""Start the standalone Work to Home dispatch website."""
import argparse
import asyncio
from copy import deepcopy
from base64 import b64decode
from binascii import Error as Base64Error
from contextlib import asynccontextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
from secrets import compare_digest, token_urlsafe
import sqlite3
import sys
from types import SimpleNamespace
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
import uvicorn

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "lylo-autoentry"))

from autoentry import morpheus
import work_home
import driver_contacts
from map_capture import BROWSER_CHANNEL, RouteCaptures


def team_settings():
    configured = os.getenv("WORK_HOME_TEAM_ORIGINS", "").strip()
    if not configured:
        configured = os.getenv("WORK_HOME_TEAM_ORIGIN", "").strip()
    accounts = os.getenv("WORK_HOME_TEAM_USERS", "").strip()
    if not configured and not accounts:
        return {}, {}
    if not configured or not accounts:
        raise ValueError("Configure a team HTTPS origin and WORK_HOME_TEAM_USERS")
    origins = {}
    for entry in configured.split(","):
        origin = entry.strip()
        parsed = urlsplit(origin)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.password is not None or parsed.path or parsed.query or parsed.fragment):
            raise ValueError("Team origins must be HTTPS URLs without credentials or a path")
        origins[parsed.netloc] = origin
    users = json.loads(Path(accounts).read_text())
    if not isinstance(users,dict) or not users or any(
        not name or ":" in name or not isinstance(digest,str)
        or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
        for name,digest in users.items()
    ):
        raise ValueError("Invalid Work to Home team account file")
    return origins, users


INVITE_COOKIE = "__Host-work-home-access"


def token_user(value, users):
    if len(value) > 1024:
        return None
    user, separator, password = value.partition(":")
    digest = sha256(password.encode()).hexdigest()
    known = users.get(user,"0" * 64)
    return user if compare_digest(digest,known) and user in users and separator else None


def team_user(header, users):
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "basic" or len(value) > 1024:
        return None
    try:
        token = b64decode(value,validate=True).decode("utf-8")
    except (Base64Error, UnicodeError):
        return None
    return token_user(token,users)


def new_workspace(tool, db, captures, shared=False):
    return SimpleNamespace(morpheus=tool, db=db, captures=captures, work_home={},
                           confirmations={}, whatsapp_task=None, whatsapp_auth="", whatsapp_problem="",
                           shared=shared)


def create_app(root, sessions, headless=True, team_port=None):
    team_origins, accounts = team_settings()
    invite_file = root / "team-invites.json"

    def invite_user(token):
        if not token or not team_origins:
            return None
        try:
            invites = json.loads(invite_file.read_text())
        except (OSError, ValueError):
            return None
        if not isinstance(invites,dict):
            return None
        return token_user(token,{name:digest for name,digest in invites.items()
                                 if name in accounts and isinstance(digest,str) and digest.isascii()})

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
        app.state.workspace = new_workspace(tool,db,RouteCaptures())
        app.state.team_workspaces = {}
        from cloud_bridge import serve
        cloud_task = asyncio.create_task(serve(app, root))
        try:
            yield
        finally:
            cloud_task.cancel()
            await asyncio.gather(cloud_task, return_exceptions=True)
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
        server = request.scope.get("server")
        team_listener = bool(team_port and server and server[1] == team_port)
        team_origin = team_origins.get(host)
        cloud_user = request.scope.get("work_home_cloud_user")
        if cloud_user:
            # This scope value is injected by the in-process task dispatcher, never by HTTP headers.
            name = "cloud:" + cloud_user
            if name not in request.app.state.team_workspaces:
                local = request.app.state.workspace
                workspace = new_workspace(local.morpheus,local.db,local.captures,shared=True)
                workspace.work_home = deepcopy(local.work_home)
                request.app.state.team_workspaces[name] = workspace
            request.state.workspace = request.app.state.team_workspaces[name]
        elif team_listener or (team_origin and not team_port):
            if not team_origin or (origin and origin != team_origin):
                return JSONResponse({"error":"Forbidden"}, status_code=403)
            path, method = request.url.path,request.method
            invite_entry = ((method == "GET" and path in ("/join","/static/join.js"))
                            or (method == "POST" and path == "/api/work-home/join"))
            if not invite_entry:
                user = (invite_user(request.cookies.get(INVITE_COOKIE,""))
                        or team_user(request.headers.get("authorization",""),accounts))
                if user is None:
                    return JSONResponse({"error":"Sign in to Work to Home"}, status_code=401,
                                        headers={"WWW-Authenticate":'Basic realm="Work to Home", charset="UTF-8"',
                                                 "Cache-Control":"no-store"})
                workspaces = request.app.state.team_workspaces
                if user not in workspaces:
                    local = request.app.state.workspace
                    workspaces[user] = new_workspace(local.morpheus,local.db,local.captures,shared=True)
                request.state.workspace = workspaces[user]
            request.state.team_origin = team_origin
        elif (urlsplit("//" + host).hostname not in ("127.0.0.1", "localhost")
                or (origin and origin != "http://" + host)):
            return JSONResponse({"error":"Forbidden"}, status_code=403)
        else:
            request.state.workspace = request.app.state.workspace
        if request.url.path.startswith("/api/") and request.headers.get("x-work-home") != "1":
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

    @app.get("/join")
    async def join_page(request: Request):
        if not getattr(request.state,"team_origin",None):
            return JSONResponse({"error":"Not found"},status_code=404)
        return FileResponse(ROOT / "static" / "join.html")

    @app.post("/api/work-home/join")
    async def redeem_invite(request: Request):
        team_origin = getattr(request.state,"team_origin",None)
        if not team_origin or request.headers.get("origin") != team_origin:
            return JSONResponse({"error":"Forbidden"},status_code=403)
        body = await request.json()
        token = body.get("access") if isinstance(body,dict) else None
        if not isinstance(token,str) or not invite_user(token):
            return JSONResponse({"error":"Invalid or revoked access link"},status_code=403)
        response = JSONResponse({"ok":True})
        response.set_cookie(INVITE_COOKIE,token,max_age=30*24*3600,path="/",secure=True,httponly=True,samesite="lax")
        return response

    @app.get("/")
    async def home():
        return FileResponse(ROOT / "static" / "index.html")

    app.mount("/static", StaticFiles(directory=ROOT / "static"))
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--team-port", type=int, help="Dedicated loopback port for the HTTPS tunnel")
    parser.add_argument("--data", type=Path, default=Path.home() / ".lylo-work-home")
    parser.add_argument("--sessions", type=Path, default=Path.home() / ".lylo-autoentry")
    parser.add_argument("--add-team-user", metavar="USERNAME",
                        help="Create a random login for a teammate in --data/team-users.json")
    parser.add_argument("--authorize", choices=("morpheus",))
    args = parser.parse_args()
    os.umask(0o077)
    if args.add_team_user:
        name = args.add_team_user.strip()
        if not name or ":" in name or not name.isascii():
            parser.error("Choose an ASCII username without a colon")
        args.data.mkdir(parents=True,exist_ok=True)
        users_path = args.data / "team-users.json"
        users = json.loads(users_path.read_text()) if users_path.exists() else {}
        password = token_urlsafe(24)
        users[name] = sha256(password.encode()).hexdigest()
        pending = users_path.with_suffix(".new")
        pending.write_text(json.dumps(users,indent=2)+"\n")
        pending.replace(users_path)
        print(f"Username: {name}\nPassword: {password}")
    elif args.authorize:
        async def authorize():
            url = work_home.BOARD
            browser = morpheus.Browser(args.sessions / args.authorize, headless=False)
            try:
                await browser.open(url, BROWSER_CHANNEL)
                await asyncio.to_thread(input, "完成登录或扫码后按 Enter / Press Enter after signing in: ")
            finally:
                await browser.close()
        asyncio.run(authorize())
    else:
        if args.team_port:
            if not team_settings()[0] or args.team_port == args.port:
                parser.error("--team-port requires the configured team origin and a separate port")
            app = create_app(args.data, args.sessions, team_port=args.team_port)
            config = uvicorn.Config(app, host="127.0.0.1", port=args.port, access_log=False)
            with config.bind_socket() as local_socket:
                config.port = args.team_port
                with config.bind_socket() as team_socket:
                    uvicorn.Server(config).run(sockets=[local_socket,team_socket])
        else:
            uvicorn.run(create_app(args.data,args.sessions),host="127.0.0.1",port=args.port,access_log=False)

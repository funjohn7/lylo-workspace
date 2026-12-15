"""Outbound Firestore task bridge for the Mac-hosted Work to Home application."""
import argparse
import asyncio
import base64
import json
import logging
import re
import sqlite3
import time
import gzip
from datetime import datetime, timezone
from pathlib import Path

import httpx

LOG = logging.getLogger(__name__)
CHUNK = 480_000
MAX_BODY = 15_000_000
POST_PATHS = {"load", "plan", "contacts", "contacts/link", "contacts/edit", "map/setup",
              "dropoff/compare", "dropoff/apply", "recipient", "confirm", "send"}


def allowed(method, path):
    from urllib.parse import urlsplit
    parsed = urlsplit(path)
    if parsed.scheme or parsed.netloc or parsed.fragment:
        return False
    if method == "POST":
        return not parsed.query and path in POST_PATHS
    return method == "GET" and (parsed.path in {"status", "contacts"}
                                or re.fullmatch(r"map/[A-Za-z0-9_-]+/\d+/image", path) is not None)


def fields(values):
    result = {}
    for name, value in values.items():
        if isinstance(value, int):
            result[name] = {"integerValue": str(value)}
        else:
            result[name] = {"stringValue": str(value)}
    return result


def values(document):
    return {key: next(iter(value.values())) for key, value in document.get("fields", {}).items()}


class Firestore:
    def __init__(self, config, root):
        self.config = config
        self.identity = root / "cloud-identity.json"
        self.http = httpx.AsyncClient(timeout=30)
        self.token = ""
        self.expires = 0
        self.base = ("https://firestore.googleapis.com/v1/projects/" + config["projectId"]
                     + "/databases/(default)/documents")

    async def authorize(self):
        if self.expires > time.time() + 60:
            return
        identity = json.loads(self.identity.read_text()) if self.identity.exists() else None
        if identity:
            response = await self.http.post("https://securetoken.googleapis.com/v1/token",
                params={"key": self.config["apiKey"]},
                data={"grant_type": "refresh_token", "refresh_token": identity["refreshToken"]})
            response.raise_for_status()
            data = response.json()
            self.token = data["id_token"]
            saved = {"refreshToken": data["refresh_token"], "uid": data["user_id"]}
            self.expires = time.time() + int(data["expires_in"])
        else:
            response = await self.http.post("https://identitytoolkit.googleapis.com/v1/accounts:signUp",
                params={"key": self.config["apiKey"]}, json={"returnSecureToken": True})
            response.raise_for_status()
            data = response.json()
            self.token = data["idToken"]
            saved = {"refreshToken": data["refreshToken"], "uid": data["localId"]}
            self.expires = time.time() + int(data["expiresIn"])
        pending = self.identity.with_suffix(".new")
        pending.write_text(json.dumps(saved))
        pending.chmod(0o600)
        pending.replace(self.identity)
        self.uid = saved["uid"]

    async def request(self, method, path, **kwargs):
        await self.authorize()
        response = await self.http.request(method, self.base + path,
            headers={"Authorization": "Bearer " + self.token}, **kwargs)
        if response.status_code == 401:
            self.expires = 0
            await self.authorize()
            response = await self.http.request(method, self.base + path,
                headers={"Authorization": "Bearer " + self.token}, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else {}

    async def put(self, path, payload, **kwargs):
        return await self.request("PATCH", path, json={"fields": fields(payload)}, **kwargs)

    async def query(self, state):
        result = await self.request("POST", ":runQuery", json={"structuredQuery": {
            "from": [{"collectionId": "workHomeRequests"}],
            "where": {"fieldFilter": {"field": {"fieldPath": "state"}, "op": "EQUAL",
                                        "value": {"stringValue": state}}}, "limit": 50}})
        return [row["document"] for row in result if "document" in row]


class CloudBridge:
    def __init__(self, app, root, config):
        self.app = app
        self.store = Firestore(config, root)
        self.db = sqlite3.connect(root / "cloud-journal.sqlite3")
        self.db.execute("CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY, response TEXT)")
        self.published = {}
        self.last_heartbeat = 0

    async def dispatch(self, owner, method, path, body=b"", content_type="application/json"):
        async def scoped_app(scope, receive, send):
            scope["work_home_cloud_user"] = owner
            await self.app(scope, receive, send)
        transport = httpx.ASGITransport(app=scoped_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8767") as client:
            return await client.request(method, "/api/work-home/" + path, content=body,
                headers={"X-Work-Home": "1", "Content-Type": content_type})

    async def reply(self, path, result):
        encoded = result["body"]
        parts = [encoded[i:i + CHUNK] for i in range(0, len(encoded), CHUNK)] or [""]
        for i, part in enumerate(parts):
            await self.store.put(f"{path}/output/{i:04d}", {"data": part})
        await self.store.put(path, {"state": "done", "code": result["code"],
            "contentType": result["contentType"], "responseParts": len(parts),
            "finished": int(time.time())}, params=[("updateMask.fieldPaths", key)
                for key in ("state", "code", "contentType", "responseParts", "finished")])

    async def handle(self, document):
        task = values(document)
        request_id = document["name"].rsplit("/", 1)[1]
        path = "/workHomeRequests/" + request_id
        owner, method, route = task.get("owner", ""), task.get("method"), task.get("path", "")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", owner) or not allowed(method, route):
            result = {"code": 400, "contentType": "application/json", "body": base64.b64encode(
                b'{"error":"Unsupported cloud operation"}').decode()}
            await self.reply(path, result)
            return
        try:
            await self.store.put(path, {"state": "running"}, params={
                "updateMask.fieldPaths": "state", "currentDocument.updateTime": document["updateTime"]})
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (409, 412):
                return
            raise
        previous = self.db.execute("SELECT response FROM requests WHERE id=?", (request_id,)).fetchone()
        if previous:
            result = json.loads(previous[0]) if previous[0] else self.error_result(
                "上一请求执行中断，请核对结果后重新操作 / Interrupted request. Verify its result before retrying.")
            await self.reply(path, result)
            return
        created = datetime.fromisoformat(task["createdAt"].replace("Z", "+00:00"))
        if (datetime.now(timezone.utc) - created).total_seconds() > 300:
            await self.reply(path, self.error_result("请求已过期，请重新操作 / Request expired. Submit again."))
            return
        part_count = int(task.get("parts", 0))
        if not 0 <= part_count <= 32:
            await self.reply(path, self.error_result("Invalid upload size"))
            return
        encoded = []
        for i in range(part_count):
            item = await self.store.request("GET", f"{path}/input/{i:04d}")
            part = values(item).get("data", "")
            if len(part) > CHUNK:
                raise ValueError("Cloud upload chunk too large")
            encoded.append(part)
        body = base64.b64decode("".join(encoded), validate=True)
        if len(body) > MAX_BODY:
            raise ValueError("Cloud upload too large")
        with self.db:
            self.db.execute("INSERT INTO requests VALUES (?,NULL)", (request_id,))
        try:
            response = await self.dispatch(owner, method, route, body, task.get("contentType", "application/json"))
            result = {"code": response.status_code, "contentType": response.headers.get("content-type", "application/json"),
                      "body": base64.b64encode(response.content).decode()}
        except Exception:
            LOG.exception("Cloud operation failed for request %s", request_id)
            result = self.error_result("Mac 处理请求失败，请核对后重试 / Mac operation failed. Verify and retry.")
        with self.db:
            self.db.execute("UPDATE requests SET response=? WHERE id=?", (json.dumps(result), request_id))
        await self.reply(path, result)

    @staticmethod
    def error_result(message):
        return {"code": 500, "contentType": "application/json", "body": base64.b64encode(
            json.dumps({"error": message}).encode()).decode()}

    async def publish(self):
        for name in list(self.app.state.team_workspaces):
            if not name.startswith("cloud:"):
                continue
            owner = name.removeprefix("cloud:")
            response = await self.dispatch(owner, "GET", "status")
            payload = response.text
            if self.published.get(owner) != payload:
                compressed = base64.b64encode(gzip.compress(payload.encode())).decode()
                if len(compressed) > 800_000:
                    raise ValueError("Workspace exceeds the cloud snapshot size limit")
                await self.store.put("/workHomeStates/" + owner, {"payload": compressed, "encoding": "gzip"})
                self.published[owner] = payload
        if time.time() - self.last_heartbeat >= 60:
            await self.store.put("/workHomeSystem/worker", {"seen": int(time.time()), "version": 1})
            self.last_heartbeat = time.time()

    async def run(self):
        try:
            # A previous process may have died after performing an action. Never execute it again silently.
            while True:
                try:
                    for document in await self.store.query("running"):
                        request_id = document["name"].rsplit("/", 1)[1]
                        previous = self.db.execute("SELECT response FROM requests WHERE id=?", (request_id,)).fetchone()
                        result = json.loads(previous[0]) if previous and previous[0] else self.error_result(
                            "上次操作中断，请核对结果 / Previous operation interrupted. Verify the result.")
                        await self.reply("/workHomeRequests/" + request_id, result)
                    for document in await self.store.query("queued"):
                        try:
                            await self.handle(document)
                        except Exception:
                            LOG.exception("Cloud task synchronization failed")
                    await self.publish()
                except (httpx.HTTPError, ValueError):
                    LOG.warning("Cloud bridge temporarily unavailable", exc_info=True)
                await asyncio.sleep(5)
        finally:
            await self.store.http.aclose()
            self.db.close()


async def serve(app, root):
    config_path = root / "cloud-config.json"
    if config_path.exists():
        config = json.loads(config_path.read_text())
        await CloudBridge(app, root, config).run()


async def setup(project, api_key, root):
    root.mkdir(parents=True, exist_ok=True)
    config = {"projectId": project, "apiKey": api_key, "authDomain": project + ".firebaseapp.com"}
    store = Firestore(config, root)
    try:
        await store.authorize()
        path = root / "cloud-config.json"
        path.write_text(json.dumps(config, indent=2) + "\n")
        path.chmod(0o600)
        template = Path(__file__).with_name("firestore.rules.template").read_text()
        rules_path = root / "firestore.rules"
        rules_path.write_text(template.replace("WORKER_UID", store.uid))
        print("Worker identity created. Deploy rules from", rules_path)
        print("Public web configuration saved to", path)
    finally:
        await store.http.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    parser.add_argument("--api-key", required=True)
    parser.add_argument("--data", type=Path, default=Path.home() / ".lylo-work-home")
    args = parser.parse_args()
    asyncio.run(setup(args.project, args.api_key, args.data))

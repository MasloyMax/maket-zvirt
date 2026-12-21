"""Loopback-only HTTP transport for the VM-management teaching model."""

from __future__ import annotations

import json
import logging
import mimetypes
import re
import sys
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import __version__
from .domain import ApiError, LabStore

ROOT = Path(__file__).resolve().parent.parent
MAX_BODY = 64 * 1024
ID = r"([^/]+)"
logger = logging.getLogger(__name__)


class LabServer(ThreadingHTTPServer):
    store: LabStore
    daemon_threads = True
    block_on_close = False
    allow_reuse_address = True

    def server_close(self):
        super().server_close()
        store = getattr(self, "store", None)
        if store is not None:
            store.close()


class Handler(BaseHTTPRequestHandler):
    server_version = "MaketZvirt/" + __version__

    def setup(self):
        if not isinstance(self.server, LabServer):
            raise TypeError("Handler requires a LabServer")
        self.lab_server = self.server
        super().setup()
        self.connection.settimeout(15)

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PATCH(self):
        self._handle("PATCH")

    def do_DELETE(self):
        self._handle("DELETE")

    def do_OPTIONS(self):
        self._json(405, {"error": {"code": "method_not_allowed", "message": "Метод не поддерживается."}})

    def do_PUT(self):
        self.do_OPTIONS()

    def _handle(self, method):
        try:
            self._check_authority(method)
            target = urlsplit(self.path)
            path = unquote(target.path)
            if "\x00" in path or "\\" in path:
                raise ApiError(400, "invalid_path", "Недопустимый путь.")
            if not path.startswith("/api/"):
                if method != "GET":
                    raise ApiError(405, "method_not_allowed", "Метод не поддерживается.")
                return self._static(path)
            query = parse_qs(target.query, keep_blank_values=True)
            payload = self._payload() if method in {"POST", "PATCH"} and path != "/api/auth/logout" else {}
            return self._api(method, path.rstrip("/"), query, payload)
        except ApiError as error:
            self._json(error.status, error.as_dict())
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            logger.exception("Unexpected server error")
            self._json(500, {"error": {"code": "internal_error", "message": "Внутренняя ошибка учебного сервера."}})

    def _check_authority(self, method):
        host = self.headers.get("Host", "")
        port = self.lab_server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if port == 80:
            allowed |= {"127.0.0.1", "localhost"}
        if host.lower() not in allowed:
            raise ApiError(400, "invalid_host", "Сервер доступен только по локальному адресу.")
        if method in {"POST", "PATCH", "DELETE"}:
            origin = self.headers.get("Origin")
            if origin is not None:
                allowed_origins = {f"http://{authority}" for authority in allowed}
                if origin.lower() not in allowed_origins:
                    raise ApiError(403, "origin_forbidden", "Запросы с другого сайта запрещены.")
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                raise ApiError(403, "origin_forbidden", "Запросы с другого сайта запрещены.")

    def _payload(self):
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            raise ApiError(400, "invalid_content_type", "Используйте Content-Type: application/json.")
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ApiError(400, "invalid_json", "Некорректная длина запроса.") from None
        if not 0 < size <= MAX_BODY:
            raise ApiError(400, "invalid_json", "JSON-запрос должен быть непустым и не больше 64 КБ.")
        try:
            return json.loads(self.rfile.read(size).decode("utf-8"), parse_constant=self._reject_constant)
        except (ValueError, UnicodeDecodeError, RecursionError):
            raise ApiError(400, "invalid_json", "Некорректный JSON.") from None

    @staticmethod
    def _reject_constant(value):
        raise ValueError("Non-finite JSON number")

    def _token(self):
        authorization = self.headers.get("Authorization")
        if authorization is not None:
            if not authorization.startswith("Bearer ") or not authorization[7:].strip():
                raise ApiError(401, "invalid_session", "Используйте Authorization: Bearer <token>.")
            return authorization[7:].strip()
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        return cookie["maket_session"].value if "maket_session" in cookie else None

    def _api(self, method, path, query, data):
        store = self.lab_server.store
        if path == "/api/health" and method == "GET":
            return self._json(200, {"status": "ok", "app": "maket-zvirt", "version": __version__})
        if path == "/api/auth/login" and method == "POST":
            response = store.login(data)
            cookie = f"maket_session={response['token']}; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800"
            return self._json(200, response, {"Set-Cookie": cookie})
        token = self._token()
        user = store.authenticate(token)
        if path == "/api/auth/me" and method == "GET":
            return self._json(200, {"user": user})
        if path == "/api/auth/logout" and method == "POST":
            store.logout(token)
            return self._json(204, None, {"Set-Cookie": "maket_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0"})
        if method != "GET" and user["role"] != "admin":
            raise ApiError(403, "permission_denied", "Роль наблюдателя разрешает только просмотр.")
        if path == "/api/hosts" and method == "GET":
            return self._json(200, store.list_hosts())
        if path == "/api/disks" and method == "GET":
            return self._json(200, store.list_disks())
        if path == "/api/vms":
            if method == "GET":
                return self._json(200, store.list_vms(query.get("search", [""])[0], query.get("status", [""])[0]))
            if method == "POST":
                vm = store.create_vm(data)
                return self._json(201, vm, {"Location": f"/api/vms/{vm['id']}"})
        if path == "/api/tasks" and method == "GET":
            return self._json(200, store.list_tasks())
        if path == "/api/events" and method == "GET":
            try:
                limit = int(query.get("limit", ["50"])[0])
            except ValueError:
                raise ApiError(422, "validation_error", "limit должен быть целым числом от 1 до 500.") from None
            return self._json(200, store.list_events(limit))
        match = re.fullmatch(r"/api/tasks/" + ID, path)
        if match and method == "GET":
            return self._json(200, store.get_task(match[1]))
        match = re.fullmatch(r"/api/vms/" + ID, path)
        if match:
            if method == "GET":
                return self._json(200, store.get_vm(match[1]))
            if method == "PATCH":
                return self._json(200, store.update_vm(match[1], data))
            if method == "DELETE":
                store.delete_vm(match[1])
                return self._json(204)
        match = re.fullmatch(r"/api/vms/" + ID + r"/clone", path)
        if match and method == "POST":
            vm = store.clone_vm(match[1], data)
            return self._json(201, vm, {"Location": f"/api/vms/{vm['id']}"})
        match = re.fullmatch(r"/api/vms/" + ID + r"/actions/(start|stop|reboot|migrate|suspend|poweroff)", path)
        if match and method == "POST":
            return self._json(202, store.action(match[1], match[2], data))
        match = re.fullmatch(r"/api/vms/" + ID + r"/snapshots", path)
        if match:
            if method == "GET":
                return self._json(200, store.list_snapshots(match[1]))
            if method == "POST":
                return self._json(201, store.create_snapshot(match[1], data))
        match = re.fullmatch(r"/api/vms/" + ID + r"/snapshots/" + ID + r"/restore", path)
        if match and method == "POST":
            return self._json(202, store.restore_snapshot(match[1], match[2], data))
        match = re.fullmatch(r"/api/vms/" + ID + r"/snapshots/" + ID + r"/(preview|commit|undo)", path)
        if match and method == "POST":
            return self._json(200, store.snapshot_preview(match[1], match[2], match[3], data))
        match = re.fullmatch(r"/api/vms/" + ID + r"/snapshots/" + ID, path)
        if match and method == "DELETE":
            store.delete_snapshot(match[1], match[2])
            return self._json(204)
        raise ApiError(404, "not_found", "API-маршрут не найден.")

    def _static(self, path):
        documents = {
            "/docs/README.md": "README.md",
            "/docs/API.md": "API.md",
            "/docs/EXERCISES.md": "EXERCISES.md",
            "/README.md": "README.md",
            "/API.md": "API.md",
            "/EXERCISES.md": "EXERCISES.md",
        }
        if path in documents:
            file_path = ROOT / documents[path]
        else:
            relative = "index.html" if path == "/" else path.lstrip("/")
            file_path = (ROOT / "static" / relative).resolve()
            if not file_path.is_relative_to((ROOT / "static").resolve()):
                raise ApiError(404, "not_found", "Файл не найден.")
        if not file_path.is_file():
            raise ApiError(404, "not_found", "Файл не найден.")
        content = file_path.read_bytes()
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        if file_path.suffix in {".js", ".css", ".html", ".md", ".svg"}:
            content_type = {".js": "text/javascript", ".css": "text/css", ".html": "text/html", ".md": "text/plain", ".svg": "image/svg+xml"}[file_path.suffix] + "; charset=utf-8"
        self.send_response(200)
        self._common_headers()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _common_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")

    def _json(self, status, body=None, headers=None):
        content = b"" if status == 204 else json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self._common_headers()
        if status != 204:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        if content:
            self.wfile.write(content)

    def log_message(self, format, *args):
        # Do not log request bodies, passwords, bearer tokens or query strings.
        path = urlsplit(self.path).path if hasattr(self, "path") else ""
        print(f"{self.log_date_time_string()} {getattr(self, 'command', '?')} {path!r}", file=sys.stderr)


def make_server(host="127.0.0.1", port=0, db_path=None, operation_delay=1.5):
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("Only loopback hosts 127.0.0.1 and localhost are supported")
    store = LabStore(db_path if db_path is not None else ROOT / "data" / "lab.sqlite3", operation_delay)
    try:
        server = LabServer((host, port), Handler)
    except Exception:
        store.close()
        raise
    server.store = store
    return server

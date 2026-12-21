"""Persistent teaching model: configurations and jobs, never real machines."""

from __future__ import annotations

import json
import math
import secrets
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


# The first value is the default for new VMs and pre-1.1 data.
VM_OPTIONS = {
    "os_type": ("linux", "rhel_9", "astra_linux", "windows_2022", "other"),
    "vnic_profile": ("ovirtmgmt", "production", "isolated", "none"),
    "boot_device": ("hd", "cdrom", "network"),
}
CONFIG_FIELDS = ("cpu", "memory_mb", "disk_gb", "description", *VM_OPTIONS)


def configuration(source):
    """Keep only settings copied by clones and snapshots, including legacy ones."""
    values = {key: choices[0] for key, choices in VM_OPTIONS.items()}
    values.update(source)
    return {key: values[key] for key in CONFIG_FIELDS}


class ApiError(Exception):
    def __init__(self, status, code, message, fields=None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields

    def as_dict(self):
        error = {"code": self.code, "message": self.message}
        if self.fields:
            error["fields"] = self.fields
        return {"error": error}


def timestamp(epoch=None):
    return datetime.fromtimestamp(
        time.time() if epoch is None else epoch, timezone.utc
    ).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def validate_fields(data, *, partial=False):
    """Strict input validation, intentionally easy to exercise with pytest."""
    if not isinstance(data, dict):
        raise ApiError(422, "validation_error", "Ожидается JSON-объект.")
    allowed = {"name", *CONFIG_FIELDS}
    if not partial:
        allowed.add("host_id")
    errors = {}
    for key in data.keys() - allowed:
        errors[key] = "Неизвестное поле."
    cleaned = {}
    if not partial:
        for key in ("name", "cpu", "memory_mb", "disk_gb"):
            if key not in data:
                errors[key] = "Обязательное поле."
    if "name" in data:
        name = data["name"]
        if not isinstance(name, str):
            errors["name"] = "Имя должно быть строкой."
        else:
            name = name.strip()
            if not 3 <= len(name) <= 40 or not all(
                character.isalnum() or character in "._-" for character in name
            ):
                errors["name"] = "От 3 до 40 букв, цифр или символов . _ -."
            else:
                cleaned["name"] = name
    for field, minimum, maximum in (
        ("cpu", 1, 16), ("memory_mb", 256, 32768), ("disk_gb", 1, 500)
    ):
        if field in data:
            value = data[field]
            if type(value) is not int or not minimum <= value <= maximum:
                errors[field] = f"Требуется целое число от {minimum} до {maximum}."
            else:
                cleaned[field] = value
    if "description" in data:
        if not isinstance(data["description"], str) or len(data["description"]) > 500:
            errors["description"] = "Описание должно быть строкой не длиннее 500 символов."
        else:
            cleaned["description"] = data["description"]
    elif not partial:
        cleaned["description"] = ""
    for field, choices in VM_OPTIONS.items():
        if not partial or field in data:
            value = data.get(field, choices[0])
            if value not in choices:
                errors[field] = f"Выберите значение из списка: {', '.join(choices)}."
            else:
                cleaned[field] = value
    if not partial:
        host_id = data.get("host_id", "host-1")
        if not isinstance(host_id, str) or not host_id:
            errors["host_id"] = "Требуется идентификатор хоста."
        else:
            cleaned["host_id"] = host_id
    if partial and not data:
        errors["body"] = "Укажите хотя бы одно изменяемое поле."
    if errors:
        raise ApiError(422, "validation_error", "Проверьте поля запроса.", errors)
    return cleaned


class LabStore:
    ALLOCATED_STATES = {"Up", "Starting", "Stopping", "Rebooting", "Migrating", "Suspending"}
    STATES = ALLOCATED_STATES | {"Down", "Restoring", "Suspended"}
    ACCOUNTS = {
        "admin": {"password": "admin123", "role": "admin"},
        "viewer": {"password": "viewer123", "role": "viewer"},
    }

    def __init__(self, db_path, operation_delay=1.5):
        if not math.isfinite(operation_delay) or not 0 <= operation_delay <= 60:
            raise ValueError("operation_delay must be between 0 and 60 seconds")
        self.operation_delay = operation_delay
        self.lock = threading.RLock()
        self.closed = False
        db_path = str(db_path)
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(db_path, check_same_thread=False, timeout=15)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys=ON")
        self.connection.execute("PRAGMA busy_timeout=15000")
        self._initialize()

    def close(self):
        with self.lock:
            if not self.closed:
                self.connection.close()
                self.closed = True

    def _initialize(self):
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS hosts (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, status TEXT NOT NULL,
                cpu_total INTEGER NOT NULL, memory_mb_total INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS vms (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, name_key TEXT NOT NULL UNIQUE,
                cpu INTEGER NOT NULL, memory_mb INTEGER NOT NULL, disk_gb INTEGER NOT NULL,
                host_id TEXT NOT NULL REFERENCES hosts(id), status TEXT NOT NULL,
                description TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS snapshots (
                id TEXT PRIMARY KEY, vm_id TEXT NOT NULL REFERENCES vms(id) ON DELETE CASCADE,
                name TEXT NOT NULL, name_key TEXT NOT NULL, created_at TEXT NOT NULL,
                configuration TEXT NOT NULL, UNIQUE(vm_id, name_key)
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY, vm_id TEXT NOT NULL, vm_name TEXT NOT NULL,
                action TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL,
                started_epoch REAL NOT NULL, due_epoch REAL NOT NULL,
                finished_at TEXT, error TEXT, payload TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
                level TEXT NOT NULL, message TEXT NOT NULL, vm_id TEXT
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY, username TEXT NOT NULL, expires_epoch REAL NOT NULL
            );
        """)
        with self.connection:
            # Migrate in place, keeping VM identities, snapshots and pending jobs.
            self.connection.execute("BEGIN IMMEDIATE")
            columns = {row["name"] for row in self.connection.execute("PRAGMA table_info(vms)")}
            for field, choices in VM_OPTIONS.items():
                if field not in columns:
                    self.connection.execute(
                        f"ALTER TABLE vms ADD COLUMN {field} TEXT NOT NULL DEFAULT '{choices[0]}'"
                    )
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS snapshot_previews (
                    vm_id TEXT PRIMARY KEY REFERENCES vms(id),
                    snapshot_id TEXT NOT NULL REFERENCES snapshots(id),
                    original_configuration TEXT NOT NULL
                )
            """)
            if not self.connection.execute("SELECT 1 FROM metadata WHERE key='seeded'").fetchone():
                self.connection.executemany(
                    "INSERT INTO hosts VALUES (?, ?, 'Up', 16, 32768)",
                    [("host-1", "node-01"), ("host-2", "node-02")],
                )
                now = timestamp()
                for vm_id, name, status, host in (
                    ("vm-web", "demo-web", "Up", "host-1"),
                    ("vm-db", "demo-db", "Down", "host-1"),
                    ("vm-worker", "demo-worker", "Down", "host-2"),
                ):
                    self.connection.execute(
                        "INSERT INTO vms (id, name, name_key, cpu, memory_mb, disk_gb, host_id, status, "
                        "description, created_at, updated_at) VALUES (?, ?, ?, 2, 2048, 20, ?, ?, ?, ?, ?)",
                        (vm_id, name, name.casefold(), host, status, "Учебная виртуальная машина", now, now),
                    )
                self.connection.execute("INSERT INTO metadata VALUES ('seeded', '1')")
                self._event("info", "Создан учебный стенд: два хоста и три ВМ.")

    @contextmanager
    def transaction(self):
        with self.lock:
            with self.connection:
                self._advance_jobs()
                yield

    def _event(self, level, message, vm_id=None):
        self.connection.execute(
            "INSERT INTO events(created_at, level, message, vm_id) VALUES (?, ?, ?, ?)",
            (timestamp(), level, message, vm_id),
        )

    def _vm(self, vm_id):
        row = self.connection.execute(
            "SELECT vms.*, hosts.name AS host_name, p.snapshot_id AS preview_snapshot_id "
            "FROM vms JOIN hosts ON hosts.id=vms.host_id "
            "LEFT JOIN snapshot_previews p ON p.vm_id=vms.id WHERE vms.id=?",
            (vm_id,),
        ).fetchone()
        if row is None:
            raise ApiError(404, "not_found", "Виртуальная машина не найдена.")
        result = dict(row)
        result.pop("name_key")
        result.update(cluster_name="Default", datacenter_name="Default")
        return result

    def _host(self, host_id):
        row = self.connection.execute("SELECT * FROM hosts WHERE id=?", (host_id,)).fetchone()
        if row is None:
            raise ApiError(404, "not_found", "Хост не найден.")
        return dict(row)

    def _snapshot(self, vm_id, snapshot_id):
        self._vm(vm_id)
        row = self.connection.execute(
            "SELECT * FROM snapshots WHERE id=? AND vm_id=?", (snapshot_id, vm_id)
        ).fetchone()
        if row is None:
            raise ApiError(404, "not_found", "Снимок не найден.")
        result = dict(row)
        result.pop("name_key")
        result["configuration"] = configuration(json.loads(result["configuration"]))
        return result

    def _apply_configuration(self, vm_id, settings):
        self.connection.execute(
            "UPDATE vms SET cpu=:cpu, memory_mb=:memory_mb, disk_gb=:disk_gb, "
            "description=:description, os_type=:os_type, vnic_profile=:vnic_profile, "
            "boot_device=:boot_device WHERE id=:id",
            {**configuration(settings), "id": vm_id},
        )

    def _task(self, task_id):
        row = self.connection.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            raise ApiError(404, "not_found", "Задача не найдена.")
        result = dict(row)
        if result["status"] == "Running":
            duration = result["due_epoch"] - result["started_epoch"]
            progress = 99 if duration <= 0 else int(100 * (time.time() - result["started_epoch"]) / duration)
            result["progress"] = max(0, min(99, progress))
        else:
            result["progress"] = 100
        for field in ("started_epoch", "due_epoch", "payload"):
            result.pop(field)
        return result

    def _usage(self, host_id):
        cpu, memory = 0, 0
        already_suspended = set()
        for task in self.connection.execute(
            "SELECT vm_id, action, payload FROM tasks WHERE status='Running' AND action IN ('migrate', 'poweroff')"
        ):
            payload = json.loads(task["payload"])
            if task["action"] == "migrate" and payload["target_host_id"] == host_id:
                cpu += payload["cpu"]
                memory += payload["memory_mb"]
            if task["action"] == "poweroff" and payload["previous_status"] == "Suspended":
                # Powering off a hibernated VM does not reclaim host RAM or CPU.
                already_suspended.add(task["vm_id"])
        for vm in self.connection.execute("SELECT * FROM vms WHERE host_id=?", (host_id,)):
            if vm["status"] in self.ALLOCATED_STATES and vm["id"] not in already_suspended:
                cpu += vm["cpu"]
                memory += vm["memory_mb"]
        return cpu, memory

    def _available(self, host_id, cpu, memory_mb):
        host = self._host(host_id)
        if host["status"] != "Up":
            raise ApiError(409, "host_unavailable", "Хост недоступен.")
        used_cpu, used_memory = self._usage(host_id)
        if used_cpu + cpu > host["cpu_total"] or used_memory + memory_mb > host["memory_mb_total"]:
            raise ApiError(409, "capacity_conflict", "На хосте недостаточно свободных CPU или памяти.")

    @staticmethod
    def _require_state(vm, *expected):
        if vm["status"] not in expected:
            raise ApiError(
                409, "invalid_state",
                f"Допустимые состояния: {', '.join(expected)}. Текущее состояние: {vm['status']}.",
            )

    @staticmethod
    def _require_no_preview(vm):
        if vm["preview_snapshot_id"] is not None:
            raise ApiError(409, "preview_active", "Сначала подтвердите или отмените просмотр снимка.")

    def _unique_name(self, name, exclude_id=None):
        row = self.connection.execute("SELECT id FROM vms WHERE name_key=?", (name.casefold(),)).fetchone()
        if row is not None and row["id"] != exclude_id:
            raise ApiError(409, "duplicate_name", "ВМ с таким именем уже существует.", {"name": "Выберите другое имя."})

    def _advance_jobs(self):
        now = time.time()
        jobs = self.connection.execute(
            "SELECT * FROM tasks WHERE status='Running' AND due_epoch<=? ORDER BY due_epoch, rowid", (now,)
        ).fetchall()
        for job in jobs:
            vm = self._vm(job["vm_id"])
            payload = json.loads(job["payload"])
            action = job["action"]
            failed = action == "start" and payload.get("simulate_failure", False)
            new_status = {
                "stop": "Down", "poweroff": "Down", "restore": "Down", "suspend": "Suspended",
            }.get(action, "Up")
            if failed:
                new_status = payload.get("previous_status", "Down")
            if action == "migrate":
                self.connection.execute("UPDATE vms SET host_id=? WHERE id=?", (payload["target_host_id"], vm["id"]))
            if action == "restore":
                self._apply_configuration(vm["id"], payload["configuration"])
            self.connection.execute(
                "UPDATE vms SET status=?, updated_at=? WHERE id=?", (new_status, timestamp(now), vm["id"])
            )
            error = "Учебная имитация ошибки запуска." if failed else None
            self.connection.execute(
                "UPDATE tasks SET status=?, finished_at=?, error=? WHERE id=?",
                ("Failed" if failed else "Completed", timestamp(now), error, job["id"]),
            )
            self._event(
                "error" if failed else "success",
                f"{vm['name']}: {action} — {'ошибка' if failed else 'завершено'}.", vm["id"],
            )

    def authenticate(self, token):
        if not token:
            raise ApiError(401, "authentication_required", "Войдите в учебный стенд.")
        with self.transaction():
            row = self.connection.execute("SELECT * FROM sessions WHERE token=?", (token,)).fetchone()
            if row is None or row["expires_epoch"] <= time.time():
                raise ApiError(401, "invalid_session", "Сессия недействительна. Войдите снова.")
            return {"username": row["username"], "role": self.ACCOUNTS[row["username"]]["role"]}

    def login(self, data):
        if not isinstance(data, dict) or set(data) != {"username", "password"}:
            raise ApiError(422, "validation_error", "Укажите имя пользователя и пароль.")
        username, password = data.get("username"), data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            raise ApiError(422, "validation_error", "Имя пользователя и пароль должны быть строками.")
        account = self.ACCOUNTS.get(username)
        expected = account["password"] if account else "invalid-placeholder"
        matches = secrets.compare_digest(password.encode("utf-8"), expected.encode("utf-8"))
        if account is None or not matches:
            raise ApiError(401, "invalid_credentials", "Неверное имя пользователя или пароль.")
        token = secrets.token_urlsafe(32)
        with self.transaction():
            self.connection.execute("DELETE FROM sessions WHERE expires_epoch<=?", (time.time(),))
            self.connection.execute("INSERT INTO sessions VALUES (?, ?, ?)", (token, username, time.time() + 8 * 3600))
        return {"token": token, "user": {"username": username, "role": account["role"]}}

    def logout(self, token):
        with self.transaction():
            self.connection.execute("DELETE FROM sessions WHERE token=?", (token,))

    def list_hosts(self):
        with self.transaction():
            items = []
            for row in self.connection.execute("SELECT * FROM hosts ORDER BY id").fetchall():
                host = dict(row)
                host["cpu_used"], host["memory_mb_used"] = self._usage(host["id"])
                items.append(host)
            return {"items": items, "total": len(items)}

    def list_disks(self):
        with self.transaction():
            rows = self.connection.execute("SELECT id, name, disk_gb FROM vms ORDER BY created_at, rowid")
            items = [
                {
                    "id": f"disk-{vm['id']}", "name": f"{vm['name']}_Disk1",
                    "vm_id": vm["id"], "vm_name": vm["name"], "size_gb": vm["disk_gb"],
                    "storage_domain": "data-01", "status": "OK", "interface": "VirtIO-SCSI",
                }
                for vm in rows
            ]
            return {"items": items, "total": len(items)}

    def list_vms(self, search="", status=""):
        if status and status not in self.STATES:
            raise ApiError(422, "validation_error", "Неизвестный статус ВМ.", {"status": "Выберите существующий статус."})
        with self.transaction():
            ids = self.connection.execute("SELECT id FROM vms ORDER BY created_at, rowid").fetchall()
            items = [self._vm(row["id"]) for row in ids]
            items = [vm for vm in items if search.casefold() in vm["name"].casefold() and (not status or vm["status"] == status)]
            return {"items": items, "total": len(items)}

    def get_vm(self, vm_id):
        with self.transaction():
            return self._vm(vm_id)

    def _insert_vm(self, data):
        self._host(data["host_id"])
        self._unique_name(data["name"])
        vm_id = "vm-" + uuid.uuid4().hex[:16]
        self.connection.execute(
            "INSERT INTO vms (id, name, name_key, cpu, memory_mb, disk_gb, host_id, status, description, "
            "os_type, vnic_profile, boot_device, created_at, updated_at) VALUES "
            "(:id, :name, :name_key, :cpu, :memory_mb, :disk_gb, :host_id, 'Down', :description, "
            ":os_type, :vnic_profile, :boot_device, :now, :now)",
            {**data, "id": vm_id, "name_key": data["name"].casefold(), "now": timestamp()},
        )
        return self._vm(vm_id)

    def create_vm(self, data):
        data = validate_fields(data)
        with self.transaction():
            vm = self._insert_vm(data)
            self._event("info", f"Создана ВМ {vm['name']}.", vm["id"])
            return vm

    def clone_vm(self, vm_id, data):
        if not isinstance(data, dict) or set(data) != {"name"}:
            raise ApiError(422, "validation_error", "Укажите только имя новой виртуальной машины.")
        name = validate_fields(data, partial=True)["name"]
        with self.transaction():
            source = self._vm(vm_id)
            self._require_no_preview(source)
            self._require_state(source, "Down", "Up")
            clone = self._insert_vm({**configuration(source), "host_id": source["host_id"], "name": name})
            self._event("info", f"Создана ВМ {name} из ВМ {source['name']}.", clone["id"])
            return clone

    def update_vm(self, vm_id, data):
        data = validate_fields(data, partial=True)
        with self.transaction():
            vm = self._vm(vm_id)
            self._require_no_preview(vm)
            self._require_state(vm, "Down")
            if "name" in data:
                self._unique_name(data["name"], vm_id)
                data["name_key"] = data["name"].casefold()
            data["updated_at"] = timestamp()
            assignments = ", ".join(f"{field}=?" for field in data)
            self.connection.execute(f"UPDATE vms SET {assignments} WHERE id=?", (*data.values(), vm_id))
            self._event("info", f"Изменена конфигурация ВМ {vm['name']}.", vm_id)
            return self._vm(vm_id)

    def delete_vm(self, vm_id):
        with self.transaction():
            vm = self._vm(vm_id)
            self._require_no_preview(vm)
            self._require_state(vm, "Down")
            self.connection.execute("DELETE FROM vms WHERE id=?", (vm_id,))
            self._event("info", f"Удалена ВМ {vm['name']} и её учебные снимки.", vm_id)

    def _begin_task(self, vm, action, transition, payload):
        task_id, now = "task-" + uuid.uuid4().hex[:16], time.time()
        payload = {**payload, "previous_status": vm["status"]}
        self.connection.execute(
            "INSERT INTO tasks VALUES (?, ?, ?, ?, 'Running', ?, ?, ?, NULL, NULL, ?)",
            (task_id, vm["id"], vm["name"], action, timestamp(now), now, now + self.operation_delay, json.dumps(payload, ensure_ascii=False)),
        )
        self.connection.execute("UPDATE vms SET status=?, updated_at=? WHERE id=?", (transition, timestamp(now), vm["id"]))
        reason = f" Причина: {payload['reason']}" if payload.get("reason") else ""
        self._event("info", f"{vm['name']}: начата операция {action}.{reason}", vm["id"])
        return {"task": self._task(task_id), "vm": self._vm(vm["id"])}

    def action(self, vm_id, action, data):
        if not isinstance(data, dict):
            raise ApiError(422, "validation_error", "Ожидается JSON-объект.")
        allowed = {
            "start": {"simulate_failure"}, "migrate": {"target_host_id"},
            "stop": {"reason"}, "reboot": {"reason"}, "poweroff": {"reason"},
        }.get(action, set())
        if data.keys() - allowed:
            raise ApiError(422, "validation_error", "Неизвестные параметры операции.")
        reason = data.get("reason", "")
        if not isinstance(reason, str) or len(reason.strip()) > 200:
            raise ApiError(422, "validation_error", "Причина должна быть строкой не длиннее 200 символов.")
        with self.transaction():
            vm = self._vm(vm_id)
            if action == "start":
                self._require_state(vm, "Down", "Suspended")
                failure = data.get("simulate_failure", False)
                if type(failure) is not bool:
                    raise ApiError(422, "validation_error", "simulate_failure должен быть логическим значением.")
                self._available(vm["host_id"], vm["cpu"], vm["memory_mb"])
                return self._begin_task(vm, action, "Starting", {"simulate_failure": failure})
            if action == "suspend":
                self._require_state(vm, "Up")
                return self._begin_task(vm, action, "Suspending", {})
            if action in ("stop", "poweroff", "reboot"):
                if action == "poweroff":
                    self._require_state(vm, "Up", "Suspended")
                else:
                    self._require_state(vm, "Up")
                transition = "Rebooting" if action == "reboot" else "Stopping"
                return self._begin_task(vm, action, transition, {"reason": reason.strip()})
            if action == "migrate":
                self._require_no_preview(vm)
                self._require_state(vm, "Up")
                target = data.get("target_host_id")
                if not isinstance(target, str) or not target:
                    raise ApiError(422, "validation_error", "Укажите target_host_id.")
                if target == vm["host_id"]:
                    raise ApiError(409, "same_host", "Выберите другой хост для миграции.")
                self._available(target, vm["cpu"], vm["memory_mb"])
                return self._begin_task(vm, action, "Migrating", {"target_host_id": target, "cpu": vm["cpu"], "memory_mb": vm["memory_mb"]})
            raise ApiError(404, "not_found", "Операция не найдена.")

    def list_snapshots(self, vm_id):
        with self.transaction():
            self._vm(vm_id)
            ids = self.connection.execute("SELECT id FROM snapshots WHERE vm_id=? ORDER BY created_at DESC, rowid DESC", (vm_id,)).fetchall()
            items = [self._snapshot(vm_id, row["id"]) for row in ids]
            return {"items": items, "total": len(items)}

    def create_snapshot(self, vm_id, data):
        if not isinstance(data, dict) or set(data) != {"name"} or not isinstance(data["name"], str) or not 1 <= len(data["name"].strip()) <= 60:
            raise ApiError(422, "validation_error", "Укажите имя снимка длиной от 1 до 60 символов.")
        name = data["name"].strip()
        with self.transaction():
            vm = self._vm(vm_id)
            self._require_no_preview(vm)
            self._require_state(vm, "Down")
            if self.connection.execute("SELECT 1 FROM snapshots WHERE vm_id=? AND name_key=?", (vm_id, name.casefold())).fetchone():
                raise ApiError(409, "duplicate_name", "Снимок с таким именем уже существует.")
            config = configuration(vm)
            snapshot_id = "snap-" + uuid.uuid4().hex[:16]
            self.connection.execute("INSERT INTO snapshots VALUES (?, ?, ?, ?, ?, ?)", (snapshot_id, vm_id, name, name.casefold(), timestamp(), json.dumps(config, ensure_ascii=False)))
            self._event("info", f"{vm['name']}: создан снимок конфигурации {name}.", vm_id)
            return self._snapshot(vm_id, snapshot_id)

    def restore_snapshot(self, vm_id, snapshot_id, data):
        if data != {}:
            raise ApiError(422, "validation_error", "Ожидается пустой JSON-объект.")
        with self.transaction():
            vm = self._vm(vm_id)
            self._require_no_preview(vm)
            self._require_state(vm, "Down")
            snapshot = self._snapshot(vm_id, snapshot_id)
            return self._begin_task(vm, "restore", "Restoring", {"configuration": snapshot["configuration"], "snapshot_id": snapshot_id})

    def snapshot_preview(self, vm_id, snapshot_id, action, data):
        if data != {}:
            raise ApiError(422, "validation_error", "Ожидается пустой JSON-объект.")
        with self.transaction():
            vm = self._vm(vm_id)
            self._require_state(vm, "Down")
            snapshot = self._snapshot(vm_id, snapshot_id)
            if action == "preview":
                self._require_no_preview(vm)
                self.connection.execute(
                    "INSERT INTO snapshot_previews (vm_id, snapshot_id, original_configuration) "
                    "VALUES (?, ?, ?)",
                    (vm_id, snapshot_id, json.dumps(configuration(vm), ensure_ascii=False)),
                )
                self._apply_configuration(vm_id, snapshot["configuration"])
                message = "начат предварительный просмотр снимка"
            elif action in ("commit", "undo"):
                if vm["preview_snapshot_id"] != snapshot_id:
                    raise ApiError(409, "preview_mismatch", "Этот снимок не открыт для просмотра.")
                if action == "undo":
                    row = self.connection.execute(
                        "SELECT original_configuration FROM snapshot_previews WHERE vm_id=?", (vm_id,)
                    ).fetchone()
                    self._apply_configuration(vm_id, json.loads(row["original_configuration"]))
                    message = "отменён просмотр снимка"
                else:
                    message = "подтверждено восстановление снимка"
                self.connection.execute("DELETE FROM snapshot_previews WHERE vm_id=?", (vm_id,))
            else:
                raise ApiError(404, "not_found", "Операция не найдена.")
            self.connection.execute("UPDATE vms SET updated_at=? WHERE id=?", (timestamp(), vm_id))
            self._event("info", f"{vm['name']}: {message} {snapshot['name']}.", vm_id)
            return self._vm(vm_id)

    def delete_snapshot(self, vm_id, snapshot_id):
        with self.transaction():
            vm = self._vm(vm_id)
            self._require_no_preview(vm)
            self._require_state(vm, "Down")
            snapshot = self._snapshot(vm_id, snapshot_id)
            self.connection.execute("DELETE FROM snapshots WHERE id=?", (snapshot_id,))
            self._event("info", f"{vm['name']}: удалён снимок {snapshot['name']}.", vm_id)

    def list_tasks(self):
        with self.transaction():
            ids = self.connection.execute("SELECT id FROM tasks ORDER BY started_epoch DESC, rowid DESC").fetchall()
            items = [self._task(row["id"]) for row in ids]
            return {"items": items, "total": len(items)}

    def get_task(self, task_id):
        with self.transaction():
            return self._task(task_id)

    def list_events(self, limit=50):
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ApiError(422, "validation_error", "limit должен быть целым числом от 1 до 500.")
        with self.transaction():
            items = [dict(row) for row in self.connection.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
            return {"items": items, "total": len(items)}

from time import monotonic, sleep
from typing import NamedTuple

import requests


class Vm(NamedTuple):
    id: str
    name: str


class LabApi:
    """HTTP-клиент для подготовки данных на текущем тестовом стенде."""

    def __init__(self, app_url: str, session: requests.Session) -> None:
        self.url = f"{app_url}api"
        self.session = session

    def login(self, username: str, password: str) -> None:
        response = self.session.post(
            f"{self.url}/auth/login",
            json={"username": username, "password": password},
            timeout=3,
        )
        response.raise_for_status()
        assert response.json()["user"]["username"] == username

    def create_vm(self, name: str, *, host_id: str = "host-2", cpu: int = 2) -> Vm:
        response = self.session.post(
            f"{self.url}/vms",
            json={
                "name": name,
                "host_id": host_id,
                "cpu": cpu,
                "memory_mb": 2048,
                "disk_gb": 20,
                "os_type": "astra_linux",
                "vnic_profile": "production",
                "boot_device": "cdrom",
            },
            timeout=3,
        )
        assert response.status_code == 201, response.text
        vm = response.json()
        assert vm["status"] == "Down"
        assert vm["name"] == name
        return Vm(vm["id"], name)

    def create_snapshot(self, vm_id: str, name: str) -> None:
        response = self.session.post(
            f"{self.url}/vms/{vm_id}/snapshots", json={"name": name}, timeout=3
        )
        assert response.status_code == 201, response.text

    def start_vm(self, vm_id: str) -> requests.Response:
        return self.session.post(
            f"{self.url}/vms/{vm_id}/actions/start", json={}, timeout=3
        )

    def start_and_wait(self, vm: Vm) -> None:
        """Дожидается результата именно той задачи, которую создала фикстура."""
        response = self.start_vm(vm.id)
        assert response.status_code == 202, response.text
        task = response.json()["task"]
        deadline = monotonic() + 10
        while task["status"] == "Running":
            if monotonic() >= deadline:
                raise TimeoutError(f"ВМ {vm.name} не успела запуститься. Задача {task}")
            sleep(0.1)
            response = self.session.get(f"{self.url}/tasks/{task['id']}", timeout=3)
            response.raise_for_status()
            task = response.json()
        assert task["status"] == "Completed", task
        assert self.vm_status(vm.id) == "Up"

    def vm_status(self, vm_id: str) -> str:
        response = self.session.get(f"{self.url}/vms/{vm_id}", timeout=3)
        response.raise_for_status()
        return response.json()["status"]

    def task_ids(self, vm_id: str) -> set[str]:
        response = self.session.get(f"{self.url}/tasks", timeout=3)
        response.raise_for_status()
        return {
            task["id"] for task in response.json()["items"] if task["vm_id"] == vm_id
        }

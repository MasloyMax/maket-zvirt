import re

from playwright.sync_api import Locator, Page


class InventoryLocators:
    """Навигация по порталу и строки таблиц инфраструктуры."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.menu = page.get_by_role("button", name="Меню разделов", exact=True)
        self.nav = page.get_by_role("navigation", name="Основная навигация")
        self.hosts = page.get_by_role("table", name="Хосты", exact=True)
        self.disks = page.get_by_role("table", name="Диски", exact=True)
        self.profiles = page.get_by_role("table", name="Профили vNIC", exact=True)
        self.tasks = page.get_by_role("table", name="Задачи", exact=True)
        self.events = page.get_by_role("table", name="События", exact=True)

    def group(self, title: str) -> Locator:
        return self.nav.get_by_role("button", name=title, exact=True)

    def section(self, title: str) -> Locator:
        return self.nav.get_by_role("link", name=title, exact=True)

    def heading(self, title: str) -> Locator:
        return self.page.get_by_role("heading", name=title, exact=True, level=1)

    def host_row(self, host_name: str) -> Locator:
        host = self.page.get_by_role("cell", name=host_name, exact=True)
        return self.hosts.get_by_role("row").filter(has=host)

    def host_usage(self, host_name: str, usage: str) -> Locator:
        return self.host_row(host_name).get_by_text(usage, exact=True)

    def host_vms(self, host_name: str) -> Locator:
        row = self.host_row(host_name)
        return row.get_by_role("button", name=re.compile(r"^\d+ ВМ$"))

    def vm_link(self, vm_name: str) -> Locator:
        return self.page.get_by_role("button", name=f"Подробнее {vm_name}", exact=True)

    def disk_rows(self, vm_name: str) -> Locator:
        return self.disks.get_by_role("row").filter(has=self.vm_link(vm_name))

    def disk_by_name(self, vm_name: str) -> Locator:
        return self.disks.get_by_role("cell", name=f"{vm_name}_Disk1", exact=True)

    def disk_value(self, vm_name: str, value: str) -> Locator:
        return self.disk_rows(vm_name).get_by_text(value, exact=True)

    def profile_row(self, profile: str) -> Locator:
        name = self.page.get_by_role("cell", name=profile, exact=True)
        return self.profiles.get_by_role("row").filter(has=name)

    def profile_vm(self, profile: str, vm_name: str) -> Locator:
        return self.profile_row(profile).locator(self.vm_link(vm_name))

    def task_rows(
        self, vm_name: str, operation: str | None, status: str | None = None
    ) -> Locator:
        rows = self.tasks.get_by_role("row").filter(
            has=self.page.get_by_text(vm_name, exact=True)
        )
        if operation is not None:
            rows = rows.filter(has=self.page.get_by_text(operation, exact=True))
        if status is not None:
            rows = rows.filter(has=self.page.get_by_text(status, exact=True))
        return rows

    def event_rows(
        self, vm_name: str, message: str, level: str | None = None
    ) -> Locator:
        # После удаления ВМ в журнале остаётся её имя в тексте события.
        text = self.page.locator(".event-text").filter(has_text=message)
        name = re.compile(rf"(?<![\w.-]){re.escape(vm_name)}(?=[:\s]|\.$|$)")
        rows = self.events.get_by_role("row").filter(has=text.filter(has_text=name))
        if level is not None:
            level_cell = self.page.get_by_role("cell", name=level, exact=True)
            rows = rows.filter(has=level_cell)
        return rows

    def task_progress(self, row: Locator) -> Locator:
        return row.get_by_role("progressbar")

    def task_result(self, vm_name: str, operation: str) -> Locator:
        return self.task_rows(vm_name, operation).first.get_by_role(
            "cell", name=re.compile(r"^(Completed|Failed)$")
        )

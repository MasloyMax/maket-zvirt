from playwright.sync_api import expect

from pages.inventory.locators import InventoryLocators


class InventoryExpect:
    """Проверки ресурсов, состояния задач и журнала событий."""

    def __init__(self, ui: InventoryLocators) -> None:
        self.ui = ui

    def check_host_usage(self, host_name: str, cpu: int, memory_gb: int) -> None:
        expect(self.ui.host_usage(host_name, f"{cpu} / 16")).to_be_visible()
        expect(self.ui.host_usage(host_name, f"{memory_gb} ГБ / 32 ГБ")).to_be_visible()

    def check_disk(self, vm_name: str, size_gb: int) -> None:
        disks = self.ui.disk_rows(vm_name)
        expect(disks).to_have_count(1)
        expect(self.ui.disk_value(vm_name, f"{vm_name}_Disk1")).to_be_visible()
        expect(self.ui.disk_value(vm_name, f"{size_gb} ГБ")).to_be_visible()

    def check_disk_absent(self, vm_name: str) -> None:
        expect(self.ui.disks).to_be_visible()
        expect(self.ui.disk_by_name(vm_name)).to_have_count(0)
        expect(self.ui.disk_rows(vm_name)).to_have_count(0)

    def check_profile_vm(self, profile: str, vm_name: str, *, visible: bool) -> None:
        expect(self.ui.profile_row(profile)).to_be_visible()
        expect(self.ui.profile_vm(profile, vm_name)).to_be_visible(visible=visible)

    def check_task(
        self,
        vm_name: str,
        operation: str,
        status: str = "Completed",
        *,
        error: str | None = None,
    ) -> None:
        # При повторном запуске у ВМ могут быть задачи с разными итогами.
        self.check_task_count(vm_name, operation, 0, status="Running")
        row = self.ui.task_rows(vm_name, operation, status).first
        expect(row).to_be_visible(timeout=10_000)
        expect(self.ui.task_progress(row)).to_have_attribute("value", "100")
        if error is not None:
            expect(row).to_contain_text(error)

    def check_task_count(
        self,
        vm_name: str,
        operation: str | None,
        count: int,
        *,
        status: str | None = None,
    ) -> None:
        expect(self.ui.tasks).to_be_visible()
        rows = self.ui.task_rows(vm_name, operation, status)
        expect(rows).to_have_count(count, timeout=10_000)

    def check_event(
        self, vm_name: str, message: str, *, level: str | None = None
    ) -> None:
        rows = self.ui.event_rows(vm_name, message, level)
        expect(rows.first).to_be_visible(timeout=10_000)

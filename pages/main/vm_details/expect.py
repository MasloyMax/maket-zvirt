from playwright.sync_api import expect

from pages.main.vm_details.locators import VmDetailsLocators


class VmDetailsExpect:
    """Проверки состояния, конфигурации и снимков открытой ВМ."""

    def __init__(self, ui: VmDetailsLocators) -> None:
        self.ui = ui

    def is_visible(self, name: str) -> None:
        expect(self.ui.dialog).to_be_visible()
        expect(self.ui.dialog).to_have_accessible_name(name)

    def is_hidden(self) -> None:
        expect(self.ui.dialog).to_be_hidden()

    def check_status(self, status: str) -> None:
        expect(self.ui.status).to_have_text(status, timeout=10_000)

    def check_event(self, message: str) -> None:
        expect(self.ui.events).to_contain_text(message, timeout=10_000)

    def check_id(self, vm_id: str) -> None:
        expect(self.ui.vm_id).to_have_text(vm_id)

    def check_other_id(self, original_id: str) -> None:
        expect(self.ui.vm_id).to_be_visible()
        expect(self.ui.vm_id).not_to_have_text("")
        expect(self.ui.vm_id).not_to_have_text(original_id)

    def check_field(self, label: str, value: str) -> None:
        expect(self.ui.field(label)).to_have_text(value)

    def check_host(self, host: str) -> None:
        expect(self.ui.field("Хост")).to_have_text(host, timeout=10_000)

    def check_cpu(self, cpu: int) -> None:
        self.check_field("Процессоры", f"{cpu} vCPU")

    def check_disk(self, disk_name: str, size_gb: int) -> None:
        expect(self.ui.disk_cells).to_have_text(
            [disk_name, f"{size_gb} ГБ", "data-01", "VirtIO-SCSI", "OK"]
        )

    def check_network(self, profile: str) -> None:
        expect(self.ui.network_cells).to_have_text(
            ["nic1", profile, "VirtIO"]
        )

    def check_snapshot(self, name: str) -> None:
        expect(self.ui.snapshot_row(name)).to_be_visible()

    def check_no_snapshots(self) -> None:
        expect(self.ui.no_snapshots).to_be_visible()

    def check_preview(self, name: str) -> None:
        expect(self.ui.preview).to_be_visible()
        expect(self.ui.preview).to_contain_text(f"Предпросмотр снимка «{name}»")

    def check_preview_closed(self) -> None:
        expect(self.ui.preview).to_be_hidden()

    def check_button_enabled(self, label: str, *, enabled: bool) -> None:
        button = self.ui.button(label)
        expect(button).to_be_visible()
        expect(button).to_be_enabled(enabled=enabled)

    def check_read_only(self) -> None:
        expect(self.ui.read_only).to_be_visible()
        expect(self.ui.commands).to_have_count(0)
        expect(self.ui.button("Создать снимок")).to_have_count(0)
        expect(self.ui.snapshot_commands).to_have_count(0)

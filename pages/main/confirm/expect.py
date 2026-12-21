from playwright.sync_api import Response, expect

from pages.main.confirm.locators import ConfirmLocators


class ConfirmExpect:
    """Проверки параметров, предупреждений и отказов операции."""

    def __init__(self, ui: ConfirmLocators) -> None:
        self.ui = ui

    def is_hidden(self) -> None:
        expect(self.ui.dialog).to_be_hidden()

    def check_vm(self, name: str) -> None:
        expect(self.ui.dialog).to_be_visible()
        expect(self.ui.vm_name).to_have_text(name)

    def check_target(self, host_name: str, free_cpu: int) -> None:
        expect(self.ui.host_option(host_name)).to_contain_text(
            f"{host_name} · свободно {free_cpu} vCPU"
        )

    def check_no_target(self, host_name: str) -> None:
        expect(self.ui.target).to_be_visible()
        expect(self.ui.host_option(host_name)).to_have_count(0)

    def check_warning(self, message: str) -> None:
        expect(self.ui.warning).to_be_visible()
        expect(self.ui.warning).to_contain_text(message)

    def check_error(self, message: str) -> None:
        expect(self.ui.dialog).to_be_visible()
        expect(self.ui.error).to_be_visible()
        expect(self.ui.error).to_contain_text(message)

    def check_capacity_conflict(self, response: Response) -> None:
        assert response.status == 409, response.text()
        assert response.json()["error"]["code"] == "capacity_conflict"

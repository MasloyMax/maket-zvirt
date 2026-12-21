from playwright.sync_api import Response

from pages.main.confirm.locators import ConfirmLocators


class ConfirmActions:
    """Ввод параметров и подтверждение операции."""

    def __init__(self, ui: ConfirmLocators) -> None:
        self.ui = ui

    def fill_reason(self, reason: str) -> None:
        self.ui.reason.fill(reason)

    def fill_clone_name(self, name: str) -> None:
        self.ui.clone_name.fill(name)

    def select_target(self, host_name: str) -> None:
        option = self.ui.host_option(host_name)
        self.ui.target.select_option(label=option.inner_text())

    def submit_click(self) -> None:
        self.ui.submit_button.click()
        self.ui.dialog.wait_for(state="hidden")

    def submit_migration(self) -> Response:
        # При отказе форма остаётся открытой до нажатия «Отмена».
        with self.ui.page.expect_response("**/api/vms/*/actions/migrate") as response:
            self.ui.submit_button.click()
        return response.value

    def cancel(self) -> None:
        self.ui.cancel_button.click()

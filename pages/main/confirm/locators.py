from playwright.sync_api import Locator, Page


class ConfirmLocators:
    """Диалоги подтверждения действий над выбранной ВМ."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.dialog = page.get_by_role("dialog").filter(
            has=page.locator("form.modal-form")
        )
        self.submit_button = self.dialog.locator('button[type="submit"]')
        self.cancel_button = self.dialog.get_by_role("button", name="Отмена")
        self.target = self.dialog.get_by_label("Целевой хост")
        self.reason = self.dialog.get_by_label("Причина")
        self.clone_name = self.dialog.get_by_label("Имя новой ВМ")
        self.warning = self.dialog.locator(".modal-warning")
        self.error = self.dialog.get_by_role("alert")
        self.vm_name = self.dialog.locator(".modal-body strong").first

    def host_option(self, host_name: str) -> Locator:
        return self.target.get_by_role("option", name=host_name)

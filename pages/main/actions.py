from playwright.sync_api import Response

from pages.main.locators import MainLocators


class MainActions:
    """Действия в списке виртуальных машин."""

    def __init__(self, ui: MainLocators) -> None:
        self.ui = ui

    def search_vm(self, name: str) -> None:
        self.ui.vm_search.fill(name)

    def read_vm_names(self) -> list[str]:
        self.wait_for_list()
        return self.ui.vm_names.all_inner_texts()

    def open_create_vm(self) -> None:
        self.ui.create_vm_btn.click()

    def wait_for_list(self) -> None:
        # Обновление доступно после загрузки ВМ и хостов.
        self.ui.refresh_button.wait_for()

    def wait_for_vm_status(self, name: str, status: str) -> None:
        self.ui.vm_status(name).filter(has_text=status).wait_for(timeout=10_000)

    def reload(self) -> None:
        self.ui.page.reload()

    def logout(self) -> None:
        self.ui.logout_button.click()
        self.ui.logout_button.wait_for(state="hidden")

    def reopen_vm_list(self, app_url: str) -> Response:
        # Смена одного только фрагмента URL не перезапускает проверку сеанса.
        self.ui.page.goto(f"{app_url}#vms")
        with self.ui.page.expect_response("**/api/auth/me") as response:
            self.reload()
        return response.value

    def open_vm(self, name: str) -> None:
        self.ui.vm_link(name).click()

    def select_vm(self, name: str) -> None:
        self.ui.vm_radio(name).click()

    def click_command(self, label: str) -> None:
        self.ui.command(label).click()

    def open_context_menu(self, name: str) -> None:
        self.ui.vm_row(name).click(button="right")

    def click_menu_item(self, label: str) -> None:
        self.ui.menu_item(label).click()

    def reset_search(self) -> None:
        self.ui.reset_button.click()

    def select_page_size(self, size: int) -> None:
        self.ui.page_size.select_option(str(size))

    def sort_by_name(self) -> None:
        self.ui.sort_name_button.click()

    def previous_page(self) -> None:
        self.ui.previous_button.click()

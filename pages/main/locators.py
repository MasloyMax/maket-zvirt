from playwright.sync_api import Locator, Page


class MainLocators:
    """Шапка и список виртуальных машин."""

    def __init__(self, page: Page) -> None:
        self.page = page
        header = page.get_by_role("banner")
        self.username = header.locator("#user-name")
        self.role = header.locator("#user-role")
        self.vm_search = page.get_by_role("searchbox", name="Поиск ВМ")
        self.vm_rows = page.get_by_test_id("vm-row")
        self.vm_names = self.vm_rows.locator(".vm-name button")
        self.refresh_button = page.get_by_role(
            "button", name="Обновить", exact=True, disabled=False
        )
        self.create_vm_btn = page.get_by_role("button", name="Создать ВМ", exact=True)
        self.logout_button = header.get_by_role("button", name="Выйти")
        self.toolbar = page.locator("#vm-commands")
        self.context_menu = page.locator("#vm-menu")
        self.selection = page.locator("#vm-summary-strip .selection-title")
        self.reset_button = page.get_by_role("button", name="Сбросить", exact=True)
        self.empty_result = page.get_by_text("Ничего не найдено", exact=True)
        self.page_size = page.get_by_label("Строк на странице")
        self.page_index = page.locator("#page-index")
        self.previous_button = page.get_by_role("button", name="Предыдущая страница")
        self.name_column = page.get_by_role("columnheader", name="Имя", exact=True)
        self.sort_name_button = self.name_column.get_by_role("button")
        self.visible_rows = self.vm_rows.filter(visible=True)

    def vm_radio(self, name: str) -> Locator:
        return self.vm_row(name).get_by_role("radio")

    def command(self, label: str) -> Locator:
        return self.toolbar.get_by_role("button", name=label, exact=True)

    def menu_item(self, label: str) -> Locator:
        return self.context_menu.get_by_role("button", name=label, exact=True)

    def vm_link(self, name: str) -> Locator:
        return self.page.get_by_role("button", name=f"Подробнее {name}", exact=True)

    def vm_row(self, name: str) -> Locator:
        return self.vm_rows.filter(has=self.vm_link(name))

    def vm_status(self, name: str) -> Locator:
        return self.vm_row(name).get_by_test_id("vm-status")

    def start_button(self, name: str) -> Locator:
        return self.vm_row(name).get_by_role(
            "button", name=f"Запустить {name}", exact=True
        )

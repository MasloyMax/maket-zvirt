from playwright.sync_api import expect

from pages.main.locators import MainLocators


class MainExpect:
    """Проверки главной страницы."""

    def __init__(self, ui: MainLocators) -> None:
        self.ui = ui

    def expect_title(self) -> None:
        expect(self.ui.page).to_have_title("Виртуальные машины — Maket zVirt")

    def check_header(self, username: str, role: str) -> None:
        expect(self.ui.username).to_be_visible()
        expect(self.ui.username).to_have_text(username)
        expect(self.ui.role).to_be_visible()
        expect(self.ui.role).to_have_text(role)

    def check_vm_count(self, count: int) -> None:
        expect(self.ui.vm_rows).to_have_count(count)

    def check_vm_name(self, name: str) -> None:
        # В отличие от доступного имени кнопки атрибут сохраняет крайние пробелы.
        expect(self.ui.vm_row(name)).to_have_attribute("data-vm-name", name)

    def check_vm_absent(self, name: str) -> None:
        expect(self.ui.vm_search).to_be_visible()
        expect(self.ui.vm_row(name)).to_have_count(0)

    def check_vm_status(self, vm_name: str, status: str) -> None:
        expect(self.ui.vm_status(vm_name)).to_have_text(status, timeout=10_000)

    def check_start_button(self, vm_name: str, *, visible: bool) -> None:
        expect(self.ui.vm_row(vm_name)).to_be_visible()
        expect(self.ui.start_button(vm_name)).to_be_visible(visible=visible)

    def check_list_hidden(self) -> None:
        expect(self.ui.vm_search).to_be_hidden()
        expect(self.ui.visible_rows).to_have_count(0)

    def check_selected_vm(self, name: str) -> None:
        expect(self.ui.vm_row(name)).to_have_attribute("aria-selected", "true")
        expect(self.ui.selection).to_contain_text(name)

    def check_search(self, query: str) -> None:
        expect(self.ui.vm_search).to_have_value(query)

    def check_empty_result(self) -> None:
        expect(self.ui.empty_result).to_be_visible()
        self.check_vm_count(0)

    def check_page(self, current: int, total: int) -> None:
        expect(self.ui.page_index).to_have_text(f"{current} / {total}")

    def check_name_ascending(self) -> None:
        expect(self.ui.name_column).to_have_attribute("aria-sort", "ascending")

    def check_read_only(self, name: str) -> None:
        expect(self.ui.context_menu).to_be_visible()
        expect(self.ui.context_menu).to_contain_text(name)
        expect(self.ui.create_vm_btn).to_have_count(0)
        for label in ("Сведения", "Снимки"):
            expect(self.ui.menu_item(label)).to_be_enabled()
        for label in ("Запустить", "Изменить", "Удалить", "Клонировать ВМ"):
            expect(self.ui.command(label)).to_have_count(0)
            expect(self.ui.menu_item(label)).to_have_count(0)
        self.check_start_button(name, visible=False)

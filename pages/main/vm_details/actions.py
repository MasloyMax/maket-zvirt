from pages.main.vm_details.locators import VmDetailsLocators


class VmDetailsActions:
    """Действия в карточке ВМ."""

    def __init__(self, ui: VmDetailsLocators) -> None:
        self.ui = ui

    def close(self) -> None:
        self.ui.button("Закрыть").click()

    def open_tab(self, title: str) -> None:
        self.ui.tab(title).click()

    def click_button(self, label: str) -> None:
        self.ui.button(label).click()

    def read_id(self) -> str:
        return self.ui.vm_id.inner_text()

    def fail_start(self) -> None:
        self.ui.training.click()
        self.ui.button("Запустить с учебной ошибкой").click()

    def create_snapshot(self, name: str) -> None:
        self.open_tab("Снимки")
        self.ui.snapshot_name.fill(name)
        self.ui.button("Создать снимок").click()
        self.ui.snapshot_row(name).wait_for()

    def preview_snapshot(self, name: str) -> None:
        self.open_tab("Снимки")
        self.ui.preview_button(name).click()

    def undo_preview(self) -> None:
        self.click_button("Отменить предпросмотр")
        self.ui.preview.wait_for(state="hidden")

    def commit_preview(self) -> None:
        self.click_button("Подтвердить")
        self.ui.preview.wait_for(state="hidden")

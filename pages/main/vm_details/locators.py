from playwright.sync_api import Locator, Page


class VmDetailsLocators:
    """Карточка ВМ и содержимое её вкладок."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.dialog = page.locator('dialog[data-kind="details"]')
        self.status = self.dialog.locator("#detail-status")
        self.vm_id = self.dialog.locator("#detail-id")
        self.fields = self.dialog.locator("#vm-summary dl > div")
        self.disks = self.dialog.get_by_role("table", name="Диски ВМ")
        self.interfaces = self.dialog.get_by_role("table", name="Сетевые интерфейсы ВМ")
        self.disk_cells = self.disks.get_by_role("cell")
        self.network_cells = self.interfaces.get_by_role("cell")
        self.training = self.dialog.get_by_text("Учебный сценарий ошибки", exact=True)
        self.snapshot_name = self.dialog.get_by_label("Имя снимка", exact=True)
        self.snapshots = self.dialog.get_by_role("table", name="Снимки ВМ")
        self.no_snapshots = self.dialog.get_by_text("Снимков пока нет.", exact=True)
        self.preview = self.dialog.locator("#preview-info")
        self.events = self.dialog.get_by_role("table", name="События ВМ")
        self.read_only = self.dialog.get_by_text("Только просмотр", exact=True)
        self.commands = self.dialog.locator("[data-detail-command]")
        self.snapshot_commands = self.dialog.locator("[data-snapshot-action]")

    def tab(self, title: str) -> Locator:
        return self.dialog.get_by_role("tab", name=title, exact=True)

    def button(self, label: str) -> Locator:
        return self.dialog.get_by_role("button", name=label, exact=True)

    def field(self, label: str) -> Locator:
        term = self.page.locator("dt").and_(self.page.get_by_text(label, exact=True))
        return self.fields.filter(has=term).locator("dd")

    def snapshot_row(self, name: str) -> Locator:
        cell = self.page.get_by_role("cell", name=name, exact=True)
        return self.snapshots.get_by_role("row").filter(has=cell)

    def preview_button(self, name: str) -> Locator:
        return self.snapshot_row(name).get_by_role(
            "button", name="Предпросмотр", exact=True
        )

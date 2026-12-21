from pages.inventory.locators import InventoryLocators


class InventoryActions:
    """Переходы по боковой панели и ссылкам в таблицах."""

    def __init__(self, ui: InventoryLocators) -> None:
        self.ui = ui

    def _open_section(self, group: str, title: str) -> None:
        if self.ui.menu.get_attribute("aria-expanded") == "false":
            self.ui.menu.click()
        button = self.ui.group(group)
        if button.get_attribute("aria-expanded") == "false":
            button.click()
        self.ui.section(title).click()
        self.ui.heading(title).wait_for()

    def open_vms(self) -> None:
        self._open_section("Ресурсы", "Виртуальные машины")

    def open_hosts(self) -> None:
        self._open_section("Ресурсы", "Хосты")

    def open_disks(self) -> None:
        self._open_section("Хранилище", "Диски")

    def open_profiles(self) -> None:
        self._open_section("Сеть", "Профили vNIC")

    def open_tasks(self) -> None:
        self._open_section("Мониторинг", "Задачи")

    def read_task_result(self, vm_name: str, operation: str) -> str:
        return self.ui.task_result(vm_name, operation).inner_text(timeout=10_000)

    def open_events(self) -> None:
        self._open_section("Мониторинг", "События")

    def open_host_vms(self, host_name: str) -> None:
        self.ui.host_vms(host_name).click()
        self.ui.heading("Виртуальные машины").wait_for()

    def open_profile_vm(self, profile: str, vm_name: str) -> None:
        self.ui.profile_vm(profile, vm_name).click()

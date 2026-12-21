from playwright.sync_api import Page


class CreateVmLocators:
    """Общие поля создания и редактирования ВМ."""

    def __init__(self, page: Page, *, edit: bool = False) -> None:
        title = "Изменить ВМ" if edit else "Создать ВМ"
        self.dialog = page.get_by_role("dialog", name=title, exact=True)

        self.name_input = self.dialog.get_by_label("Имя ВМ")
        self.cpu_input = self.dialog.get_by_label("vCPU")
        self.memory_input = self.dialog.get_by_label("Память, МБ")
        self.disk_input = self.dialog.get_by_label("Диск, ГБ")
        self.required_fields = {
            "name": self.name_input,
            "cpu": self.cpu_input,
            "memory": self.memory_input,
            "disk": self.disk_input,
        }
        self.description = self.dialog.get_by_label("Описание")
        self.host = self.dialog.get_by_label("Хост", exact=True)
        self.os_type = self.dialog.get_by_label("Операционная система")
        self.network = self.dialog.get_by_label("vNIC-профиль (nic1)")
        self.boot_device = self.dialog.get_by_label("Первое устройство")
        self.error = self.dialog.get_by_role("alert")

        self.submit_button = self.dialog.get_by_role(
            "button", name="Сохранить" if edit else "Создать", exact=True
        )
        self.cancel_button = self.dialog.get_by_role("button", name="Отмена", exact=True)

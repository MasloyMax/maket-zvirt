from pages.main.create_vm.locators import CreateVmLocators


class CreateVmActions:
    """Действия с формой создания ВМ."""

    def __init__(self, ui: CreateVmLocators) -> None:
        self.ui = ui

    def fill_name(self, name: str) -> None:
        self.ui.name_input.fill(name)

    def fill_cpu(self, cpu: str) -> None:
        self.ui.cpu_input.fill(cpu)

    def fill_memory(self, memory_mb: str) -> None:
        self.ui.memory_input.fill(memory_mb)

    def fill_disk(self, disk_gb: str) -> None:
        self.ui.disk_input.fill(disk_gb)

    def fill_required_field(self, field: str, value: str) -> None:
        self.ui.required_fields[field].fill(value)

    def fill_description(self, description: str) -> None:
        self.ui.description.fill(description)

    def select_host(self, name: str) -> None:
        self.ui.host.select_option(label=name)

    def select_os(self, name: str) -> None:
        self.ui.os_type.select_option(label=name)

    def select_network(self, profile: str) -> None:
        self.ui.network.select_option(value=profile)

    def select_boot(self, device: str) -> None:
        self.ui.boot_device.select_option(value=device)

    def submit_click(self) -> None:
        self.ui.submit_button.click()

    def cancel(self) -> None:
        self.ui.cancel_button.click()
        self.ui.dialog.wait_for(state="hidden")

    def read_error(self) -> str:
        return self.ui.error.inner_text()

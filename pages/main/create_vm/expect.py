from playwright.sync_api import expect

from pages.main.create_vm.locators import CreateVmLocators


class CreateVmExpect:
    """Проверки диалога создания ВМ."""

    def __init__(self, ui: CreateVmLocators) -> None:
        self.ui = ui

    def is_visible(self) -> None:
        expect(self.ui.dialog).to_be_visible()

    def is_hidden(self) -> None:
        expect(self.ui.dialog).to_be_hidden()

    def check_invalid_field(self, field: str, reason: str) -> None:
        """Проверяем причину отказа независимо от языка браузера."""
        control = self.ui.required_fields[field]
        expect(control).to_be_focused()
        assert control.evaluate(
            "(input, key) => input.matches(':user-invalid') && input.validity[key]",
            reason,
        ), reason

    def check_error(self, message: str) -> None:
        expect(self.ui.error).to_be_visible()
        expect(self.ui.error).to_contain_text(message)

    def check_values(self, name: str, cpu: str, description: str) -> None:
        expect(self.ui.name_input).to_have_value(name)
        expect(self.ui.cpu_input).to_have_value(cpu)
        expect(self.ui.description).to_have_value(description)

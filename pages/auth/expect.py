from playwright.sync_api import Response, expect

from pages.auth.locators import AuthLocators


class AuthExpect:
    """Проверки ошибок браузера и приложения на форме входа."""

    def __init__(self, ui: AuthLocators) -> None:
        self.ui = ui

    def check_password_required(self) -> None:
        password = self.ui.password_input
        expect(password).to_be_focused()
        assert password.evaluate("input => input.validity.valueMissing")
        assert password.evaluate("input => input.matches(':user-invalid')")

    def check_login_error(self, message: str) -> None:
        expect(self.ui.login_error).to_be_visible()
        expect(self.ui.login_error).to_have_text(message)

    def check_form_visible(self) -> None:
        expect(self.ui.username_input).to_be_visible()
        expect(self.ui.password_input).to_be_visible()
        expect(self.ui.submit_button).to_be_enabled()

    def check_session_closed(self, response: Response) -> None:
        assert response.status == 401, response.status
        expect(self.ui.submit_button).to_be_visible()

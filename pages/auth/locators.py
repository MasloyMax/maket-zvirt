from playwright.sync_api import Page


class AuthLocators:
    """Элементы формы входа."""

    def __init__(self, page: Page) -> None:
        self.username_input = page.get_by_label("Имя пользователя")
        self.password_input = page.get_by_label("Пароль")
        self.submit_button = page.get_by_role("button", name="Войти", exact=True)
        self.login_error = page.locator("#login-error")

from pages.auth.locators import AuthLocators


class AuthActions:
    """Действия с формой входа."""

    def __init__(self, ui: AuthLocators) -> None:
        self.ui = ui

    def fill_username(self, username: str) -> None:
        self.ui.username_input.fill(username)

    def fill_password(self, password: str) -> None:
        self.ui.password_input.fill(password)

    def submit_click(self) -> None:
        self.ui.submit_button.click()

    def login(self, username: str, password: str) -> None:
        self.fill_username(username)
        self.fill_password(password)
        self.submit_click()

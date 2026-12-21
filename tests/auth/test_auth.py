import pytest

from pages.app import OpenPage

pytestmark = pytest.mark.ui


@pytest.mark.parametrize(
    "username, password, role",
    [
        ("admin", "admin123", "Администратор"),
        ("viewer", "viewer123", "Наблюдатель"),
    ],
    ids=["admin", "viewer"],
)
def test_login(open_page: OpenPage, username: str, password: str, role: str) -> None:
    auth, main = open_page()
    auth.actions.login(username, password)

    main.check.expect_title()
    main.check.check_header(username, role)


@pytest.mark.parametrize("username", ["admin", "viewer"])
def test_login_without_password(open_page: OpenPage, username: str) -> None:
    auth = open_page().auth
    auth.actions.fill_username(username)
    auth.actions.submit_click()

    auth.check.check_password_required()


@pytest.mark.parametrize(
    "username, password",
    [("admin", "123"), ("viewer", "123")],
    ids=["admin", "viewer"],
)
def test_login_with_wrong_password(
    open_page: OpenPage, username: str, password: str
) -> None:
    auth = open_page().auth
    auth.actions.login(username, password)

    auth.check.check_login_error("Неверное имя пользователя или пароль.")


@pytest.mark.e2e
@pytest.mark.parametrize("username, password", [("admin", "admin123")], ids=["admin"])
def test_fixes_login_error_session(
    open_page: OpenPage, app_url: str, username: str, password: str
) -> None:
    """E2E-01. Исправление пароля, повторное открытие списка и выход."""
    auth, main = open_page()
    auth.actions.login(username, "123")
    auth.actions.fill_password(password)
    auth.actions.submit_click()
    main.actions.wait_for_list()
    main.actions.reload()
    main.actions.logout()
    session = main.actions.reopen_vm_list(app_url)

    auth.check.check_session_closed(session)
    main.check.check_list_hidden()

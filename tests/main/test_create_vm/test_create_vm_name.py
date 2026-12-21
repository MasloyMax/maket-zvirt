import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


@pytest.mark.parametrize(
    "entered_name, saved_name",
    [
        pytest.param("vm1", "vm1", id="min-length"),
        pytest.param("v" * 40, "v" * 40, id="max-length"),
        pytest.param("v" * 40 + "x", "v" * 40, id="maxlength-clips-input"),
        pytest.param("  ВМ_01.test-2  ", "ВМ_01.test-2", id="trim-spaces"),
    ],
)
def test_create_vm_with_valid_name(
    logged_in: MainPage, entered_name: str, saved_name: str
) -> None:
    """В списке отображается сохранённое имя ВМ."""
    main = logged_in
    dialog = main.create_vm

    main.actions.open_create_vm()
    dialog.actions.fill_name(entered_name)
    dialog.actions.submit_click()

    main.check.check_vm_name(saved_name)


@pytest.mark.parametrize(
    "name, reason",
    [("", "valueMissing"), ("vm", "tooShort")],
    ids=["empty", "too-short"],
)
def test_browser_rejects_invalid_name(
    logged_in: MainPage, name: str, reason: str
) -> None:
    """Браузер блокирует отправку пустого или слишком короткого имени."""
    main = logged_in
    dialog = main.create_vm

    main.actions.open_create_vm()
    dialog.actions.fill_name(name)
    dialog.actions.submit_click()

    dialog.check.check_invalid_field("name", reason)


@pytest.mark.parametrize(
    "name",
    ["   ", "qa server", "qa@server"],
    ids=["spaces-only", "space-inside", "forbidden-symbol"],
)
def test_server_rejects_invalid_name(logged_in: MainPage, name: str) -> None:
    """Форма показывает ошибку сервера для недопустимого имени."""
    main = logged_in
    dialog = main.create_vm

    main.actions.open_create_vm()
    dialog.actions.fill_name(name)
    dialog.actions.submit_click()

    dialog.check.check_error("От 3 до 40 букв, цифр или символов . _ -.")


def test_duplicate_name_keeps_form_data(logged_in: MainPage) -> None:
    """Пробелы по краям и регистр не делают занятое имя уникальным."""
    main = logged_in
    dialog = main.create_vm
    name = "  DEMO-WEB  "
    description = "Новый веб-сервер"

    main.actions.open_create_vm()
    dialog.actions.fill_name(name)
    dialog.actions.fill_cpu("4")
    dialog.actions.fill_description(description)
    dialog.actions.submit_click()

    dialog.check.check_error("ВМ с таким именем уже существует.")
    dialog.check.check_values(name, "4", description)

import pytest

from pages.app import MainPage


pytestmark = [
    pytest.mark.ui,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


def test_create_vm(logged_in: MainPage) -> None:
    main = logged_in
    dialog = main.create_vm
    vm_name = "test-server"

    main.actions.open_create_vm()
    dialog.actions.fill_name(vm_name)
    dialog.actions.fill_cpu("5")
    dialog.actions.fill_memory("2048")
    dialog.actions.fill_disk("20")
    dialog.actions.fill_description("Для автотестов")
    dialog.actions.submit_click()

    main.check.check_vm_status(vm_name, "Down")


def test_create_vm_with_defaults(logged_in: MainPage) -> None:
    """Если указать только имя, ВМ получит стандартную конфигурацию."""
    main = logged_in
    dialog = main.create_vm
    vm_name = "qa-default"

    main.actions.open_create_vm()
    dialog.actions.fill_name(vm_name)
    dialog.actions.submit_click()
    main.actions.open_vm(vm_name)

    main.vm_details.check.check_cpu(2)
    main.vm_details.check.check_field("Память", "2 ГБ")
    main.vm_details.check.check_field("Диск", "20 ГБ")


def test_create_vm_without_network(logged_in: MainPage) -> None:
    """ВМ создаётся на выбранном хосте без подключения к сети."""
    main = logged_in
    dialog = main.create_vm
    vm_name = "qa-offline"

    main.actions.open_create_vm()
    dialog.actions.fill_name(vm_name)
    dialog.actions.select_host("node-02")
    dialog.actions.select_network("none")
    dialog.actions.submit_click()
    main.actions.open_vm(vm_name)

    main.vm_details.check.check_host("node-02")
    main.vm_details.check.check_field("vNIC-профиль", "Без подключения")


def test_create_vm_description_limit(logged_in: MainPage) -> None:
    """В карточке сохраняются первые 500 символов введённого описания."""
    main = logged_in
    dialog = main.create_vm
    vm_name = "qa-description"
    description = "абвгд" * 100

    main.actions.open_create_vm()
    dialog.actions.fill_name(vm_name)
    dialog.actions.fill_description(description + "!")
    dialog.actions.submit_click()
    main.actions.open_vm(vm_name)

    main.vm_details.check.check_field("Описание", description)


def test_cancel_create_vm(logged_in: MainPage) -> None:
    """Отмена заполненной формы не создаёт ВМ."""
    main = logged_in
    dialog = main.create_vm
    vm_name = "qa-cancel"

    main.actions.open_create_vm()
    dialog.actions.fill_name(vm_name)
    dialog.actions.fill_cpu("4")
    dialog.actions.cancel()
    main.actions.reload()
    main.actions.wait_for_list()

    main.check.check_vm_absent(vm_name)

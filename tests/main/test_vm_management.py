import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.e2e,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


def test_create_vm_with_disk_and_network(logged_in: MainPage) -> None:
    """E2E-02. Диск и профиль сети новой ВМ сохраняются после обновления."""
    main = logged_in
    dialog = main.create_vm
    details = main.vm_details
    name = "qa-731"

    main.actions.open_create_vm()
    dialog.actions.fill_name(name)
    dialog.actions.select_host("node-02")
    dialog.actions.select_os("Astra Linux")
    dialog.actions.select_network("production")
    dialog.actions.fill_cpu("2")
    dialog.actions.fill_memory("2048")
    dialog.actions.fill_disk("20")
    dialog.actions.select_boot("cdrom")
    dialog.actions.submit_click()
    main.actions.open_vm(name)
    vm_id = details.actions.read_id()
    main.actions.reload()
    main.actions.open_vm(name)

    details.check.check_id(vm_id)
    details.check.check_field("Диск", "20 ГБ")
    details.check.check_field("vNIC-профиль", "production")


def test_fix_duplicate_vm_name(vm_name: str, logged_in: MainPage) -> None:
    """E2E-08. После конфликта имени достаточно исправить одно поле."""
    main = logged_in
    dialog = main.create_vm
    new_name = "qa-732"
    description = "Вторая служба"

    main.actions.open_create_vm()
    dialog.actions.fill_name(vm_name.upper())
    dialog.actions.fill_cpu("4")
    dialog.actions.fill_description(description)
    dialog.actions.submit_click()
    error = dialog.actions.read_error()
    dialog.actions.fill_name(new_name)
    dialog.actions.submit_click()
    main.actions.open_vm(new_name)

    assert "ВМ с таким именем уже существует." in error
    main.vm_details.check.check_cpu(4)
    main.vm_details.check.check_field("Описание", description)


def test_edit_offline_vm_configuration(vm_name: str, logged_in: MainPage) -> None:
    """E2E-07. Новая конфигурация доступна по ссылке из профиля isolated."""
    main = logged_in
    details = main.vm_details
    edit = main.edit_vm

    main.actions.open_vm(vm_name)
    details.actions.click_button("Изменить")
    edit.actions.fill_cpu("4")
    edit.actions.fill_memory("4096")
    edit.actions.fill_disk("40")
    edit.actions.select_network("isolated")
    edit.actions.select_boot("network")
    edit.actions.submit_click()
    details.actions.close()
    main.inventory.actions.open_profiles()
    main.inventory.actions.open_profile_vm("isolated", vm_name)

    details.check.check_cpu(4)
    details.check.check_field("Память", "4 ГБ")
    details.check.check_field("Диск", "40 ГБ")
    details.check.check_field("Первое устройство", "Сеть (PXE)")


def test_clone_is_independent(vm_with_snapshot: str, logged_in: MainPage) -> None:
    """E2E-15. Изменение и удаление клона не затрагивают работающую ВМ."""
    main = logged_in
    details = main.vm_details
    source = vm_with_snapshot
    clone = "qa-copy-731"

    main.actions.select_vm(source)
    main.actions.click_command("Запустить")
    main.actions.wait_for_vm_status(source, "Up")
    main.actions.open_context_menu(source)
    main.actions.click_menu_item("Клонировать ВМ")
    main.confirm.actions.fill_clone_name(clone)
    main.confirm.actions.submit_click()

    main.actions.open_vm(clone)
    details.actions.click_button("Изменить")
    main.edit_vm.actions.fill_cpu("4")
    main.edit_vm.actions.submit_click()
    details.actions.click_button("Удалить")
    main.confirm.actions.submit_click()
    remaining_vms = main.actions.read_vm_names()
    main.actions.open_vm(source)

    assert clone not in remaining_vms
    details.check.check_status("Up")
    details.check.check_cpu(2)


def test_cancel_then_delete_vm(vm_with_snapshot: str, logged_in: MainPage) -> None:
    """E2E-05. После отмены ВМ можно удалить вместе с её диском."""
    main = logged_in
    name = vm_with_snapshot

    main.actions.select_vm(name)
    main.actions.click_command("Удалить")
    main.confirm.actions.cancel()
    main.actions.reload()
    main.actions.select_vm(name)
    main.actions.click_command("Удалить")
    main.confirm.actions.submit_click()
    main.actions.reload()
    remaining_vms = main.actions.read_vm_names()
    main.inventory.actions.open_disks()

    assert name not in remaining_vms
    assert "demo-worker" in remaining_vms
    main.inventory.check.check_disk_absent(name)

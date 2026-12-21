import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.e2e,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


def test_undo_snapshot_preview(vm_name: str, logged_in: MainPage) -> None:
    """E2E-13. Отмена после пробного запуска возвращает параметры до просмотра."""
    main = logged_in
    details = main.vm_details
    edit = main.edit_vm
    snapshot = "before-change"

    main.actions.open_vm(vm_name)
    details.actions.create_snapshot(snapshot)
    details.actions.click_button("Изменить")
    edit.actions.fill_cpu("4")
    edit.actions.select_network("isolated")
    edit.actions.submit_click()

    details.actions.preview_snapshot(snapshot)
    details.actions.click_button("Запустить")
    details.actions.click_button("Выключить")
    main.confirm.actions.submit_click()
    details.actions.undo_preview()
    main.actions.reload()
    main.actions.open_vm(vm_name)

    details.check.check_preview_closed()
    details.check.check_cpu(4)
    details.check.check_field("vNIC-профиль", "isolated")


def test_commit_snapshot_preview(vm_name: str, logged_in: MainPage) -> None:
    """E2E-14. После подтверждения ВМ с новым именем получает параметры снимка."""
    main = logged_in
    details = main.vm_details
    edit = main.edit_vm
    new_name = f"{vm_name}-updated"

    main.actions.open_vm(vm_name)
    details.actions.create_snapshot("stable")
    details.actions.click_button("Изменить")
    edit.actions.fill_name(new_name)
    edit.actions.fill_disk("40")
    edit.actions.select_boot("hd")
    edit.actions.submit_click()
    details.actions.create_snapshot("changed")

    details.actions.preview_snapshot("stable")
    details.actions.commit_preview()
    main.actions.reload()
    main.actions.open_vm(new_name)

    details.check.check_preview_closed()
    details.check.check_field("Диск", "20 ГБ")
    details.check.check_field("Первое устройство", "CD-ROM")

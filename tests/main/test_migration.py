import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.e2e,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


def test_migrate_running_vm(running_vm: str, logged_in: MainPage) -> None:
    """E2E-11. Та же ВМ продолжает работать на целевом хосте."""
    main = logged_in
    details = main.vm_details

    main.actions.open_vm(running_vm)
    vm_id = details.actions.read_id()
    details.actions.click_button("Мигрировать")
    main.confirm.actions.select_target("node-01")
    main.confirm.actions.submit_click()
    main.actions.open_vm(running_vm)

    details.check.check_host("node-01")
    details.check.check_status("Up")
    details.check.check_id(vm_id)


def test_retry_migration_after_freeing_cpu(
    running_vm: str, capacity_vm: str, logged_in: MainPage
) -> None:
    """E2E-12. После отказа из-за нехватки vCPU можно повторить миграцию."""
    main = logged_in
    dialog = main.confirm

    main.actions.select_vm(running_vm)
    main.actions.click_command("Мигрировать")
    dialog.actions.select_target("node-01")
    first_attempt = dialog.actions.submit_migration()
    dialog.actions.cancel()

    main.actions.select_vm(capacity_vm)
    main.actions.click_command("Выключить")
    dialog.actions.submit_click()
    main.actions.wait_for_vm_status(capacity_vm, "Down")

    main.actions.select_vm(running_vm)
    main.actions.click_command("Мигрировать")
    dialog.actions.select_target("node-01")
    dialog.actions.submit_click()
    main.actions.open_vm(running_vm)

    dialog.check.check_capacity_conflict(first_attempt)
    main.vm_details.check.check_host("node-01")
    main.vm_details.check.check_status("Up")

import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.e2e,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


def test_start_and_shutdown_vm(vm_name: str, logged_in: MainPage) -> None:
    """E2E-03. ВМ выключена штатно, причина записана в её журнал."""
    main = logged_in
    details = main.vm_details
    reason = f"Обслуживание-{vm_name}"

    main.actions.select_vm(vm_name)
    main.actions.click_command("Запустить")
    main.actions.open_vm(vm_name)
    details.actions.click_button("Выключить")
    main.confirm.actions.fill_reason(reason)
    main.confirm.actions.submit_click()
    details.actions.open_tab("События")

    details.check.check_status("Down")
    details.check.check_event(reason)


def test_suspend_and_resume_vm(running_vm: str, logged_in: MainPage) -> None:
    """E2E-09. После возобновления ВМ занимает ресурсы один раз."""
    main = logged_in
    details = main.vm_details

    main.actions.open_vm(running_vm)
    details.actions.click_button("Приостановить")
    details.actions.click_button("Возобновить")
    details.actions.close()
    main.actions.wait_for_vm_status(running_vm, "Up")
    main.inventory.actions.open_hosts()

    main.inventory.check.check_host_usage("node-02", cpu=2, memory_gb=2)


def test_retry_vm_start_after_failure(vm_name: str, logged_in: MainPage) -> None:
    """E2E-10. После неудачного запуска ВМ запускается со второй попытки."""
    main = logged_in
    inventory = main.inventory

    main.actions.open_vm(vm_name)
    main.vm_details.actions.fail_start()
    main.vm_details.actions.close()
    inventory.actions.open_tasks()
    first_start = inventory.actions.read_task_result(vm_name, "Запуск")
    inventory.actions.open_vms()
    main.actions.select_vm(vm_name)
    main.actions.click_command("Запустить")

    assert first_start == "Failed"
    main.check.check_vm_status(vm_name, "Up")


def test_power_off_suspended_vm(running_vm: str, logged_in: MainPage) -> None:
    """E2E-16. После отмены оператор подтверждает отключение питания."""
    main = logged_in
    details = main.vm_details
    reason = f"Сброс-{running_vm}"

    main.actions.select_vm(running_vm)
    main.actions.click_command("Приостановить")
    main.actions.wait_for_vm_status(running_vm, "Suspended")
    main.actions.open_vm(running_vm)
    details.actions.click_button("Отключить питание")
    main.confirm.actions.cancel()
    details.actions.click_button("Отключить питание")
    main.confirm.actions.fill_reason(reason)
    main.confirm.actions.submit_click()
    details.actions.open_tab("События")

    details.check.check_status("Down")
    details.check.check_event(reason)


def test_reboot_vm_after_maintenance(running_vm: str, logged_in: MainPage) -> None:
    """E2E-17. Перезагрузка завершена, ВМ работает на прежнем хосте."""
    main = logged_in
    details = main.vm_details
    inventory = main.inventory

    main.actions.open_vm(running_vm)
    details.actions.click_button("Перезагрузить")
    main.confirm.actions.fill_reason(f"Обновление-{running_vm}")
    main.confirm.actions.submit_click()
    details.actions.close()
    inventory.actions.open_tasks()
    reboot = inventory.actions.read_task_result(running_vm, "Перезагрузка")
    inventory.actions.open_vms()
    main.actions.reload()
    main.actions.open_vm(running_vm)

    assert reboot == "Completed"
    details.check.check_status("Up")
    details.check.check_host("node-02")

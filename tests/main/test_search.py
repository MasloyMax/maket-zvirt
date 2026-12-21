import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.e2e,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


def test_start_only_filtered_vm(vm_name: str, logged_in: MainPage) -> None:
    """E2E-06. После сброса фильтра работает только выбранная ВМ из двух."""
    main = logged_in

    main.inventory.actions.open_hosts()
    main.inventory.actions.open_host_vms("node-02")
    main.actions.search_vm("name = qa* AND status = Down")
    main.actions.click_command("Запустить")
    main.actions.reset_search()

    main.check.check_vm_status(vm_name, "Up")
    main.check.check_vm_status("demo-worker", "Down")


@pytest.mark.usefixtures("full_vm_page")
def test_new_vm_outside_filter_on_next_page(logged_in: MainPage) -> None:
    """E2E-18. Созданная ВМ выбирается на второй странице после сброса поиска."""
    main = logged_in
    name = "zzz-731"

    main.actions.select_page_size(10)
    main.actions.sort_by_name()
    main.actions.search_vm("demo-web")
    main.actions.open_create_vm()
    main.create_vm.actions.fill_name(name)
    main.create_vm.actions.submit_click()

    main.check.check_search("")
    main.check.check_page(2, 2)
    main.check.check_selected_vm(name)

import pytest

from pages.app import MainPage


@pytest.mark.ui
@pytest.mark.parametrize(
    "username, password, show_start_button",
    [("admin", "admin123", True), ("viewer", "viewer123", False)],
    ids=["admin", "viewer"],
)
def test_start_button_in_search_results(
    logged_in: MainPage, show_start_button: bool
) -> None:
    main = logged_in
    vm_name = "demo-db"
    main.actions.search_vm(vm_name)

    main.check.check_vm_count(1)
    main.check.check_start_button(vm_name, visible=show_start_button)

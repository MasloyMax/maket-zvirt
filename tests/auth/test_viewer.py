import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.e2e,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


def test_viewer_can_only_read_vm(
    vm_with_snapshot: str, logged_in: MainPage, viewer_page: MainPage
) -> None:
    """E2E-04. Наблюдателю доступен снимок без команд изменения ВМ."""
    name = vm_with_snapshot
    viewer = viewer_page
    admin = logged_in

    viewer.actions.search_vm(name)
    viewer.actions.open_context_menu(name)
    viewer.actions.click_menu_item("Снимки")
    admin.actions.reload()
    admin.actions.open_vm(name)

    viewer.vm_details.check.check_snapshot("baseline")
    viewer.vm_details.check.check_read_only()
    admin.vm_details.check.check_status("Down")

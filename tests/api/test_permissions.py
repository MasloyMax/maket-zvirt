import pytest
import requests

from api.client import LabApi, Vm


@pytest.mark.api
def test_viewer_cannot_start_vm(app_url: str, admin_api: LabApi, vm: Vm) -> None:
    """Дополнение к E2E-04. Сервер отклоняет запуск без создания задачи."""
    before = admin_api.task_ids(vm.id)
    with requests.Session() as session:
        viewer = LabApi(app_url, session)
        viewer.login("viewer", "viewer123")
        response = viewer.start_vm(vm.id)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"
    assert admin_api.vm_status(vm.id) == "Down"
    assert admin_api.task_ids(vm.id) == before

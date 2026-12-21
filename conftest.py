from collections.abc import Callable, Iterator
from threading import Thread

import pytest
import requests
from playwright.sync_api import BrowserContext, Page

from api.client import LabApi, Vm
from maket.server import make_server
from pages.app import AppPages, MainPage, OpenPage, build_pages


@pytest.fixture
def app_url() -> Iterator[str]:
    """Запускает отдельный стенд с временной базой в памяти."""
    with make_server(db_path=":memory:") as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


@pytest.fixture
def open_page(app_url: str, page: Page) -> OpenPage:
    """Возвращает функцию, которая открывает стенд по вызову из теста."""
    pages = build_pages(page)

    def open_app() -> AppPages:
        page.goto(app_url)
        return pages

    return open_app


@pytest.fixture
def logged_in(open_page: OpenPage, username: str, password: str) -> MainPage:
    """Возвращает главную страницу после входа под учётной записью из параметров."""
    auth, main = open_page()
    auth.actions.login(username, password)
    main.actions.wait_for_list()
    return main


@pytest.fixture
def viewer_page(app_url: str, new_context: Callable[[], BrowserContext]) -> MainPage:
    """Второй сеанс на том же стенде, со своими cookie наблюдателя."""
    page = new_context().new_page()
    auth, main = build_pages(page)
    page.goto(app_url)
    auth.actions.login("viewer", "viewer123")
    main.actions.wait_for_list()
    return main


@pytest.fixture
def admin_api(app_url: str) -> Iterator[LabApi]:
    with requests.Session() as session:
        api = LabApi(app_url, session)
        api.login("admin", "admin123")
        yield api


@pytest.fixture
def vm(admin_api: LabApi) -> Vm:
    """Отдельная выключенная ВМ с параметрами из e2e/guide.md."""
    return admin_api.create_vm("qa-731")


@pytest.fixture
def vm_name(vm: Vm) -> str:
    return vm.name


@pytest.fixture
def running_vm(admin_api: LabApi, vm: Vm) -> str:
    admin_api.start_and_wait(vm)
    return vm.name


@pytest.fixture
def capacity_vm(admin_api: LabApi) -> str:
    """Вместе с demo-web занимает 15 из 16 vCPU на node-01."""
    extra = admin_api.create_vm("qa-load", host_id="host-1", cpu=13)
    admin_api.start_and_wait(extra)
    return extra.name


@pytest.fixture
def vm_with_snapshot(admin_api: LabApi, vm: Vm) -> str:
    admin_api.create_snapshot(vm.id, "baseline")
    return vm.name


@pytest.fixture
def full_vm_page(admin_api: LabApi) -> None:
    """Семь дополнительных ВМ и три исходных заполняют страницу из десяти строк."""
    for number in range(1, 8):
        admin_api.create_vm(f"qa-{number:02}")

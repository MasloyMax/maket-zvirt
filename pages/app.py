from collections.abc import Callable
from typing import NamedTuple

from playwright.sync_api import Page

from pages.auth.actions import AuthActions
from pages.auth.expect import AuthExpect
from pages.auth.locators import AuthLocators
from pages.inventory.actions import InventoryActions
from pages.inventory.expect import InventoryExpect
from pages.inventory.locators import InventoryLocators
from pages.main.actions import MainActions
from pages.main.confirm.actions import ConfirmActions
from pages.main.confirm.expect import ConfirmExpect
from pages.main.confirm.locators import ConfirmLocators
from pages.main.create_vm.actions import CreateVmActions
from pages.main.create_vm.expect import CreateVmExpect
from pages.main.create_vm.locators import CreateVmLocators
from pages.main.expect import MainExpect
from pages.main.locators import MainLocators
from pages.main.vm_details.actions import VmDetailsActions
from pages.main.vm_details.expect import VmDetailsExpect
from pages.main.vm_details.locators import VmDetailsLocators


class AuthPage(NamedTuple):
    actions: AuthActions
    check: AuthExpect


class CreateVm(NamedTuple):
    actions: CreateVmActions
    check: CreateVmExpect


class VmDetails(NamedTuple):
    actions: VmDetailsActions
    check: VmDetailsExpect


class Confirm(NamedTuple):
    actions: ConfirmActions
    check: ConfirmExpect


class Inventory(NamedTuple):
    actions: InventoryActions
    check: InventoryExpect


class MainPage(NamedTuple):
    actions: MainActions
    check: MainExpect
    create_vm: CreateVm
    edit_vm: CreateVm
    vm_details: VmDetails
    confirm: Confirm
    inventory: Inventory


class AppPages(NamedTuple):
    auth: AuthPage
    main: MainPage


OpenPage = Callable[[], AppPages]


def build_pages(page: Page) -> AppPages:
    """Собирает страницы и диалоги для одной вкладки Playwright."""
    auth_ui = AuthLocators(page)
    main_ui = MainLocators(page)
    create_vm_ui = CreateVmLocators(page)
    edit_vm_ui = CreateVmLocators(page, edit=True)
    details_ui = VmDetailsLocators(page)
    confirm_ui = ConfirmLocators(page)
    inventory_ui = InventoryLocators(page)
    return AppPages(
        auth=AuthPage(AuthActions(auth_ui), AuthExpect(auth_ui)),
        main=MainPage(
            actions=MainActions(main_ui),
            check=MainExpect(main_ui),
            create_vm=CreateVm(
                actions=CreateVmActions(create_vm_ui),
                check=CreateVmExpect(create_vm_ui),
            ),
            edit_vm=CreateVm(
                actions=CreateVmActions(edit_vm_ui),
                check=CreateVmExpect(edit_vm_ui),
            ),
            vm_details=VmDetails(
                actions=VmDetailsActions(details_ui),
                check=VmDetailsExpect(details_ui),
            ),
            confirm=Confirm(
                actions=ConfirmActions(confirm_ui),
                check=ConfirmExpect(confirm_ui),
            ),
            inventory=Inventory(
                actions=InventoryActions(inventory_ui),
                check=InventoryExpect(inventory_ui),
            ),
        ),
    )

import pytest

from pages.app import MainPage

pytestmark = [
    pytest.mark.ui,
    pytest.mark.parametrize(
        "username, password", [("admin", "admin123")], ids=["admin"]
    ),
]


@pytest.mark.parametrize(
    "cpu, memory_mb, disk_gb, expected_memory",
    [(1, 256, 1, "0,25 ГБ"), (16, 32768, 500, "32 ГБ")],
    ids=["minimum", "maximum"],
)
def test_create_vm_at_resource_limits(
    logged_in: MainPage, cpu: int, memory_mb: int, disk_gb: int, expected_memory: str
) -> None:
    """Минимальные и максимальные значения сохраняются в карточке ВМ."""
    main = logged_in
    dialog = main.create_vm
    vm_name = "qa-limits"

    main.actions.open_create_vm()
    dialog.actions.fill_name(vm_name)
    dialog.actions.fill_cpu(str(cpu))
    dialog.actions.fill_memory(str(memory_mb))
    dialog.actions.fill_disk(str(disk_gb))
    dialog.actions.submit_click()
    main.actions.open_vm(vm_name)

    main.vm_details.check.check_cpu(cpu)
    main.vm_details.check.check_field("Память", expected_memory)
    main.vm_details.check.check_field("Диск", f"{disk_gb} ГБ")


@pytest.mark.parametrize(
    "field, value, reason",
    [
        ("cpu", "", "valueMissing"),
        ("cpu", "0", "rangeUnderflow"),
        ("cpu", "17", "rangeOverflow"),
        ("cpu", "1.5", "stepMismatch"),
        ("memory", "", "valueMissing"),
        ("memory", "255", "rangeUnderflow"),
        ("memory", "32769", "rangeOverflow"),
        ("memory", "512.5", "stepMismatch"),
        ("disk", "", "valueMissing"),
        ("disk", "0", "rangeUnderflow"),
        ("disk", "501", "rangeOverflow"),
        ("disk", "1.5", "stepMismatch"),
    ],
)
def test_create_vm_with_invalid_resource(
    logged_in: MainPage, field: str, value: str, reason: str
) -> None:
    """Одно неверное значение блокирует отправку формы."""
    main = logged_in
    dialog = main.create_vm

    main.actions.open_create_vm()
    dialog.actions.fill_name("qa-invalid")
    dialog.actions.fill_required_field(field, value)
    dialog.actions.submit_click()

    dialog.check.check_invalid_field(field, reason)

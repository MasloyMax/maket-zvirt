# Тесты Maket zVirt

В [tests/](tests/) лежат только исполняемые тесты. Фикстуры находятся в [conftest.py](conftest.py), страницы и диалоги — в [pages/](pages/), HTTP-клиент — в [api/client.py](api/client.py).

Запускай тесты из корня проекта. Фикстура `app_url` поднимает отдельный сервер с базой в памяти для каждого теста и останавливает его после проверки.

```powershell
.\.venv\Scripts\python.exe -m pytest --collect-only -q
.\.venv\Scripts\python.exe -m pytest -m e2e -v
.\.venv\Scripts\python.exe -m pytest -m api -v
.\.venv\Scripts\python.exe -m pytest tests/auth -v
.\.venv\Scripts\python.exe -m pytest tests/main -v
.\.venv\Scripts\python.exe -m pytest tests/main/test_create_vm -v
.\.venv\Scripts\python.exe -m pytest -m ui --headed
```

## Как запустить один сценарий

Для [E2E-03](e2e/03-power.md#e2e-03) запусти из PowerShell следующую команду. Откроется Chromium, а при падении теста Playwright сохранит трассировку.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/main/test_power.py::test_start_and_shutdown_vm -v --headed --tracing retain-on-failure
```

Для запуска всей группы убери из команды `::test_start_and_shutdown_vm`. Предварительно запускать `START.cmd` не требуется.

## Сквозные сценарии

Маркеры `ui` и `e2e` стоят у всех 18 [сквозных сценариев](E2E_SCENARIOS.md). В описании каждой тестовой функции есть номер, например `E2E-03`. Его можно найти поиском по проекту.

В каждом тесте сначала выполни все действия, затем отдели пустой строкой проверки основного результата. Подробные шаги в `e2e/` пригодятся для ручного прогона. Если сообщение исчезнет после следующего действия, сохрани его в переменную и проверь в конце, как в [сценарии с занятым именем](tests/main/test_vm_management.py#L41).

| Тема | Номера E2E | Файлы |
|---|---|---|
| [Вход и роли](e2e/01-access.md) | 01, 04 | [Сеанс](tests/auth/test_auth.py), [наблюдатель](tests/auth/test_viewer.py) |
| [Управление ВМ](e2e/02-vm-management.md) | 02, 05, 07, 08, 15 | [test_vm_management.py](tests/main/test_vm_management.py) |
| [Питание](e2e/03-power.md) | 03, 09, 10, 16, 17 | [test_power.py](tests/main/test_power.py) |
| [Поиск и страницы](e2e/04-search.md) | 06, 18 | [test_search.py](tests/main/test_search.py) |
| [Миграция](e2e/05-migration.md) | 11, 12 | [test_migration.py](tests/main/test_migration.py) |
| [Снимки](e2e/06-snapshots.md) | 13, 14 | [test_snapshots.py](tests/main/test_snapshots.py) |

У E2E-04 есть [отдельный API-тест](tests/api/test_permissions.py) с маркером `api`. Он проверяет отказ сервера, сохранность состояния ВМ и отсутствие новой задачи. Для проверки интерфейса наблюдателя фикстура `viewer_page` открывает второй контекст Chromium со своими cookie на том же стенде.

## Страницы и диалоги

| Сценарий | Тесты | Код страницы |
|---|---|---|
| Вход, пустой и неверный пароль | [auth/test_auth.py](tests/auth/test_auth.py) | [pages/auth/](pages/auth/) |
| Поиск ВМ и видимость кнопки запуска | [main/test_main.py](tests/main/test_main.py) | [pages/main/](pages/main/) |
| Создание ВМ, настройки по умолчанию, сеть, описание и отмена | [test_create_vm.py](tests/main/test_create_vm/test_create_vm.py) | [pages/main/create_vm/](pages/main/create_vm/) |
| Длина имени, допустимые символы, пробелы и дубликаты | [test_create_vm_name.py](tests/main/test_create_vm/test_create_vm_name.py) | [pages/main/create_vm/](pages/main/create_vm/) |
| Границы vCPU, памяти и диска, обязательные поля и дробные значения | [test_create_vm_resources.py](tests/main/test_create_vm/test_create_vm_resources.py) | [pages/main/create_vm/](pages/main/create_vm/) |
| Общие поля создания и редактирования | [main/test_vm_management.py](tests/main/test_vm_management.py) | [main.create_vm и main.edit_vm](pages/main/create_vm/) |
| Карточка ВМ и вкладки | [main/test_snapshots.py](tests/main/test_snapshots.py) | [main.vm_details](pages/main/vm_details/) |
| Подтверждение действий | [main/test_power.py](tests/main/test_power.py) | [main.confirm](pages/main/confirm/) |
| Разделы портала, хосты, диски, задачи и события | [main/test_migration.py](tests/main/test_migration.py) | [main.inventory](pages/inventory/) |

У каждой страницы есть три файла. В `locators.py` описаны элементы, в `actions.py` собраны действия пользователя, в `expect.py` — проверки. Функция [build_pages](pages/app.py) собирает объекты `AuthPage` и `MainPage` для одной вкладки Playwright. Внутри каждого объекта `actions` и `check` используют один набор локаторов.

## Как подготовить сценарий

В [conftest.py](conftest.py) фикстуры готовят исходные данные через [клиент API](api/client.py) до проверяемого действия. Они используют временную базу текущего теста. Это позволяет повторять одни и те же имена ВМ в независимых тестах.

| Фикстура | Что готовит |
|---|---|
| `vm_name` | Имя выключенной ВМ на `node-02` |
| `running_vm` | Имя той же ВМ после успешного запуска |
| `vm_with_snapshot` | Имя выключенной ВМ со снимком `baseline` |
| `capacity_vm` | Имя работающей ВМ, которая вместе с `demo-web` занимает 15 из 16 vCPU на `node-01` |
| `full_vm_page` | Семь дополнительных ВМ для проверки перехода на вторую страницу |

Фикстура [open_page](conftest.py) возвращает функцию. При вызове `open_page()` браузер открывает стенд. Результат можно распаковать в `auth` и `main`. Если нужна только форма входа, достаточно `auth = open_page().auth`.

```python
from pages.app import OpenPage


def test_admin_login(open_page: OpenPage) -> None:
    auth, main = open_page()
    auth.actions.login("admin", "admin123")

    main.check.expect_title()
    main.check.check_header("admin", "Администратор")
```

Для [сценариев после входа](tests/main/test_main.py) используй фикстуру `logged_in`. Она берёт `username` и `password` из `@pytest.mark.parametrize`, входит в приложение, дожидается загрузки списка ВМ и возвращает объект `MainPage`. Вызывать `open_page()` повторно не нужно.

Диалог создания ВМ доступен через `main.create_vm` в той же вкладке. Для создания ВМ войди как администратор. Кнопку «Создать ВМ» нажимает `main.actions.open_create_vm()`. Внутри диалога используй `main.create_vm.actions` для заполнения полей и `main.create_vm.check` для проверок.

Ожидаемые значения, например `show_start_button`, задавай в данных теста. Для отложенных операций выбирай результат, который подтверждает выполнение команды. Например, при [перезагрузке](tests/main/test_power.py) машина и до, и после операции находится в `Up`. Поэтому тест сохраняет итог задачи «Перезагрузка» и проверяет его вместе с состоянием ВМ в конце.

[Задания для практики](EXERCISES.md) · [Контракт API](API.md) · [Запуск проекта](README.md)

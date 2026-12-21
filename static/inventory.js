"use strict";

function grid(label, headers, rows, noRows = "Нет записей") {
  return `<div class="resource-grid"><div class="table-scroll">
    <table aria-label="${escapeHtml(label)}">
      <thead><tr>${headers.map(text => `<th>${text}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(row => `<tr>${row.map(cell => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody>
    </table></div>
    ${rows.length ? `<div class="grid-count">Всего записей · ${rows.length}</div>` : emptyState(noRows, "Данные появятся после операций с ВМ.")}
  </div>`;
}
function meter(used, total, format = String) {
  const ratio = total ? Math.min(100, 100 * used / total) : 0;
  return `<div class="usage"><span>${format(used)} / ${format(total)}</span>
    <div class="bar"><span class="${ratio >= 90 ? "full" : ""}" style="width:${ratio}%"></span></div></div>`;
}
function viewLink(title, view, query = "") {
  return `<button type="button" class="link" data-go="${view}" data-filter="${escapeHtml(query)}">${escapeHtml(title)}</button>`;
}
function totals(field) { return state.hosts.reduce((sum, host) => sum + host[field], 0); }
function hostGrid() {
  return grid("Хосты", ["Имя", "Состояние", "Кластер", "ВМ на хосте", "Занято vCPU", "Память"], state.hosts.map(host => [
    `<span class="resource-name">${icon("server")}${escapeHtml(host.name)}</span>`, statusBadge(host.status),
    viewLink("Default", "clusters"),
    viewLink(state.vms.filter(vm => vm.host_id === host.id).length + " ВМ", "vms", "hosts.name = " + host.name),
    meter(host.cpu_used, host.cpu_total), meter(host.memory_mb_used, host.memory_mb_total, memoryText)
  ]));
}
function eventsGrid(events) {
  const levels = {info: "Информация", error: "Ошибка", success: "Успешно", warning: "Внимание"};
  return grid("События", ["Время", "Уровень", "ВМ", "Событие"], events.map(event => {
    const vm = findVm(event.vm_id);
    return [
      dateText(event.created_at),
      `<span class="event-level ${escapeHtml(event.level)}">${escapeHtml(levels[event.level] || event.level)}</span>`,
      vm ? vmLink(vm) : "—", `<div class="event-text">${escapeHtml(event.message)}</div>`
    ];
  }), "Событий пока нет");
}
function tasksGrid() {
  return grid("Задачи", ["Операция", "Виртуальная машина", "Состояние", "Выполнение", "Начало", "Завершение"], state.tasks.map(task => {
    const vm = findVm(task.vm_id);
    return [
      `<span title="${escapeHtml(task.id)}">${escapeHtml(actionNames[task.action] || task.action)}</span>${task.error ? `<div class="failure">${escapeHtml(task.error)}</div>` : ""}`,
      vm ? vmLink(vm) : escapeHtml(task.vm_name), statusBadge(task.status),
      `<div class="task-progress">${task.progress}%<progress max="100" value="${task.progress}" aria-label="Выполнение задачи"></progress></div>`,
      dateText(task.created_at), dateText(task.finished_at)
    ];
  }), "Задач пока нет");
}
function overview() {
  const metrics = [
    ["Центры данных", "datacenters", "server", 1], ["Кластеры", "clusters", "cluster", 1],
    ["Хосты", "hosts", "server", state.hosts.length], ["Виртуальные машины", "vms", "vm", state.vms.length],
    ["Диски", "disks", "disk", state.disks.length]
  ];
  const working = state.vms.filter(vm => vm.status === "Up").length;
  return `<div class="totals">${metrics.map(([label, view, glyph, n]) => `<button type="button" data-go="${view}">${icon(glyph)}<span>${label}</span><strong>${n}</strong></button>`).join("")}</div>
    <div class="utilization">
      <div><h2>Выделено vCPU</h2>${meter(totals("cpu_used"), totals("cpu_total"))}</div>
      <div><h2>Выделено памяти</h2>${meter(totals("memory_mb_used"), totals("memory_mb_total"), memoryText)}</div>
      <div><h2>ВМ в состоянии Up</h2>${meter(working, state.vms.length)}</div>
    </div>
    <div class="grid-title"><h2>Хосты</h2>${viewLink("Открыть хосты", "hosts")}</div>${hostGrid()}
    <div class="grid-title"><h2>Последние события</h2>${viewLink("Все события", "events")}</div>${eventsGrid(state.events.slice(0, 5))}`;
}
function renderInventory() {
  const page = $("#resource-page");
  if (!page) return;
  const {vms, disks, hosts, view} = state;
  const profiles = ["ovirtmgmt", "production", "isolated"];
  const allocated = disks.reduce((sum, disk) => sum + disk.size_gb, 0);
  let markup;
  switch (view) {
    case "dashboard-main": markup = overview(); break;
    case "datacenters":
      markup = grid("Центры данных", ["Имя", "Состояние", "Тип", "Кластеры", "Хосты", "Домены хранения"], [
        ["Default", statusBadge("Up"), "Общий", viewLink("Default", "clusters"), viewLink(hosts.length, "hosts"), viewLink("data-01", "domains")]
      ]); break;
    case "clusters":
      markup = grid("Кластеры", ["Имя", "Центр данных", "Хосты", "Виртуальные машины", "Всего vCPU", "Всего памяти"], [
        ["Default", viewLink("Default", "datacenters"), viewLink(hosts.length, "hosts"), viewLink(vms.length, "vms", "cluster = Default"), totals("cpu_total"), memoryText(totals("memory_mb_total"))]
      ]); break;
    case "hosts": markup = hostGrid(); break;
    case "domains":
      markup = grid("Домены хранения", ["Имя", "Состояние", "Тип домена", "Центр данных", "Диски", "Виртуальный размер"], [
        ["data-01", statusBadge("Active"), "Данные", viewLink("Default", "datacenters"), viewLink(disks.length, "disks"), allocated + " ГБ"]
      ]); break;
    case "disks":
      markup = grid("Диски", ["Имя", "Состояние", "Виртуальный размер", "Интерфейс", "Домен хранения", "ВМ"], disks.map(disk => {
        const vm = findVm(disk.vm_id);
        return [escapeHtml(disk.name), statusBadge(disk.status), disk.size_gb + " ГБ", escapeHtml(disk.interface),
          viewLink(disk.storage_domain, "domains"), vm ? vmLink(vm) : escapeHtml(disk.vm_name)];
      }), "Нет виртуальных дисков"); break;
    case "networks":
      markup = grid("Сети", ["Имя", "Центр данных", "Назначение", "Профиль vNIC", "Подключено ВМ"], profiles.map((profile, i) => [
        profile, viewLink("Default", "datacenters"), ["Управление и ВМ", "Виртуальные машины", "Изолированная сеть"][i],
        viewLink(profile, "profiles"), viewLink(vms.filter(vm => vm.vnic_profile === profile).length, "vms", "vnic = " + profile)
      ])); break;
    case "profiles":
      markup = grid("Профили vNIC", ["Имя", "Сеть", "Центр данных", "Интерфейсы ВМ"], profiles.map(profile => [
        profile, viewLink(profile, "networks"), viewLink("Default", "datacenters"),
        `<div class="linked-vms">${vms.filter(vm => vm.vnic_profile === profile).map(vmLink).join(" ") || "—"}</div>`
      ])); break;
    case "tasks": markup = tasksGrid(); break;
    case "events": markup = eventsGrid(state.events); break;
    case "practice":
      markup = `<article class="guide">
        <h2>Самостоятельная практика</h2>
        <p>В этом тренажёре хосты, диски и гостевые ОС моделируются локально. Для тестов используй контракт макета и отдельную базу.</p>
        <div class="guide-links"><a href="/docs/EXERCISES.md" target="_blank" rel="noopener">Задания</a><a href="/docs/API.md" target="_blank" rel="noopener">Описание API</a><a href="/docs/README.md" target="_blank" rel="noopener">Запуск и настройка</a></div>
        <h2>С чего начать</h2>
        <ol>
          <li>Найди выключенные ВМ с помощью ${viewLink("поиска по состоянию", "vms", "status = Down")}. Создай свою ВМ, укажи ОС и сетевой профиль.</li>
          <li>Открой ВМ по имени. Создай снимок, измени число vCPU и проверь оба исхода предпросмотра.</li>
          <li>Запусти ВМ и перенеси её на другой хост. Сравни данные в разделах ${viewLink("Хосты", "hosts")}, ${viewLink("Задачи", "tasks")} и ${viewLink("События", "events")}.</li>
          <li>Повтори вход под учётной записью viewer. Какие действия доступны для этой роли через интерфейс и API?</li>
        </ol>
        <h2>Документация Orion soft</h2><p>Сравни макет с руководствами по <a href="https://wiki.orionsoft.ru/zvirt/latest/vms/vm-linux-create/" target="_blank" rel="noopener">созданию</a> и <a href="https://wiki.orionsoft.ru/zvirt/latest/vms/vm-admin/" target="_blank" rel="noopener">администрированию ВМ</a>.</p>
      </article>`; break;
    default: return;
  }
  updateMarkup(page, markup);
}
$("#view-content").addEventListener("click", event => {
  const target = event.target.closest("[data-filter]");
  if (target) {
    state.search = target.dataset.filter;
    state.page = 1;
    state.filter = "";
  }
});

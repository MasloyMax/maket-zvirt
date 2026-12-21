"use strict";

const vmCommands = {
  details: ["Сведения", "info"], edit: ["Изменить", "edit"], delete: ["Удалить", "trash"],
  start: ["Запустить", "play"], suspend: ["Приостановить", "pause"], stop: ["Выключить", "power"],
  poweroff: ["Отключить питание", "stop"], reboot: ["Перезагрузить", "refresh"],
  migrate: ["Мигрировать", "migrate"], clone: ["Клонировать ВМ", "copy"], snapshots: ["Снимки", "camera"]
};
const columns = {
  name: "Имя", status: "Состояние", host_name: "Хост", cluster_name: "Кластер", os_type: "ОС",
  cpu: "vCPU", memory_mb: "Память", disk_gb: "Диск", vnic_profile: "vNIC", boot_device: "Загрузка",
  datacenter_name: "Центр данных", description: "Описание"
};
const queryFields = new Map(Object.entries({
  name: "name", status: "status", "hosts.name": "host_name", host: "host_name", cluster: "cluster_name",
  datacenter: "datacenter_name", os: "os_type", memory: "memory_mb", cpu: "cpu", vnic: "vnic_profile", id: "id"
}));
function defaultColumns() {
  const defaults = ["name", "status", "host_name", "cluster_name", "os_type", "cpu", "memory_mb", "disk_gb"];
  try {
    const saved = JSON.parse(localStorage.getItem("maket.columns." + state.user.username));
    if (Array.isArray(saved) && saved.includes("name") && saved.includes("status")) return new Set(saved);
  } catch { /* The browser may block persistent storage. */ }
  return new Set(defaults);
}

// A small, bounded subset of portal search. Wildcards are text, never user-supplied regular expressions.
function matchesPattern(text, pattern) {
  if (!pattern.includes("*")) return text.includes(pattern);
  const parts = pattern.split("*");
  const first = parts.shift(), last = parts.pop();
  if (!text.startsWith(first) || !text.endsWith(last)) return false;
  let index = first.length;
  for (const part of parts) {
    const next = text.indexOf(part, index);
    if (next < 0) return false;
    index = next + part.length;
  }
  return index <= text.length - last.length;
}
function vmFilter(input) {
  const text = input.trim().toLowerCase().replace(/^vms:\s*/, "");
  if (!/[=<>!]/.test(text)) return vm => matchesPattern(vm.name.toLowerCase(), text);
  const conditions = text.split(/\s+and\s+/).map(item => {
    const match = /^([\w.]+)\s*(!=|>=|<=|=|<|>)\s*("[^"]+"|[^\s"=<>!]+)$/.exec(item);
    if (!match || !queryFields.has(match[1])) throw new Error("Проверьте условие. Пример запроса — name = demo* AND status = Down");
    const key = queryFields.get(match[1]), op = match[2], value = match[3].replace(/^"|"$/g, "");
    if (key === "memory_mb" || key === "cpu") {
      if (!/^\d+$/.test(value)) throw new Error("Для CPU и памяти в МБ укажите целое число.");
      const n = Number(value);
      return vm => ({"=": vm[key] === n, "!=": vm[key] !== n, ">": vm[key] > n, "<": vm[key] < n, ">=": vm[key] >= n, "<=": vm[key] <= n})[op];
    }
    if (!["=", "!="].includes(op)) throw new Error("Для этого поля доступны сравнения = и !=.");
    return vm => {
      const field = String(vm[key]).toLowerCase();
      const matches = key === "name" || value.includes("*") ? matchesPattern(field, value) : field === value;
      return op === "=" ? matches : !matches;
    };
  });
  return vm => conditions.every(condition => condition(vm));
}

function commandButton(command, vm, style = "") {
  const [label, glyph] = vmCommands[command];
  const text = command === "start" && vm?.status === "Suspended" ? "Возобновить" : label;
  return `<button type="button" class="${style}" data-command="${command}" ${canDo(command, vm) ? "" : "disabled"}>${icon(glyph)}${text}</button>`;
}
function vmLink(vm) {
  return `<button type="button" class="link vm-link" data-vm-details="${escapeHtml(vm.id)}" aria-label="Подробнее ${escapeHtml(vm.name)}">${escapeHtml(vm.name)}</button>`;
}
function renderVmShell() {
  state.columns = defaultColumns();
  const statuses = ["Up", "Down", "Suspended", ...transitions];
  $("#view-content").innerHTML = `
    <div class="vm-workspace">
      <div class="filter-row">
        <div class="search-wrap"><span>Vms:</span>
          <input type="search" id="vm-search" aria-label="Поиск ВМ" placeholder="Поиск по имени или условию" maxlength="240" autocomplete="off" value="${escapeHtml(state.search)}">
          <button type="button" data-popup="search" aria-label="Примеры поиска" title="Примеры поиска" aria-expanded="false">${icon("down")}</button>
        </div>
        <select id="vm-filter" aria-label="Статус ВМ"><option value="">Все состояния</option>${statuses.map(s => `<option value="${s}" ${s === state.filter ? "selected" : ""}>${s} · ${statusLabels[s]}</option>`).join("")}</select>
        <button type="button" class="button secondary" id="reset-filter" hidden>Сбросить</button>
        <button type="button" data-popup="columns" class="button secondary" title="Настроить столбцы" aria-label="Настроить столбцы" aria-expanded="false">${icon("columns")}${icon("down")}</button>
      </div>
      <div class="inline-error" id="filter-error" role="alert" hidden></div>
      <div class="command-bar" id="vm-commands"></div>
      <div class="table-scroll">
        <table class="vm-table" aria-label="Виртуальные машины"><thead id="vm-head"></thead><tbody id="vm-rows"></tbody></table>
        <div id="vm-empty" hidden></div>
      </div>
      <div class="pagination">
        <span id="vm-result-count"></span>
        <label>Строк на странице <select id="page-size">${[10,20,50,100].map(n => `<option ${n === state.pageSize ? "selected" : ""}>${n}</option>`).join("")}</select></label>
        <button type="button" class="plain previous" id="prev-page" aria-label="Предыдущая страница">${icon("arrow")}</button>
        <span id="page-index"></span>
        <button type="button" class="plain" id="next-page" aria-label="Следующая страница">${icon("arrow")}</button>
      </div>
    </div>
    <div id="vm-summary-strip"></div>`;
  $("#vm-search").addEventListener("input", event => { state.search = event.target.value; applyFilters(); });
  $("#vm-filter").addEventListener("change", event => { state.filter = event.target.value; applyFilters(); });
  $("#reset-filter").addEventListener("click", () => { state.filter = state.search = ""; applyFilters(); });
  $("#page-size").addEventListener("change", event => { state.pageSize = Number(event.target.value); applyFilters(); });
  $("#prev-page").addEventListener("click", () => { state.page--; renderVmRows(); });
  $("#next-page").addEventListener("click", () => { state.page++; renderVmRows(); });
}
function applyFilters() {
  $("#vm-search").value = state.search;
  $("#vm-filter").value = state.filter;
  state.page = 1;
  closePopup();
  renderVmRows();
}
function rowCell(vm, key) {
  switch (key) {
    case "name": return `<div class="vm-name">${icon("vm")}${vmLink(vm)}${vm.preview_snapshot_id ? '<span title="Просмотр снимка">' + icon("camera") + '</span>' : ""}</div>`;
    case "status": return statusBadge(vm.status, true);
    case "memory_mb": return memoryText(vm.memory_mb);
    case "os_type": return osNames[vm.os_type];
    case "disk_gb": return `${vm.disk_gb} ГБ`;
    case "boot_device": return bootNames[vm.boot_device];
    case "vnic_profile": return networkNames[vm.vnic_profile];
    default: return escapeHtml(vm[key] || "—");
  }
}
function rowActions(vm) {
  const command = vm.status === "Up" ? "stop" : "start";
  const label = command === "stop" ? "Остановить" : vm.status === "Suspended" ? "Возобновить" : "Запустить";
  return `<div class="row-actions">${isAdmin() ? `<button type="button" data-command="${command}" class="plain ${command}" title="${label}" aria-label="${label} ${escapeHtml(vm.name)}" ${canDo(command, vm) ? "" : "disabled"}>${icon(vmCommands[command][1])}</button>` : ""}
      <button type="button" class="plain" data-popup="row" aria-expanded="false" title="Действия" aria-label="Действия ${escapeHtml(vm.name)}">${icon("more")}</button></div>`;
}
function revealCreatedVm(id) {
  const vm = findVm(id);
  if (!vm) return;
  let visible = false;
  try { visible = vmFilter(state.search)(vm) && (!state.filter || state.filter === vm.status); }
  catch { /* An incomplete search cannot show the newly created VM. */ }
  if (!visible) {
    state.search = $("#vm-search").value = "";
    state.filter = $("#vm-filter").value = "";
  }
  state.selected = id;
  renderVmRows(id);
  $('#vm-rows [aria-selected="true"]')?.scrollIntoView({block: "nearest"});
}
function renderVmRows(revealId = null) {
  let filtered = [];
  $("#filter-error").hidden = true;
  try {
    const accepts = vmFilter(state.search);
    filtered = state.vms.filter(vm => (!state.filter || vm.status === state.filter) && accepts(vm));
  } catch (error) { showError(error, $("#filter-error")); }
  if (state.sort) {
    const collator = new Intl.Collator("ru", {numeric: true, sensitivity: "base"});
    filtered.sort((a, b) => collator.compare(a[state.sort], b[state.sort]) * (state.ascending ? 1 : -1));
  }
  const totalPages = Math.max(1, Math.ceil(filtered.length / state.pageSize));
  if (revealId) {
    const index = filtered.findIndex(vm => vm.id === revealId);
    if (index >= 0) state.page = Math.floor(index / state.pageSize) + 1;
  }
  state.page = Math.max(1, Math.min(state.page, totalPages));
  const offset = (state.page - 1) * state.pageSize;
  const items = filtered.slice(offset, offset + state.pageSize);
  if (!items.some(vm => vm.id === state.selected)) state.selected = items[0]?.id || null;
  const current = findVm(state.selected);
  if (!popup.hidden && ["row", "more"].includes(popup.dataset.type) &&
      (popup.dataset.id !== state.selected || popup.dataset.status !== current?.status ||
       popup.dataset.preview !== (current?.preview_snapshot_id || ""))) closePopup();
  const keys = Object.keys(columns).filter(key => state.columns.has(key));
  updateMarkup($("#vm-head"), `<tr><th class="select-cell"><span class="sr-only">Выбор</span></th>${keys.map(key => {
    const sorted = state.sort === key;
    return `<th aria-sort="${sorted ? (state.ascending ? "ascending" : "descending") : "none"}"><button type="button" data-sort="${key}">${columns[key]}${icon(sorted ? (state.ascending ? "up" : "down") : "sort")}</button></th>`;
  }).join("")}<th class="actions-cell"><span class="sr-only">Действия</span></th></tr>`);
  updateMarkup($("#vm-rows"), items.map(vm => `
    <tr data-testid="vm-row" data-vm-id="${escapeHtml(vm.id)}" data-vm-name="${escapeHtml(vm.name)}" aria-selected="${vm.id === state.selected}">
      <td class="select-cell"><input type="radio" name="vm" aria-label="Выбрать ${escapeHtml(vm.name)}" ${vm.id === state.selected ? "checked" : ""}></td>
      ${keys.map(key => `<td class="cell-${key}">${rowCell(vm,key)}</td>`).join("")}
      <td class="actions-cell">${rowActions(vm)}</td>
    </tr>`).join(""));
  updateMarkup($("#vm-commands"), isAdmin() ? `
    <button class="button primary" id="create-vm" type="button" ${state.hosts.length ? "" : "disabled"}>${icon("plus")}Создать ВМ</button>
    ${["edit", "delete"].map(k => commandButton(k, current, "button secondary")).join("")}
    <span class="separator"></span>
    ${["start", "suspend", "stop", "migrate"].map(k => commandButton(k, current, "button secondary")).join("")}
    <button type="button" class="button secondary" aria-expanded="false" data-popup="more" ${current ? "" : "disabled"}>Ещё ${icon("down")}</button>` :
    commandButton("details", current, "button secondary") + commandButton("snapshots", current, "button secondary"));
  $("#reset-filter").hidden = !state.search && !state.filter;
  $("#vm-result-count").textContent = `Показано ${filtered.length ? offset + 1 : 0}–${offset + items.length} из ${filtered.length}`;
  $("#page-index").textContent = `${state.page} / ${totalPages}`;
  $("#next-page").disabled = state.page >= totalPages;
  $("#prev-page").disabled = state.page <= 1;
  $("#vm-empty").hidden = !!filtered.length;
  if (!filtered.length) $("#vm-empty").innerHTML = state.filter || state.search ? emptyState("Ничего не найдено", "Измените запрос или сбросьте фильтры.") : emptyState("Нет виртуальных машин", "Список обновится автоматически.");
  renderSelection(current);
}
function renderSelection(vm) {
  const node = $("#vm-summary-strip");
  node.hidden = !vm;
  if (!vm) return;
  const latest = state.events.find(event => event.vm_id === vm.id);
  const facts = [
    ["Центр данных", vm.datacenter_name], ["Кластер", vm.cluster_name], ["Хост", vm.host_name],
    ["Профиль vNIC", networkNames[vm.vnic_profile]], ["Загрузка", bootNames[vm.boot_device]],
    ["Описание", vm.description || "—"]
  ];
  updateMarkup(node, `<div class="selection-title"><span>${icon("vm")}${escapeHtml(vm.name)}</span>${statusBadge(vm.status)}
    <div><button class="link" data-command="snapshots">${icon("camera")}Снимки</button><button class="link" data-command="details">Все сведения ${icon("arrow")}</button></div></div>
    ${vm.preview_snapshot_id ? '<div class="preview-strip">Идёт предварительный просмотр снимка. Подтвердите или отмените изменения на вкладке «Снимки».</div>' : ""}
    <dl>${facts.map(([name, value]) => `<div><dt>${name}</dt><dd>${escapeHtml(value)}</dd></div>`).join("")}</dl>
    ${latest ? `<div class="recent">${icon("events")}${escapeHtml(dateText(latest.created_at))} · ${escapeHtml(latest.message)}</div>` : ""}`);
}


let popupAnchor = null;
const popup = $("#vm-menu");
function closePopup() {
  popup.hidden = true;
  popupAnchor?.setAttribute("aria-expanded", "false");
  popupAnchor = null;
}
function showPopup(type, anchor, point = null) {
  const toggle = popupAnchor === anchor;
  closePopup();
  if (toggle && !point) return;
  const vm = findVm(state.selected);
  popup.dataset.type = type;
  popup.dataset.id = vm?.id || "";
  popup.dataset.status = vm?.status || "";
  popup.dataset.preview = vm?.preview_snapshot_id || "";
  if (type === "columns") {
    popup.innerHTML = Object.entries(columns).map(([key, title]) =>
      `<label><input type="checkbox" value="${key}" ${state.columns.has(key) ? "checked" : ""} ${["name","status"].includes(key) ? "disabled" : ""}>${title}</label>`).join("");
  } else if (type === "search") {
    const examples = ["name = demo* AND status = Down", "hosts.name = node-01", "cluster = Default", "memory >= 2048", "os = linux"];
    popup.innerHTML = '<strong>Примеры поиска</strong>' + examples.map(example => `<button type="button" data-query="${escapeHtml(example)}">${escapeHtml(example)}</button>`).join("");
  } else {
    if (!vm) return;
    const commands = !isAdmin() ? ["details", "snapshots"] : type === "row" ? Object.keys(vmCommands) : ["details", "reboot", "poweroff", "clone", "snapshots"];
    popup.innerHTML = `<strong>${escapeHtml(vm.name)}</strong>` + commands.map(command => commandButton(command, vm)).join("");
  }
  popup.hidden = false;
  popupAnchor = anchor;
  anchor?.setAttribute("aria-expanded", "true");
  const rect = anchor.getBoundingClientRect();
  const x = point ? point.clientX : rect.right - popup.offsetWidth;
  let y = point ? point.clientY : rect.bottom + 5;
  if (!point && y + popup.offsetHeight > innerHeight && rect.top > popup.offsetHeight) y = rect.top - popup.offsetHeight - 5;
  popup.style.left = Math.max(6, Math.min(x, innerWidth - popup.offsetWidth - 8)) + "px";
  popup.style.top = Math.max(6, Math.min(y, innerHeight - popup.offsetHeight - 8)) + "px";
  popup.querySelector("button:enabled,input:enabled")?.focus({preventScroll: true});
}
function selectRow(row) {
  if (!row || row.dataset.vmId === state.selected) return;
  state.selected = row.dataset.vmId;
  renderVmRows();
}
$("#view-content").addEventListener("click", event => {
  const row = event.target.closest("[data-vm-id]");
  const button = event.target.closest("button");
  const radio = event.target.matches("input[type=radio]");
  selectRow(row);
  if (radio) $("#vm-rows input:checked")?.focus({preventScroll: true});
  if (!button || button.disabled) return;
  if (button.dataset.popup) {
    // Selecting another row may have replaced the old button.
    const anchor = row ? $('#vm-rows [aria-selected="true"] [data-popup="row"]') : button;
    return showPopup(button.dataset.popup, anchor);
  }
  closePopup();
  if (button.id === "create-vm") openVmForm();
  if (button.dataset.vmDetails) dispatchVm("details", button.dataset.vmDetails);
  if (button.dataset.command) dispatchVm(button.dataset.command, state.selected);
  if (button.dataset.sort) {
    state.ascending = state.sort !== button.dataset.sort || !state.ascending;
    state.sort = button.dataset.sort;
    state.page = 1;
    renderVmRows();
    $(`[data-sort="${state.sort}"]`).focus({preventScroll: true});
  }
});
$("#view-content").addEventListener("contextmenu", event => {
  const row = event.target.closest("[data-vm-id]");
  if (!row) return;
  event.preventDefault();
  selectRow(row);
  showPopup("row", $('#vm-rows [aria-selected="true"] [data-popup="row"]'), event);
});
popup.addEventListener("change", event => {
  const box = event.target;
  if (box.checked) state.columns.add(box.value);
  else state.columns.delete(box.value);
  if (!state.columns.has(state.sort)) state.sort = "";
  try { localStorage.setItem("maket.columns." + state.user.username, JSON.stringify([...state.columns])); }
  catch { notice("Выбор столбцов действует до перезагрузки."); }
  renderVmRows();
});
popup.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button || button.disabled) return;
  closePopup();
  if (button.dataset.query) {
    state.search = button.dataset.query;
    applyFilters();
    $("#vm-search").focus();
  } else if (button.dataset.command) dispatchVm(button.dataset.command, popup.dataset.id);
});
document.addEventListener("pointerdown", event => {
  if (!popup.contains(event.target) && !popupAnchor?.contains(event.target)) closePopup();
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    if (!popup.hidden) { popupAnchor?.focus(); closePopup(); }
    else if (compact.matches && !$("#modal").open) toggleNav(false);
  }
});
addEventListener("resize", closePopup);
document.addEventListener("scroll", event => { if (!popup.hidden && event.target !== popup) closePopup(); }, true);


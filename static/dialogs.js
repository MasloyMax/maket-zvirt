"use strict";

// Keep a single native dialog. Opening another form replaces its contents.
function openModal(kind, title, symbol, content, data = {}) {
  const modal = $("#modal");
  const previous = state.dialog;
  const origin = previous?.kind === "details" && previous.vmId === data.vmId
    ? previous.tab : null;
  state.dialog = {kind, origin, ...data};
  modal.dataset.kind = kind;
  modal.innerHTML = `
    <div class="modal-header">
      ${icon(symbol)}
      <h2 id="modal-title">${escapeHtml(title)}</h2>
      <button type="button" class="modal-dismiss" data-close aria-label="Закрыть окно">${icon("x")}</button>
    </div>
    <div id="modal-error" class="inline-error" role="alert" hidden></div>
    ${content}`;
  if (!modal.open) modal.showModal();
  modal.scrollTop = 0;
  ($("[autofocus]", modal) || $(".modal-dismiss", modal)).focus({preventScroll: true});
}

function closeModal() {
  state.dialog = null;
  $("#modal").close();
}

function cancelModal() {
  const current = state.dialog;
  if (current?.kind !== "details" && current?.origin && findVm(current.vmId)) {
    openDetails(current.vmId, current.origin);
  } else closeModal();
}

function openModalForm(kind, title, symbol, vm, body, submitText, callback, danger = false) {
  const formId = ["create", "edit"].includes(kind) ? "vm-form" : `${kind}-form`;
  openModal(kind, title, symbol, `
    <form id="${formId}" class="modal-form">
      <div class="modal-body">${body}</div>
      <div class="modal-footer">
        <button type="button" class="button secondary" data-close>Отмена</button>
        <button type="submit" class="button ${danger ? "danger" : "primary"}">${submitText}</button>
      </div>
    </form>`, {vmId: vm?.id});
  const form = $(`#${formId}`);
  const current = state.dialog;
  form.addEventListener("submit", async event => {
    event.preventDefault();
    const submit = $("button[type=submit]", form);
    if (submit.disabled) return;
    submit.disabled = true;
    $("#modal-error").hidden = true;
    try {
      const {message, tab, id, createdId} = await callback(form.elements, current);
      await refresh();
      if (state.dialog !== current) return;
      if (tab && findVm(id || current.vmId)) openDetails(id || current.vmId, tab);
      else closeModal();
      if (createdId && state.view === "vms") revealCreatedVm(createdId);
      notice(message);
    } catch (error) {
      if (state.dialog === current) {
        const fields = Object.values(error.fields || {});
        showError(fields.length ? new Error([error.message, ...fields].join(" ")) : error, $("#modal-error"));
        $("#modal").scrollTop = 0;
      }
    } finally {
      submit.disabled = false;
    }
  });
}

function modalOptions(names, current) {
  return Object.entries(names).map(([key, text]) =>
    `<option value="${escapeHtml(key)}"${key === current ? " selected" : ""}>${escapeHtml(text)}</option>`
  ).join("");
}

function vmNameInput(value = "", label = "Имя ВМ") {
  return `<div class="modal-field">
      <label for="vm-name">${label}</label>
      <input id="vm-name" name="name" value="${escapeHtml(value)}" placeholder="Например, test-server"
        minlength="3" maxlength="40" aria-describedby="vm-name-help" required autofocus>
      <small id="vm-name-help">3–40 знаков. Буквы, цифры, точка, дефис или _</small>
    </div>`;
}

function openVmForm(vm = null) {
  if (!isAdmin() || (vm && !canDo("edit", vm))) return;
  const edit = Boolean(vm);
  const hosts = Object.fromEntries(state.hosts.map(host => [host.id, host.name]));
  const body = `
    <fieldset class="vm-group">
      <legend>Общее</legend>
      <div class="vm-fields">
        ${vmNameInput(vm?.name)}
        <div class="modal-field">
          <label for="vm-os">Операционная система</label>
          <select id="vm-os" name="os_type">${modalOptions(osNames, vm?.os_type || "linux")}</select>
        </div>
        <div class="modal-field vm-full">
          <label for="vm-description">Описание</label>
          <textarea id="vm-description" name="description" rows="2" maxlength="500" placeholder="Необязательно">${escapeHtml(vm?.description)}</textarea>
        </div>
        <div class="modal-field">
          <label for="vm-host">Хост</label>
          <select id="vm-host" name="host_id" required${edit ? " disabled" : ""}>
            ${modalOptions(hosts, vm?.host_id || "host-1")}
          </select>
          <small>${edit ? "Для смены хоста используйте миграцию." : "Центр данных и кластер — Default"}</small>
        </div>
        <div class="modal-field">
          <label for="vm-vnic">vNIC-профиль (nic1)</label>
          <select id="vm-vnic" name="vnic_profile">${modalOptions(networkNames, vm?.vnic_profile || "ovirtmgmt")}</select>
        </div>
      </div>
    </fieldset>
    <fieldset class="vm-group">
      <legend>Система</legend>
      <div class="vm-fields vm-resources">
        <div class="modal-field">
          <label for="vm-cpu">vCPU</label>
          <input id="vm-cpu" name="cpu" type="number" min="1" max="16" value="${Number(vm?.cpu || 2)}" required>
          <small>1–16</small>
        </div>
        <div class="modal-field">
          <label for="vm-memory">Память, МБ</label>
          <input id="vm-memory" name="memory_mb" type="number" min="256" max="32768" value="${Number(vm?.memory_mb || 2048)}" required>
          <small>256–32 768 МБ</small>
        </div>
        <div class="modal-field">
          <label for="vm-disk">Диск, ГБ</label>
          <input id="vm-disk" name="disk_gb" type="number" min="1" max="500" value="${Number(vm?.disk_gb || 20)}" required>
          <small>1–500 ГБ · data-01</small>
        </div>
      </div>
    </fieldset>
    <fieldset class="vm-group">
      <legend>Параметры загрузки</legend>
      <div class="modal-field vm-boot">
        <label for="vm-boot">Первое устройство</label>
        <select id="vm-boot" name="boot_device">${modalOptions(bootNames, vm?.boot_device || "hd")}</select>
      </div>
    </fieldset>`;
  openModalForm(edit ? "edit" : "create", edit ? "Изменить ВМ" : "Создать ВМ",
    edit ? "edit" : "vm", vm, body, edit ? "Сохранить" : "Создать", async fields => {
      const payload = {
        name: fields.name.value, description: fields.description.value,
        cpu: Number(fields.cpu.value), memory_mb: Number(fields.memory_mb.value), disk_gb: Number(fields.disk_gb.value),
        os_type: fields.os_type.value, vnic_profile: fields.vnic_profile.value, boot_device: fields.boot_device.value
      };
      if (!edit) payload.host_id = fields.host_id.value;
      const result = await api(edit ? vmPath(vm.id) : "/api/vms", {method: edit ? "PATCH" : "POST", body: payload});
      return edit
        ? {message: `Параметры ${result.name} сохранены`, tab: "general"}
        : {message: `ВМ ${result.name} создана`, createdId: result.id};
    });
}

function vmPath(id) {
  return `/api/vms/${encodeURIComponent(id)}`;
}

function openClone(vm) {
  openModalForm("clone", "Клонировать ВМ", "copy", vm, `
    <p>Новая ВМ получит конфигурацию <strong>${escapeHtml(vm.name)}</strong> и будет выключена.
      Снимки и история операций останутся у исходной машины.</p>
    ${vmNameInput("", "Имя новой ВМ")}`, "Клонировать", async fields => {
    const result = await api(`${vmPath(vm.id)}/clone`, {method: "POST", body: {name: fields.name.value}});
    return {message: `Создана копия ${result.name}`, createdId: result.id};
  });
}

function confirmDeleteVm(vm) {
  openModalForm("delete", "Удалить ВМ", "trash", vm, `
    <p>Удалить ВМ <strong>${escapeHtml(vm.name)}</strong> вместе с её виртуальным диском и всеми снимками?</p>
    <p class="modal-note">Вернуть удалённую машину в этом стенде нельзя.</p>`, "Удалить", async () => {
    await api(vmPath(vm.id), {method: "DELETE"});
    return {message: `ВМ ${vm.name} удалена`};
  }, true);
}

function openMigration(vm) {
  const targets = state.hosts.filter(host => host.id !== vm.host_id && host.status === "Up");
  const options = Object.fromEntries(targets.map(host => [
    host.id, `${host.name} · свободно ${host.cpu_total - host.cpu_used} vCPU, ${memoryText(host.memory_mb_total - host.memory_mb_used)}`
  ]));
  openModalForm("migration", "Миграция ВМ", "migrate", vm, `
    <p>Перенести работающую ВМ <strong>${escapeHtml(vm.name)}</strong> с хоста <strong>${escapeHtml(vm.host_name)}</strong>?</p>
    <div class="modal-field">
      <label for="target-host">Целевой хост</label>
      <select id="target-host" name="target_host_id" required autofocus>${modalOptions(options)}</select>
      <small>${targets.length ? `Потребуется ${vm.cpu} vCPU и ${memoryText(vm.memory_mb)} памяти.` : "Нет доступных хостов."}</small>
    </div>`, "Мигрировать", async fields => {
    await api(`${vmPath(vm.id)}/actions/migrate`, {method: "POST", body: {target_host_id: fields.target_host_id.value}});
    return {message: `Миграция ${vm.name} началась`};
  });
  if (!targets.length) $("#migration-form button[type=submit]").disabled = true;
}

function confirmPower(vm, action) {
  const titles = {stop: "Выключить", poweroff: "Отключить питание", reboot: "Перезагрузить"};
  const verb = titles[action];
  openModalForm(action, `${verb} ВМ`, action === "reboot" ? "refresh" : "power", vm, `
    <p>${verb} ВМ <strong>${escapeHtml(vm.name)}</strong>?</p>
    ${action === "poweroff" ? '<p class="modal-warning">Принудительное отключение питания завершает работу ВМ без штатного выключения ОС.</p>' : ""}
    <div class="modal-field">
      <label for="power-reason">Причина</label>
      <input id="power-reason" name="reason" maxlength="200" placeholder="Необязательно" autofocus>
      <small>Причина появится в журнале событий.</small>
    </div>`, "ОК", async (fields, current) => {
    const reason = fields.reason.value.trim();
    await api(`${vmPath(vm.id)}/actions/${action}`, {method: "POST", body: reason ? {reason} : {}});
    return {message: `${actionNames[action]} ВМ ${vm.name} · задача принята`, tab: current.origin};
  }, action === "poweroff");
}

const vmDetailTabs = {
  general: "Общее", snapshots: "Снимки", disks: "Диски",
  interfaces: "Сетевые интерфейсы", events: "События"
};

function vmActionButton(command, symbol, label) {
  return `<button type="button" class="button secondary small" data-detail-command="${command}">
    ${icon(symbol)}<span>${label}</span>
  </button>`;
}

function openDetails(id, tab) {
  const vm = findVm(id);
  if (!vm) return;
  const tabs = Object.entries(vmDetailTabs).map(([key, text]) =>
    `<button role="tab" id="tab-${key}" aria-controls="panel-${key}" data-tab="${key}" type="button">${text}</button>`
  ).join("");
  const panel = (key, body) => `<section role="tabpanel" aria-labelledby="tab-${key}"
    id="panel-${key}" hidden>${body}</section>`;
  openModal("details", vm.name, "vm", `
    <div class="detail-tools">
      <span id="detail-status"></span>
      ${isAdmin() ? `
        ${vmActionButton("start", "play", "Запустить")}
        ${vmActionButton("suspend", "pause", "Приостановить")}
        ${vmActionButton("stop", "stop", "Выключить")}
        ${vmActionButton("reboot", "refresh", "Перезагрузить")}
        ${vmActionButton("poweroff", "power", "Отключить питание")}`
        : '<span class="modal-note">Только просмотр</span>'}
    </div>
    <div class="detail-tabs" role="tablist" aria-label="Сведения о ВМ">${tabs}</div>
    <div class="modal-body">
      <div id="preview-info" class="modal-warning" hidden></div>
      ${panel("general", `
        <div id="vm-summary"></div>
        ${isAdmin() ? `<details class="vm-training">
          <summary>Учебный сценарий ошибки</summary>
          <p>Задача запуска завершится ошибкой, и ВМ вернётся в состояние Down.</p>
          <button type="button" class="button secondary small" data-detail-command="fail-start">Запустить с учебной ошибкой</button>
        </details>` : ""}`)}
      ${panel("snapshots", `
        <p class="modal-note" id="snapshot-note"></p>
        ${isAdmin() ? `<form id="snapshot-form">
          <label for="snapshot-name" class="sr-only">Имя снимка</label>
          <input id="snapshot-name" name="name" placeholder="Имя снимка" maxlength="60" required>
          <button class="button primary" type="submit">${icon("camera")} Создать снимок</button>
        </form>` : ""}
        <div id="snapshot-list" class="detail-table">Загрузка снимков…</div>
        <div id="snapshot-result" role="status"></div>`)}
      ${panel("disks", '<div class="detail-table" id="vm-disks"></div>')}
      ${panel("interfaces", '<div class="detail-table" id="vm-interfaces"></div>')}
      ${panel("events", '<div class="detail-table" id="vm-events"></div>')}
    </div>
    <div class="modal-footer">
      ${isAdmin() ? `
        ${vmActionButton("edit", "edit", "Изменить")}
        ${vmActionButton("clone", "copy", "Клонировать")}
        ${vmActionButton("migrate", "migrate", "Мигрировать")}
        ${vmActionButton("delete", "trash", "Удалить")}` : ""}
      <button type="button" class="button secondary small detail-close" data-close>Закрыть</button>
    </div>`, {vmId: id});
  $("#snapshot-form")?.addEventListener("submit", event => {
    event.preventDefault();
    snapshotAction("create");
  });
  showDetailTab(tab || (vm.preview_snapshot_id ? "snapshots" : "general"));
}

function showDetailTab(tab) {
  if (!Object.hasOwn(vmDetailTabs, tab)) return;
  state.dialog.tab = tab;
  $$(".detail-tabs [role=tab]").forEach(button => {
    const active = button.dataset.tab === tab;
    button.setAttribute("aria-selected", String(active));
    button.tabIndex = active ? 0 : -1;
    $(`#panel-${button.dataset.tab}`).hidden = !active;
    if (active) button.focus({preventScroll: true});
  });
  updateDetails();
}

// Keep DOM and focus stable on periodic refresh, especially in the snapshots tab.
function fillDetail(selector, markup) {
  updateMarkup($(selector), markup);
}

function vmSummary(vm) {
  const values = [
    ["Центр данных", vm.datacenter_name], ["Кластер", vm.cluster_name],
    ["Хост", vm.host_name, "detail-host"], ["Операционная система", osNames[vm.os_type]],
    ["Процессоры", `${vm.cpu} vCPU`, "detail-cpu"], ["Память", memoryText(vm.memory_mb), "detail-memory"],
    ["Диск", `${vm.disk_gb} ГБ`, "detail-disk"], ["Первое устройство", bootNames[vm.boot_device]],
    ["vNIC-профиль", networkNames[vm.vnic_profile]], ["Создана", dateText(vm.created_at)],
    ["ID", vm.id, "detail-id"], ["Описание", vm.description || "—", "detail-description"]
  ];
  return `<dl>${values.map(([label, value, id]) => `
    <div><dt>${label}</dt><dd${id ? ` id="${id}"` : ""}>${escapeHtml(value)}</dd></div>`).join("")}</dl>`;
}

function vmDetailTable(label, headers, rows, empty) {
  if (!rows.length) return `<div class="detail-empty">${empty}</div>`;
  return `<table aria-label="${label}">
    <thead><tr>${headers.map(title => `<th scope="col">${title}</th>`).join("")}</tr></thead>
    <tbody>${rows.map(row => `<tr>${row.map(cell => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody>
  </table>`;
}

function updateDetails() {
  const current = state.dialog;
  if (current?.kind !== "details") return;
  const vm = findVm(current.vmId);
  if (!vm) {
    closeModal();
    notice("Виртуальная машина больше недоступна.");
    return;
  }
  if ($("#modal-title").textContent !== vm.name) $("#modal-title").textContent = vm.name;
  fillDetail("#detail-status", statusBadge(vm.status));
  $$("[data-detail-command]", $("#modal")).forEach(button => {
    const command = button.dataset.detailCommand;
    button.disabled = current.busy || (command === "fail-start"
      ? !isAdmin() || vm.status !== "Down"
      : !canDo(command, vm));
    if (command === "start") {
      const label = vm.status === "Suspended" ? "Возобновить" : "Запустить";
      if ($("span", button).textContent !== label) $("span", button).textContent = label;
    }
  });
  $("#preview-info").hidden = !vm.preview_snapshot_id;
  if (vm.preview_snapshot_id) {
    const snapshot = current.snapshots?.find(item => item.id === vm.preview_snapshot_id);
    const caption = snapshot ? `«${escapeHtml(snapshot.name)}»` : "";
    const hint = vm.status !== "Down" ? "Чтобы подтвердить или отменить изменения, выключите ВМ."
      : current.tab !== "snapshots" ? "Подтвердите или отмените изменения на вкладке «Снимки»."
      : "Для проверки можно запустить ВМ и затем снова выключить её.";
    fillDetail("#preview-info", `<strong>Предпросмотр снимка ${caption}</strong>
      <span>Параметры применены временно. ${hint}</span>`);
  }
  fillDetail("#vm-summary", vmSummary(vm));
  if (current.tab === "snapshots") {
    renderSnapshots(vm, current);
    if (!current.busy) loadSnapshots(current);
  } else if (current.tab === "disks") {
    const rows = state.disks.filter(disk => disk.vm_id === vm.id).map(disk =>
      [disk.name, `${disk.size_gb} ГБ`, disk.storage_domain, disk.interface, disk.status].map(escapeHtml));
    fillDetail("#vm-disks", vmDetailTable("Диски ВМ",
      ["Имя", "Размер", "Домен хранения", "Интерфейс", "Состояние"], rows, "Нет дисков."));
  } else if (current.tab === "interfaces") {
    const rows = vm.vnic_profile === "none" ? [] : [["nic1", escapeHtml(networkNames[vm.vnic_profile]), "VirtIO"]];
    fillDetail("#vm-interfaces", vmDetailTable("Сетевые интерфейсы ВМ",
      ["Имя", "vNIC-профиль", "Тип"], rows, "Сетевые интерфейсы не подключены."));
  } else if (current.tab === "events") {
    const rows = state.events.filter(event => event.vm_id === vm.id).map(event =>
      [dateText(event.created_at), event.level, event.message].map(escapeHtml));
    fillDetail("#vm-events", vmDetailTable("События ВМ",
      ["Время", "Уровень", "Событие"], rows, "В журнале пока нет событий этой ВМ."));
  }
}

async function loadSnapshots(current) {
  if (current.loading) return;
  const request = Symbol();
  current.loading = request;
  try {
    const data = await api(`${vmPath(current.vmId)}/snapshots`);
    if (state.dialog !== current || current.loading !== request) return;
    current.snapshots = data.items;
    const vm = findVm(current.vmId);
    if (vm) renderSnapshots(vm, current);
  } catch (error) {
    if (state.dialog === current && current.loading === request && current.tab === "snapshots") {
      showError(error, $("#modal-error"));
    }
  } finally {
    if (current.loading === request) current.loading = null;
  }
}

function renderSnapshots(vm, current) {
  const preview = vm.preview_snapshot_id;
  const disabled = vm.status !== "Down" || current.busy;
  $("#snapshot-note").textContent = preview
    ? "Подтверждение сохранит параметры снимка. Отмена вернёт исходную конфигурацию."
    : "Снимок сохраняет конфигурацию ВМ. Создание, предпросмотр и удаление доступны в состоянии Down.";
  if ($("#snapshot-form")) {
    $("#snapshot-form").hidden = Boolean(preview);
    $$("#snapshot-form input, #snapshot-form button").forEach(field => { field.disabled = disabled || Boolean(preview); });
  }
  if (!current.snapshots) return;
  const rows = current.snapshots.map(snapshot => {
    const active = preview === snapshot.id;
    const config = snapshot.configuration;
    const cells = [
      escapeHtml(snapshot.name) + (active ? '<strong class="snapshot-active">Предпросмотр</strong>' : ""),
      escapeHtml(dateText(snapshot.created_at)),
      `<details class="snapshot-config">
        <summary>${Number(config.cpu)} vCPU · ${memoryText(config.memory_mb)} · ${Number(config.disk_gb)} ГБ</summary>
        <div>${escapeHtml(osNames[config.os_type])} · ${escapeHtml(networkNames[config.vnic_profile])}</div>
        <div>Загрузка · ${escapeHtml(bootNames[config.boot_device])}</div>
        <div>${escapeHtml(config.description || "Без описания")}</div>
      </details>`
    ];
    if (isAdmin()) {
      const action = (key, label) => `<button type="button" class="button secondary small" data-snapshot-action="${key}"
        ${key === "delete" ? `aria-label="Удалить снимок ${escapeHtml(snapshot.name)}"` : ""}
        data-snapshot-id="${escapeHtml(snapshot.id)}"${disabled ? " disabled" : ""}>${label}</button>`;
      const controls = active
        ? action("commit", "Подтвердить") + action("undo", "Отменить предпросмотр")
        : !preview ? action("preview", "Предпросмотр") + action("delete", "Удалить") : "";
      cells.push(`<div class="snapshot-actions">${controls}</div>`);
    }
    return cells;
  });
  const columns = ["Имя", "Создан", "Конфигурация"];
  if (isAdmin()) columns.push("Действия");
  fillDetail("#snapshot-list", vmDetailTable("Снимки ВМ", columns, rows, "Снимков пока нет."));
}

async function snapshotAction(action, id) {
  const current = state.dialog;
  const vm = findVm(current?.vmId);
  if (current?.kind !== "details" || current.busy || !isAdmin() || vm?.status !== "Down") return;
  const path = `${vmPath(vm.id)}/snapshots`;
  const snapshot = current.snapshots?.find(item => item.id === id);
  if (action !== "create" && !snapshot) return;
  if (action === "delete") {
    openModalForm("delete-snapshot", "Удалить снимок", "trash", vm, `
      <p>Удалить снимок <strong>${escapeHtml(snapshot.name)}</strong> ВМ ${escapeHtml(vm.name)}?</p>`, "Удалить", async () => {
      await api(`${path}/${encodeURIComponent(id)}`, {method: "DELETE"});
      return {message: "Снимок удалён", tab: "snapshots"};
    }, true);
    return;
  }
  const messages = {
    create: "Снимок создан.", preview: "Конфигурация временно применена.",
    commit: "Изменения подтверждены.", undo: "Исходная конфигурация восстановлена."
  };
  // Ignore any list request started before the mutation.
  current.loading = null;
  current.busy = true;
  $("#modal-error").hidden = true;
  $("#snapshot-result").textContent = "";
  updateDetails();
  try {
    if (action === "create") {
      await api(path, {method: "POST", body: {name: $("#snapshot-name").value}});
      if (state.dialog === current) $("#snapshot-form").reset();
    } else {
      await api(`${path}/${encodeURIComponent(id)}/${action}`, {method: "POST", body: {}});
    }
    await refresh();
    if (state.dialog === current) $("#snapshot-result").textContent = messages[action];
  } catch (error) {
    if (state.dialog === current) showError(error, $("#modal-error"));
  } finally {
    current.busy = false;
    if (state.dialog === current) updateDetails();
  }
}

function dispatchVm(command, id) {
  const vm = findVm(id);
  if (!vm) return;
  if (command === "details") return openDetails(id);
  if (command === "snapshots") return openDetails(id, "snapshots");
  if (!isAdmin()) return;
  const inDialog = state.dialog?.kind === "details";
  if (command === "fail-start" && vm.status === "Down") {
    return runAction(id, "start", {simulate_failure: true}, inDialog);
  }
  if (!canDo(command, vm)) return;
  switch (command) {
    case "edit": return openVmForm(vm);
    case "clone": return openClone(vm);
    case "delete": return confirmDeleteVm(vm);
    case "migrate": return openMigration(vm);
    case "start":
    case "suspend": return runAction(id, command, {}, inDialog);
    case "stop":
    case "reboot":
    case "poweroff": return confirmPower(vm, command);
  }
}

$("#modal").addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button || button.disabled) return;
  if (button.hasAttribute("data-close")) return cancelModal();
  const {tab, detailCommand, snapshotAction: action, snapshotId} = button.dataset;
  if (tab) showDetailTab(tab);
  else if (detailCommand) dispatchVm(detailCommand, state.dialog.vmId);
  else if (action) snapshotAction(action, snapshotId);
});
$("#modal").addEventListener("keydown", event => {
  if (!event.target.matches("[role=tab]")) return;
  const tabs = Object.keys(vmDetailTabs);
  const i = tabs.indexOf(state.dialog.tab);
  const keys = {ArrowLeft: (i + tabs.length - 1) % tabs.length, ArrowRight: (i + 1) % tabs.length,
    Home: 0, End: tabs.length - 1};
  if (Object.hasOwn(keys, event.key)) {
    event.preventDefault();
    showDetailTab(tabs[keys[event.key]]);
    event.currentTarget.querySelector('[aria-selected="true"]').scrollIntoView({block: "nearest", inline: "nearest"});
  }
});
$("#modal").addEventListener("cancel", event => {
  event.preventDefault();
  cancelModal();
});
$("#modal").addEventListener("close", () => {
  // The queued close event can arrive after another dialog has opened.
  if (!$("#modal").open) state.dialog = null;
});

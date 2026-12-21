"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const state = {
  user: null, view: "vms", vms: [], hosts: [], tasks: [], events: [], disks: [],
  dialog: null, search: "", filter: "", selected: null, sort: "", ascending: true,
  page: 1, pageSize: 20, pending: null, toastTimer: null
};
const osNames = {linux: "Linux", rhel_9: "Red Hat Enterprise Linux 9", astra_linux: "Astra Linux", windows_2022: "Windows Server 2022", other: "Другая ОС"};
const networkNames = {ovirtmgmt: "ovirtmgmt", production: "production", isolated: "isolated", none: "Без подключения"};
const bootNames = {hd: "Жёсткий диск", cdrom: "CD-ROM", network: "Сеть (PXE)"};
const transitions = new Set(["Starting", "Stopping", "Rebooting", "Migrating", "Restoring", "Suspending"]);
const statusLabels = {
  Up: "Работает", Down: "Выключена", Starting: "Запускается", Stopping: "Выключается", Rebooting: "Перезагружается",
  Migrating: "Переносится", Restoring: "Восстанавливается", Suspended: "Приостановлена", Suspending: "Приостанавливается",
  Running: "Выполняется", Completed: "Завершено", Failed: "Ошибка"
};
const actionNames = {start: "Запуск", stop: "Выключение", reboot: "Перезагрузка", migrate: "Миграция", restore: "Восстановление", suspend: "Приостановка", poweroff: "Отключение питания"};
const sections = [
  ["Обзор", "dashboard", "dashboard-main"],
  ["Ресурсы", "server", {datacenters: "Центры данных", clusters: "Кластеры", hosts: "Хосты", vms: "Виртуальные машины"}],
  ["Сеть", "network", {networks: "Сети", profiles: "Профили vNIC"}],
  ["Хранилище", "disk", {domains: "Домены хранения", disks: "Диски"}],
  ["Мониторинг", "events", {events: "События", tasks: "Задачи"}],
  ["Практика", "book", "practice"]
];
const pages = new Map();
const compact = window.matchMedia("(max-width: 930px)");
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[char]));
}
function dateText(value) {
  if (!value) return "—";
  return new Intl.DateTimeFormat("ru-RU", {day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit"}).format(new Date(value));
}
function memoryText(mb) { return `${Number((Number(mb) / 1024).toFixed(2)).toLocaleString("ru-RU")} ГБ`; }
function isAdmin() { return state.user?.role === "admin"; }
function findVm(id) { return state.vms.find(vm => vm.id === id); }
function statusBadge(status, testId = false) {
  const category = transitions.has(status) ? "busy" : String(status).toLowerCase();
  return `<span class="status-badge ${escapeHtml(category)}" title="${escapeHtml(statusLabels[status] || status)}"${testId ? ' data-testid="vm-status"' : ""}>${escapeHtml(status)}</span>`;
}
function emptyState(title, message) {
  return `<div class="empty-state"><strong>${escapeHtml(title)}</strong><p>${escapeHtml(message)}</p></div>`;
}

// Replacing a table on every tick loses focus and interrupts text selection.
const lastRender = new WeakMap();
function updateMarkup(node, markup) {
  if (lastRender.get(node) === markup) return;
  node.innerHTML = markup;
  lastRender.set(node, markup);
}
function canDo(command, vm) {
  if (!vm) return false;
  if (["details", "snapshots"].includes(command)) return true;
  if (!isAdmin()) return false;
  const up = vm.status === "Up", down = vm.status === "Down", asleep = vm.status === "Suspended";
  switch (command) {
    case "start": return down || asleep;
    case "stop": case "reboot": case "suspend": return up;
    case "poweroff": return up || asleep;
    case "migrate": return up && !vm.preview_snapshot_id;
    case "clone": return (down || up) && !vm.preview_snapshot_id;
    case "delete": case "edit": return down && !vm.preview_snapshot_id;
    default: return false;
  }
}

async function api(path, options = {}) {
  const request = {credentials: "same-origin", headers: {Accept: "application/json"}, ...options};
  if (Object.hasOwn(options, "body")) {
    request.headers["Content-Type"] = "application/json";
    request.body = JSON.stringify(options.body);
  }
  let response;
  try { response = await fetch(path, request); }
  catch { throw new Error("Не удалось связаться со стендом. Проверь, что приложение запущено."); }
  let result = null;
  if (response.status !== 204) {
    try { result = await response.json(); }
    catch { throw new Error(`Стенд вернул неожиданный ответ (HTTP ${response.status}).`); }
  }
  if (!response.ok) {
    const error = new Error(result?.error?.message || `Ошибка запроса: HTTP ${response.status}`);
    error.status = response.status;
    error.fields = result?.error?.fields;
    throw error;
  }
  return result;
}

function notice(message) {
  clearTimeout(state.toastTimer);
  const element = $("#notice");
  element.textContent = message;
  element.hidden = false;
  state.toastTimer = setTimeout(() => { element.hidden = true; }, 5000);
}
function clearError() { $("#app-error").hidden = true; }
function showError(error, element = $("#app-error")) {
  element.textContent = error.message || String(error);
  element.hidden = false;
}
function connection(available) {
  const element = $("#connection-status");
  element.classList.toggle("disconnected", !available);
  element.textContent = available ? "Стенд доступен" : "Нет связи со стендом";
}


async function runAction(id, action, body = {}, fromModal = false) {
  clearError();
  if (fromModal && $("#modal-error")) $("#modal-error").hidden = true;
  const vm = findVm(id);
  try {
    await api(`/api/vms/${encodeURIComponent(id)}/actions/${action}`, {method: "POST", body});
    notice(`${actionNames[action] || "Операция"}: ${vm?.name || "ВМ"}. Задача принята.`);
    await refresh();
  } catch (error) { showError(error, fromModal ? ($("#modal-error") || $("#app-error")) : $("#app-error")); }
}



function buildNavigation() {
  $("#nav").innerHTML = sections.map(([title, glyph, section], i) => {
    if (typeof section === "string") {
      pages.set(section, {title, parent: ""});
      return `<a class="nav-entry" href="#${section}" data-view="${section}">${icon(glyph)}${title}</a>`;
    }
    const links = Object.entries(section).map(([id, name]) => {
      pages.set(id, {title: name, parent: title});
      return `<a href="#${id}" data-view="${id}">${name}</a>`;
    }).join("");
    return `<section><button class="nav-entry" type="button" aria-controls="group-${i}" aria-expanded="false">${icon(glyph)}${title}${icon("down")}</button><div class="nav-children" id="group-${i}" hidden>${links}</div></section>`;
  }).join("");
}
function expandGroup(button, expanded) {
  button.setAttribute("aria-expanded", expanded);
  document.getElementById(button.getAttribute("aria-controls")).hidden = !expanded;
}
function toggleNav(open) {
  $("#workspace").classList.toggle("nav-open", open);
  $("#nav-toggle").setAttribute("aria-expanded", open);
}
function showLogin() {
  state.user = null;
  if ($("#modal").open) closeModal();
  $("#workspace").hidden = true;
  $("#login-view").hidden = false;
  $("#notice").hidden = true;
  $("#password").value = "";
  $("#username").focus();
  document.title = "Maket zVirt — учебная лаборатория";
}
async function showWorkspace(user) {
  Object.assign(state, {user, selected: null, filter: "", search: "", page: 1, sort: "", vms: [], hosts: [], tasks: [], events: [], disks: []});
  $("#login-view").hidden = true;
  $("#workspace").hidden = false;
  $("#user-name").textContent = user.username;
  $("#user-role").textContent = isAdmin() ? "Администратор" : "Наблюдатель";
  $("#viewer-banner").hidden = isAdmin();
  toggleNav(!compact.matches);
  navigate();
  await refresh(true);
}
async function readResources(user, manual) {
  try {
    const [vms, hosts, tasks, events, disks] = await Promise.all([
      api("/api/vms"), api("/api/hosts"), api("/api/tasks"), api("/api/events?limit=100"), api("/api/disks")
    ]);
    if (state.user !== user) return;
    Object.assign(state, {vms: vms.items, hosts: hosts.items, tasks: tasks.items, events: events.items, disks: disks.items});
    const count = state.tasks.filter(task => task.status === "Running").length;
    $("#task-count").hidden = !count;
    $("#task-count").textContent = count;
    connection(true);
    renderCurrent();
    updateDetails();
    $("#last-updated").textContent = `Обновлено в ${new Date().toLocaleTimeString("ru-RU")}`;
    if (manual) clearError();
  } catch (error) {
    if (state.user !== user) return;
    if (error.status === 401) {
      showLogin();
      showError(new Error("Сессия завершена. Войди в лабораторию ещё раз."), $("#login-error"));
    } else {
      connection(false);
      if (manual) showError(error.status === 404
        ? new Error("Сервер не поддерживает новую версию портала. Перезапустите START.cmd и обновите страницу.")
        : error);
      if (!error.status) console.error(error);
    }
  }
}
async function refresh(manual = false) {
  // A mutation must wait for a fresh read, even when a previous poll is in flight.
  const user = state.user;
  if (!user) return;
  if (manual) $("#refresh").disabled = true;
  while (state.pending) await state.pending;
  if (user !== state.user) return;
  state.pending = readResources(user, manual);
  try { await state.pending; }
  finally {
    state.pending = null;
    if (manual) $("#refresh").disabled = false;
  }
}
function go(view) {
  if (location.hash === "#" + view) navigate();
  else location.hash = view;
}
function navigate() {
  if (!state.user) return;
  if ($("#modal").open) closeModal();
  closePopup();
  const view = location.hash.slice(1);
  state.view = pages.has(view) ? view : "vms";
  const {title, parent} = pages.get(state.view);
  $("#page-parent").textContent = parent;
  $("#page-title").textContent = title;
  $("#refresh").hidden = state.view === "practice";
  $("#last-updated").hidden = state.view === "practice";
  document.title = `${title} — Maket zVirt`;
  $$("[data-view]").forEach(link => {
    if (link.dataset.view === state.view) {
      link.setAttribute("aria-current", "page");
      if (link.closest("section")) expandGroup($(".nav-entry", link.closest("section")), true);
    } else link.removeAttribute("aria-current");
  });
  if (compact.matches) toggleNav(false);
  clearError();
  if (state.view === "vms") renderVmShell();
  else $("#view-content").innerHTML = '<div id="resource-page"></div>';
  renderCurrent();
  window.scrollTo(0, 0);
}
function renderCurrent() {
  if (state.view === "vms") renderVmRows();
  else renderInventory();
}
function initApp() {
  buildNavigation();
  $("#login-form").addEventListener("submit", async event => {
    event.preventDefault();
    const button = $("button[type=submit]", event.target);
    button.disabled = true;
    $("#login-error").hidden = true;
    try {
      const result = await api("/api/auth/login", {method: "POST", body: {username: $("#username").value, password: $("#password").value}});
      await showWorkspace(result.user);
    } catch (error) { showError(error, $("#login-error")); }
    finally { button.disabled = false; }
  });
  $$("[data-demo]").forEach(button => button.addEventListener("click", () => {
    $("#username").value = button.dataset.demo;
    $("#password").value = button.dataset.demo === "admin" ? "admin123" : "viewer123";
    $("#login-error").hidden = true;
    $("#login-form button[type=submit]").focus();
  }));
  $("#logout").addEventListener("click", async () => {
    try {
      await api("/api/auth/logout", {method: "POST", body: {}});
      showLogin();
      history.replaceState(null, "", location.pathname);
    } catch (error) { showError(error); }
  });
  $("#nav-toggle").addEventListener("click", () => toggleNav(!$("#workspace").classList.contains("nav-open")));
  $("#nav-shade").addEventListener("click", () => toggleNav(false));
  compact.addEventListener("change", () => toggleNav(!compact.matches));
  $("#nav").addEventListener("click", event => {
    const button = event.target.closest("button");
    if (button) expandGroup(button, button.getAttribute("aria-expanded") !== "true");
    if (event.target.closest("a") && compact.matches) toggleNav(false);
  });
  $("#refresh").addEventListener("click", () => refresh(true));
  addEventListener("hashchange", navigate);
  document.addEventListener("click", event => {
    const target = event.target.closest("[data-go]");
    if (target) go(target.dataset.go);
  });
  setInterval(() => {
    if (!document.hidden && !state.pending && state.user) refresh();
  }, 1500);
  document.addEventListener("visibilitychange", () => { if (!document.hidden && !state.pending) refresh(); });
  api("/api/auth/me").then(result => showWorkspace(result.user)).catch(error => {
    if (state.user) return;
    showLogin();
    if (error.status !== 401) showError(error, $("#login-error"));
  });
}
document.addEventListener("DOMContentLoaded", initApp);


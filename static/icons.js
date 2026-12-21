"use strict";

// Local line icons use the surrounding text colour, including disabled controls.
const paths = {
  vm: "M3 4h18v13H3z M9 21h6m-3 0v-4",
  menu: "M3 5h18M3 12h18M3 19h18",
  dashboard: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  server: "M3 3h18v7H3z M3 14h18v7H3z M6 6.5h1m-1 11h1m8-11h3m-3 11h3",
  cluster: "M8 3h8v6H8z M3 16h7v5H3z M14 16h7v5h-7z M12 9v4M6.5 16v-3h11v3",
  network: "M9 2h6v6H9z M2 16h6v6H2z M16 16h6v6h-6z M12 8v4M5 16v-4h14v4M2 12h20",
  disk: "M3 6c0-5 18-5 18 0s-18 5-18 0v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0",
  tasks: "M9 4h6v4H9z M9 6H5v15h14V6h-4 M8 14l3 3 5-6",
  events: "M8 5h13M8 12h13M8 19h13M3 5h.3M3 12h.3M3 19h.3",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M9 9a3 3 0 1 1 5 2l-2 2v1m0 3h.01",
  user: "M20 21a8 7 0 0 0-16 0M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0",
  logout: "M10 4H4v16h6M9 12h12m-5-5 5 5-5 5",
  plus: "M12 4v16M4 12h16", x: "M6 6l12 12M6 18 18 6",
  trash: "M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3m-5 4v7m4-7v7",
  play: "M6 3l14 9-14 9z", stop: "M5 5h14v14H5z", pause: "M6 4h3v16H6z M15 4h3v16h-3z",
  power: "M12 2v10M7 5a9 9 0 1 0 10 0",
  edit: "M3 21l1-5L17 3l4 4L8 20zM14 6l4 4",
  refresh: "M21 4v6h-6M3 20v-6h6M21 10a9 9 0 0 0-16-4M3 14a9 9 0 0 0 16 4",
  search: "M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0M16 16l5 5",
  arrow: "M9 6l6 6-6 6", down: "M6 9l6 6 6-6", up: "M6 15l6-6 6 6",
  sort: "M8 8l4-4 4 4M8 16l4 4 4-4", check: "M4 12l5 5L20 6",
  copy: "M9 9h12v12H9zM5 15H3V3h12v2",
  migrate: "M3 7h17m-5-5 5 5-5 5m6 5H4m5 5-5-5 5-5",
  camera: "M3 7h5l2-3h4l2 3h5v13H3zM16 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
  columns: "M3 4h18v16H3z M9 4v16M15 4v16",
  more: "M12 4h.01M12 12h.01M12 20h.01", book: "M12 6C10 4 6 4 2 4v15c4 0 7 0 10 2 3-2 6-2 10-2V4c-4 0-8 0-10 2v15",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 11v6m0-10h.01"
};
function icon(name) {
  return `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${name === 'more' ? 3.8 : 1.8}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name] || paths.info}"/></svg>`;
}
document.querySelectorAll("[data-icon]").forEach(node => { node.innerHTML = icon(node.dataset.icon); });

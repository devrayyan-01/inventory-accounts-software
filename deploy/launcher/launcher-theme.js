import { accentTokens } from '/theme_colour.mjs';

const root = document.documentElement;
const appearance = document.getElementById('appearance');
const handle = document.getElementById('appearance-handle');
const panel = document.getElementById('appearance-panel');
const themeButton = document.getElementById('theme-button');
const coloursButton = document.getElementById('colours-button');
const themeMenu = document.getElementById('theme-menu');
const coloursMenu = document.getElementById('colours-menu');
const hexField = document.getElementById('custom-colour');
const map = document.getElementById('colour-map');
const marker = map.querySelector('.colour-marker');
const hueField = document.getElementById('colour-hue');
const media = matchMedia('(prefers-color-scheme: dark)');
const preset = {
  savtech: ['#7535f9', '#b19bff'],
  orange: ['#f97316', '#fb923c'],
  pink: ['#e6007e', '#eb0d83'],
  violet: ['#6d28d9', '#b19bff'],
  blue: ['#1d4ed8', '#82b1ff'],
  teal: ['#0f766e', '#56d3bf'],
  amber: ['#b45309', '#f5bd62'],
  slate: ['#475569', '#b7c5d9'],
};
const ink = {
  savtech: ['#6022d4', '#cebfff'], orange: ['#9a3412', '#ffb77e'],
  pink: ['#c9006e', '#f57bb9'], violet: ['#6d28d9', '#c7b8ff'],
  blue: ['#1d4ed8', '#a6c8ff'], teal: ['#0f766e', '#79e2d1'],
  amber: ['#92400e', '#f5ce8c'], slate: ['#334155', '#d2dcec'],
};
const soft = {
  savtech: ['#efe8ff', '#302451'], orange: ['#fff0e6', '#3b2417'],
  pink: ['#fce7f1', '#35182c'], violet: ['#ede9fe', '#29213f'],
  blue: ['#e8efff', '#172a45'], teal: ['#dff7f1', '#153832'],
  amber: ['#fff1d6', '#3b2c19'], slate: ['#e9edf2', '#28303d'],
};
const read = (key, fallback) => { try { return localStorage.getItem(key) || fallback; } catch { return fallback; } };
const save = (key, value) => { try { localStorage.setItem(key, value); } catch { /* Appearance still works for this visit. */ } };
let mode = read('launcher-theme-mode', 'automatic');
if (!['light', 'dark', 'automatic'].includes(mode)) mode = 'automatic';
let colour = read('launcher-theme-colour', 'savtech');
if (!Object.hasOwn(preset, colour) && !accentTokens(colour, false)) colour = 'savtech';
let pinned = false;
let openMenu = null;
let closeTimer;
let hsv = { h: 260, s: 1, v: 1 };

function hexToHsv(value) {
  const [r, g, b] = value.slice(1).match(/../g).map(pair => parseInt(pair, 16) / 255);
  const max = Math.max(r, g, b), min = Math.min(r, g, b), delta = max - min;
  let h = 0;
  if (delta) {
    h = max === r ? ((g - b) / delta) % 6 : max === g ? (b - r) / delta + 2 : (r - g) / delta + 4;
    h = (h * 60 + 360) % 360;
  }
  return { h, s: max ? delta / max : 0, v: max };
}
function hsvToHex({ h, s, v }) {
  const a = v * s;
  const x = a * (1 - Math.abs((h / 60) % 2 - 1));
  const [r, g, b] = h < 60 ? [a,x,0] : h < 120 ? [x,a,0] : h < 180 ? [0,a,x] :
    h < 240 ? [0,x,a] : h < 300 ? [x,0,a] : [a,0,x];
  return '#' + [r, g, b].map(channel => Math.round((channel + v - a) * 255).toString(16).padStart(2, '0')).join('');
}
function syncPicker(value, decode = true) {
  if (decode) hsv = hexToHsv(value);
  hueField.value = String(Math.round(hsv.h));
  map.style.setProperty('--hue', String(hsv.h));
  marker.style.left = `${hsv.s * 100}%`;
  marker.style.top = `${(1 - hsv.v) * 100}%`;
  map.setAttribute('aria-valuenow', String(Math.round(hsv.v * 100)));
  map.setAttribute('aria-valuetext', value);
  if (!decode || document.activeElement !== hexField) hexField.value = value;
  hexField.removeAttribute('aria-invalid');
}
function apply(preservePicker = false) {
  const dark = mode === 'dark' || (mode === 'automatic' && media.matches);
  root.dataset.theme = dark ? 'dark' : 'light';
  root.dataset.themeMode = mode;
  root.dataset.colour = Object.hasOwn(preset, colour) ? colour : 'custom';
  const custom = accentTokens(colour, dark);
  const index = Number(dark);
  for (const [name, value] of Object.entries({
    '--accent': custom?.accent || preset[colour][index],
    '--accent-ink': custom?.ink || ink[colour][index],
    '--accent-soft': custom?.soft || soft[colour][index],
  })) root.style.setProperty(name, value);
  document.querySelectorAll('[data-mode]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
  document.querySelectorAll('.preset-list [data-colour]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.colour === colour)));
  syncPicker(custom?.accent || preset[colour][index], !preservePicker);
}
function chooseColour(value, preservePicker = false) {
  if (!Object.hasOwn(preset, value) && !accentTokens(value, false)) return;
  colour = value;
  save('launcher-theme-colour', colour);
  apply(preservePicker);
}
function setOpen(open) {
  clearTimeout(closeTimer);
  appearance.classList.toggle('is-open', open);
  handle.setAttribute('aria-expanded', String(open));
  panel.inert = !open;
  if (!open) showMenu(null);
}
function showMenu(menu) {
  openMenu = menu;
  themeMenu.hidden = menu !== themeMenu;
  coloursMenu.hidden = menu !== coloursMenu;
  themeButton.setAttribute('aria-expanded', String(menu === themeMenu));
  coloursButton.setAttribute('aria-expanded', String(menu === coloursMenu));
  if (menu === coloursMenu) syncPicker(Object.hasOwn(preset, colour) ? preset[colour][Number(root.dataset.theme === 'dark')] : colour);
}
function closeLater() {
  clearTimeout(closeTimer);
  closeTimer = setTimeout(() => {
    if (!pinned && !openMenu && !appearance.matches(':hover') && !appearance.contains(document.activeElement)) setOpen(false);
  }, 220);
}
appearance.addEventListener('pointerenter', () => setOpen(true));
appearance.addEventListener('pointerleave', closeLater);
appearance.addEventListener('focusin', () => setOpen(true));
appearance.addEventListener('focusout', () => setTimeout(closeLater, 0));
handle.addEventListener('click', () => { pinned = !pinned; setOpen(pinned); });
themeButton.addEventListener('click', () => { setOpen(true); showMenu(openMenu === themeMenu ? null : themeMenu); });
coloursButton.addEventListener('click', () => { setOpen(true); showMenu(openMenu === coloursMenu ? null : coloursMenu); });
document.querySelectorAll('[data-mode]').forEach(button => button.addEventListener('click', () => {
  mode = button.dataset.mode;
  save('launcher-theme-mode', mode);
  apply();
}));
document.querySelectorAll('.preset-list [data-colour]').forEach(button => button.addEventListener('click', () => chooseColour(button.dataset.colour)));
document.addEventListener('pointerdown', event => { if (!appearance.contains(event.target)) { pinned = false; setOpen(false); } });
appearance.addEventListener('keydown', event => {
  if (event.key !== 'Escape') return;
  if (openMenu) {
    const trigger = openMenu === themeMenu ? themeButton : coloursButton;
    showMenu(null);
    trigger.focus();
  } else {
    pinned = false;
    handle.focus();
    setOpen(false);
  }
  event.stopPropagation();
});
hexField.addEventListener('input', () => {
  const value = hexField.value;
  const valid = !!accentTokens(value, false);
  hexField.setAttribute('aria-invalid', String(!valid));
  if (valid) chooseColour(value.toLowerCase());
});
function pickAt(x, y) {
  const bounds = map.getBoundingClientRect();
  hsv.s = Math.max(0, Math.min(1, (x - bounds.left) / bounds.width));
  hsv.v = 1 - Math.max(0, Math.min(1, (y - bounds.top) / bounds.height));
  chooseColour(hsvToHex(hsv), true);
}
map.addEventListener('pointerdown', event => { map.setPointerCapture(event.pointerId); pickAt(event.clientX, event.clientY); });
map.addEventListener('pointermove', event => { if (map.hasPointerCapture(event.pointerId)) pickAt(event.clientX, event.clientY); });
map.addEventListener('keydown', event => {
  if (['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) {
    event.preventDefault();
    if (event.key === 'ArrowLeft') hsv.s = Math.max(0, hsv.s - .02);
    if (event.key === 'ArrowRight') hsv.s = Math.min(1, hsv.s + .02);
    if (event.key === 'ArrowUp') hsv.v = Math.min(1, hsv.v + .02);
    if (event.key === 'ArrowDown') hsv.v = Math.max(0, hsv.v - .02);
    chooseColour(hsvToHex(hsv), true);
  }
});
hueField.addEventListener('input', () => { hsv.h = Number(hueField.value); chooseColour(hsvToHex(hsv), true); });
media.addEventListener('change', () => { if (mode === 'automatic') apply(); });
apply();

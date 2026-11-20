const rgb = hex => hex.slice(1).match(/../g).map(v => parseInt(v, 16));
const hex = values => '#' + values.map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
const blend = (a, b, weight) => hex(rgb(a).map((v, i) => v + (rgb(b)[i] - v) * weight));
function luminance(colour) {
  return rgb(colour).map(v => v / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
    .reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0);
}
export function contrast(a, b) {
  const values = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (values[0] + .05) / (values[1] + .05);
}
export function accentTokens(value, dark) {
  if (typeof value !== 'string' || !/^#[\da-f]{6}$/i.test(value)) return null;
  const surface = dark ? '#19161f' : '#ffffff';
  const target = dark ? '#f0edf4' : '#27222f';
  const soft = blend(surface, value, .13);
  let ink = value;
  for (let step = 1; step <= 20 && Math.min(contrast(ink, surface), contrast(ink, soft)) < 4.5; step++) {
    ink = blend(value, target, step / 20);
  }
  const foreground = contrast(value, '#ffffff') >= contrast(value, '#000000') ? '#ffffff' : '#000000';
  return { accent: value, ink, soft, foreground };
}

// Recolour the supplied transparent mark while retaining its original light/dark detail.
export function brandFilter(value, monochrome = false) {
  if (typeof value !== 'string' || !/^#[\da-f]{6}$/i.test(value)) return 'none';
  if (monochrome) return 'grayscale(1)';
  const [r,g,b] = rgb(value).map(v => v / 255);
  const max = Math.max(r,g,b), delta = max - Math.min(r,g,b);
  if (!delta) return 'grayscale(1)';
  const hue = 60 * (max === r ? (g-b)/delta : max === g ? (b-r)/delta+2 : (r-g)/delta+4);
  return `grayscale(1) sepia(1) saturate(4) hue-rotate(${Math.round(hue-45)}deg)`;
}

// Stable categories across light/dark mode; colours contrast with both surfaces.
export function chartPalette() {
  return ['#0d9488','#8b5cf6','#ea580c','#db2777','#b98309','#16a34a','#0284c7','#c026d3'];
}

import { contrast } from './theme_colour.mjs';

// Consistent category meanings across dashboards and reports, in either theme.
export const palette = ['#2563eb', '#8b5cf6', '#f97316', '#ec4899', '#06b6d4', '#22c55e'];
export const profitGreen = '#22c55e';
export const lossRed = '#ef4444';
const ageing = {'<0':'#06b6d4','0-30':'#2563eb','31-60':'#8b5cf6','61-90':'#eab308','91-120':'#f97316','121-above':lossRed};

export function shuffledPalette(random = Math.random) {
  const colours = [...palette];
  for (let index = colours.length - 1; index > 0; index--) {
    const selected = Math.floor(random() * (index + 1));
    [colours[index], colours[selected]] = [colours[selected], colours[index]];
  }
  return colours;
}

export function hasExplicitChartColours(options) {
  return Boolean(options.colors?.length && JSON.stringify(options.colors) !== JSON.stringify(palette));
}

export function isProfitSeries(name, translate = value => value) {
  return ['Net Profit/Loss', 'Profit'].some(label => name === label || name === translate(label));
}

export function themePalette(accent, dark = false) {
  if (!/^#[\da-f]{6}$/i.test(accent || '')) return palette;
  const [r, g, b] = accent.slice(1).match(/../g).map(value => parseInt(value, 16) / 255);
  const max = Math.max(r, g, b), min = Math.min(r, g, b), delta = max - min;
  const hue = !delta ? 260 : ((max === r ? (g - b) / delta : max === g ? (b - r) / delta + 2 : (r - g) / delta + 4) * 60 + 360) % 360;
  return [0, -48, 48, 96, -96, 144].map(offset => {
    const h = (hue + offset + 360) % 360, s = .68;
    const colorAt = l => {
      const a = s * Math.min(l, 1 - l);
      const channel = n => {
        const k = (n + h / 30) % 12;
        return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0');
      };
      return `#${channel(0)}${channel(8)}${channel(4)}`;
    };
    const surface = dark ? '#19161f' : '#ffffff';
    let lightness = dark ? .66 : .42, colour = colorAt(lightness);
    while (contrast(colour, surface) < 4.5 && lightness > .2 && lightness < .8) {
      lightness += dark ? .02 : -.02;
      colour = colorAt(lightness);
    }
    return colour;
  });
}

export function chartColours(options, translate = value => value, appearance = {}) {
  if (options.type === 'heatmap') return options.colors;
  if (hasExplicitChartColours(options)) return options.colors;
  const colours = appearance.mode === 'theme' ? themePalette(appearance.accent, appearance.dark) : appearance.randomPalette || palette;
  const labels = options.data?.labels || [];
  const buckets = labels.map(label => ageing[String(label).replace(/\s/g, '').toLowerCase()]);
  if (labels.length && buckets.every(Boolean)) return buckets;
  const semantic = Object.fromEntries(Object.entries({
    Income:colours[0], Sales:colours[0], Revenue:colours[0], Expense:colours[2],
    Expenses:colours[2], Purchases:colours[1], 'Net Profit/Loss':profitGreen, Profit:profitGreen,
    'Bank Balance':colours[4],
  }).map(([name, colour]) => [translate(name), colour]));
  if (['pie', 'donut', 'percentage'].includes(options.type)) {
    return labels.map((_, i) => colours[i % colours.length]);
  }
  return (options.data?.datasets || []).map((series, i) =>
    isProfitSeries(series.name, translate) && series.values?.some(value => Number(value) < 0)
      && !series.values?.some(value => Number(value) >= 0)
      ? lossRed : semantic[series.name] || colours[i % colours.length]);
}

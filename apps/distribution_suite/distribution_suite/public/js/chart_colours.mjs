// Consistent category meanings across dashboards and reports, in either theme.
export const palette = ['#0d9488', '#8b5cf6', '#ea580c', '#db2777', '#0284c7', '#16a34a'];
const ageing = {'<0':'#0d9488','0-30':'#0284c7','31-60':'#8b5cf6','61-90':'#b77908','91-120':'#ea580c','121-above':'#dc2626'};

export function chartColours(options, translate = value => value) {
  if (options.type === 'heatmap') return options.colors;
  const explicit = options.colors?.length && JSON.stringify(options.colors) !== JSON.stringify(palette);
  if (explicit) return options.colors;
  const labels = options.data?.labels || [];
  const buckets = labels.map(label => ageing[String(label).replace(/\s/g, '').toLowerCase()]);
  if (labels.length && buckets.every(Boolean)) return buckets;
  const semantic = Object.fromEntries(Object.entries({
    Income:palette[0], Sales:palette[0], Revenue:palette[0], Expense:palette[2],
    Expenses:palette[2], Purchases:palette[2], 'Net Profit/Loss':palette[5], Profit:palette[5],
    'Bank Balance':palette[1],
  }).map(([name, colour]) => [translate(name), colour]));
  if (['pie', 'donut', 'percentage'].includes(options.type)) {
    return labels.map((_, i) => palette[i % palette.length]);
  }
  return (options.data?.datasets || []).map((series, i) =>
    semantic[series.name] || palette[i % palette.length]);
}

// Consistent category meanings across dashboards and reports, in either theme.
export const palette = ['#2563eb', '#8b5cf6', '#f97316', '#ec4899', '#06b6d4', '#22c55e'];
export const profitGreen = '#22c55e';
export const lossRed = '#ef4444';
const ageing = {'<0':'#06b6d4','0-30':'#2563eb','31-60':'#8b5cf6','61-90':'#eab308','91-120':'#f97316','121-above':lossRed};

export function hasExplicitChartColours(options) {
  return Boolean(options.colors?.length && JSON.stringify(options.colors) !== JSON.stringify(palette));
}

export function isProfitSeries(name, translate = value => value) {
  return ['Net Profit/Loss', 'Profit'].some(label => name === label || name === translate(label));
}

export function chartColours(options, translate = value => value) {
  if (options.type === 'heatmap') return options.colors;
  if (hasExplicitChartColours(options)) return options.colors;
  const labels = options.data?.labels || [];
  const buckets = labels.map(label => ageing[String(label).replace(/\s/g, '').toLowerCase()]);
  if (labels.length && buckets.every(Boolean)) return buckets;
  const semantic = Object.fromEntries(Object.entries({
    Income:palette[0], Sales:palette[0], Revenue:palette[0], Expense:palette[2],
    Expenses:palette[2], Purchases:palette[1], 'Net Profit/Loss':profitGreen, Profit:profitGreen,
    'Bank Balance':palette[4],
  }).map(([name, colour]) => [translate(name), colour]));
  if (['pie', 'donut', 'percentage'].includes(options.type)) {
    return labels.map((_, i) => palette[i % palette.length]);
  }
  return (options.data?.datasets || []).map((series, i) =>
    isProfitSeries(series.name, translate) && series.values?.some(value => Number(value) < 0)
      && !series.values?.some(value => Number(value) >= 0)
      ? lossRed : semantic[series.name] || palette[i % palette.length]);
}

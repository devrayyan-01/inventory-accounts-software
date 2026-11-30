import { chartColours, hasExplicitChartColours, isProfitSeries, lossRed, profitGreen } from './chart_colours.mjs';

const decorated = new Set();
if (typeof window !== 'undefined') window.addEventListener('distribution-chart-appearance', refreshChartAppearances);

export function refreshChartAppearances() {
  for (const reference of decorated) {
    const chart = reference.deref();
    if (chart) {
      const {options, translate, getAppearance} = chart._distributionAppearance;
      paintChart(chart, options, translate, getAppearance);
    }
    else decorated.delete(reference);
  }
}

// ChartComponent.make replaces its SVG store on every render, including after animation.
// updateNav is called immediately after make in both native render paths.
export function decorateChartAppearance(chart, options, translate = value => value, getAppearance) {
  if (hasExplicitChartColours(options) || !chart?.components || typeof chart.updateNav !== 'function') return chart;
  const nativeUpdateNav = chart.updateNav;
  chart.updateNav = function (...args) {
    const result = nativeUpdateNav.apply(this, args);
    paintChart(this, options, translate, getAppearance);
    return result;
  };
  if (getAppearance && typeof chart.resetHover === 'function') {
    const nativeResetHover = chart.resetHover;
    chart.resetHover = function (...args) {
      const result = nativeResetHover.apply(this, args);
      paintChart(this, options, translate, getAppearance);
      return result;
    };
  }
  if (getAppearance) {
    chart._distributionAppearance = {options, translate, getAppearance};
    decorated.add(new WeakRef(chart));
  }
  paintChart(chart, options, translate, getAppearance);
  return chart;
}

function paintChart(chart, options, translate, getAppearance) {
  if (getAppearance && options.type !== 'heatmap') colourChartGradients(chart, options, translate, getAppearance());
  colourProfitMarks(chart, translate);
}

function colourChartGradients(chart, options, translate, appearance) {
  const defs = chart.svgDefs, document = defs?.ownerDocument;
  if (!document) return;
  const colours = chartColours({...options, data:chart.data}, translate, appearance);
  if (!colours?.length) return;
  if (chart.colors && JSON.stringify(chart.colors.slice(0, colours.length)) !== JSON.stringify(colours)) {
    chart.colors.splice(0, colours.length, ...colours);
    if (chart.tip) chart.tip.colors = chart.colors;
    Object.values(chart.dataByIndex || {}).forEach(point => point.values?.forEach((value, index) => {
      value.color = colours[index % colours.length];
    }));
    if (chart.config?.showLegend) chart.renderLegend?.();
  }
  const gradientFor = (key, base) => {
    const gradients = chart._distributionChartGradients ||= new Map();
    let gradient = gradients.get(key);
    if (gradient?.parentNode !== defs) {
      gradient = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
      gradient.id = `distribution-chart-${Math.random().toString(36).slice(2)}`;
      gradient.setAttribute('x1', '0%'); gradient.setAttribute('y1', '0%');
      gradient.setAttribute('x2', '100%'); gradient.setAttribute('y2', '100%');
      defs.appendChild(gradient);
      gradients.set(key, gradient);
    }
    const mix = (target, amount) => '#' + base.slice(1).match(/../g).map((value, index) => {
      const from = parseInt(value, 16), to = parseInt(target.slice(1 + index * 2, 3 + index * 2), 16);
      return Math.round(from + (to - from) * amount).toString(16).padStart(2, '0');
    }).join('');
    [mix('#ffffff', appearance.dark ? .22 : .18), mix('#000000', appearance.dark ? .08 : .12)].forEach((color, index) => {
      const stop = gradient.children[index] || document.createElementNS('http://www.w3.org/2000/svg', 'stop');
      stop.setAttribute('offset', index ? '100%' : '0%');
      stop.setAttribute('stop-color', color);
      if (!stop.parentNode) gradient.appendChild(stop);
    });
    return `url(#${gradient.id})`;
  };
  chart.data?.datasets?.forEach((series, index) => {
    if (isProfitSeries(series.name, translate)) return;
    const fill = gradientFor(`series-${index}`, colours[index % colours.length]);
    chart.components.get(`barGraph-${index}`)?.store?.forEach(mark => {
      const rect = mark.querySelector?.('rect.bar') || mark;
      if (rect?.style) rect.style.fill = fill;
    });
    const line = chart.components.get(`lineGraph-${index}`);
    if (line?.paths?.path?.style) line.paths.path.style.stroke = fill;
    line?.units?.forEach(mark => { if (mark?.style) mark.style.fill = fill; });
  });
  const component = chart.components.get({pie:'pieSlices',donut:'donutSlices',percentage:'percentageBars'}[options.type]);
  component?.store?.forEach((mark, index) => {
    if (mark?.style) mark.style[options.type === 'donut' ? 'stroke' : 'fill'] = gradientFor(`slice-${index}`, colours[index % colours.length]);
  });
}

function colourProfitMarks(chart, translate) {
  chart.data?.datasets?.forEach((dataset, index) => {
    if (!isProfitSeries(dataset.name, translate)) return;
    const values = dataset.values || [];
    for (const kind of ['barGraph', 'lineGraph']) {
      const component = chart.components.get(`${kind}-${index}`);
      if (!component) continue;
      const units = kind === 'lineGraph' ? component.units : component.store;
      units?.forEach((unit, position) => {
        const nativeIndex = unit.getAttribute?.('data-point-index');
        const point = nativeIndex !== undefined && nativeIndex !== null && Number.isInteger(Number(nativeIndex)) && Number(nativeIndex) >= 0
          ? Number(nativeIndex) : position;
        const mark = unit.querySelector?.(kind === 'barGraph' ? 'rect.bar' : 'circle') || unit;
        if (mark?.style) {
          const colour = Number(values[point]) < 0 ? lossRed : profitGreen;
          mark.style.fill = colour;
          if (kind === 'lineGraph' && mark.style.stroke && !mark.style.stroke.startsWith('url(')) mark.style.stroke = colour;
        }
      });
      if (kind === 'lineGraph') colourProfitLine(chart, component, values);
    }
  });
}

function colourProfitLine(chart, component, values) {
  const path = component.paths?.path;
  if (!path?.style || !values.length) return;
  const hasLoss = values.some(value => Number(value) < 0);
  const hasProfit = values.some(value => Number(value) >= 0);
  if (!(hasLoss && hasProfit)) {
    path.style.stroke = hasLoss ? lossRed : profitGreen;
    return;
  }
  const zero = chart.state?.yAxis?.zeroLine;
  const height = chart.height;
  const defs = chart.svgDefs;
  if (!Number.isFinite(zero) || !Number.isFinite(height) || height <= 0 || !defs?.ownerDocument) return;
  const document = defs.ownerDocument;
  const svgNS = 'http://www.w3.org/2000/svg';
  let gradient = component._distributionProfitGradient;
  if (gradient?.parentNode !== defs) {
    gradient = document.createElementNS(svgNS, 'linearGradient');
    gradient.id = `distribution-profit-${Math.random().toString(36).slice(2)}`;
    gradient.setAttribute('gradientUnits', 'userSpaceOnUse');
    gradient.setAttribute('x1', '0');
    gradient.setAttribute('x2', '0');
    gradient.setAttribute('y1', '0');
    defs.appendChild(gradient);
    component._distributionProfitGradient = gradient;
  }
  gradient.setAttribute('y2', String(height));
  const cutoff = `${Math.max(0, Math.min(100, zero / height * 100))}%`;
  [[profitGreen,'0%'],[profitGreen,cutoff],[lossRed,cutoff],[lossRed,'100%']].forEach(([color, offset], index) => {
    const stop = gradient.children[index] || document.createElementNS(svgNS, 'stop');
    stop.setAttribute('offset', offset);
    stop.setAttribute('stop-color', color);
    if (!stop.parentNode) gradient.appendChild(stop);
  });
  path.style.stroke = `url(#${gradient.id})`;
}

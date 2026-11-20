import { hasExplicitChartColours, isProfitSeries, lossRed, profitGreen } from './chart_colours.mjs';

// ChartComponent.make replaces its SVG store on every render, including after animation.
// updateNav is called immediately after make in both native render paths.
export function decorateChartAppearance(chart, options, translate = value => value) {
  if (hasExplicitChartColours(options) || !chart?.components || typeof chart.updateNav !== 'function') return chart;
  const nativeUpdateNav = chart.updateNav;
  chart.updateNav = function (...args) {
    const result = nativeUpdateNav.apply(this, args);
    colourProfitMarks(this, translate);
    return result;
  };
  colourProfitMarks(chart, translate);
  return chart;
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

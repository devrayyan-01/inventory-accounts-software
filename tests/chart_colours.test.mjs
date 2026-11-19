import test from 'node:test';
import assert from 'node:assert/strict';
import { chartColours, palette } from '../apps/distribution_suite/distribution_suite/public/js/chart_colours.mjs';

test('financial series have distinct stable meanings without changing data', () => {
  const options = { type:'bar', data:{datasets:[{name:'Income',values:[100]},{name:'Expense',values:[40]},{name:'Net Profit/Loss',values:[60]}]} };
  const before = JSON.stringify(options);
  assert.deepEqual(chartColours(options), ['#0d9488','#ea580c','#16a34a']);
  assert.equal(JSON.stringify(options), before);
});
test('ageing colours follow the bucket label even when zero buckets are removed', () => {
  const full = {type:'donut', data:{labels:['<0','0-30','31-60','61-90','91-120','121-Above']}};
  const colours = chartColours(full);
  assert.equal(new Set(colours).size, 6);
  assert.deepEqual(chartColours({type:'percentage',data:{labels:['0-30','121-Above']}}),[colours[1],colours[5]]);
  assert.equal(colours[5], '#dc2626');
});
test('explicit colours and heatmaps survive, default categories get the new palette', () => {
  assert.deepEqual(chartColours({type:'line',colors:['#123456'],data:{datasets:[{name:'Custom'}]}}), ['#123456']);
  assert.deepEqual(chartColours({type:'bar',colors:['#123456'],data:{datasets:[{name:'Sales'}]}}), ['#123456']);
  assert.deepEqual(chartColours({type:'donut',colors:['#123456'],data:{labels:['0-30']}}), ['#123456']);
  assert.equal(chartColours({type:'heatmap'}), undefined);
  assert.deepEqual(chartColours({type:'pie',data:{labels:['A','B','C']}}),palette.slice(0,3));
});

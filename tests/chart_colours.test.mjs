import test from 'node:test';
import assert from 'node:assert/strict';
import { chartColours, palette } from '../apps/distribution_suite/distribution_suite/public/js/chart_colours.mjs';
import { decorateChartAppearance } from '../apps/distribution_suite/distribution_suite/public/js/chart_appearance.mjs';

test('financial series have distinct stable meanings without changing data', () => {
  const options = { type:'bar', data:{datasets:[{name:'Income',values:[100]},{name:'Expense',values:[40]},{name:'Net Profit/Loss',values:[60]}]} };
  const before = JSON.stringify(options);
  assert.deepEqual(chartColours(options), ['#2563eb','#f97316','#22c55e']);
  assert.equal(JSON.stringify(options), before);
});
test('ageing colours follow the bucket label even when zero buckets are removed', () => {
  const full = {type:'donut', data:{labels:['<0','0-30','31-60','61-90','91-120','121-Above']}};
  const colours = chartColours(full);
  assert.equal(new Set(colours).size, 6);
  assert.deepEqual(chartColours({type:'percentage',data:{labels:['0-30','121-Above']}}),[colours[1],colours[5]]);
  assert.equal(colours[5], '#ef4444');
});

test('negative profit uses red, mixed profit remains green in the legend', () => {
  const dataset = values => ({type:'bar',data:{datasets:[{name:'Net Profit/Loss',values}]}});
  assert.deepEqual(chartColours(dataset([-15,-2])), ['#ef4444']);
  assert.deepEqual(chartColours(dataset([-15,12])), ['#22c55e']);
  assert.deepEqual(chartColours(dataset([0,12])), ['#22c55e']);
});

test('translated financial series retain their category colours', () => {
  const translate = value => ({Sales:'Ventes',Purchases:'Achats','Bank Balance':'Solde bancaire'})[value] || value;
  const options = {type:'bar',data:{datasets:[{name:'Ventes'},{name:'Achats'},{name:'Solde bancaire'}]}};
  assert.deepEqual(chartColours(options,translate), ['#2563eb','#8b5cf6','#06b6d4']);
});

test('profit bars and dots follow each actual value after native redraw', () => {
  const makeMark = () => ({style:{},querySelector(){return this;}});
  const bars = [makeMark(),makeMark(),makeMark()];
  const dots = [makeMark(),makeMark(),makeMark()];
  const component = (name,store) => [name,{store}];
  const chart = {data:{datasets:[{name:'Profit',values:[-8,0,14]},{name:'Sales',values:[3,4,5]}]},components:new Map([component('barGraph-0',bars),['lineGraph-0',{units:dots}]]),updateNav(){}};
  decorateChartAppearance(chart,{type:'bar',data:chart.data});
  chart.updateNav();
  assert.deepEqual(bars.map(mark => mark.style.fill),['#ef4444','#22c55e','#22c55e']);
  assert.deepEqual(dots.map(mark => mark.style.fill),['#ef4444','#22c55e','#22c55e']);
  chart.data.datasets[0].values = [4,-3,-1];
  chart.updateNav();
  assert.deepEqual(bars.map(mark => mark.style.fill),['#22c55e','#ef4444','#ef4444']);
});

test('explicit chart colours are never recoloured by semantic appearance', () => {
  const mark = {style:{fill:'#123456'},querySelector(){return this;}};
  const chart = {data:{datasets:[{name:'Profit',values:[-7]}]},components:new Map([['barGraph-0',{store:[mark]}]]),updateNav(){}};
  decorateChartAppearance(chart,{type:'bar',colors:['#123456'],data:chart.data});
  chart.updateNav();
  assert.equal(mark.style.fill,'#123456');
});

test('mixed profit line changes from green to red at the chart zero line', () => {
  const node = tagName => ({tagName,attributes:{},children:[],setAttribute(name,value){this.attributes[name]=value;},appendChild(child){this.children.push(child);child.parentNode=this;}});
  const defs = node('defs');
  defs.ownerDocument = {createElementNS(_namespace, tagName){return node(tagName);}};
  const path = {style:{}};
  const dot = index => ({style:{},getAttribute(name){return name === 'data-point-index' ? String(index) : null;}});
  const firstDot = dot(0);
  const trailingDot = dot(1);
  const component = {store:[path,firstDot,trailingDot],units:[firstDot,trailingDot],paths:{path}};
  const chart = {
    data:{datasets:[{name:'Profit',values:[12,-4]}]},
    state:{yAxis:{zeroLine:80}},height:200,svgDefs:defs,
    components:new Map([['lineGraph-0',component]]),updateNav(){}
  };
  decorateChartAppearance(chart,{type:'line',data:chart.data});
  const gradient = defs.children[0];
  assert.equal(gradient.attributes.gradientUnits,'userSpaceOnUse');
  assert.equal(path.style.stroke,`url(#${gradient.id})`);
  assert.deepEqual(gradient.children.map(stop => [stop.attributes.offset,stop.attributes['stop-color']]),[
    ['0%','#22c55e'],['40%','#22c55e'],['40%','#ef4444'],['100%','#ef4444']
  ]);
  assert.equal(firstDot.style.fill,'#22c55e');
  assert.equal(trailingDot.style.fill,'#ef4444');
  chart.state.yAxis.zeroLine = 100;
  chart.updateNav();
  assert.equal(defs.children.length,1);
  assert.deepEqual(gradient.children.map(stop => stop.attributes.offset),['0%','50%','50%','100%']);
  const resizedDefs = node('defs');
  resizedDefs.ownerDocument = defs.ownerDocument;
  chart.svgDefs = resizedDefs;
  chart.updateNav();
  assert.equal(resizedDefs.children.length,1);
  assert.equal(path.style.stroke,`url(#${resizedDefs.children[0].id})`);
});

test('single trailing dot reads its native point index', () => {
  const dot = {style:{},getAttribute(name){return name === 'data-point-index' ? '2' : null;}};
  const chart = {data:{datasets:[{name:'Profit',values:[8,3,-5]}]},components:new Map([['lineGraph-0',{store:[{style:{}},dot],units:[dot],paths:{}}]]),updateNav(){}};
  decorateChartAppearance(chart,{type:'line',data:chart.data});
  assert.equal(dot.style.fill,'#ef4444');
});
test('explicit colours and heatmaps survive, default categories get the new palette', () => {
  assert.deepEqual(chartColours({type:'line',colors:['#123456'],data:{datasets:[{name:'Custom'}]}}), ['#123456']);
  assert.deepEqual(chartColours({type:'bar',colors:['#123456'],data:{datasets:[{name:'Sales'}]}}), ['#123456']);
  assert.deepEqual(chartColours({type:'donut',colors:['#123456'],data:{labels:['0-30']}}), ['#123456']);
  assert.equal(chartColours({type:'heatmap'}), undefined);
  assert.deepEqual(chartColours({type:'pie',data:{labels:['A','B','C']}}),palette.slice(0,3));
});

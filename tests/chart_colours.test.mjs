import test from 'node:test';
import assert from 'node:assert/strict';
import { chartColours, palette, themePalette } from '../apps/distribution_suite/distribution_suite/public/js/chart_colours.mjs';
import * as colourModule from '../apps/distribution_suite/distribution_suite/public/js/chart_colours.mjs';
import { contrast } from '../apps/distribution_suite/distribution_suite/public/js/theme_colour.mjs';
import { decorateChartAppearance } from '../apps/distribution_suite/distribution_suite/public/js/chart_appearance.mjs';
import * as appearanceModule from '../apps/distribution_suite/distribution_suite/public/js/chart_appearance.mjs';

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

test('theme palette follows the chosen accent while keeping multiple series distinct and profit semantic', () => {
  const options = {type:'bar',data:{datasets:[{name:'Sales'},{name:'Expenses'},{name:'Purchases'},{name:'Profit'}]}};
  const violet = chartColours(options, value => value, {mode:'theme', accent:'#6022d4', dark:false});
  const orange = chartColours(options, value => value, {mode:'theme', accent:'#9a3412', dark:false});
  assert.equal(new Set(violet.slice(0,3)).size,3);
  assert.notDeepEqual(violet.slice(0,3),orange.slice(0,3));
  assert.equal(violet[3],'#22c55e');
  assert.deepEqual(chartColours({...options,colors:['#123456']},value => value,{mode:'theme',accent:'#6022d4'}),['#123456']);
});

test('random colours shuffle once per chart while semantic profit and ageing remain fixed', () => {
  const shuffled = colourModule.shuffledPalette?.(() => 0);
  assert.deepEqual(shuffled, [...palette.slice(1),palette[0]]);
  const data = {datasets:[{name:'Sales',values:[4]},{name:'Expense',values:[2]},{name:'Profit',values:[1]}]};
  const options = {type:'bar',data};
  const appearance = {mode:'random',randomPalette:shuffled};
  assert.deepEqual(chartColours(options,value => value,appearance),[shuffled[0],shuffled[2],'#22c55e']);
  assert.deepEqual(chartColours(options,value => value,appearance),[shuffled[0],shuffled[2],'#22c55e']);
  assert.deepEqual(chartColours({type:'donut',data:{labels:['0-30','121-Above']}},value => value,appearance),['#2563eb','#ef4444']);
});

test('theme palette keeps chart marks readable against both chart surfaces', () => {
  for (const [accent,dark,surface] of [['#f5ce8c',false,'#ffffff'],['#cebfff',true,'#19161f']]) {
    assert.ok(themePalette(accent,dark).every(colour => contrast(colour,surface) >= 4.5));
  }
});

test('chart gradients refresh on native redraw and appearance change without replacing native data', () => {
  const node = tagName => ({tagName,attributes:{},children:[],style:{},setAttribute(name,value){this.attributes[name]=value;},appendChild(child){this.children.push(child);child.parentNode=this;}});
  const defs = node('defs');
  defs.ownerDocument = {createElementNS(_namespace, tagName){return node(tagName);}};
  const marks = [node('rect'),node('rect')];
  const data = {datasets:[{name:'Sales',values:[2,4]},{name:'Purchases',values:[3,5]}]};
  let renders = 0;
  const chart = {data,svgDefs:defs,colors:['#2563eb','#8b5cf6'],config:{showLegend:1},tip:{colors:[]},
    dataByIndex:{0:{values:[{color:'#2563eb'},{color:'#8b5cf6'}]}},legendRenders:0,renderLegend(){this.legendRenders++;},
    components:new Map([['barGraph-0',{store:[marks[0]]}],['barGraph-1',{store:[marks[1]]}]]),updateNav(){renders++;}};
  let appearance = {mode:'theme',accent:'#6022d4',dark:false};
  decorateChartAppearance(chart,{type:'bar',data},value => value,() => appearance);
  assert.equal(defs.children.length,2);
  assert.match(marks[0].style.fill,/^url\(#distribution-chart-/);
  assert.notEqual(marks[0].style.fill,marks[1].style.fill);
  const previous = defs.children[0].children[0].attributes['stop-color'];
  appearance = {mode:'theme',accent:'#9a3412',dark:false};
  appearanceModule.refreshChartAppearances?.();
  assert.notEqual(defs.children[0].children[0].attributes['stop-color'],previous);
  assert.deepEqual(chart.colors,chartColours({type:'bar',data},value => value,appearance));
  assert.deepEqual(chart.tip.colors,chart.colors);
  assert.deepEqual(chart.dataByIndex[0].values.map(value => value.color),chart.colors);
  assert.ok(chart.legendRenders >= 2);
  chart.updateNav();
  assert.equal(renders,1);
  assert.equal(defs.children.length,2);
  assert.equal(chart.data,data);
  appearance = {mode:'random',accent:'#9a3412',dark:false};
  appearanceModule.refreshChartAppearances?.();
  assert.equal(defs.children.length,2);
  assert.match(marks[0].style.fill,/^url\(#distribution-chart-/);
});

test('donut segments keep their gradient stroke after native hover reset', () => {
  const node = tagName => ({tagName,attributes:{},children:[],style:{},setAttribute(name,value){this.attributes[name]=value;},appendChild(child){this.children.push(child);child.parentNode=this;}});
  const defs = node('defs');
  defs.ownerDocument = {createElementNS(_namespace, tagName){return node(tagName);}};
  const slices = [node('path'),node('path')];
  const data = {labels:['A','B'],datasets:[{values:[1,2]}]};
  const chart = {data,svgDefs:defs,components:new Map([['donutSlices',{store:slices}]]),updateNav(){},resetHover(path,color){path.style.stroke=color;}};
  decorateChartAppearance(chart,{type:'donut',data},value => value,() => ({mode:'theme',accent:'#6022d4',dark:false}));
  assert.match(slices[0].style.stroke,/^url\(#distribution-chart-/);
  assert.equal(slices[0].style.fill,undefined);
  chart.resetHover(slices[0],'#6022d4');
  assert.match(slices[0].style.stroke,/^url\(#distribution-chart-/);
});

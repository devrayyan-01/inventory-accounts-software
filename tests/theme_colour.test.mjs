import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { accentTokens, contrast, brandFilter, chartPalette } from '../apps/distribution_suite/distribution_suite/public/js/theme_colour.mjs';

test('custom colours retain readable text on light and dark surfaces', () => {
  for (const dark of [false, true]) {
    for (const hex of ['#ffffff','#000000','#ffff00','#00ff00','#0000ff','#eb0d83','#777777']) {
      const t=accentTokens(hex,dark);
      assert.ok(contrast(t.accent,t.foreground)>=4.5,hex);
      assert.ok(contrast(t.ink,t.soft)>=4.5,hex);
      assert.ok(contrast(t.ink,dark?'#19161f':'#ffffff')>=4.5,hex);
    }
  }
});
test('invalid values cannot enter CSS', () => {
  for (const bad of ['red','url(https://example.com)','#fff',';color:red',null]) assert.equal(accentTokens(bad,false),null);
});
test('shared light and dark text and financial status tokens are readable', () => {
  const css=readFileSync(new URL('../apps/distribution_suite/distribution_suite/public/css/distribution_desk.bundle.css',import.meta.url),'utf8');
  const values=name=>[...css.matchAll(new RegExp('--distribution-'+name+': (#[0-9a-f]{6});','g'))].slice(0,2).map(m=>m[1]);
  for(let mode=0;mode<2;mode++) for(const fg of ['text','muted','success','danger']) for(const bg of ['page','surface','raised']) {
    assert.ok(contrast(values(fg)[mode],values(bg)[mode])>=4.5,`${mode} ${fg} on ${bg}`);
  }
});
test('company presets retain readable controls and text across surfaces', () => {
  const css=readFileSync(new URL('../apps/distribution_suite/distribution_suite/public/css/distribution_desk.bundle.css',import.meta.url),'utf8');
  for (const name of ['savtech','orange']) {
    const blocks=[...css.matchAll(new RegExp('body\\.distribution-desk\\[data-distribution-colour="'+name+'"\\](?: #desk-dock)? \\{([^}]+)\\}','g'))];
    assert.equal(blocks.length,3);
    const inherited={};
    for (const [index,match] of blocks.entries()) {
      const tokens=Object.fromEntries([...match[1].matchAll(/--distribution-([\w-]+): (#[0-9a-f]{6});/g)].map(m=>[m[1],m[2]]));
      Object.assign(inherited,tokens);
      for(const fg of ['text','muted']) for(const bg of ['page','surface','raised'])
        assert.ok(contrast(inherited[fg],inherited[bg])>=4.5,`${name} ${index} ${fg}/${bg}`);
      assert.ok(contrast(inherited['accent-ink'],inherited['accent-soft'])>=4.5,`${name} selected text`);
      assert.ok(contrast(inherited['on-accent'],inherited.accent)>=4.5,`${name} button text`);
    }
  }
});

test('brand filters accept validated hex colours and preserve neutral marks', () => {
  for (const value of ['red', 'url(x)', null, '#fff']) assert.equal(brandFilter(value), 'none');
  assert.equal(brandFilter('#000000'), 'grayscale(1)');
  assert.notEqual(brandFilter('#f97316'), brandFilter('#2563eb'));
  assert.match(brandFilter('#f97316'), /^grayscale\(1\) sepia\(1\) saturate\(4\) hue-rotate\(-?\d+deg\)$/);
});

test('Slate uses a monochrome logo in both appearance modes', () => {
  for (const colour of ['#475569', '#b7c5d9'])
    assert.equal(brandFilter(colour, true), 'grayscale(1)');
  assert.equal(brandFilter('url(x)', true), 'none');
});

test('categorical charts use distinct colours visible on light and dark surfaces', () => {
  const palette=chartPalette();
  assert.equal(new Set(palette).size,8);
  for (const bg of ['#ffffff','#1c1c1c','#101329'])
    for (const colour of palette) assert.ok(contrast(colour,bg)>=3, `${colour} on ${bg}`);
});

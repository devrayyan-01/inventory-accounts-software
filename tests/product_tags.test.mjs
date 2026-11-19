import test from 'node:test';
import assert from 'node:assert/strict';
import { productTagHues, tagHue } from '../apps/distribution_suite/distribution_suite/public/js/product_tags.mjs';

test('tag colours never cycle through a small fixed palette within a product', () => {
  const colours = productTagHues(Array.from({length:100},(_,i)=>`Tag ${i}`).join(','));
  assert.equal(new Set(colours.values()).size,100);
  assert.ok([...colours.values()].every(hue=>Number.isFinite(hue) && hue>=0 && hue<360));
});
test('form and list order agree, duplicates collapse, another product may reuse colours', () => {
  assert.deepEqual(productTagHues('Surgical,Fast moving,Surgical'),productTagHues('Fast moving,Surgical'));
  assert.equal([...productTagHues('Different product tag').values()][0],tagHue(0));
  assert.equal(productTagHues('').size,0);
});

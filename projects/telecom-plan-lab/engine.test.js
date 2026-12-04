'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { compare, plans } = require('./engine');

test('zero usage charges only the base fee', () => {
  assert.equal(compare(0)[0].name, 'Starter');
  assert.equal(compare(0)[0].total, 19900);
  assert.ok(compare(0).every(plan => plan.extraCost === 0));
});
test('exactly at the allowance does not incur overages', () => {
  assert.equal(compare(15).find(plan => plan.name === 'Starter').extra, 0);
});
test('one GB over the allowance bills one GB in integer paise', () => {
  const starter = compare(16).find(plan => plan.name === 'Starter');
  assert.equal(starter.extra, 1);
  assert.equal(starter.total, 21500);
  assert.ok(Number.isSafeInteger(starter.total));
});
test('42 GB recommends Everyday with a transparent cost split', () => {
  const [first, next] = compare(42);
  assert.equal(first.name, 'Everyday');
  assert.equal(first.extraCost, 6300);
  assert.equal(first.total, 41200);
  assert.equal(next.total - first.total, 8700);
});
test('upper supported input can switch the best plan', () => {
  assert.equal(compare(500)[0].name, 'Power');
});
test('rejects missing, invalid, fractional, and out-of-range input', () => {
  for (const amount of [undefined, null, NaN, '', '42', 2.1, -1, 501]) {
    assert.throws(() => compare(amount), /whole number/);
  }
});
test('cost ties prefer fewer overage GB without changing input', () => {
  const catalog = [
    { name: 'B', base: 900, included: 5, overage: 100 },
    { name: 'A', base: 1000, included: 6, overage: 100 }
  ];
  assert.deepEqual(compare(6, catalog).map(plan => plan.name), ['A','B']);
  assert.equal(catalog[0].name, 'B');
  assert.equal(plans[0].name, 'Starter');
});

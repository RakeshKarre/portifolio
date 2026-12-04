(function (root) {
  'use strict';
  const plans = Object.freeze([
    { name: 'Starter', base: 19900, included: 15, overage: 1600 },
    { name: 'Everyday', base: 34900, included: 35, overage: 900 },
    { name: 'Power', base: 49900, included: 70, overage: 600 }
  ].map(Object.freeze));

  // Prices are whole paise; usage is modeled in whole GB.
  function compare(usage, catalog = plans) {
    if (!Number.isSafeInteger(usage) || usage < 0 || usage > 500) {
      throw new RangeError('Enter a whole number from 0 to 500 GB.');
    }
    return catalog.map(plan => {
      const extra = Math.max(0, usage - plan.included);
      const extraCost = extra * plan.overage;
      return { ...plan, extra, extraCost, total: plan.base + extraCost };
    }).sort((a, b) => a.total - b.total || a.extra - b.extra || a.name.localeCompare(b.name));
  }

  const api = { compare, plans };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.PlanLab = api;
})(globalThis);

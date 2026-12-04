# Telecom Plan Lab

A dependency-free telecom pricing simulator. See which mock data plan gives the lowest monthly bill after overage charges, and inspect how each estimate was calculated.

## Try it

1. Download or clone the repository.
2. Open `index.html` in a browser. No server or account is needed.
3. Try **42 GB**. Everyday costs **₹412** (₹349 base + 7 GB × ₹9). Power is the next option at ₹499. Then try **70 GB** to see the recommendation change.

## Design

- **Pricing logic:** total = base price + max(0, usage − allowance) × overage rate. All money is calculated in integer paise. Usage is modeled in whole GB.
- **Ranking:** lowest total first. A tie favors the plan with fewer overage GB, then the plan name.
- **Interface:** responsive plan cards, keyboard-accessible form, and inline error and result announcements.
- **Scope:** fictional prices only; no taxes, discounts, usage rounding below 1 GB, or live provider integrations.

`engine.js` holds the catalog and pure ranking function. `app.js` validates input and renders the price breakdown. The pricing engine is shared by the browser and the tests.

## Test

With Node.js 18 or newer:

```sh
node --test engine.test.js
```

The tests cover base charges, allowance boundaries, overage math, ranking changes, ties, and invalid inputs.

## Origin

AI-assisted portfolio demo inspired by an academic telecom plan optimization project. This is a new implementation, not the original project source or a deployed service. No real customer data is included.

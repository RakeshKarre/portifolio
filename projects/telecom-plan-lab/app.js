'use strict';
const form = document.querySelector('#sim');
const usage = document.querySelector('#usage');
const results = document.querySelector('#results');
const summary = document.querySelector('#summary');
const message = document.querySelector('#message');
const format = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' });
const money = paise => format.format(paise / 100);

function element(tag, text, cls) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function card(plan, index) {
  const article = element('article', '', index === 0 ? 'best' : '');
  if (index === 0) article.append(element('span', 'Recommended', 'badge'));
  article.append(element('h3', plan.name), element('p', money(plan.total), 'price'));
  const details = element('dl');
  for (const [label, value] of [
    ['Included data', plan.included + ' GB'],
    ['Base price', money(plan.base)],
    ['Overage rate', money(plan.overage) + ' / GB'],
    ['Extra usage', plan.extra + ' GB'],
    ['Overage cost', money(plan.extraCost)]
  ]) details.append(element('dt', label), element('dd', value));
  article.append(details);
  return article;
}
function render() {
  try {
    const gb = usage.valueAsNumber;
    const ranked = PlanLab.compare(gb);
    usage.removeAttribute('aria-invalid');
    message.textContent = '';
    results.replaceChildren(...ranked.map(card));
    const difference = ranked[1].total - ranked[0].total;
    summary.textContent = ranked[0].name + ' costs ' + money(ranked[0].total) +
      ' at ' + gb + ' GB. ' + (difference ? 'That is ' + money(difference) +
      ' less than the next option.' : 'The two lowest-cost plans are tied.');
  } catch (error) {
    usage.setAttribute('aria-invalid', 'true');
    results.replaceChildren();
    summary.textContent = '';
    message.textContent = error.message;
  }
}
form.addEventListener('submit', event => {
  event.preventDefault();
  render();
});
render();

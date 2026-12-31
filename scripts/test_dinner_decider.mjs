import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../assets/js/site.js', import.meta.url), 'utf8');
const el = (dataset = {}) => ({
  dataset, innerHTML: '', classList: { toggle() {} },
  addEventListener(type, fn) { this[type] = fn; },
  setAttribute() {},
  scrollIntoView() {}
});
const build = (recipes, picks = {}) => {
  const button = el(), reroll = el(), result = el();
  const keys = Object.entries(picks).map(([choice, value]) => el({choice, value}));
  result.querySelector = () => reroll;
  const decider = {
    querySelector: s => s === '[data-decide]' ? button : result,
    querySelectorAll: s => s === '[data-choice]' ? keys : keys.filter(k => s.includes('"'+k.dataset.choice+'"'))
  };
  vm.runInNewContext(source, {document:{
    body:{}, querySelector: s => s === '[data-decider]' ? decider : null,
    querySelectorAll: () => [], addEventListener() {}
  }, window:{DISHGAL_RECIPES: recipes}});
  keys.forEach(k => k.click());
  button.click();
  return {result, reroll, button, keys};
};
const recipe = (slug, total_minutes, collection, tags = []) => ({
  slug, title: slug, total_minutes, collection, tags, image: '/test.jpg', image_alt: slug, cost_per_serving: '$2'
});
const options = [
  recipe('meat', 20, 'chicken'), recipe('slow-vegetarian', 55, 'chicken', ['vegetarian']),
  recipe('wrong-collection', 20, 'sides', ['vegetarian']), recipe('plant-dinner', 20, 'dinner', ['vegan'])
];
const conflict = build(options, {time:'25', collection:'chicken', tag:'vegetarian'});
const empty = conflict.result.innerHTML;
assert.match(empty, /No recipes match/);
assert.doesNotMatch(empty, /href="\/recipes\//);
assert.match(empty, /adjust/i);
conflict.keys.find(k => k.dataset.choice === 'collection').click();
conflict.button.click();
assert.match(conflict.result.innerHTML, /\/recipes\/(wrong-collection|plant-dinner)\//);
assert.doesNotMatch(conflict.result.innerHTML, /\/recipes\/meat\//);
assert.match(build(options, {time:'10'}).result.innerHTML, /No recipes match/);
assert.match(build(options, {tag:'vegetarian',collection:'dinner'}).result.innerHTML, /plant-dinner/);
const normal = build(options, {time:'25',collection:'chicken'});
assert.match(normal.result.innerHTML, /\/recipes\/meat\//);
normal.reroll.click();
assert.match(normal.result.innerHTML, /\/recipes\/meat\//);
assert.match(build(options).result.innerHTML, /Make this/);
assert.match(build([]).result.innerHTML, /No recipes match/);
console.log('PASS: Decider: strict time, collection and diet; vegan qualifies for vegetarian; reroll and unconstrained cases');

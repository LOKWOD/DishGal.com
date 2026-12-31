import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../assets/js/site.js', import.meta.url), 'utf8');
const recipe = (slug, minutes, tags = [], collection = 'dinner') => ({
  slug, title: slug, total_minutes: minutes, tags, collection,
  image: '/example.jpg', image_alt: slug, ingredients: ['ingredient ' + slug]
});
const fixture = (recipes) => {
  const el = () => ({innerHTML: '', hidden: false, disabled: false, listeners: {},
    addEventListener(type, fn) { this.listeners[type] = fn; },
    click() { if (!this.disabled) this.listeners.click?.(); },
    scrollIntoView() {}
  });
  const build = el(), reroll = el(), grocery = el(), grid = el(), wrap = el(), list = el();
  const time = {value: '45'}, vegetarian = {checked: false};
  const elements = {
    '[data-build-plan]': build, '[data-build-list]': grocery,
    '[data-plan-grid]': grid, '[data-shopping-wrap]': wrap, '[data-shopping-list]': list,
    '[name="planner-time"]': time, '[name="planner-vegetarian"]': vegetarian
  };
  const planner = {
    querySelector: selector => elements[selector] || null,
    querySelectorAll: selector => selector === '[data-build-plan]' ? [build, reroll] : []
  };
  const document = {
    body: {}, querySelector: selector => selector === '[data-planner]' ? planner : null,
    querySelectorAll: () => [], addEventListener() {}
  };
  vm.runInNewContext(source, {document, window:{DISHGAL_RECIPES: recipes}});
  const slugs = () => [...grid.innerHTML.matchAll(/href="\/recipes\/([^/]+)\//g)].map(m => m[1]);
  return {build, reroll, grocery, grid, wrap, list, time, vegetarian, slugs};
};

const foods = [
  ...Array.from({length: 12}, (_, i) => recipe('veg-' + i, 20, [i % 2 ? 'vegetarian' : 'vegan'], ['a','b','c'][i % 3])),
  recipe('meat', 20), recipe('slow-veg', 60, ['vegetarian'])
];
const page = fixture(foods);
assert.equal(page.slugs().length, 5);
page.time.value = '30';
page.vegetarian.checked = true;
page.build.click();
const before = page.slugs();
assert.equal(before.length, 5);
assert.equal(new Set(before).size, 5);
assert.ok(before.every(s => s.startsWith('veg-')));
page.grocery.click();
assert.equal(page.wrap.hidden, false);
assert.ok(before.every(s => page.list.innerHTML.includes('ingredient ' + s)));
page.reroll.click();
const after = page.slugs();
assert.equal(after.length, 5);
assert.ok(after.every(s => s.startsWith('veg-') && !before.includes(s)));
assert.equal(page.time.value, '30');
assert.equal(page.vegetarian.checked, true);
assert.equal(page.wrap.hidden, true);
assert.equal(page.list.innerHTML, '');
page.grocery.click();
assert.ok(after.every(s => page.list.innerHTML.includes('ingredient ' + s)));
assert.ok(before.every(s => !page.list.innerHTML.includes('ingredient ' + s + ' ')));
page.build.click();
assert.ok(page.slugs().every(s => s.startsWith('veg-') && !after.includes(s)));

const scarce = fixture([recipe('chicken', 20), recipe('salad', 15, ['vegan']), recipe('slow', 60, ['vegetarian'])]);
scarce.time.value = '30';
scarce.vegetarian.checked = true;
scarce.build.click();
assert.deepEqual(scarce.slugs(), ['salad']);
assert.match(scarce.grid.innerHTML, /Only 1 matching dinner/);
scarce.reroll.click();
assert.deepEqual(scarce.slugs(), ['salad']);
scarce.time.value = '10';
scarce.reroll.click();
assert.deepEqual(scarce.slugs(), []);
assert.match(scarce.grid.innerHTML, /No dinners match/);
assert.equal(scarce.grocery.disabled, true);
scarce.time.value = '30';
scarce.build.click();
assert.equal(scarce.grocery.disabled, false);
const sameCollection = fixture(Array.from({length: 5}, (_, i) => recipe('meal' + i, 15)));
assert.equal(sameCollection.slugs().length, 5);
const ordered = sameCollection.slugs();
sameCollection.reroll.click();
assert.notDeepEqual(sameCollection.slugs(), ordered);
assert.equal(new Set(sameCollection.slugs()).size, 5);
console.log('PASS: Build, Reroll, preserved filters, fresh recipes, short/empty pools, collection fallback, grocery reset');

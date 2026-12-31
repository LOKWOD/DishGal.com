(() => {
  const body = document.body;
  const menuButton = document.querySelector('[data-menu-button]');
  const menuClose = () => {
    body.classList.remove('nav-open');
    if (menuButton) menuButton.setAttribute('aria-expanded', 'false');
  };
  if (menuButton) {
    menuButton.addEventListener('click', () => {
      const open = body.classList.toggle('nav-open');
      menuButton.setAttribute('aria-expanded', String(open));
    });
    document.querySelectorAll('.main-nav a').forEach(a => a.addEventListener('click', menuClose));
  }

  const STORAGE_KEY = 'dishgal:saved';
  const getSaved = () => {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]'); }
    catch { return []; }
  };
  const setSaved = items => localStorage.setItem(STORAGE_KEY, JSON.stringify([...new Set(items)]));
  const syncSaveButtons = () => {
    const saved = getSaved();
    document.querySelectorAll('[data-save-recipe]').forEach(button => {
      const active = saved.includes(button.dataset.saveRecipe);
      button.classList.toggle('is-saved', active);
      button.setAttribute('aria-pressed', String(active));
      const text = button.querySelector('[data-save-label]');
      if (text) text.textContent = active ? 'Saved' : 'Save recipe';
      if (!text) button.setAttribute('aria-label', active ? 'Remove saved recipe' : 'Save recipe');
    });
  };
  document.addEventListener('click', event => {
    const button = event.target.closest('[data-save-recipe]');
    if (!button) return;
    const slug = button.dataset.saveRecipe;
    const saved = getSaved();
    const next = saved.includes(slug) ? saved.filter(item => item !== slug) : [...saved, slug];
    setSaved(next);
    syncSaveButtons();
    if (document.querySelector('[data-saved-grid]')) renderSaved();
  });
  syncSaveButtons();

  const filterForm = document.querySelector('[data-recipe-filters]');
  if (filterForm) {
    const grid = document.querySelector('[data-library-grid]');
    const count = document.querySelector('[data-result-count]');
    const empty = document.querySelector('[data-empty-state]');
    const pagination = document.querySelector('[data-library-pagination]');
    const initialHTML = grid.innerHTML;
    const initialCount = count.textContent;
    let dataPromise;
    let limit = 24;
    const more = document.createElement('button');
    more.setAttribute('data-library-more', '');
    more.type = 'button'; more.className = 'btn btn-outline';
    more.textContent = 'Show more matches'; more.hidden = true;
    grid.after(more);
    count.setAttribute('aria-live', 'polite');
    const loadData = () => {
      if (window.DISHGAL_RECIPES) return Promise.resolve(window.DISHGAL_RECIPES);
      if (!dataPromise) dataPromise = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = `${window.DISHGAL_BASE || ''}/assets/js/recipes.js?v=20261012compactimages1`;
        script.onload = () => resolve(window.DISHGAL_RECIPES);
        script.onerror = () => { script.remove(); dataPromise = null; reject(new Error('Recipe search could not load.')); };
        document.head.append(script);
      });
      return dataPromise;
    };
    const readFilters = () => Object.fromEntries(['q','time','protein','collection','diet'].map(name => [name, (filterForm.querySelector(`[name="${name}"]`)?.value || '').trim().toLowerCase()]));
    const run = async () => {
      let filters = readFilters();
      const params = new URLSearchParams();
      Object.entries(filters).forEach(([key,value]) => { if (value) params.set(key,value); });
      history.replaceState(null, '', `${location.pathname}${params.toString() ? '?' + params : ''}`);
      if (!params.size) {
        grid.innerHTML = initialHTML; count.textContent = initialCount;
        pagination.hidden = false; more.hidden = true; empty.classList.remove('is-visible');
        syncSaveButtons(); return;
      }
      count.textContent = 'Searching all recipes…';
      let recipes;
      try { recipes = await loadData(); }
      catch { count.textContent = 'Search could not load. Please try again; you can still browse the numbered pages.'; return; }
      filters = readFilters();
      if (!Object.values(filters).some(Boolean)) return;
      const {q,time,protein,collection,diet} = filters;
      const matches = recipes.filter(r => {
        const tags = r.tags || [];
        const proteins = r.protein || [];
        const search = [r.title,r.dek,...tags,...proteins,...(r.ingredients || []),...(r.pantry || [])].join(' ').toLowerCase();
        const minutes = r.total_minutes ?? r.prep_minutes + r.cook_minutes;
        return (!q || search.includes(q)) && (!time || minutes <= Number(time)) &&
          (!protein || proteins.includes(protein)) && (!collection || r.collection === collection) && (!diet || tags.includes(diet));
      });
      grid.innerHTML = matches.slice(0,limit).map(recipeCard).join('');
      count.textContent = `${matches.length} matching recipe${matches.length === 1 ? '' : 's'} · Showing ${Math.min(limit,matches.length)}`;
      pagination.hidden = true; more.hidden = matches.length <= limit;
      empty.classList.toggle('is-visible', matches.length === 0);
      syncSaveButtons();
    };
    const params = new URLSearchParams(location.search);
    ['q','time','protein','collection','diet'].forEach(name => {
      const field = filterForm.querySelector(`[name="${name}"]`);
      if (field && params.get(name)) field.value = params.get(name);
    });
    const changed = () => { limit = 24; run(); };
    filterForm.addEventListener('input', changed);
    filterForm.addEventListener('change', changed);
    filterForm.querySelector('[data-reset-filters]')?.addEventListener('click', () => { filterForm.reset(); changed(); });
    more.addEventListener('click', () => { limit += 24; run(); });
    if (params.size) run();
  }

  const recipePage = document.querySelector('[data-recipe-page]');
  if (recipePage) {
    const originalServings = Number(recipePage.dataset.servings);
    let servings = originalServings;
    const output = document.querySelector('[data-servings-output]');
    const ingredientEls = [...document.querySelectorAll('[data-ingredient]')];

    const parseFraction = token => {
      if (!token) return null;
      if (token.includes('/')) {
        const [a, b] = token.split('/').map(Number);
        return b ? a / b : null;
      }
      const n = Number(token);
      return Number.isFinite(n) ? n : null;
    };
    const toFraction = value => {
      const rounded = Math.round(value * 8) / 8;
      const whole = Math.floor(rounded + 1e-9);
      const fraction = Math.round((rounded - whole) * 8);
      const map = {1:'1/8',2:'1/4',3:'3/8',4:'1/2',5:'5/8',6:'3/4',7:'7/8'};
      if (!fraction) return String(whole);
      return `${whole ? whole + ' ' : ''}${map[fraction]}`;
    };
    const scaleText = (text, ratio) => text.replace(/^(\d+\s+\d+\/\d+|\d+\/\d+|\d+(?:\.\d+)?)(?=\s|$)/, raw => {
      const parts = raw.split(/\s+/);
      let number = 0;
      if (parts.length === 2) number = Number(parts[0]) + parseFraction(parts[1]);
      else number = parseFraction(parts[0]);
      return number == null ? raw : toFraction(number * ratio);
    });
    const updateServings = next => {
      servings = Math.max(1, Math.min(24, next));
      if (output) output.textContent = servings;
      const ratio = servings / originalServings;
      ingredientEls.forEach(el => { el.textContent = scaleText(el.dataset.original, ratio); });
    };
    document.querySelector('[data-serving-minus]')?.addEventListener('click', () => updateServings(servings - 1));
    document.querySelector('[data-serving-plus]')?.addEventListener('click', () => updateServings(servings + 1));
    document.querySelector('[data-print]')?.addEventListener('click', () => window.print());

    const cookMode = document.querySelector('[data-cook-mode]');
    let wakeLock = null;
    const releaseLock = async () => {
      if (wakeLock) { try { await wakeLock.release(); } catch {} }
      wakeLock = null;
    };
    document.querySelector('[data-open-cook]')?.addEventListener('click', async () => {
      cookMode?.classList.add('is-open');
      body.style.overflow = 'hidden';
      if ('wakeLock' in navigator) {
        try { wakeLock = await navigator.wakeLock.request('screen'); } catch {}
      }
    });
    document.querySelector('[data-close-cook]')?.addEventListener('click', async () => {
      cookMode?.classList.remove('is-open');
      body.style.overflow = '';
      await releaseLock();
    });
    document.addEventListener('visibilitychange', async () => {
      if (document.visibilityState === 'visible' && cookMode?.classList.contains('is-open') && 'wakeLock' in navigator) {
        try { wakeLock = await navigator.wakeLock.request('screen'); } catch {}
      }
    });
  }

  function recipeCard(recipe) {
    const tags = (recipe.tags || []).join(' ');
    const proteins = (Array.isArray(recipe.protein) ? recipe.protein : [recipe.protein || '']).join(' ');
    const search = [recipe.title, recipe.dek, tags, proteins, ...(recipe.ingredients || []), ...(recipe.pantry || [])].join(' ').toLowerCase();
    return `<article class="recipe-card" data-recipe-card data-search="${escapeHtml(search)}" data-tags="${escapeHtml(tags)}" data-proteins="${escapeHtml(proteins)}" data-collection="${recipe.collection}" data-minutes="${(recipe.total_minutes ?? recipe.prep_minutes + recipe.cook_minutes)}">
      <button class="icon-button recipe-card-save" data-save-recipe="${recipe.slug}" aria-label="Save recipe">♡</button>
      <a class="recipe-card-media" href="/recipes/${recipe.slug}/"><img src="${recipe.image}" alt="${escapeHtml(recipe.image_alt)}" ${recipe.image_srcset ? `srcset="${recipe.image_srcset}" sizes="(max-width: 560px) 100vw, (max-width: 900px) 50vw, 360px"` : ''} loading="lazy" decoding="async" width="800" height="600"><span class="recipe-card-badge">${(recipe.total_minutes ?? recipe.prep_minutes + recipe.cook_minutes)} min</span></a>
      <div class="recipe-card-body"><h3><a href="/recipes/${recipe.slug}/">${escapeHtml(recipe.title)}</a></h3><p>${escapeHtml(recipe.dek)}</p><div class="recipe-card-meta"><span>⏱ ${(recipe.total_minutes ?? recipe.prep_minutes + recipe.cook_minutes)} min</span><span>${recipe.cost_per_serving}/serving</span></div></div>
    </article>`;
  }
  function escapeHtml(value) {
    return String(value).replace(/[&<>'"]/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[char]));
  }
  function renderSaved() {
    const grid = document.querySelector('[data-saved-grid]');
    if (!grid || !window.DISHGAL_RECIPES) return;
    const saved = getSaved();
    const matches = window.DISHGAL_RECIPES.filter(r => saved.includes(r.slug));
    grid.innerHTML = matches.length ? matches.map(recipeCard).join('') : '<div class="empty-state is-visible"><h3>No saved recipes yet</h3><p>Tap the heart on any recipe and it will live here on this device.</p><a class="btn btn-primary" href="/recipes/">Browse recipes</a></div>';
    syncSaveButtons();
  }
  renderSaved();

  const decider = document.querySelector('[data-decider]');
  if (decider && window.DISHGAL_RECIPES) {
    const state = { time: '', collection: '', tag: '' };
    decider.querySelectorAll('[data-choice]').forEach(button => {
      button.setAttribute('aria-pressed', 'false');
      button.addEventListener('click', () => {
        const key = button.dataset.choice;
        state[key] = state[key] === button.dataset.value ? '' : button.dataset.value;
        decider.querySelectorAll(`[data-choice="${key}"]`).forEach(b => {
          const selected = b.dataset.value === state[key];
          b.classList.toggle('is-active', selected);
          b.setAttribute('aria-pressed', String(selected));
        });
      });
    });
    const show = recipe => {
      const target = decider.querySelector('[data-decider-result]');
      target.innerHTML = `<div class="tool-result-feature"><img src="${recipe.image}" alt="${escapeHtml(recipe.image_alt)}" ${recipe.image_srcset ? `srcset="${recipe.image_srcset}" sizes="(max-width: 700px) 100vw, 600px"` : ''} decoding="async"><div><p class="eyebrow">Tonight's move</p><h2>${escapeHtml(recipe.title)}</h2><p class="lede">${escapeHtml(recipe.dek)}</p><div class="recipe-card-meta"><span>⏱ ${(recipe.total_minutes ?? recipe.prep_minutes + recipe.cook_minutes)} min</span><span>${recipe.cost_per_serving}/serving</span></div><div class="button-row" style="margin-top:1rem"><a class="btn btn-primary" href="/recipes/${recipe.slug}/">Make this</a><button class="btn btn-outline" type="button" data-reroll>Try another</button></div></div></div>`;
      target.querySelector('[data-reroll]').addEventListener('click', choose);
      target.scrollIntoView({behavior:'smooth', block:'center'});
    };
    const choose = () => {
      const pool = window.DISHGAL_RECIPES.filter(r => {
        const minutes = (r.total_minutes ?? r.prep_minutes + r.cook_minutes);
        const tags = r.tags || [];
        return (!state.time || minutes <= Number(state.time)) &&
          (!state.collection || r.collection === state.collection) &&
          (!state.tag || tags.includes(state.tag) || (state.tag === 'vegetarian' && tags.includes('vegan')));
      });
      if (!pool.length) {
        const target = decider.querySelector('[data-decider-result]');
        target.innerHTML = '<div class="empty-state is-visible" role="status"><h3>No recipes match these choices</h3><p>Adjust your cook time, collection, or preference above and try again. To clear a filter, select its highlighted option again.</p></div>';
        target.scrollIntoView({behavior:'smooth', block:'center'});
        return;
      }
      show(pool[Math.floor(Math.random() * pool.length)]);
    };
    decider.querySelector('[data-decide]')?.addEventListener('click', choose);
  }

  const pantry = document.querySelector('[data-pantry-tool]');
  if (pantry && window.DISHGAL_RECIPES) {
    const run = () => {
      const selected = [...pantry.querySelectorAll('input[type="checkbox"]:checked')].map(i => i.value.toLowerCase());
      const extra = (pantry.querySelector('[name="extras"]')?.value || '').toLowerCase().split(',').map(s => s.trim()).filter(Boolean);
      const terms = [...selected, ...extra];
      const scored = window.DISHGAL_RECIPES.map(recipe => {
        const hay = [...(recipe.pantry || []), ...(recipe.ingredients || [])].join(' ').toLowerCase();
        const score = terms.reduce((n, term) => n + (hay.includes(term) ? 1 : 0), 0);
        return {recipe, score};
      }).filter(x => x.score > 0).sort((a,b) => b.score - a.score).slice(0, 8);
      const target = pantry.querySelector('[data-pantry-results]');
      target.innerHTML = scored.length ? `<p class="result-count">Best matches for ${terms.length} selected ingredient${terms.length === 1 ? '' : 's'}</p><div class="recipe-grid">${scored.map(x => recipeCard(x.recipe)).join('')}</div>` : '<div class="empty-state is-visible"><h3>Pick a few ingredients first</h3><p>We will rank recipes by ingredient overlap. Pantry staples like oil, salt, and pepper are assumed.</p></div>';
      syncSaveButtons();
      target.scrollIntoView({behavior:'smooth', block:'start'});
    };
    pantry.querySelector('[data-match-pantry]')?.addEventListener('click', run);
  }

  const planner = document.querySelector('[data-planner]');
  if (planner && window.DISHGAL_RECIPES) {
    const dayNames = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'];
    let current = [];
    const build = () => {
      const max = Number(planner.querySelector('[name="planner-time"]')?.value || 999);
      const vegetarian = planner.querySelector('[name="planner-vegetarian"]')?.checked;
      const pool = window.DISHGAL_RECIPES.filter(r => (r.total_minutes ?? r.prep_minutes + r.cook_minutes) <= max && (!vegetarian || (r.tags || []).includes('vegetarian') || (r.tags || []).includes('vegan')));
      const shuffled = [...new Map(pool.map(r => [r.slug, r])).values()];
      for (let i = shuffled.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
      }
      const previous = new Set(current.map(r => r.slug));
      // On a reroll, try recipes not in the previous week first.
      const fresh = shuffled.filter(r => !previous.has(r.slug));
      const candidates = fresh.length >= 5 ? fresh : [...fresh, ...shuffled.filter(r => previous.has(r.slug))];
      const chosen = [];
      const collections = new Set();
      for (const recipe of candidates) {
        if (chosen.length >= 3) break;
        if (!collections.has(recipe.collection)) {
          chosen.push(recipe); collections.add(recipe.collection);
        }
      }
      for (const recipe of candidates) {
        if (chosen.length >= 5) break;
        if (!chosen.includes(recipe)) chosen.push(recipe);
      }
      // With no unused recipes, change the order whenever possible.
      if (chosen.length > 1 && chosen.length === current.length && chosen.every((r, i) => r.slug === current[i].slug)) {
        chosen.push(chosen.shift());
      }
      current = chosen;
      const grid = planner.querySelector('[data-plan-grid]');
      const notice = current.length < 5 ? `<p class="result-count" role="status" style="grid-column:1/-1">${current.length ? `Only ${current.length} matching dinner${current.length === 1 ? '' : 's'} available.` : 'No dinners match your preferences.'} Try increasing the time limit or changing your preferences.</p>` : '';
      grid.innerHTML = notice + current.map((r, i) => `<div class="plan-day"><img src="${r.image}" alt="${escapeHtml(r.image_alt)}" ${r.image_srcset ? `srcset="${r.image_srcset}" sizes="(max-width: 600px) 100vw, 240px"` : ''} loading="lazy" decoding="async"><small>${dayNames[i]}</small><strong><a href="/recipes/${r.slug}/">${escapeHtml(r.title)}</a></strong><span class="muted">${(r.total_minutes ?? r.prep_minutes + r.cook_minutes)} min</span></div>`).join('');
      planner.querySelector('[data-shopping-wrap]').hidden = true;
      planner.querySelector('[data-shopping-list]').innerHTML = '';
      planner.querySelector('[data-build-list]').disabled = !current.length;
    };
    const shopping = () => {
      if (!current.length) return;
      const all = current.flatMap(r => r.ingredients.map(item => ({item, recipe:r.title})));
      const target = planner.querySelector('[data-shopping-list]');
      target.innerHTML = all.map(x => `<li><label><input type="checkbox"> ${escapeHtml(x.item)} <small class="muted">(${escapeHtml(x.recipe)})</small></label></li>`).join('');
      planner.querySelector('[data-shopping-wrap]').hidden = false;
      planner.querySelector('[data-shopping-wrap]').scrollIntoView({behavior:'smooth'});
    };
    planner.querySelectorAll('[data-build-plan]').forEach(button => button.addEventListener('click', build));
    planner.querySelector('[data-build-list]')?.addEventListener('click', shopping);
    build();
  }

  document.querySelectorAll('[data-current-year]').forEach(el => { el.textContent = new Date().getFullYear(); });
})();


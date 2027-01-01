#!/usr/bin/env python3
from __future__ import annotations

import html
import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / os.environ.get("PUBLIC_DIR", "public")
RECIPES = json.loads((ROOT / "content" / "recipes.json").read_text(encoding="utf-8"))
ARTICLES = json.loads((ROOT / "content" / "articles.json").read_text(encoding="utf-8"))

SITE_NAME = "DishGal"
SITE_URL = "https://dishgal.com"
BASE = os.environ.get("SITE_BASE", "/DishGal.com").rstrip("/")
if BASE == "/":
    BASE = ""
FORM_EMAIL = os.environ.get("FORM_EMAIL") or "hello@dishgal.com"
AMAZON_TAG = (os.environ.get("AMAZON_TAG") or "dishgal-20").strip()
ADSENSE_CLIENT = (os.environ.get("ADSENSE_CLIENT") or "").strip()
ADSENSE_PUBLISHER_ID = (os.environ.get("ADSENSE_PUBLISHER_ID") or "").strip()
CLOUDFLARE_TOKEN = (os.environ.get("CLOUDFLARE_TOKEN") or "").strip()

COLLECTION_META = {
    "30-minute": ("30-Minute Dinners", "Fast dinners with enough structure to feel like a real meal.", "⏱"),
    "instant-pot": ("Instant Pot Family Dinners", "Pressure-cooker dinners with realistic total times, mild-first seasoning, and fewer dishes for busy family nights.", "⚡"),
    "one-pot": ("One-Pot Dinners", "Less cleanup, full dinner energy, one main pot.", "🍲"),
    "sheet-pan": ("Sheet-Pan Dinners", "Hands-off roasting, browned edges, fewer dishes.", "🥘"),
    "slow-cooker": ("Slow-Cooker Dinners", "Set-it-up meals for days when dinner needs to wait for you.", "♨"),
    "budget": ("Budget Dinners", "Good dinners built around useful, repeatable groceries.", "💸"),
    "breakfast": ("Breakfast Recipes", "Practical breakfasts with clear timing, realistic costs, and options for busy mornings or relaxed brunches.", "☀"),
    "vegetarian": ("Vegetarian Dinners", "Meatless meals that still eat like dinner.", "🥬"),
    "family": ("Family Favorites", "Low-drama dinners designed for the whole table.", "🍽"),
}

INGREDIENT_HUBS = {
    "chicken": {
        "title": "Easy Chicken Recipes",
        "description": "Practical chicken dinners for busy nights, from fast skillets and rice bowls to sheet-pan meals and family casseroles.",
        "terms": {"chicken"},
    },
    "beef": {
        "title": "Easy Beef Recipes",
        "description": "Weeknight beef recipes with clear timing, useful swaps, and options ranging from ground-beef dinners to steak-night favorites.",
        "terms": {"beef", "steak", "ribeye", "brisket", "ground-beef"},
    },
    "ground-beef": {
        "title": "Easy Ground Beef Recipes",
        "description": "Reliable ground beef dinners for tacos, skillets, casseroles, pasta, and other family-friendly meals that earn a repeat.",
        "terms": {"ground-beef", "ground beef", "ground chuck"},
    },
    "ribeye": {
        "title": "Ribeye Steak Recipes",
        "description": "Ribeye recipes for skillets, grills, sandwiches, tacos, and steakhouse-style dinners, with practical doneness and slicing notes.",
        "terms": {"ribeye"},
    },
    "pork": {
        "title": "Easy Pork Recipes",
        "description": "Straightforward pork dinners built around chops, tenderloin, sausage, and other weeknight-friendly cuts and flavors.",
        "terms": {"pork", "bacon", "ham", "prosciutto", "sausage", "kielbasa", "chorizo"},
    },
    "seafood": {
        "title": "Easy Seafood Recipes",
        "description": "Approachable seafood dinners featuring shrimp, salmon, fish, tuna, and more, with realistic cook times plus FDA-aligned doneness, thawing, and leftover guidance.",
        "terms": {"seafood", "fish", "salmon", "shrimp", "tuna", "trout", "cod", "tilapia", "calamari"},
    },
    "beans": {
        "title": "Bean Recipes & Cooking Guide",
        "description": "Practical bean recipes plus dependable dry-bean yields, soaking guidance, safety notes, and weeknight canned-bean shortcuts.",
        "terms": {"beans", "bean", "white-bean", "black-bean", "kidney bean", "cannellini", "navy bean"},
    },
}

PROTEIN_META = {
    "beef": "Beef",
    "chicken": "Chicken",
    "pork": "Pork",
    "turkey": "Turkey",
    "lamb": "Lamb",
    "veal": "Veal",
    "beans": "Beans",
    "vegetarian": "Vegetarian",
    "sausage": "Sausage",
    "seafood": "Seafood",
    "meatless": "Meatless",
}

GUIDE_CATEGORY_META = {
    "meal-planning": ("Meal Planning", "Smarter weekly plans with less waste and fewer one-use groceries.", "🗓"),
    "kitchen-systems": ("Kitchen Systems", "Practical routines that reduce weeknight decision fatigue.", "✓"),
    "kitchen-gear": ("Kitchen Gear", "Honest buying guidance based on function, fit, and tradeoffs.", "🍳"),
}

SHOP_CARD_CSS = """<style>
.shop-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:1rem;margin-top:1.25rem}
.shop-card{display:flex;min-width:0;flex-direction:column;overflow:hidden;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:18px;box-shadow:var(--shadow-sm);text-decoration:none;transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease}
.shop-card:hover{transform:translateY(-3px);border-color:var(--tomato);box-shadow:0 15px 34px rgba(61,38,26,.14)}
.shop-card:focus-visible{outline:3px solid var(--mustard);outline-offset:3px}
.shop-card-media{display:block;position:relative;overflow:hidden;aspect-ratio:3/2;background-color:#eee7dd;background-position:center;background-repeat:no-repeat;background-size:cover}
.shop-card-media::after{content:"Kitchen pick";position:absolute;right:.7rem;bottom:.7rem;padding:.28rem .55rem;color:#fff;background:rgba(32,28,25,.78);border-radius:999px;font-size:.69rem;font-weight:800;letter-spacing:.04em;text-transform:uppercase}
.shop-card-media img{width:100%;height:100%;object-fit:cover;transition:transform .3s ease}
.shop-card:hover .shop-card-media img{transform:scale(1.035)}
.shop-card-copy{display:flex;flex:1;min-width:0;flex-direction:column;align-items:flex-start;padding:1rem 1.05rem 1.1rem}\n.shop-card--text-only .shop-card-copy{min-height:190px;justify-content:flex-start}
.shop-card-copy small{margin-bottom:.28rem;color:var(--tomato-dark);font-size:.71rem;font-weight:850;letter-spacing:.065em;text-transform:uppercase}
.shop-card-copy strong{font-family:Georgia,"Times New Roman",serif;font-size:1.18rem;line-height:1.2}
.shop-card-copy span{margin-top:.45rem;color:var(--ink-soft);font-size:.9rem;line-height:1.45}
.shop-card-copy b{margin-top:auto;padding-top:.8rem;color:var(--plum);font-size:.84rem}
.comparison-scroll{margin:1.5rem 0 2rem;overflow-x:auto;border:1px solid var(--line);border-radius:18px;background:var(--paper);box-shadow:var(--shadow-sm)}
.comparison-table{width:100%;min-width:720px;border-collapse:collapse;font-size:.92rem;line-height:1.45}
.comparison-table th,.comparison-table td{padding:.8rem .9rem;text-align:left;vertical-align:top;border-bottom:1px solid var(--line)}
.comparison-table th{color:var(--ink);background:var(--cream);font-family:Georgia,"Times New Roman",serif;font-size:1rem}
.comparison-table tr:last-child td{border-bottom:0}
.guide-recipe-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;margin:1rem 0 2rem}
.guide-recipe-card{display:block;padding:1rem 1.1rem;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:16px;text-decoration:none}
.guide-recipe-card:hover{border-color:var(--tomato);box-shadow:var(--shadow-sm)}
.guide-recipe-card strong{display:block;font-family:Georgia,"Times New Roman",serif;font-size:1.08rem}
.guide-recipe-card span{display:block;margin-top:.35rem;color:var(--ink-soft);font-size:.9rem;line-height:1.45}
@media(max-width:860px){.shop-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:560px){.shop-grid{grid-template-columns:1fr}.shop-card{display:grid;grid-template-columns:124px minmax(0,1fr)}.shop-card-media{height:100%;min-height:168px;aspect-ratio:auto}.shop-card-copy{padding:.9rem}.shop-card-media::after{display:none}}
</style>"""

def esc(value) -> str:
    return html.escape(str(value), quote=True)

def clean_text(value) -> str:
    return re.sub(r"\s+", " ", str(value)).strip()

def pretty_slug(slug: str) -> str:
    return slug.replace("-", " ").title()

def recipe_proteins(recipe) -> list[str]:
    explicit = recipe.get("protein", [])
    if isinstance(explicit, str):
        explicit = [explicit]
    cleaned = [str(value).strip().lower() for value in explicit if str(value).strip()]
    if cleaned:
        return list(dict.fromkeys(cleaned))

    haystack = " ".join([
        recipe.get("title", ""),
        recipe.get("dek", ""),
        " ".join(recipe.get("tags", [])),
        " ".join(recipe.get("ingredients", [])),
        " ".join(recipe.get("pantry", [])),
    ]).lower()
    rules = {
        "beef": ("beef", "steak", "ribeye", "brisket", "chuck roast", "ground chuck"),
        "chicken": ("chicken",),
        "pork": ("pork", "bacon", "ham", "prosciutto"),
        "turkey": ("turkey",),
        "lamb": ("lamb",),
        "sausage": ("sausage", "kielbasa", "chorizo"),
        "seafood": ("seafood", "fish", "salmon", "tuna", "shrimp", "cod", "tilapia"),
    }
    matches = [
        protein
        for protein, terms in rules.items()
        if any(re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", haystack) for term in terms)
    ]
    tags = {str(tag).lower() for tag in recipe.get("tags", [])}
    if not matches and tags.intersection({"vegetarian", "vegan"}):
        matches.append("meatless")
    return matches

def recipe_search_text(recipe) -> str:
    return " ".join([
        recipe.get("title", ""),
        recipe.get("dek", ""),
        " ".join(recipe.get("tags", [])),
        " ".join(recipe.get("ingredients", [])),
        " ".join(recipe.get("pantry", [])),
        " ".join(recipe_proteins(recipe)),
    ]).lower()

def recipes_for_ingredient(slug: str):
    terms = INGREDIENT_HUBS[slug]["terms"]
    protein_hub_groups = {
        "chicken": {"chicken"},
        "beef": {"beef"},
        "ground-beef": {"beef"},
        "ribeye": {"beef"},
        "pork": {"pork", "sausage"},
        "beans": {"beans"},
        "seafood": {"seafood", "fish", "salmon", "tuna", "shrimp", "cod", "tilapia", "trout", "calamari"},
    }
    matches = []
    for recipe in RECIPES:
        tags = {str(tag).lower() for tag in recipe.get("tags", [])}
        proteins = set(recipe_proteins(recipe))
        if slug in protein_hub_groups and not proteins.intersection(protein_hub_groups[slug]):
            continue
        haystack = " ".join([
            recipe.get("title", ""),
            " ".join(recipe.get("tags", [])),
            " ".join(recipe.get("pantry", [])),
            " ".join(recipe_proteins(recipe)),
        ]).lower()
        if tags.intersection(terms) or proteins.intersection(terms) or any(term in haystack for term in terms):
            matches.append(recipe)
    return stable_recipe_mix(matches)

def ingredient_hubs_for_recipe(recipe):
    active_slugs = {slug for slug, _ in active_ingredient_hubs()}
    return [slug for slug in INGREDIENT_HUBS if slug in active_slugs and recipe in recipes_for_ingredient(slug)]

def active_ingredient_hubs():
    return [(slug, meta) for slug, meta in INGREDIENT_HUBS.items() if len(recipes_for_ingredient(slug)) >= 3]

def recipe_seo_title(recipe) -> str:
    title = clean_text(recipe.get("title", "Recipe"))
    if len(title) > 49 and " with " in title.lower():
        title = re.split(r"\s+with\s+", title, maxsplit=1, flags=re.IGNORECASE)[0]
    if "recipe" not in title.lower():
        title += " Recipe"
    return title

def truncate_description(value: str, limit: int = 158) -> str:
    value = clean_text(value)
    if len(value) <= limit:
        return value
    shortened = value[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return shortened + "…"

def rss_date(value: str) -> str:
    parsed = datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return format_datetime(parsed)

def recipe_meta_description(recipe) -> str:
    if recipe.get("meta_description"):
        return truncate_description(recipe["meta_description"])
    minutes = int(recipe.get("total_minutes", int(recipe.get("prep_minutes", 0)) + int(recipe.get("cook_minutes", 0))))
    return truncate_description(f"Make {recipe.get('title', 'this recipe')} in {minutes} minutes. {recipe.get('dek', '')}")

def stable_recipe_mix(recipes):
    """Keep browsing varied without changing the order on every page load."""
    return sorted(
        recipes,
        key=lambda recipe: hashlib.sha256(recipe.get("slug", "").encode("utf-8")).hexdigest(),
    )

def href(path: str = "/") -> str:
    if not path.startswith("/"):
        path = "/" + path
    if path == "/":
        return f"{BASE}/" if BASE else "/"
    return f"{BASE}{path}" if BASE else path

def canonical(path: str = "/") -> str:
    if not path.startswith("/"):
        path = "/" + path
    return SITE_URL.rstrip("/") + path

def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)

def write_page(path: str, content: str) -> None:
    if path == "/":
        target = PUBLIC / "index.html"
    elif path == "/404.html":
        target = PUBLIC / "404.html"
    else:
        target = PUBLIC / path.strip("/") / "index.html"
    ensure_dir(target.parent)
    target.write_text(content, encoding="utf-8")

def json_script(data) -> str:
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

def brand() -> str:
    return f'''<a class="brand" href="{href('/')}">
      <span class="brand-name">Dish<em>Gal</em></span>
    </a>'''

def header() -> str:
    return f'''<header class="site-header">
      <div class="wrap header-inner">
        {brand()}
        <nav class="main-nav" aria-label="Primary">
          <a href="{href('/recipes/')}">Recipes</a>
          <a href="{href('/collections/instant-pot/')}">Instant Pot</a>
          <a href="{href('/#browse-recipes')}">Collections</a>
          <a href="{href('/meal-planner/')}">Meal Planner</a>
          <a href="{href('/guides/')}">Kitchen Picks</a>
          <a href="{href('/saved/')}">Saved</a>
        </nav>
        <div class="header-actions">
          <a class="btn btn-sm btn-primary" href="{href('/recipes/')}">Find dinner</a>
          <button class="icon-button menu-button" type="button" data-menu-button aria-expanded="false" aria-label="Open menu">☰</button>
        </div>
      </div>
    </header>'''

def footer() -> str:
    return f'''<footer class="site-footer">
      <div class="wrap">
        <div class="footer-grid">
          <div class="footer-brand">
            {brand()}
            <p>Dinner help for real nights: practical recipes, useful planning tools, and kitchen advice without the performance.</p>
          </div>
          <div class="footer-column"><h3>Cook</h3>
            <a href="{href('/recipes/')}">All recipes</a>
            <a href="{href('/collections/instant-pot/')}">Instant Pot dinners</a>
            <a href="{href('/collections/30-minute/')}">30-minute dinners</a>
            {''.join(f'<a href="{href("/ingredients/" + slug + "/")}">{esc(meta["title"])}</a>' for slug, meta in active_ingredient_hubs()[:3])}
            <a href="{href('/dinner-decider/')}">Dinner Decider</a>
            <a href="{href('/pantry-rescue/')}">Pantry Rescue</a>
          </div>
          <div class="footer-column"><h3>Plan</h3>
            <a href="{href('/meal-planner/')}">5-night planner</a>
            <a href="{href('/saved/')}">Saved recipes</a>
            <a href="{href('/guides/')}">Kitchen picks</a>
            <a href="{href('/newsletter/')}">Newsletter</a>
          </div>
          <div class="footer-column"><h3>DishGal</h3>
            <a href="{href('/about/')}">About</a>
            <a href="{href('/editorial-policy/')}">Editorial policy</a>
            <a href="{href('/affiliate-disclosure/')}">Affiliate disclosure</a>
            <a href="{href('/contact/')}">Contact</a>
          </div>
        </div>
        <div class="footer-bottom">
          <span>© <span data-current-year></span> DishGal.com</span>
          <span><a href="{href('/privacy/')}">Privacy</a> · <a href="{href('/terms/')}">Terms</a></span>
        </div>
      </div>
    </footer>'''

def page(title: str, description: str, path: str, body: str, *, schema=None, noindex=False,
         image=None, page_type="website", published=None, modified=None, needs_recipe_data=False) -> str:
    title_full = title if title.endswith("DishGal") else f"{title} | DishGal"
    desc = clean_text(description)
    schema_html = ""
    if schema is not None:
        schema_html = f'<script type="application/ld+json">{json_script(schema)}</script>'
    adsense = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={esc(ADSENSE_CLIENT)}" crossorigin="anonymous"></script>' if ADSENSE_CLIENT else ""
    cloudflare = (
        '<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
        f'data-cf-beacon=\'{{"token":"{esc(CLOUDFLARE_TOKEN)}"}}\'></script>'
        if CLOUDFLARE_TOKEN else ""
    )
    robots = '<meta name="robots" content="noindex,follow">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'
    social_image = image or f"{SITE_URL}/assets/social-card.png"
    article_meta = ""
    if page_type == "article":
        if published:
            article_meta += f'\n  <meta property="article:published_time" content="{esc(published)}">'
        if modified:
            article_meta += f'\n  <meta property="article:modified_time" content="{esc(modified)}">'
    recipe_data_script = f'<script defer src="{href("/assets/js/recipes.js?v=20261012compactimages1")}"></script>' if needs_recipe_data else ""
    return f'''<!doctype html>
<html lang="en" data-base="{esc(BASE)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{esc(title_full)}</title>
  <meta name="description" content="{esc(desc)}">
  <meta name="theme-color" content="#e94f37">
  {robots}
  <link rel="canonical" href="{esc(canonical(path))}">
  <meta property="og:type" content="{esc(page_type)}">
  <meta property="og:site_name" content="DishGal">
  <meta property="og:title" content="{esc(title_full)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:url" content="{esc(canonical(path))}">
  <meta property="og:image" content="{esc(social_image)}">
  <meta property="og:image:alt" content="{esc(title)}">
  {article_meta}
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title_full)}">
  <meta name="twitter:description" content="{esc(desc)}">
  <meta name="twitter:image" content="{esc(social_image)}">
  <link rel="alternate" type="application/rss+xml" title="DishGal recipes and guides" href="{href('/feed.xml')}">
  <link rel="preconnect" href="https://images.pexels.com" crossorigin>
  <link rel="preconnect" href="https://images.unsplash.com" crossorigin>
  <link rel="stylesheet" href="{href('/assets/css/styles.css')}?v=20260922b">\n  {SHOP_CARD_CSS}
  <link rel="manifest" href="{href('/site.webmanifest')}">
  {adsense}
  {schema_html}
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  {header()}
  <main id="main">{body}</main>
  {footer()}
  <script>window.DISHGAL_BASE={json.dumps(BASE)};</script>
  {recipe_data_script}
  <script defer src="{href('/assets/js/site.js?v=20261231diet1')}"></script>
  {cloudflare}
</body>
</html>'''

def breadcrumbs(items) -> str:
    parts = [f'<a href="{href("/")}">Home</a>']
    for label, path in items:
        if path:
            parts.append(f'<span><a href="{href(path)}">{esc(label)}</a></span>')
        else:
            parts.append(f'<span>{esc(label)}</span>')
    return f'<nav class="breadcrumbs" aria-label="Breadcrumb">{"".join(parts)}</nav>'

def breadcrumb_schema(items) -> dict:
    entries = [("Home", "/")] + [(label, path) for label, path in items]
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": position,
                "name": label,
                **({"item": canonical(path)} if path else {}),
            }
            for position, (label, path) in enumerate(entries, start=1)
        ],
    }

def recipe_card(recipe) -> str:
    minutes = int(recipe.get("total_minutes", int(recipe.get("prep_minutes", 0)) + int(recipe.get("cook_minutes", 0))))
    tags = " ".join(recipe.get("tags", []))
    proteins = " ".join(recipe_proteins(recipe))
    search = recipe_search_text(recipe)
    return f'''<article class="recipe-card" data-recipe-card data-search="{esc(search)}" data-tags="{esc(tags)}" data-proteins="{esc(proteins)}" data-collection="{esc(recipe.get('collection',''))}" data-minutes="{minutes}">
      <button class="icon-button recipe-card-save" data-save-recipe="{esc(recipe['slug'])}" aria-label="Save recipe">♡</button>
      <a class="recipe-card-media" href="{href('/recipes/' + recipe['slug'] + '/')}">
        <img src="{esc(recipe.get('image',''))}" alt="{esc(recipe.get('image_alt', recipe.get('title','Recipe')))}" loading="lazy" decoding="async" width="800" height="600">
        <span class="recipe-card-badge">{minutes} min</span>
      </a>
      <div class="recipe-card-body">
        <h3><a href="{href('/recipes/' + recipe['slug'] + '/')}">{esc(recipe.get('title','Recipe'))}</a></h3>
        <p>{esc(recipe.get('dek',''))}</p>
        <div class="recipe-card-meta"><span>⏱ {minutes} min</span><span>{esc(recipe.get('cost_per_serving',''))}/serving</span></div>
      </div>
    </article>'''

def article_card(article) -> str:
    return f'''<article class="article-card">
      <img src="{esc(article.get('image',''))}" alt="{esc(article.get('image_alt', article.get('title','Guide')))}" loading="lazy" decoding="async" width="800" height="500">
      <div class="article-card-body">
        <small>{esc(article.get('category','Guide'))}</small>
        <h3><a href="{href('/guides/' + article['slug'] + '/')}">{esc(article.get('title','Guide'))}</a></h3>
        <p>{esc(article.get('dek',''))}</p>
        <a class="read-link" href="{href('/guides/' + article['slug'] + '/')}">See the guide →</a>
      </div>
    </article>'''

SHOP_IMAGES = {
    "6 quart electric pressure cooker": ("https://upload.wikimedia.org/wikipedia/commons/3/31/Instant_Pot_DUO60_pressure_cooker.jpg", "Stainless six-quart electric pressure cooker with a locking lid and digital controls"),
    "enameled cooking pot with lid": ("https://images.pexels.com/photos/20430669/pexels-photo-20430669.jpeg?auto=compress&dpr=1&h=750&w=1260", "Red enameled cooking pot with a fitted lid and two side handles"),
    "enameled dutch oven 6 quart": ("https://images.pexels.com/photos/20430669/pexels-photo-20430669.jpeg?auto=compress&dpr=1&h=750&w=1260", "Red enameled Dutch oven on a kitchen work surface"),
    "immersion blender stainless steel": ("https://images.pexels.com/photos/6605163/pexels-photo-6605163.jpeg?auto=compress&dpr=1&h=750&w=1260", "Chef using an immersion blender in a tall mixing cup"),
    "digital probe meat thermometer": ("https://images.unsplash.com/photo-1622001545761-9bd12a4b465b?auto=format&fit=crop&w=900&q=80", "Two digital probe cooking thermometers beside prepared ingredients"),
    "stainless steel pasta pot colander": ("https://images.pexels.com/photos/5907595/pexels-photo-5907595.jpeg?auto=compress&dpr=1&h=750&w=1260", "Pasta draining through a stainless-steel colander"),
    "stainless steel mesh colander strainer": ("https://images.pexels.com/photos/5907595/pexels-photo-5907595.jpeg?auto=compress&dpr=1&h=750&w=1260", "Pasta being lifted from a stainless-steel mesh colander"),
    "microplane zester grater stainless": ("https://images.pexels.com/photos/6287524/pexels-photo-6287524.jpeg?auto=compress&dpr=1&h=750&w=1260", "Cheese being grated on a stainless-steel grater"),
    "stainless steel kitchen tongs silicone tip": ("https://images.pexels.com/photos/11968836/pexels-photo-11968836.jpeg?auto=compress&dpr=1&h=750&w=1260", "Kitchen tongs turning food over a grill"),
    "long stainless steel kitchen tongs": ("https://images.pexels.com/photos/11968836/pexels-photo-11968836.jpeg?auto=compress&dpr=1&h=750&w=1260", "Long stainless-steel kitchen tongs turning food over a grill"),
    "heavy gauge aluminum half sheet pan": ("https://images.pexels.com/photos/13156063/pexels-photo-13156063.jpeg?auto=compress&dpr=1&h=750&w=1260", "Rimmed metal baking sheet lined with parchment"),
    "9 by 13 baking dish casserole": ("https://images.pexels.com/photos/19145679/pexels-photo-19145679/free-photo-of-meal-in-glass-box.jpeg?auto=compress&dpr=1&h=750&w=1260", "Rectangular glass baking dish filled with a browned eggplant casserole"),
    "oven safe baking dish": ("https://images.unsplash.com/photo-1533777324565-a040eb52facd?auto=format&fit=crop&w=900&q=80", "Oven-safe rectangular baking dish holding a finished baked meal"),
    "silicone oven mitts heat resistant": ("https://images.unsplash.com/photo-1743684456567-a3d32dbf702e?auto=format&fit=crop&w=900&q=80", "Two heat-safe oven mitts hanging above kitchen pots and pans"),
    "heat resistant oven mitts": ("https://images.unsplash.com/photo-1743684456567-a3d32dbf702e?auto=format&fit=crop&w=900&q=80", "Two heat-resistant oven mitts hanging above kitchen pots and pans"),
    "rice cooker family stainless inner pot": ("https://images.unsplash.com/photo-1599182345361-9542815e73f6?auto=format&fit=crop&w=900&h=600&q=80", "Round countertop rice cooker with a metal lid and removable inner pot"),
    "glass meal prep containers locking lids": ("https://images.pexels.com/photos/30635719/pexels-photo-30635719.jpeg?auto=compress&dpr=1&h=750&w=1260", "Prepared meals arranged in clear lidded containers"),
    "digital kitchen scale grams ounces": ("https://images.pexels.com/photos/5622193/pexels-photo-5622193.jpeg", "Bowl of vegetables resting on a digital kitchen scale"),
    "12 inch cast iron skillet": ("https://images.unsplash.com/photo-1569810912653-c0e8d1184623?auto=format&fit=crop&w=900&q=80", "Cast-iron skillet with a finished baked pasta"),
    "cast iron skillet": ("https://images.unsplash.com/photo-1569810912653-c0e8d1184623?auto=format&fit=crop&w=900&q=80", "Cast-iron skillet with a finished baked pasta"),
    "silicone fish spatula turner": ("https://images.unsplash.com/photo-1673155225557-bee5d2540158?auto=format&fit=crop&w=900&q=80", "Flexible kitchen spatula being used during cooking"),
    "stainless steel mixing bowls nesting": ("https://images.pexels.com/photos/31109993/pexels-photo-31109993.jpeg?auto=compress&dpr=1&h=750&w=1260", "Stainless-steel mixing bowl and matching strainer bowl"),
    "stainless steel bowl colander set": ("https://images.pexels.com/photos/31109993/pexels-photo-31109993.jpeg?auto=compress&dpr=1&h=750&w=1260", "Stainless-steel bowl and matching colander set"),
    "stainless steel measuring scoops set": ("https://images.unsplash.com/photo-1781082580025-407abed1d50f?auto=format&fit=crop&w=900&h=600&crop=entropy&q=80", "Stainless-steel measuring scoops arranged on a work surface"),
    "8 inch chef knife kitchen": ("https://images.unsplash.com/photo-1711065060638-675df8e8c358?auto=format&fit=crop&w=900&q=80", "Chef's knife resting on a wooden cutting board"),
    "chef knife kitchen": ("https://images.unsplash.com/photo-1711065060638-675df8e8c358?auto=format&fit=crop&w=900&q=80", "Chef's knife resting on a wooden cutting board"),
    "large nonslip cutting board": ("https://images.unsplash.com/photo-1635321593217-40050ad13c74?auto=format&fit=crop&w=900&q=80", "Large cutting board with a chef's knife and vegetables"),
    "family size air fryer wide basket": ("https://images.pexels.com/photos/29461935/pexels-photo-29461935.jpeg?auto=compress&dpr=1&h=750&w=1260", "Countertop air fryer in a home kitchen"),
    "heavy gauge aluminum half sheet pan wire rack": ("https://images.pexels.com/photos/7059458/pexels-photo-7059458.jpeg?auto=compress&dpr=1&h=750&w=1260", "Rimmed sheet pan holding roasted potatoes and asparagus"),
    "glass meal prep containers locking lids stackable": ("https://images.pexels.com/photos/30635719/pexels-photo-30635719.jpeg?auto=compress&dpr=1&h=750&w=1260", "Stackable clear meal-prep containers filled with food"),
}

DEFAULT_SHOP_IMAGE = (
    "https://images.unsplash.com/photo-1635321593217-40050ad13c74?auto=format&fit=crop&w=900&q=80",
    "Useful kitchen tools arranged on a food-prep surface",
)

SHOP_IMAGE_RULES = [
    (("cut-resistant", "cut resistant"), ("https://images.pexels.com/photos/8093920/pexels-photo-8093920.jpeg?auto=compress&dpr=1&h=750&w=1260", "Gloved hands using kitchen knives on a cutting board")),
    (("immersion blender",), ("https://images.pexels.com/photos/6605163/pexels-photo-6605163.jpeg?auto=compress&dpr=1&h=750&w=1260", "Chef using an immersion blender in a tall mixing cup")),
    (("baking dish", "casserole dish", "baking pan"), ("https://images.unsplash.com/photo-1533777324565-a040eb52facd?auto=format&fit=crop&w=900&q=80", "Oven-safe baking dishes holding finished food")),
    (("sheet pan",), ("https://images.pexels.com/photos/7059458/pexels-photo-7059458.jpeg?auto=compress&dpr=1&h=750&w=1260", "Rimmed sheet pan holding roasted vegetables")),
    (("pantry",), ("https://images.pexels.com/photos/8580727/pexels-photo-8580727.jpeg?auto=compress&dpr=1&h=750&w=1260", "Clear pantry jars arranged on shelves")),
    (("handle cover", "scraper"), ("https://images.unsplash.com/photo-1569810912653-c0e8d1184623?auto=format&fit=crop&w=900&q=80", "Cast-iron cookware ready for a family meal")),
    (("lid knob",), ("https://images.pexels.com/photos/20430669/pexels-photo-20430669.jpeg?auto=compress&dpr=1&h=750&w=1260", "Enameled Dutch oven with a fitted lid knob")),
    (("mandoline",), ("https://images.pexels.com/photos/11369848/pexels-photo-11369848.jpeg?auto=compress&dpr=1&h=750&w=1260", "Mandoline slicer beside onions and cabbage")),
    (("tongs",), ("https://images.pexels.com/photos/11968836/pexels-photo-11968836.jpeg?auto=compress&dpr=1&h=750&w=1260", "Kitchen tongs turning food over a grill")),
    (("utensil", "measuring spoon", "measuring cup"), ("https://images.pexels.com/photos/38848778/pexels-photo-38848778.jpeg?auto=compress&dpr=1&h=750&w=1260", "Assorted measuring tools and kitchen utensils")),
    (("knife", "cutting board", "spatula"), ("https://images.unsplash.com/photo-1635321593217-40050ad13c74?auto=format&fit=crop&w=900&q=80", "Kitchen prep tools on a cutting board")),
    (("cookware set", "pot set", "pans set", "saucepan", "saute pan", "sauté pan"), ("https://images.unsplash.com/photo-1556911220-e15b29be8c8f?auto=format&fit=crop&w=900&q=80", "Pots and pans in use in a home kitchen")),
    (("skillet", "dutch oven", "cookware"), ("https://images.unsplash.com/photo-1569810912653-c0e8d1184623?auto=format&fit=crop&w=900&q=80", "Sturdy cookware ready for a family meal")),
    (("food processor",), ("https://images.pexels.com/photos/5847235/pexels-photo-5847235.jpeg?auto=compress&dpr=1&h=750&w=1260", "Food processor bowl with ingredients around the center blade")),
    (("stand mixer",), ("https://images.pexels.com/photos/1450907/pexels-photo-1450907.jpeg?auto=compress&dpr=1&h=750&w=1260", "Stand mixer with a stainless-steel bowl")),
    (("blender",), ("https://images.pexels.com/photos/6802635/pexels-photo-6802635.jpeg?auto=compress&dpr=1&h=750&w=1260", "Countertop blender mixing ingredients")),
    (("mixing bowl",), ("https://images.unsplash.com/photo-1540660290370-8aa90e451e8a?auto=format&fit=crop&w=900&q=80", "Mixing bowl and ingredients on a kitchen counter")),
    (("rice cooker",), ("https://images.pexels.com/photos/11770362/pexels-photo-11770362.jpeg?auto=compress&dpr=1&h=750&w=1260", "Countertop rice cooker in a home kitchen")),
    (("slow cooker",), ("https://upload.wikimedia.org/wikipedia/commons/6/65/6_quart_Crock_Pot_slow_cooker.jpg", "Six-quart oval slow cooker with its glass lid closed")),
    (("air fryer", "toaster oven"), ("https://images.pexels.com/photos/29461935/pexels-photo-29461935.jpeg?auto=compress&dpr=1&h=750&w=1260", "Countertop air fryer and toaster oven")),
    (("thermometer",), ("https://images.unsplash.com/photo-1622001545761-9bd12a4b465b?auto=format&fit=crop&w=900&q=80", "Two digital probe cooking thermometers beside prepared ingredients")),
    (("scale",), ("https://images.pexels.com/photos/5622193/pexels-photo-5622193.jpeg", "Bowl resting on a digital kitchen scale")),
    (("refrigerator",), ("https://images.pexels.com/photos/5418583/pexels-photo-5418583.jpeg?auto=compress&dpr=1&h=750&w=1260", "Food and containers organized on refrigerator shelves")),
    (("container", "storage", "labels"), ("https://images.pexels.com/photos/30635719/pexels-photo-30635719.jpeg?auto=compress&dpr=1&h=750&w=1260", "Organized food in clear storage containers")),
    (("colander", "strainer", "pasta"), ("https://images.pexels.com/photos/5907595/pexels-photo-5907595.jpeg?auto=compress&dpr=1&h=750&w=1260", "Pasta draining through a stainless-steel colander")),
    (("grater", "microplane"), ("https://images.pexels.com/photos/6287524/pexels-photo-6287524.jpeg?auto=compress&dpr=1&h=750&w=1260", "Cheese being grated on a stainless-steel grater")),
]

def shop_image(query: str):
    normalized = clean_text(query).lower()
    if normalized in SHOP_IMAGES:
        return SHOP_IMAGES[normalized]
    for terms, image in SHOP_IMAGE_RULES:
        if any(term in normalized for term in terms):
            return image
    return DEFAULT_SHOP_IMAGE

def amazon_link(query: str, label: str, note: str = "") -> str:
    """Render a compliant text-first Amazon category card.

    DishGal intentionally does not attach editorial/stock photography to an
    Amazon shopping link. A product image belongs on a commercial card only
    when the exact linked product/category image has been independently
    verified through an approved Amazon mechanism. Until that verification is
    available, the text-first card is more accurate than a decorative photo
    that could imply the wrong product.
    """
    url = f"https://www.amazon.com/s?k={quote_plus(query)}&amp;tag={quote_plus(AMAZON_TAG)}"
    return f"""<a class="shop-card shop-card--text-only" href="{url}" target="_blank" rel="sponsored nofollow noopener noreferrer" data-commercial-link="true" data-affiliate-active="true" data-affiliate-network="amazon" data-affiliate-tag="{esc(AMAZON_TAG)}">
      <span class="shop-card-copy"><small>Compare on Amazon</small><strong>{esc(label)}</strong>{f'<span>{esc(note)}</span>' if note else ''}<b>See current options →</b></span>
    </a>"""

def recipe_guide_link(recipe) -> str:
    if recipe.get("slug", "") == "passover-chicken-matzo-ball-soup-carrots-celery":
        return f'''<div class="recipe-panel"><p class="eyebrow">Safety guide</p><h2>Check broth chicken safely without guessing</h2><p>Use the instant-read thermometer guide's side-entry method and two-piece verification before handling or reserving the chicken used to build the broth.</p><a class="btn btn-outline" href="{href('/guides/instant-read-thermometer-guide/')}">Instant-read thermometer guide</a></div>'''
    if recipe.get("slug", "") == "taiwanese-three-cup-chicken-thai-basil-ginger-garlic":
        return f'''<div class="recipe-panel"><p class="eyebrow">Technique guide</p><h2>Check small chicken pieces accurately</h2><p>Use the instant-read thermometer guide's side-entry method, two-piece verification and hot-sauce cautions while the braising liquid reduces.</p><a class="btn btn-outline" href="{href('/guides/instant-read-thermometer-guide/')}">Instant-read thermometer guide</a></div>'''
    links = {
        "welsh-buck-rarebit-fried-egg-mustard-cabbage-slaw": (
            "Grate the cheese coarsely for a smooth rarebit",
            "Use the box-grater guide to choose the coarse face, keep compact cheese blocks stable and avoid fine shreds that clump before melting into the ale base.",
        ),
        "pakistani-chapli-kebab-tomato-green-chile-anardana": (
            "Why coarse onion shreds hold together better",
            "Use the box-grater guide to compare a drainable coarse onion shred with wet fine-rasp paste, then apply its safe stopping and cleaning rules before mixing the kebabs.",
        ),
        "north-indian-gajar-ka-halwa-cardamom-cashews": (
            "Why a box grater beats a fine rasp here",
            "This tool guide compares the exact coarse carrot cut used in this halwa with fine zesting, aromatics and cheese jobs.",
        ),
        "ukrainian-meat-filled-deruny-sour-cream": (
            "Choose the right grater for potato structure",
            "Compare box-grater and fine-rasp results, safe stopping points and cleaning before your next batch of deruny.",
        ),
        "crispy-swiss-rosti-potato-cake-butter-parsley": (
            "Why the large holes matter for rösti",
            "Compare coarse box-grater strands with fine-rasp results, then use the guide’s safe stopping and cleaning rules before frying this Swiss potato cake.",
        ),
        "romanian-mamaliga-sour-cream-brined-cheese": (
            "Grate brined cheese without compacting it",
            "Use the box-grater guide to choose the coarse face, keep a slippery cheese block stable and clean the grater promptly after topping the hot mămăligă.",
        ),
        "turkish-menemen-tomatoes-green-peppers-white-cheese": (
            "Grate ripe tomatoes without peeling",
            "Use the box-grater guide to choose the coarse face, steady a juicy tomato safely and stop at the skin before building the menemen base.",
        ),
    }
    item = links.get(recipe.get("slug", ""))
    if not item:
        return ""
    heading, copy = item
    return f'''<div class="recipe-panel"><p class="eyebrow">Technique guide</p><h2>{esc(heading)}</h2><p>{esc(copy)}</p><a class="btn btn-outline" href="{href('/guides/box-grater-vs-microplane-guide/')}">Box grater vs. Microplane guide</a></div>'''

def recipe_shop(recipe) -> str:
    haystack = " ".join([
        recipe.get("title", ""), recipe.get("dek", ""), recipe.get("collection", ""),
        " ".join(recipe.get("tags", [])), " ".join(recipe.get("ingredients", [])),
    ]).lower()
    if recipe.get("slug") == "quick-hoppin-john-black-eyed-peas-smoked-ham-rice":
        products = [
            ("3 quart stainless steel heavy bottom saucepan", "Heavy 3- to 4-quart saucepan", "Use a broad base to brown the smoked ham and enough room to simmer the peas without crowding."),
            ("2 quart stainless steel saucepan tight fitting lid", "2-quart saucepan with a tight lid", "A snug lid holds steam so the rice cooks evenly and stays fluffy."),
            ("stainless steel fine mesh strainer rice 6 inch", "Fine-mesh strainer", "Rinse the long-grain rice without losing grains through a wide colander."),
        ]
    elif recipe.get("slug") == "norwegian-krumkake-crisp-cardamom-wafer-cones":
        products = [
            ("Norwegian krumkake iron cone roller", "Krumkake iron", "Choose shallow patterned plates made to press a thin wafer. A deep waffle iron won’t make the same shell."),
            ("wooden Norwegian krumkake cone roller", "Wooden krumkake cone roller", "A handled cone helps roll the hot wafer quickly; check if one already comes with your iron."),
        ]
    elif recipe.get("slug") == "romanian-salata-de-vinete-roasted-eggplant-spread":
        products = [
            ("13 by 18 rimmed aluminum half sheet pan", "Rimmed half-sheet pan", "Roast both eggplants with room to turn them and a rim to catch their juices."),
            ("stainless steel fine mesh strainer 8 inch kitchen", "8-inch fine-mesh strainer", "Drain both eggplants in one layer over a bowl before adding oil."),
            ("12 inch stainless steel kitchen tongs silicone tips high heat", "Long heat-safe kitchen tongs", "Turn the hot eggplants and hold them steady while you open the skins."),
        ]
    elif recipe.get("slug") == "greek-shrimp-saganaki-tomatoes-feta-flatbread":
        products = [
            ("12 inch stainless steel skillet with lid", "12-inch stainless-steel skillet with lid", "Reduce the tomatoes uncovered, then cover to cook the shrimp in one layer and soften the feta."),
            ("stainless steel seafood kitchen shears shrimp shells", "Kitchen shears for shrimp shells", "Slit the shell just far enough to remove the vein while leaving the shrimp intact."),
            ("thin tip digital instant read kitchen thermometer", "Thin-tip instant-read thermometer", "Check the flesh through the back slit without pushing the probe through the other side."),
        ]
    elif recipe.get("slug") == "ghanaian-kelewele-ginger-chile-fried-plantains":
        products = [
            ("10 inch heavy cast iron skillet", "Heavy 10-inch skillet", "Use a heavy pan to hold the shallow oil at an even temperature between batches."),
            ("stainless steel slotted turner spatula frying", "Slotted turner", "Turn the pieces and lift them out while letting oil drain back into the skillet."),
            ("stainless steel wire rack for rimmed quarter sheet baking pan", "Small wire cooling rack", "Drain the fried plantains in a single layer so their browned edges don’t steam."),
        ]
    elif recipe.get("slug") == "stovetop-japanese-purin-caramel-custard":
        products = [
            ("5 ounce heat safe porcelain custard cups ramekins set", "5- to 6-ounce heatproof custard cups", "Choose tapered cups if you want each pudding to release neatly onto a saucer."),
            ("small stainless steel fine mesh strainer kitchen", "Fine-mesh strainer", "Strain out egg strands before filling the molds for a smoother custard."),
            ("thin tip instant read digital kitchen food thermometer", "Thin-tip instant-read thermometer", "Check the custard center without relying on a surface jiggle alone."),
        ]
    elif recipe.get("slug") == "mexican-molletes-refried-pinto-beans-melted-cheese":
        products = [
            ("heavy rimmed aluminum half sheet broiler safe baking pan", "Broiler-safe rimmed sheet pan", "Toast and finish all eight halves on one pan; check the manufacturer's broiler rating before using high heat."),
            ("10 inch heavy stainless steel skillet", "10-inch skillet", "The beans simmer and reduce in a single layer so you can judge when the paste is ready to spread."),
            ("stainless steel potato masher wire hand kitchen", "Hand potato masher", "Crush the warm pinto beans in the skillet while leaving a few small pieces for texture."),
        ]
    elif recipe.get("slug") == "french-duchess-potatoes-crisp-piped-rosettes":
        products = [
            ("stainless steel potato ricer kitchen", "Stainless-steel potato ricer", "Press the hot potatoes through once for smooth mash that won't clog the piping tip."),
            ("large open star piping tip and piping bags set", "Piping bags with a large open star tip", "Use a tip with an opening about half an inch wide to make deep ridges that brown in the oven."),
            ("rimmed half sheet baking pan 18 by 13", "Rimmed half-sheet pan", "A flat 18-by-13-inch pan gives the rosettes room to brown without touching."),
        ]
    elif recipe.get("slug") == "polish-barszcz-czerwony-mushroom-uszka":
        products = [
            ("5 quart stainless steel soup pot with lid", "5-quart soup pot", "Use it for a gentle beet simmer, then wash it and boil the uszka separately so flour does not cloud the broth."),
            ("stainless steel fine mesh kitchen strainer", "Fine-mesh kitchen strainer", "Catch the beet slices and whole spices without pressing them into the broth."),
            ("smooth wooden rolling pin for dough", "Smooth wooden rolling pin", "Roll the rested dough evenly so the doubled edges of the little dumplings cook through before the centers soften."),
        ]
    elif "sua gai" in haystack and ("shredded chicken" in haystack or "lao" in haystack):
        products = [
            ("4 quart stainless steel saucepan with lid heavy bottom", "Heavy 4-quart saucepan", "One measured pot poaches both chicken cuts gently, then boils the reserved broth dressing after a thorough wash so the warm salad stays streamlined."),
            ("granite mortar and pestle 2 cup", "Medium granite mortar and pestle", "A rough, stable bowl turns cooled toasted rice into coarse khao khua and the blistered shallots, garlic and chile into the recipe's aromatic paste."),
            ("thin probe instant read poultry thermometer", "Thin-probe instant-read thermometer", "A narrow probe enters a breast and a thigh from the side to verify 165°F without cutting away the juices needed for clean shreds."),
        ]
    elif "misir wot" in haystack and "gomen besiga" in haystack:
        products = [
            ("6 quart enameled cast iron dutch oven", "Heavy 5- to 6-quart Dutch oven", "A broad heavy base browns lamb in uncrowded batches, holds the bulky collards and maintains the quiet covered braise needed for tender shoulder."),
            ("4 quart stainless steel saucepan heavy bottom lid", "Heavy 3- to 4-quart saucepan with lid", "A thick base and close lid steady the red-lentil simmer while leaving enough room to stir the bottom frequently as the misir wot thickens."),
            ("8 inch fine mesh strainer stainless steel", "Eight-inch fine-mesh strainer", "A fine screen rinses split red lentils without losing them and drains their surface water before they enter the measured cooking liquid."),
        ]
    elif ("feteer meshaltet" in haystack or "fateer meshaltet" in haystack) and "egyptian" in haystack:
        products = [
            ("extra large silicone pastry mat non slip", "Extra-large silicone pastry mat", "A broad non-slip surface gives each rested dough ball room to stretch into a translucent sheet while keeping ghee contained and the counter easier to clean."),
            ("wide flexible stainless steel bench scraper dough", "Wide flexible bench scraper", "A thin broad edge lifts the folded packet cleanly from the work surface without puncturing the delicate laminated sheets."),
            ("14 inch heavy aluminum pizza pan solid", "Heavy 14-inch aluminum pizza pan", "A rigid conductive round supports the twelve-inch pastry and transfers high oven heat quickly for a browned base and fully set center."),
        ]
    elif ("matzo ball soup" in haystack or "matzah ball soup" in haystack) and "chicken" in haystack:
        products = [
            ("8 quart stainless steel stockpot heavy bottom lid", "Heavy 8-quart stockpot with lid", "A tall heavy pot holds the chicken and twelve cups of water with enough headroom for slow heating, skimming and a quiet broth-building simmer."),
            ("fine mesh skimmer shallow soup broth", "Fine-mesh broth skimmer", "A shallow fine screen lifts coagulated protein from the surface during the first simmer without removing useful broth or disturbing the chicken."),
            ("medium cookie scoop 1 tablespoon", "One-tablespoon cookie scoop", "A consistent scoop portions eighteen similar matzo balls so their centers finish together during the covered thirty-minute simmer."),
        ]
    elif ("buck rarebit" in haystack or "welsh rarebit" in haystack) and "fried egg" in haystack:
        products = [
            ("stainless steel box grater coarse cheese", "Sturdy four-sided box grater", "The coarse face makes loose cheddar and Caerphilly shreds that melt evenly into the warm ale base without compacting."),
            ("2 quart stainless steel saucepan heavy bottom", "Heavy 2-quart stainless saucepan", "A small heavy pan gives the flour-and-ale base enough depth for steady whisking and limits hot spots while the cheese melts off heat."),
            ("rimmed broiler safe sheet pan heavy gauge", "Rimmed broiler-safe sheet pan", "A rigid rimmed pan holds all four thick toasts level and contains any cheese drips while the rarebit bubbles six inches below the broiler."),
        ]
    elif "rice and peas" in haystack and "jamaican" in haystack:
        products = [
            ("3 quart heavy saucepan tight fitting lid", "Heavy 3- to 4-quart saucepan with a tight lid", "A heavy base limits scorching while the close lid traps the steam needed to cook the coconut rice evenly without stirring."),
            ("fine mesh rice strainer 8 inch", "Fine-mesh rice strainer", "A fine screen lets you rinse away loose starch and drain the long-grain rice for the measured 10 minutes without losing grains."),
            ("heat resistant silicone rice paddle", "Heat-resistant silicone rice paddle", "A broad flexible paddle lifts the rested rice from bottom to top without scratching the pot or crushing the kidney beans."),
        ]
    elif "three-cup chicken" in haystack and ("taiwanese" in haystack or "san bei ji" in haystack):
        products = [
            ("5 quart wide stainless steel saute pan with lid", "Wide 4- to 5-quart braiser or sauté pan", "A broad base browns thigh pieces in two quick batches, then exposes enough liquid for a controlled reduction to the visible spoonable sauce."),
            ("thin probe instant read chicken thermometer", "Thin-probe instant-read thermometer", "A narrow probe can enter the largest pieces from the side and confirm 165°F in two centers without reading the hot sauce or pan."),
            ("12 inch stainless steel locking kitchen tongs", "Long locking tongs", "Tongs turn chicken pieces through the shallow sauce without putting hands near bubbling soy, rice wine and sugar."),
        ]
    elif "chapli kebab" in haystack and ("ground beef" in haystack or "pakistani" in haystack):
        products = [
            ("12 inch cast iron skillet with lid", "12-inch cast-iron skillet or rimmed tawa", "A broad heavy surface holds two or three wide patties at a steady shallow-frying temperature while the craggy edges brown."),
            ("wide slotted metal spatula fish turner", "Wide slotted metal spatula", "A thin, broad edge slides under the fragile five-inch patties only after the first crust has set, then drains excess oil during transfer."),
            ("thin probe instant read meat thermometer", "Thin-probe instant-read thermometer", "A narrow probe can enter the shallow patty from the side and confirm the USDA-aligned 160°F ground-beef center without tearing it."),
        ]
    elif "japanese anpan" in haystack and ("red bean" in haystack or "anko" in haystack):
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Equal 72- to 73-gram dough portions and 40-gram anko centers keep every bun balanced and help the wrappers bake at the same rate."),
            ("stand mixer dough hook 5 quart", "Stand mixer with dough hook", "Steady kneading develops the elastic windowpane needed to stretch the enriched dough around a firm red-bean center without tearing."),
            ("half sheet pan heavy aluminum", "Rimmed half-sheet pan", "A rigid full-size pan holds all eight buns with the two-inch spacing needed for even proofing, browning and airflow."),
        ]
    elif "menemen" in haystack and ("green peppers" in haystack or "white cheese" in haystack):
        products = [
            ("12 inch nonstick skillet with lid oven safe", "Wide 10- to 12-inch skillet with lid", "A broad cooking surface reduces grated tomato quickly, while the lid warms the cheese for one minute without drying the soft egg curds."),
            ("heat resistant silicone spatula flexible", "Heat-resistant silicone spatula", "A flexible edge draws slow folds through the egg and tomato without scraping the skillet or breaking the curds into dry fragments."),
            ("stainless steel box grater nonslip coarse holes", "Nonslip box grater", "The large holes turn ripe tomato into skin-free pulp for the saucy base; a stable nonslip foot matters when the fruit becomes slippery."),
        ]
    elif ("mămăligă" in haystack or "mamaliga" in haystack) and ("sour cream" in haystack or "brined cheese" in haystack):
        products = [
            ("5 quart heavy bottom stainless steel saucepan with lid", "Heavy-bottomed 4- to 5-quart saucepan", "A broad, sturdy base spreads low heat evenly while the cornmeal hydrates and leaves enough headroom for safe stirring when the thick mixture bubbles."),
            ("stainless steel balloon whisk heat resistant handle", "Heat-resistant balloon whisk", "A comfortable whisk keeps the first stream of cornmeal moving through the hot water before the starch can set into dry lumps."),
            ("stainless steel box grater nonslip coarse holes", "Nonslip box grater", "The coarse face makes soft snowy shreds of chilled telemea or block feta that match the licensed photograph without compressing the cheese."),
        ]
    elif "skolebrød" in haystack or "skolebrod" in haystack or "norwegian school buns" in haystack:
        products = [
            ("5 quart stand mixer dough hook", "5-quart stand mixer with dough hook", "The dough hook develops the enriched cardamom dough through the recipe's long knead while leaving both hands free to add softened butter gradually."),
            ("digital kitchen scale 1 gram baking", "Digital kitchen scale", "Gram measurements keep the flour and custard precise, then divide the dough into twelve equal 105- to 110-gram buns for even proofing and baking."),
            ("half sheet pan wire cooling rack set", "Half-sheet pans with cooling racks", "Two rimmed pans give the large buns proper spacing, while wire racks cool the custard-filled centers before the icing and coconut are applied."),
        ]
    elif "fasolada" in haystack and ("white bean" in haystack or "cannellini" in haystack):
        products = [
            ("5 quart enameled cast iron dutch oven with lid", "5- to 6-quart Dutch oven", "A heavy pot keeps the tomato-bean soup at a steady gentle simmer and leaves enough room to stir without crushing the beans."),
            ("fine mesh stainless steel strainer 8 inch", "Fine-mesh bean strainer", "A fine mesh rinses canned beans thoroughly while keeping the small white beans from slipping through larger colander holes."),
            ("stainless steel soup ladle 6 ounce", "Deep soup ladle", "A deep bowl portions broth, beans and vegetables together so each serving keeps the intended balance."),
        ]
    elif "moqueca" in haystack and ("shrimp" in haystack or "seafood" in haystack):
        products = [
            ("12 inch enameled cast iron braiser with lid", "Wide 12-inch braiser", "A broad cooking surface keeps the fish in one layer while a snug lid supports the recipe’s gentle, even simmer."),
            ("thin probe digital instant read food thermometer", "Thin-probe instant-read thermometer", "A narrow probe checks the thickest fish piece for 145°F without breaking apart the layered seafood."),
            ("wide silicone fish spatula slotted", "Wide fish turner", "A broad flexible edge lifts tender fish pieces from the coconut broth with less shredding at serving time."),
        ]
    elif "swiss rösti" in haystack or "swiss rosti" in haystack or "raw potato rösti" in haystack:
        products = [
            ("stainless steel box grater nonslip large holes", "Sturdy nonslip box grater", "Large holes make the long potato strands that bind into a crisp cake; a grippy base keeps the tool stable through two pounds of potatoes."),
            ("10 inch cast iron skillet pre seasoned", "10-inch cast-iron skillet", "Steady heat browns one broad 9-inch rösti evenly while the sloped working area still leaves room to loosen the edge before flipping."),
            ("wide thin flexible stainless steel turner spatula", "Wide thin turner", "A broad, low-profile blade checks whether the first crust has released and supports the cake as it slides onto the flip plate."),
        ]
    elif "tortang talong" in haystack or "eggplant omelet" in haystack:
        products = [
            ("10 inch nonstick frying pan skillet", "10-inch nonstick skillet", "One flattened eggplant fits without crowding, and the slick surface releases its delicate egg coating for a clean plate-assisted flip."),
            ("extra wide flexible silicone turner spatula", "Extra-wide flexible turner", "Full-width support protects the soft eggplant fan and intact stem when the first golden side leaves the pan."),
            ("12 inch stainless steel locking kitchen tongs", "Long locking tongs", "Turn blackening eggplants beneath the broiler while keeping hands away from the high heat and the softened flesh intact."),
        ]
    elif "reina pepiada" in haystack or "masarepa" in haystack and "chicken" in haystack:
        products = [
            ("12 inch cast iron griddle skillet", "Heavy 12-inch griddle or skillet", "A broad, heat-steady surface fits three thick arepas without crowding and creates the distinct golden-brown griddle marks shown in the finished dish."),
            ("thin probe digital instant read food thermometer", "Thin-probe instant-read thermometer", "Verify the poached chicken reaches 165°F at its thickest point without guessing from color or cutting away moisture."),
            ("wide slotted stainless steel turner spatula", "Wide slotted turner", "A broad, thin edge supports each soft disk during the first flip so the sealed rim and future filling pocket stay intact."),
        ]
    elif "gajar ka halwa" in haystack or "carrot halwa" in haystack and "cardamom" in haystack:
        products = [
            ("stainless steel box grater nonslip large holes", "Sturdy nonslip box grater", "Large holes create the visible carrot strands this halwa needs; a grippy base keeps the tool stable while you work through two pounds."),
            ("5 quart wide stainless steel saute pan with lid", "Wide heavy sauté pan", "A broad 5-quart pan speeds milk evaporation and gives a spatula room to sweep the corners before milk solids scorch."),
            ("heat resistant silicone spatula long handle", "Heatproof silicone spatula", "A flexible edge scrapes concentrated milk solids from the base and lets you test the two-second track without scratching the pan."),
        ]
    elif "albanian tavë kosi" in haystack or "albanian tave kosi" in haystack or "yogurt custard" in haystack and "bone-in lamb" in haystack:
        products = [
            ("3 quart oval ceramic casserole baking dish", "3-quart oval ceramic baker", "The low oval shape keeps the yogurt custard shallow enough to brown while leaving the bone-in lamb exposed like the photographed dish."),
            ("12 inch stainless steel skillet oven safe", "Heavy 12-inch skillet", "A broad skillet browns the lamb in uncrowded batches and captures the fond that becomes the measured braising liquid."),
            ("thin probe digital instant read food thermometer", "Thin-probe instant-read thermometer", "Check the egg-rich yogurt custard for 160°F between the lamb pieces and verify tenderness in the thickest meat without touching bone."),
        ]
    elif "south african milk tart" in haystack or "melktert" in haystack:
        products = [
            ("9 inch fluted tart pan removable bottom", "9-inch removable-bottom tart pan", "The fluted metal shell matches the photographed edge, while the lift-out base releases the chilled custard without inverting it."),
            ("8 inch fine mesh stainless steel strainer", "Fine-mesh strainer", "Straining the tempered custard directly into the warm shell removes any cooked egg flecks and protects the tart's pale, silky finish."),
            ("thin probe digital instant read food thermometer", "Thin-probe instant-read thermometer", "Check the custard near its center for the FDA's 160°F egg-dish minimum without cutting the filling or guessing from its color."),
        ]
    elif "singapore chilli crab" in haystack or "singapore chili crab" in haystack or "sambal tomato sauce" in haystack:
        products = [
            ("14 inch carbon steel wok with lid", "Wide lidded wok", "The broad cooking surface sears the crab in uncrowded batches, while the lid contains splatter and steam during the measured sauce braise."),
            ("stainless steel seafood cracker pick set", "Crab cracker and pick set", "Cracked claws let the sauce reach the meat during cooking, and dedicated picks help diners extract it without biting sharp shells."),
            ("thin probe digital instant read food thermometer", "Thin-probe instant-read thermometer", "A narrow probe can reach thick body or claw meat between shell plates to support the 145°F seafood check without shredding the crab."),
        ]
    elif "czech svíčková" in haystack or "czech svickova" in haystack or "bread dumplings" in haystack:
        products = [
            ("7 quart enameled cast iron dutch oven", "Wide 7-quart Dutch oven", "The heavy covered pot browns the beef and root vegetables, then holds a steady 325°F braise with enough room for the measured stock."),
            ("variable speed immersion blender stainless steel", "Immersion blender", "Blend the hot braising vegetables directly in the pot into the smooth orange-brown cream sauce shown on the finished plate."),
            ("digital instant read food thermometer", "Instant-read thermometer", "Verify the beef roast's safe minimum and tenderness range, then check the centers of both bread-dumpling logs for 190°F."),
        ]
    elif "dominican mangú" in haystack or "dominican mangu" in haystack or "queso frito & salami" in haystack:
        products = [
            ("heavy 5 quart stainless steel stockpot", "Heavy 5-quart pot", "The measured capacity gives four large plantains room to simmer in three quarts of water without crowding or overflowing."),
            ("stainless steel potato masher wide plate", "Wide-plate potato masher", "A broad perforated plate breaks the hot green plantains down quickly while you work in the measured butter and water before the starch firms."),
            ("12 inch cast iron skillet", "Wide 12-inch skillet", "A broad heat-steady surface keeps the salami rounds and frying-cheese pieces in uncrowded layers so their cut faces brown instead of steam."),
        ]
    elif "norwegian creamy salmon" in haystack or "norwegian fish soup" in haystack or "salmon & cod fish soup" in haystack:
        products = [
            ("heavy 5 quart stainless steel saucepan", "Heavy 5-quart saucepan", "A broad heavy base holds the measured stock, vegetables, dairy and fish with safe headroom while maintaining the quiet simmer that keeps the pieces intact."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe checks the center of the thickest salmon and cod pieces for 145°F without breaking the surrounding fish apart."),
            ("stainless steel slotted spoon fish poaching", "Wide slotted spoon", "A broad perforated spoon portions tender salmon and cod with minimal stirring, then lets excess broth drain when checking doneness."),
        ]
    elif "japanese tamago sando" in haystack or "tamago sando" in haystack or "egg salad sandwich" in haystack:
        products = [
            ("3 quart stainless steel saucepan with lid", "3-quart saucepan", "A medium saucepan holds six eggs in one layer with at least an inch of water above them, supporting the measured 11-minute cook."),
            ("stainless steel slotted spoon", "Slotted spoon", "A broad perforated spoon lowers eggs into boiling water and moves them directly to the ice bath with less cracking."),
            ("10 inch serrated bread knife", "Long serrated bread knife", "A long fine-toothed blade trims crusts and cuts the very soft filled bread with gentle strokes instead of compressing the crumb."),
        ]
    elif "ghanaian red red" in haystack or "black-eyed pea stew" in haystack:
        products = [
            ("wide 5 quart enameled dutch oven", "Wide 5-quart Dutch oven", "A broad heavy base gives the onion and tomato room to reduce without scorching, then holds the three-cup bean simmer at a steady gentle bubble."),
            ("12 inch heavy skillet shallow frying", "Wide 12-inch heavy skillet", "A broad heat-steady surface keeps the plantain slices in one uncrowded layer and helps the measured oil stay in the 340–350°F frying range."),
            ("clip on deep fry thermometer 12 inch", "Clip-on frying thermometer", "A long stem tracks the shallow oil temperature between batches so the ripe plantains caramelize before absorbing excess oil."),
        ]
    elif "egyptian macarona béchamel" in haystack or "egyptian macarona bechamel" in haystack:
        products = [
            ("9 x 13 inch baking dish broiler safe", "9-by-13-inch baking dish", "The measured capacity holds the two penne layers, reduced beef center and thick béchamel cap at the intended depth; choose a broiler-safe model if you plan to brown the top."),
            ("4 quart stainless steel saucepan heavy bottom", "Heavy 4-quart saucepan", "A broad, heavy base gives five cups of milk room to simmer while reducing hot spots that can scorch or lump the béchamel."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe verifies both the crumbled beef at 160°F and the dense casserole center at 165°F, where surface color cannot confirm safety."),
        ]
    elif "cambodian fish amok" in haystack or "amok trey" in haystack:
        products = [
            ("wide stainless steel steamer basket 12 inch", "Wide steamer basket", "A broad stable basket holds four banana-leaf cups level above the water so the custards steam evenly without crowding."),
            ("small food processor 4 cup", "Small food processor", "A compact bowl keeps the low-volume lemongrass, galangal and lime-leaf paste against the blades until the tough fibers are finely cut."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe reaches the center of the fish-and-egg custard to verify 160°F without tearing the banana-leaf cup or mistaking set edges for a safe center."),
        ]
    elif "malaysian hainanese chicken chop" in haystack:
        products = [
            ("12 inch heavy skillet shallow frying", "Wide 12-inch heavy skillet", "A broad heat-steady surface gives two breaded thighs room to fry without crowding and keeps the measured oil temperature steadier between batches."),
            ("half sheet pan wire rack oven safe", "Half-sheet pan with oven-safe rack", "The rack drains fried cutlets without trapping steam, holds them for a safe oven finish if needed and reheats leftovers while restoring the crust."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe verifies each thigh reaches 165°F and refrigerated chicken reheats to the same temperature without treating crust color as a safety cue."),
        ]
    elif "costa rican gallo pinto" in haystack:
        products = [
            ("12 inch heavy cast iron skillet", "Wide 12-inch skillet", "A broad heat-steady surface reduces the seasoned bean liquid, folds in six portions of rice and creates toasted patches without crowding."),
            ("3 quart stainless steel saucepan with lid", "3-quart saucepan with lid", "A close-fitting lid and measured capacity cook the long-grain rice evenly before it cools for the skillet."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe verifies the fried eggs reach the USDA 160°F target and refrigerated leftovers reheat to 165°F."),
        ]
    elif "georgian lobio" in haystack:
        products = [
            ("wide 6 quart enameled dutch oven", "Wide 6-quart Dutch oven", "A roomy heavy pot provides safe headroom for the required vigorous kidney-bean boil, then steady heat for the long tenderizing simmer and final mash."),
            ("12 inch heavy cast iron skillet", "12-inch heavy skillet", "One broad heat-steady surface toasts the walnuts and coriander, then cooks all six compact mchadi corn cakes in an uncrowded layer."),
            ("food processor small bowl", "Food processor", "Short pulses turn toasted walnuts, coriander, fenugreek, chile and garlic into a fine pebbly seasoning without releasing enough oil to make walnut butter."),
        ]
    elif "provençal pissaladière" in haystack or "provencal pissaladiere" in haystack:
        products = [
            ("12 inch heavy stainless steel skillet", "Wide 12-inch heavy skillet", "A broad heavy base gives three pounds of sliced onions room to lose moisture slowly without steaming or scorching at the edges."),
            ("heavy rimmed aluminum half sheet pan", "Heavy rimmed half-sheet pan", "A rigid conductive pan supports the 10-by-14-inch rectangle and crisps its olive-oiled bottom while the substantial onion topping heats through."),
            ("stainless steel pizza wheel cutter", "Sturdy pizza wheel", "A sharp wheel divides the rested rectangular tart into clean appetizer squares without dragging the whole anchovies or olives through the soft onion layer."),
        ]
    elif "königsberger klopse" in haystack or "konigsberger klopse" in haystack:
        products = [
            ("wide 6 quart enameled dutch oven", "Wide 6-quart Dutch oven", "A broad heavy pot keeps twelve large meatballs in a quiet poach, then gives the roux and strained broth room to become a smooth caper cream sauce."),
            ("fine mesh stainless steel strainer large", "Large fine-mesh strainer", "Straining removes the poaching onion, bay and peppercorns before the seasoned broth is measured into the pale sauce."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe checks several meatball centers for the USDA-required 160°F without relying on their deliberately pale poached color."),
        ]
    elif "meat-filled deruny" in haystack or "meat filled potato pancakes" in haystack:
        products = [
            ("stainless steel box grater fine coarse", "Sturdy box grater", "Fine grating releases enough potato starch to bind the crisp shell, while a stable nonslip base keeps the five-potato prep controlled."),
            ("12 inch heavy cast iron skillet", "12-inch heavy skillet", "A broad heavy pan holds a steady 340–350°F oil temperature through four small batches so the filled pancakes brown evenly instead of soaking up cool oil."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe can enter sideways through the potato edge to confirm the enclosed ground-beef center reaches 160°F without mistaking crust color for doneness."),
        ]
    elif "egyptian molokhia" in haystack or "egyptian molokheya" in haystack:
        products = [
            ("heavy bottom stockpot 8 quart stainless steel", "Heavy 8-quart stockpot", "A roomy heavy pot keeps the whole chicken submerged at a quiet simmer while producing enough clear broth for both the molokhia and rice."),
            ("fine mesh stainless steel strainer large", "Large fine-mesh strainer", "Straining the poaching broth removes the onion, cardamom and surface particles before the broth is divided between the green soup and vermicelli rice."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe verifies the deepest breast and innermost thigh both reach 165°F before the chicken is browned and carved."),
        ]
    elif "kuku sabzi" in haystack:
        products = [
            ("10 inch oven safe nonstick skillet", "10-inch oven-safe skillet", "A measured 10-inch surface gives the herb-heavy egg mixture enough depth for clean wedges while moving safely from a browned stovetop base to an evenly set oven finish."),
            ("large salad spinner herb dryer", "Large salad spinner", "Thoroughly dried parsley, cilantro, dill, chives and scallions build a firm green crumb instead of steaming water into the egg cake."),
            ("instant read digital thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe checks the thick center for the FDA's 160°F egg-dish target without relying on the naturally dark-green surface for doneness."),
        ]
    elif "singapore-style kaya toast" in haystack or "singapore style kaya toast" in haystack:
        products = [
            ("heatproof glass mixing bowl double boiler", "Heatproof double-boiler bowl", "A bowl that sits securely above—not in—barely simmering water protects the coconut-egg custard from direct heat while leaving room for continuous stirring."),
            ("fine mesh strainer stainless steel medium", "Medium fine-mesh strainer", "Straining before cooking removes egg strands; a second pass can smooth small curds without thinning the finished kaya."),
            ("instant read digital thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe confirms the kaya has reached 160°F in several spots without relying on pandan-influenced color as a safety cue."),
        ]
    elif "afghan-style aushak" in haystack or "afghan style aushak" in haystack:
        products = [
            ("wide stock pot 8 quart stainless steel", "Wide 8-quart stockpot", "A broad pot gives delicate dumplings room to rise and circulate in three calm batches without crowding or colliding."),
            ("wide stainless steel slotted spoon", "Wide slotted spoon", "A broad shallow bowl supports the cooked wrappers while their water drains, avoiding the tearing and pileup caused by tipping them into a colander."),
            ("large oval serving platter ceramic", "Large oval serving platter", "A broad platter holds the dumplings in one slightly overlapping layer so the tomato sauce, yogurt ribbons and mint stay visible and evenly distributed."),
        ]
    elif "brazilian pão de queijo" in haystack or "brazilian pao de queijo" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Thirty-gram portions bake at the same rate, and weighing tapioca starch avoids the compaction errors that make this dough unexpectedly dry."),
            ("heavy rimmed aluminum half sheet pan", "Heavy rimmed half-sheet pan", "A rigid conductive pan gives all 24 rolls room to puff while browning their bases and scattered cheese patches evenly."),
            ("stand mixer paddle attachment 5 quart", "Stand mixer with paddle", "The paddle works hot liquid into resistant tapioca starch, then emulsifies the eggs without requiring you to wrestle the sticky dough by hand."),
        ]
    elif "dark-roux shrimp" in haystack or "dark roux shrimp" in haystack:
        products = [
            ("heavy bottom 6 quart dutch oven", "Heavy 6-quart Dutch oven", "A broad heavy base spreads the heat under the roux and leaves enough room to whisk in six measured cups of stock without splashing."),
            ("stainless steel flat roux whisk", "Flat roux whisk", "A flat whisk reaches the pot's bottom and corners during the constant 30-minute stir, where flour is most likely to scorch."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe checks the thickest shrimp for 145°F without relying only on shell color or curl."),
        ]
    elif "individual beef cottage pies" in haystack:
        products = [
            ("4 inch mini pie tins set", "4-inch individual pie tins", "Shallow metal tins conduct heat into the pastry bases and give all six pies the crisp freestanding shape shown in the finished dish."),
            ("stainless steel potato ricer", "Stainless-steel potato ricer", "Fine, lump-free potatoes pass cleanly through a large piping tip and hold defined ridges as they brown."),
            ("reusable piping bag large star tip", "Piping bag with large star tip", "A broad star tip builds the overlapping potato swirls that cover the filling and create extra golden edges."),
        ]
    elif "grilled turmeric chicken satay" in haystack:
        products = [
            ("flat bamboo skewers 8 inch grilling", "Flat bamboo grilling skewers", "Flat-sided skewers help the thin chicken strips stay facing the heat instead of spinning when they are turned."),
            ("cast iron grill pan 12 inch", "12-inch cast-iron grill pan", "A broad ridged pan provides a reliable indoor route to charred edges when an outdoor grill is unavailable."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe checks the thickest folded chicken section for 165°F without relying on yellow color or grill marks."),
        ]
    elif "stuffed acorn squash with wheat berries" in haystack:
        products = [
            ("heavy rimmed half sheet pan", "Heavy rimmed half-sheet pan", "A broad sturdy pan fits all four squash halves cut-side down so their maple-brushed edges caramelize without crowding."),
            ("3 quart stainless steel saucepan with lid", "3-quart saucepan with lid", "A medium covered saucepan gives the wheat berries room to simmer until plump while limiting evaporation during their longer cook."),
            ("12 inch stainless steel skillet", "Wide 12-inch skillet", "A broad skillet evaporates the mushrooms' moisture, browns the vegetables and holds the grain-lentil filling without steaming."),
        ]
    elif "thai-style red curry fish cakes" in haystack or "thai style red curry fish cakes" in haystack:
        products = [
            ("food processor 8 cup", "8-cup food processor", "A chilled processor bowl and short pulses turn the cold fish into a cohesive paste without warming it into a loose puree."),
            ("12 inch stainless steel skillet", "Wide 12-inch skillet", "A broad skillet fits four cakes without crowding, helping the shallow oil stay near the target temperature between batches."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe checks the thickest cake for a 145°F center without relying on exterior color or firmness."),
        ]
    elif "honey-walnut baked pears" in haystack or "honey walnut baked pears" in haystack:
        products = [
            ("2 quart ceramic baking dish", "2-quart baking dish", "A snug oven-safe dish holds eight pear halves in one layer so the measured steam and glaze stay close to the fruit."),
            ("stainless steel melon baller small", "Small melon baller", "A compact round scoop removes the fibrous seed core while leaving a thick fruit wall that will not leak."),
            ("silicone pastry brush small", "Small pastry brush", "A soft brush distributes the cinnamon-honey mixture over the cut fruit and into every hollow without bruising the pears."),
        ]
    elif "miso savory oats" in haystack:
        products = [
            ("2 quart stainless steel saucepan with lid", "2-quart saucepan", "A small heavy saucepan keeps the oats at a controlled simmer and leaves enough room to stir without splashing."),
            ("fine mesh skimmer spoon stainless steel", "Fine-mesh skimmer", "A shallow mesh skimmer lifts poached eggs gently while draining their cooking water."),
            ("small nonstick skillet 8 inch", "Small skillet", "A compact skillet toasts the sesame-panko topping evenly without needing extra oil."),
        ]
    elif "smoky warm lentils" in haystack:
        products = [
            ("3 quart stainless steel saucepan with lid", "3-quart saucepan", "A medium saucepan gives lentils enough water to move freely while keeping the simmer easy to control."),
            ("fine mesh strainer stainless steel large", "Large fine-mesh strainer", "Small lentils drain cleanly without escaping, and a broad basket sheds the cooking water quickly."),
            ("8 inch chef knife kitchen", "8-inch chef's knife", "A sharp, controllable blade makes uniform pepper and onion dice for even cooking."),
        ]
    elif "crispy fried beef empanadas" in haystack:
        products = [
            ("6 quart enameled cast iron dutch oven", "5- to 6-quart Dutch oven", "High sides contain the two-inch oil layer and give it room to bubble safely without approaching the rim."),
            ("deep fry thermometer clip pot", "Clip-on deep-fry thermometer", "Continuous temperature readings keep each batch in the 340°F to 360°F crisping range."),
            ("half sheet pan wire rack set", "Sheet pan with wire rack", "A rack lets excess oil drain without trapping steam against the crisp underside of the empanadas."),
        ]
    elif "soupy sichuan-style dan dan noodles" in haystack or "soupy sichuan style dan dan noodles" in haystack:
        products = [
            ("stainless steel pasta pot colander", "Pasta pot and colander", "A roomy pot lets the wheat noodles move freely, while fast draining keeps them springy before they enter the hot sesame broth."),
            ("12 inch stainless steel skillet", "Wide 12-inch skillet", "A broad skillet gives the pork room to brown before the aromatics, chile-bean paste and preserved mustard greens are added."),
            ("large ramen bowls set", "Deep ramen-style bowls", "Deep heat-safe bowls leave enough room to whisk the sesame base with broth, then add noodles and toppings without spilling."),
        ]
    elif "weeknight aloo gobi" in haystack:
        products = [
            ("12 inch saute pan with lid", "Wide 12-inch sauté pan with lid", "The broad base coats the vegetables evenly, while the lid traps enough steam to tenderize potatoes and cauliflower without turning the curry soupy."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade makes even potato cubes and clean cauliflower florets so the vegetables become tender at the same time."),
            ("digital instant read thermometer kitchen", "Instant-read thermometer", "A thin probe confirms refrigerated leftovers have reheated to 165°F without relying on steam or touch."),
        ]
    elif "turkish çılbır" in haystack or "turkish cilbir" in haystack:
        products = [
            ("3 quart wide stainless steel saucepan", "Wide 3-quart saucepan", "A broad base gives four eggs room to poach in two calm batches without crowding or colliding."),
            ("stainless steel slotted spoon egg poacher", "Stainless-steel slotted spoon", "A shallow perforated bowl lifts delicate eggs while leaving excess poaching water behind."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe can verify a firm-cooked egg reaches 160°F without tearing most of the white."),
        ]
    elif "creamy lemon-parmesan farfalle" in haystack or "creamy lemon parmesan farfalle" in haystack:
        products = [
            ("stainless steel pasta pot colander", "Pasta pot and colander", "A roomy pot lets farfalle circulate, while fast draining preserves the starchy water needed to emulsify the cream sauce."),
            ("12 inch stainless steel skillet", "Wide 12-inch skillet", "A broad skillet warms the tomatoes gently and gives the pasta room to toss through the sauce without crushing the bow ties."),
            ("microplane zester grater stainless", "Fine zester and grater", "A fine tool removes fragrant lemon zest and produces Parmesan thin enough to melt smoothly off the heat."),
        ]
    elif "skillet chicken meatballs in tomato-basil sauce" in haystack or "skillet chicken meatballs in tomato basil sauce" in haystack:
        products = [
            ("wide 12 inch heavy skillet", "Wide 12-inch skillet", "A broad heavy pan browns the meatballs in batches, then holds all sixteen in one sauce layer for even simmering."),
            ("instant read thermometer ground poultry", "Instant-read thermometer", "Check the largest meatball and a cooler edge position for the required 165°F center without relying on color."),
            ("heavy rimmed sheet pan", "Heavy rimmed sheet pan", "A sturdy pan gives the garlic bread room to toast at the edges while the meatballs finish in their sauce."),
        ]
    elif "spinach-feta stuffed portobellos" in haystack or "spinach feta stuffed portobellos" in haystack:
        products = [
            ("heavy rimmed sheet pan", "Heavy rimmed sheet pan", "A broad metal pan gives four large mushroom caps room to shed moisture during the first roast without crowding."),
            ("12 inch stainless steel skillet", "Wide 12-inch skillet", "The broad surface evaporates liquid from the chopped stems and spinach before the creamy filling is assembled."),
            ("medium saucepan with lid 3 quart", "3-quart saucepan with lid", "A close-fitting lid and steady base cook pearl couscous evenly in the measured vegetable broth."),
        ]
    elif "air fryer chili-lime shrimp avocado toast" in haystack or "air fryer chili lime shrimp avocado toast" in haystack:
        products = [
            ("5 quart basket air fryer", "5- to 6-quart basket air fryer", "A roomy basket keeps one pound of shrimp in an uncrowded layer and then crisps the sourdough with the appliance already hot."),
            ("instant read digital food thermometer", "Instant-read thermometer", "Check the thickest shrimp for 145°F without extending the short cook until every piece curls tightly."),
            ("fine citrus zester microplane", "Fine citrus zester", "Remove fragrant lime zest for the shrimp while leaving the bitter white pith behind."),
        ]
    elif "roasted pumpkin-cardamom soup" in haystack or "roasted pumpkin cardamom soup" in haystack:
        products = [
            ("heavy rimmed sheet pan", "Heavy rimmed sheet pan", "A broad metal surface roasts the pumpkin wedges in one layer so their cut sides brown instead of steaming."),
            ("enameled dutch oven 5 quart", "5- to 6-quart Dutch oven", "A heavy pot softens the aromatics evenly and contains the hot soup safely during immersion blending."),
            ("immersion blender stainless steel", "Immersion blender", "Blend the roasted pumpkin directly in the pot with the head submerged, avoiding the transfer of hot soup to a sealed jar."),
        ]
    elif "chicken chilaquiles verdes" in haystack:
        products = [
            ("heavy rimmed sheet pan", "Heavy rimmed sheet pan", "A broad broiler-safe surface blisters the tomatillos, peppers, onion and garlic in one uncrowded layer."),
            ("12 inch stainless steel skillet", "Wide 12-inch skillet", "The wide base reduces the salsa evenly and gives sturdy tortilla chips room to fold without crushing."),
            ("digital probe cooking thermometer", "Instant-read thermometer", "Verify the reheated shredded chicken reaches 165°F before the tortilla chips enter the skillet."),
        ]
    elif "breton buckwheat galettes with smoked salmon" in haystack:
        products = [
            ("10 inch nonstick crepe pan", "10-inch nonstick crepe pan", "A low-sided, evenly heated surface makes it easier to spread, release and turn each thin buckwheat galette."),
            ("thin flexible silicone crepe spatula", "Thin flexible crepe spatula", "A broad, slim edge slides beneath a fully set galette without tearing its lacy rim."),
            ("mixing bowl with pouring spout", "Batter bowl with pouring spout", "A handled bowl keeps the rested batter easy to whisk and portion consistently between eight skillet rounds."),
        ]
    elif "slow cooker apple cider pulled pork sandwiches" in haystack:
        products = [
            ("6 quart programmable slow cooker", "6-quart programmable slow cooker", "The four pork portions, onions and measured cider-broth braise are calibrated for this family-size capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several pork chunks for the 195 to 205°F shredding range instead of relying on the clock alone."),
            ("stainless steel fat separator 4 cup", "Fat separator", "Separate rendered pork fat from the cider braising liquid before reducing it into a concentrated finishing sauce."),
        ]
    elif "no-knead tomato, olive & red onion focaccia" in haystack or "no-knead tomato olive red onion focaccia" in haystack:
        products = [
            ("9 by 13 metal baking pan", "9-by-13-inch metal baking pan", "A light-colored metal pan gives the olive-oiled dough crisp, evenly browned edges without scorching the base."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the high-hydration dough consistent and prevent extra flour from closing its open crumb."),
            ("digital probe cooking thermometer", "Instant-read thermometer", "A center reading of 200 to 205°F confirms the moist bread crumb has set before cooling."),
        ]
    elif "instant pot turkish kuru fasulye" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The soaked-bean volume, five-cup thin-liquid base and 20-minute natural release are written for this family capacity."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Pick over, rinse and drain the white beans cleanly before and after their overnight soak."),
            ("stainless steel soup ladle", "Stainless-steel soup ladle", "A deep ladle portions the creamy beans with enough tomato broth in every bowl."),
        ]
    elif "instant pot norwegian fårikål" in haystack or "instant pot norwegian farikal" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1½-cup thin-broth base, 20-minute cycle and two-stage release are calibrated for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several lamb pieces away from bone for a safe center, then use temperature and fork texture to judge braise tenderness."),
            ("silicone tipped kitchen tongs", "Silicone-tipped kitchen tongs", "Brown lamb in batches and lift tender cabbage wedges without scratching the inner pot."),
        ]
    elif "cantonese-style char siu pork belly" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan wire rack", "Rimmed sheet pan with wire rack", "The rack circulates heat around the pork and keeps it above rendered fat while the glaze lacquers."),
            ("silicone pastry brush", "Silicone pastry brush", "Apply thin, even layers of the clean reserved honey marinade near the end of roasting."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the pork clears 145°F with a three-minute rest and continue toward the recipe's tender belly range."),
        ]
    elif "filipino lumpiang sariwa" in haystack:
        products = [
            ("8 inch nonstick skillet", "8-inch nonstick skillet", "A small slick surface turns the thin egg batter into consistently sized, flexible fresh-lumpia wrappers."),
            ("julienne peeler hand guard", "Julienne peeler with hand guard", "Uniform carrot and sweet-potato matchsticks cook evenly; use the guard and stop before the piece is unsafe to hold."),
            ("silicone whisk heat resistant", "Heat-safe silicone whisk", "Whisk the peanut sauce and cornstarch slurry smooth as they thicken on the stove."),
        ]
    elif "japanese dorayaki" in haystack:
        products = [
            ("12 inch nonstick griddle", "Nonstick griddle", "Steady medium-low heat produces several smooth, evenly golden three-inch pancake rounds at once."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighing 120 grams of flour prevents a packed cup from making the honey pancakes dry."),
            ("2 tablespoon cookie scoop", "2-tablespoon scoop", "Equal batter portions make sixteen rounds that pair neatly around the anko filling."),
        ]
    elif "instant pot korean-style dakbokkeumtang" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1½-cup thin-broth base, eight-minute cycle and two-stage release are calibrated for this common family capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several bone-in chicken pieces at their thickest points without touching bone and confirm each reaches 165°F."),
            ("silicone tipped kitchen tongs", "Silicone-tipped kitchen tongs", "Turn chicken and lift tender potatoes without scratching the inner pot or breaking the finished stew apart."),
        ]
    elif "instant pot romanian-style sarmale" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The half-full grain safeguard, 1½-cup broth base and 15-minute natural release are written for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Probe through the cabbage into several roll centers and verify every ground-meat filling reaches 160°F."),
            ("stainless steel slotted spoon", "Wide slotted spoon", "Lift the tender cabbage rolls from their broth with less tearing after the pressure release."),
        ]
    elif "dutch boerenkool stamppot" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "Large Dutch oven", "One roomy pot simmers potatoes, steams kale and reheats the intact smoked sausage."),
            ("stainless steel potato masher", "Hand potato masher", "A hand masher combines the drained vegetables without releasing the excess starch a food processor would."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the fully cooked smoked sausage is reheated to 165°F at its center."),
        ]
    elif "puerto rican mofongo with garlic shrimp" in haystack:
        products = [
            ("wooden pilon mortar pestle large", "Large pilón or mortar", "Pound hot fried plantains with garlic and measured broth into four cohesive, rustic portions."),
            ("deep fry thermometer clip on", "Clip-on frying thermometer", "Hold the oil between 300°F and 325°F so the thick plantain rounds cook through without hardening."),
            ("digital probe cooking thermometer", "Instant-read thermometer", "Remove the shrimp from the simmering broth as soon as their thickest parts reach 145°F."),
        ]
    elif "australian lamingtons" in haystack:
        products = [
            ("8 inch square metal cake pan", "8-inch square metal cake pan", "The recipe's bake time and sixteen 2-inch portions are calibrated for this pan size."),
            ("wire cooling rack rimmed sheet pan", "Wire rack and rimmed sheet pan", "The rack catches excess chocolate and coconut while air reaches every coated side."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the sponge light and the confectioners' sugar-to-cocoa coating consistent."),
        ]
    elif "instant pot french-style coq au vin" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The wine-and-broth base, ten-minute cycle and two-stage release are calibrated for this common family capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several chicken thighs beside, but not touching, the bone and confirm each reaches 165°F."),
            ("silicone tipped kitchen tongs", "Silicone-tipped kitchen tongs", "Turn chicken and vegetables cleanly without scratching the inner pot during the two browning stages."),
        ]
    elif "instant pot vegan corn & potato chowder" in haystack or "instant pot vegan corn and potato chowder" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The four-cup thin-broth base, five-minute cycle and controlled release are written for this capacity."),
            ("immersion blender stainless steel", "Immersion blender", "Short pulses thicken part of the chowder while leaving visible potato pieces and corn kernels."),
            ("stainless steel soup ladle", "Stainless-steel soup ladle", "A deep ladle portions the chunky finished chowder without crushing its reserved corn and potatoes."),
        ]
    elif "spanish tortilla española" in haystack or "spanish tortilla espanola" in haystack:
        products = [
            ("10 inch nonstick skillet oven safe", "10-inch nonstick skillet", "A predictable release makes the thick potato-and-egg round safer to invert and slide back into the pan."),
            ("stainless steel mandoline slicer hand guard", "Mandoline with hand guard", "Uniform 1/8-inch potato slices soften at the same pace; always use the guard and stop early."),
            ("digital probe cooking thermometer", "Instant-read thermometer", "Check the thick center for the 160°F egg-safety target without overcooking the outer layers."),
        ]
    elif "sheet-pan chicken shawarma stuffed pitas" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy rimmed sheet pan", "Preheating a broad metal pan gives marinated thighs room to brown instead of steam."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify multiple thighs reach 165°F before resting, chopping or broiling their edges."),
            ("microplane zester grater stainless", "Fine zester", "Finely grate garlic for the marinade and sauce, then take clean zest from the lemon."),
        ]
    elif "argentine alfajores de maicena" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighed cornstarch and flour prevent compacted cups from making the delicate cookies chalky."),
            ("2.5 inch round cookie cutter", "2½-inch round cutter", "One consistent diameter produces 28 matching rounds and 14 tidy sandwich cookies."),
            ("heavy rimmed baking sheet set", "Rimmed sheet pans", "Flat, light-colored pans help the cornstarch cookies set while their tops remain characteristically pale."),
        ]
    elif "instant pot mexican-style beef birria" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The three-cup thin-broth base, 45-minute cycle and 20-minute natural release are written for this family capacity."),
            ("fine mesh stainless steel strainer", "Fine-mesh strainer", "Strain the blended chile broth for a smoother consommé and fewer solids that can settle against the cooker base."),
            ("cast iron griddle 12 inch", "12-inch griddle", "A broad, heat-steady surface crisps several filled corn tortillas at once without crowding."),
        ]
    elif "instant pot indian-style vegetable biryani" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The two-cup rice quantity, measured thin broth, half-full safeguard and controlled release are calibrated for this capacity."),
            ("fine mesh rice strainer", "Fine-mesh rice strainer", "Rinse basmati thoroughly and drain it for ten minutes so the pressure-cooker liquid ratio stays accurate."),
            ("stainless steel serving fork rice", "Wide serving fork", "A broad fork lifts and separates the cooked grains without crushing the tender vegetables."),
        ]
    elif "greek-style lamb moussaka" in haystack:
        products = [
            ("9 by 13 ceramic baking dish deep", "Deep 9-by-13-inch baking dish", "Enough depth supports two eggplant layers, the lamb filling and a tall béchamel cap."),
            ("heavy rimmed baking sheet set", "Rimmed sheet pans", "Two broad pans roast the eggplant in one layer so it browns instead of steaming."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the ground lamb reaches 160°F and the assembled casserole reaches 165°F at the center."),
        ]
    elif "korean-style tteokbokki" in haystack:
        products = [
            ("12 inch stainless steel skillet", "Wide 12-inch skillet", "A broad cooking surface reduces the broth into a glossy sauce while the rice cakes stay in a shallow, even layer."),
            ("silicone spatula heat resistant", "Heat-safe silicone spatula", "Frequent bottom-scraping keeps softening rice cakes from sticking without scratching the skillet."),
            ("digital probe cooking thermometer", "Instant-read thermometer", "Confirm the fish cakes are reheated to 165°F before serving."),
        ]
    elif "breton kouign-amann" in haystack:
        products = [
            ("standard metal muffin pan 12 cup", "12-cup metal muffin pan", "Metal cups drive the dark caramel shell and hold each folded pastry upright as it expands."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the dough, butter block and shaping sugar balanced for dependable lamination."),
            ("french rolling pin hardwood", "Straight rolling pin", "A long smooth pin applies even pressure across the butter packet without creating thin hot spots."),
        ]
    elif "instant pot brazilian-style feijoada" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The soaked-bean volume, four-cup thin-broth base and 20-minute natural release are written for this family capacity."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Rinse and inspect black beans before soaking, then drain them thoroughly before pressure cooking."),
            ("stainless steel potato masher", "Stainless-steel bean masher", "Mash a measured scoop of tender beans against the pot wall to thicken the stew naturally."),
        ]
    elif "instant pot uzbek-style lamb plov" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The two-stage lamb-and-rice method, half-full grain limit and controlled releases are calibrated for this family capacity."),
            ("fine mesh rice strainer", "Fine-mesh rice strainer", "Rinse basmati until nearly clear and drain it for 15 minutes so the measured liquid ratio remains accurate."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify lamb reaches at least 145°F with a three-minute rest, then use tenderness to judge shoulder collagen."),
        ]
    elif "turkish mercimek köftesi" in haystack or "turkish mercimek koftesi" in haystack:
        products = [
            ("heavy bottom saucepan 3 quart", "Heavy 3-quart saucepan", "Even heat lets red lentils collapse without scorching as the last cooking liquid reduces."),
            ("stainless steel measuring cups spoons", "Measuring cup and spoon set", "Accurate lentil, water and fine-bulgur proportions determine whether the mixture shapes cleanly."),
            ("large rectangular serving platter", "Large serving platter", "A broad platter keeps the ridged kofta in neat rows with lemon and lettuce at the edges."),
        ]
    elif "peruvian causa rellena" in haystack:
        products = [
            ("stainless steel potato ricer", "Stainless-steel potato ricer", "Rice hot potatoes into a smooth, non-gluey base that holds a clean molded edge."),
            ("3 inch food ring molds set", "3-inch ring molds", "Straight-sided molds build six compact potato, tuna and avocado stacks with tidy layers."),
            ("offset spatula small stainless", "Small offset spatula", "Level each potato layer and lift filling cleanly without dragging it up the mold walls."),
        ]
    elif "south african-style malva puddings" in haystack:
        products = [
            ("8 ounce ceramic ramekins set of 6", "Six 8-ounce ramekins", "Individual dishes create the rounded presentation and give every serving caramelized edges."),
            ("rimmed baking sheet heavy duty", "Rimmed baking sheet", "A sturdy sheet keeps the six ramekins stable and contains any sauce that bubbles over."),
            ("digital probe cooking thermometer", "Digital cooking thermometer", "Check the egg-flour sponge for a 200–205°F center before adding the hot cream sauce."),
        ]
    elif "instant pot jamaican-style oxtail" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The two-cup thin-broth base, 45-minute cycle and 20-minute natural release are written for this family capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check oxtail for safe temperature, then use the 195–205°F tenderness range and fork texture to judge collagen breakdown."),
            ("gravy fat separator heat resistant", "Heat-safe fat separator", "Separate the rendered oxtail fat from the cooking liquid before reducing the glossy butter-bean gravy."),
        ]
    elif "instant pot ghanaian-style chicken peanut stew" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The two-cup thin-broth base, six-minute cycle and ten-minute natural release are calibrated for this family capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several chicken-thigh pieces at their centers for 165°F before finishing the peanut sauce."),
            ("silicone whisk heat resistant", "Heat-safe silicone whisk", "Whisk hot broth into peanut butter smoothly without scratching the pressure cooker's inner pot."),
        ]
    elif "balkan-style meat burek" in haystack:
        products = [
            ("12 inch round metal baking pan", "12-inch round baking pan", "A shallow metal pan supports the coiled phyllo and encourages a crisp, evenly browned base."),
            ("silicone pastry brush", "Silicone pastry brush", "A flexible brush spreads a thin, even layer of butter without tearing delicate phyllo sheets."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the beef filling reaches 160°F and the assembled burek is hot through at the center."),
        ]
    elif "armenian-style ghapama" in haystack:
        products = [
            ("8 inch chef knife kitchen", "Chef's knife", "A sharp, controllable blade cuts the pumpkin lid cleanly; angle it inward so the lid cannot fall through."),
            ("enameled dutch oven 6 quart", "Snug Dutch oven", "A heavy, close-fitting vessel steadies the whole pumpkin and catches any syrup as the shell softens."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip and forearm coverage matter when moving a heavy, softened stuffed pumpkin from the oven."),
        ]
    elif "eastern european syrniki" in haystack:
        products = [
            ("12 inch nonstick skillet", "12-inch skillet", "A broad, even surface cooks four delicate cheese patties at a time without crowding."),
            ("silicone fish spatula turner", "Thin flexible spatula", "A slim edge slides beneath tender syrniki so their golden crusts stay intact when turned."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the egg-based centers reach 160°F without overbrowning the cheese cakes."),
        ]
    elif "instant pot hainanese-style chicken rice" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The two-cup thin-broth base, five-minute cycle, half-full grain safeguard and ten-minute natural release are written for this family capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several chicken thighs beside, but not touching, the bone for 165°F before slicing or serving."),
            ("fine mesh rice strainer", "Fine-mesh rice strainer", "Rinse jasmine rice until the water is nearly clear, then drain it thoroughly so the measured pressure-cooker ratio stays accurate."),
        ]
    elif "instant pot greek beef stifado" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The wine-and-broth base, layered tomato, 35-minute cycle and 15-minute natural release are calibrated for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm beef clears 145°F with its three-minute rest, then use fork texture to judge the additional collagen breakdown needed for a braise."),
            ("silicone tipped kitchen tongs", "Silicone-tipped kitchen tongs", "Turn pearl onions and beef batches cleanly without scratching the inner pot or crowding the browning surface."),
        ]
    elif "thai-style shrimp som tam" in haystack:
        products = [
            ("large granite mortar pestle thai", "Large mortar and pestle", "A roomy sturdy mortar bruises green papaya and beans while leaving their centers crisp."),
            ("julienne peeler hand guard", "Julienne peeler with hand guard", "Uniform green-papaya strands absorb dressing evenly; use the guard and stop before the piece becomes unsafe to hold."),
            ("stainless steel citrus press", "Handheld citrus press", "Press enough fresh lime juice quickly for the sharp-salty-sweet dressing without seeds."),
        ]
    elif "syrian-style muhammara" in haystack:
        products = [
            ("food processor 8 cup", "8-cup food processor", "Short controlled pulses combine roasted peppers, walnuts and breadcrumbs while preserving the dip's characteristic texture."),
            ("rimmed baking sheet heavy duty", "Rimmed baking sheet", "Toast walnuts evenly, then reuse the same pan for zaatar-dusted pita wedges."),
            ("silicone spatula heat resistant", "Flexible silicone spatula", "Scrape the processor bowl thoroughly and shape the finished dip into a clean serving swirl."),
        ]
    elif "belgian liège waffles" in haystack or "belgian liege waffles" in haystack:
        products = [
            ("belgian waffle maker adjustable temperature", "Adjustable Belgian waffle maker", "Medium heat gives the enriched dough time to cook through while pearl sugar caramelizes instead of scorching."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weigh flour, butter, pearl sugar and each dough portion for eight evenly cooking waffles."),
            ("digital probe cooking thermometer", "Digital cooking thermometer", "Check 105–110°F milk for yeast and a minimum 190°F in each waffle's bready center."),
        ]
    elif "instant pot dominican-style sancocho" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The two-stage pork, chicken and root-vegetable method, four-cup thin-broth base and controlled releases are written for this family-size capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check chicken pieces for 165°F and pork for at least 145°F plus fork-tender texture before serving the family bowls."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade makes consistent cuts through plantain, yuca, squash, corn and both meats."),
        ]
    elif "instant pot italian-style creamy polenta" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The trivet, base-water amount, ten-minute cycle and natural release are calibrated for this common family capacity."),
            ("stainless steel pressure cooker insert bowl 3 quart", "Pressure-cooker-safe inner bowl", "A 2½- to 3-quart uncovered metal bowl keeps expanding cornmeal off the heating element for pot-in-pot cooking."),
            ("12 inch cast iron skillet", "12-inch skillet", "A broad hot surface browns sliced mushrooms in batches while the polenta cooks hands-off."),
        ]
    elif "finnish lohikeitto" in haystack:
        products = [
            ("heavy bottom dutch oven 5 quart", "Heavy 5-quart soup pot", "Steady heat brings potatoes to tenderness, then holds the salmon and cream at a bare simmer."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several thick salmon pieces for 145°F without overcooking the entire pot."),
            ("stainless steel fish bone tweezers", "Fish-bone tweezers", "A precise grip removes hidden pin bones cleanly before the salmon is cut into soup-size pieces."),
        ]
    elif "south indian-style masala dosa" in haystack:
        products = [
            ("countertop blender glass jar", "High-speed countertop blender", "Separate smooth rice and urad-dal batters combine into a reliably aerated base for overnight fermentation."),
            ("cast iron dosa tawa griddle 12 inch", "12-inch dosa griddle", "A broad, moderately hot surface gives the ladle room to spread thin spirals and crisp their undersides."),
            ("stainless steel offset spatula wide", "Wide offset spatula", "A slim broad edge releases each lacy dosa without tearing before the potato filling is added."),
        ]
    elif "german bienenstich" in haystack:
        products = [
            ("9 inch springform pan", "9-inch springform pan", "Tall removable sides support the yeast cake, almond crown and substantial vanilla-cream layer."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighed flour keeps the enriched dough soft enough to rise while still holding the filling."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "Check warm milk, pastry cream and the cake center at their different target temperatures instead of guessing."),
        ]
    elif "instant pot vietnamese-style bò kho" in haystack or "instant pot vietnamese-style bo kho" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The two-stage meat-and-root-vegetable method, measured thin broth and controlled releases are written for this family-size capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check beef for at least 145°F and honeycomb tripe for 160°F before serving the aromatic noodle bowls."),
            ("stainless steel pasta pot colander", "Pasta pot and colander", "Cook and drain the noodles separately so their starch cannot thicken the pressure-cooker liquid or stick to its base."),
        ]
    elif "instant pot egyptian-style ful medames" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The soaked-bean volume, half-full safeguard, 35-minute cycle and full natural release are calibrated for this capacity."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Fine mesh contains the small fava beans while you rinse them, inspect for stones and drain the overnight soak."),
            ("stainless steel potato masher", "Stainless-steel bean masher", "Mash one-third of the cooked favas directly in the pot to build the platter's naturally creamy body."),
        ]
    elif "japanese oyakodon" in haystack:
        products = [
            ("10 inch stainless steel skillet lid", "10-inch skillet with lid", "A lidded shallow pan cooks the chicken in one layer and lets the two egg additions set evenly over the onion."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify several chicken pieces reach 165°F and the finished egg mixture reaches 160°F without overcooking the whole bowl."),
            ("stainless steel rice cooker family", "Family-size rice cooker", "Cook and hold the short-grain rice hands-off while the chicken-and-egg topping comes together in about 20 minutes."),
        ]
    elif "bacalhau à brás" in haystack or "bacalhau a bras" in haystack:
        products = [
            ("stainless steel mandoline slicer hand guard", "Mandoline with hand guard", "Uniform 1/8-inch potato matchsticks fry at the same rate; always use the included guard and a cut-resistant glove."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the poached cod reaches 145°F and the final egg mixture reaches 160°F."),
            ("stainless steel spider strainer", "Spider strainer", "Lift each batch of crisp potato sticks from the hot oil quickly while leaving loose crumbs behind."),
        ]
    elif "tarte tatin" in haystack:
        products = [
            ("10 inch cast iron skillet", "10-inch cast-iron skillet", "A heat-steady oven-safe skillet takes the caramel, tightly packed apples and pastry from stovetop to oven in one pan."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weights keep the apple and pastry proportions consistent so the inverted tart is fruit-forward without overloading its crust."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand and forearm protection is essential when inverting a skillet filled with very hot caramel."),
        ]
    elif "instant pot louisiana-style red beans" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The six-cup thin-liquid ratio, half-full bean limit and long natural release are written for this common family capacity."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Fine mesh contains dry kidney beans while you rinse away dust and inspect carefully for small stones."),
            ("heavy bottom rice saucepan lid", "Heavy saucepan with lid", "Cooking the white rice separately keeps its grains fluffy while the beans complete their much longer pressure cycle."),
        ]
    elif "instant pot persian-style chicken fesenjan" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The thin-broth pressure stage and post-pressure walnut reduction are calibrated for this family-size capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several chicken thighs for 165°F before building the thick walnut-pomegranate sauce."),
            ("food processor 8 cup", "8-cup food processor", "Short pulses grind toasted walnuts finely enough to thicken the sauce without turning them into nut butter."),
        ]
    elif "instant pot taiwanese-style lu rou fan" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1 1/2-cup thin-broth base, 18-minute cycle and staged release are calibrated for this family-size capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check pork from different parts of the pot for 145°F followed by the specified three-minute rest."),
            ("stainless steel rice cooker family", "Family-size rice cooker", "It cooks and holds the separate short-grain rice while the pork browns, pressure-cooks and reduces."),
        ]
    elif "instant pot swedish-style meatballs" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1 1/2-cup thin-broth base, two loose meatball layers and staged release are written for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check beef-and-pork meatballs from both layers through the center for the required 160°F."),
            ("stainless steel potato masher", "Stainless-steel potato masher", "Mash the separately simmered Yukon Golds while the pressure-cooked meatballs rest before their gravy finish."),
        ]
    elif "instant pot japanese-style beef curry" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The short sirloin-and-vegetable cycle, thin-broth base and fill-limit guidance are written for this family-size capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several sirloin pieces for 145°F and give them the specified three-minute rest before serving."),
            ("stainless steel rice cooker family", "Family-size rice cooker", "It cooks and holds the short-grain rice while the beef and vegetables complete their shared pressure cycle."),
        ]
    elif "instant pot rajma masala" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The layered tomato method, 1 1/2-cup thin-liquid base and staged release are calibrated for this capacity."),
            ("stainless steel potato masher", "Stainless-steel potato masher", "A few presses against the pot wall thicken the bean gravy without turning every kidney bean into purée."),
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad dry surface warms six roti quickly while the finished rajma rests off heat."),
        ]
    elif "instant pot filipino-style chicken arroz caldo" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The six-cup thin-broth base, half-full grain limit and staged release are written for this common family capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several chicken pieces for 165°F before shredding instead of relying on pressure time alone."),
            ("stainless steel mesh colander strainer", "Fine-mesh strainer", "Fine mesh keeps jasmine rice contained while you rinse away excess surface starch before pressure cooking."),
        ]
    elif "instant pot polish-style bigos" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1 1/2-cup thin-broth base, 30-minute cycle and staged release are calibrated for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Temperature plus easy fork tenderness confirms that pork shoulder is both safe and ready to eat."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade handles pork cubes, cabbage ribbons, mushrooms and sausage with consistent cuts."),
        ]
    elif "instant pot cuban-style ropa vieja" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1 1/2-cup thin-broth base, 50-minute cycle and staged release are written for this family-size capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Chuck becomes safe before it becomes shreddable; temperature plus an easy-pulling texture confirms the intended finish."),
            ("long stainless steel kitchen tongs", "Long stainless-steel tongs", "A secure reach makes browning large pieces and lifting hot pressure-braised beef safer and more controlled."),
        ]
    elif "instant pot ukrainian-style beet borscht" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The six-cup thin-liquid base, vegetable load and staged release are calibrated for this common capacity."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp controllable blade makes the beet, potato, carrot and cabbage prep faster and more even."),
            ("glass meal prep containers locking lids", "Glass meal-prep containers", "Shallow lidded containers help the soup cool promptly and make refrigerator or freezer portions practical."),
        ]
    elif "instant pot korean galbijjim" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The thin-broth base, 35-minute cycle and staged release are written for this common family size."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Short ribs become safe before they become tender; temperature plus an easy-piercing texture confirms the intended finish."),
            ("stainless steel mesh colander strainer", "Fine-mesh strainer", "A fine strainer catches bone fragments during a quick rinse and helps skim the finished pear-soy braising sauce cleanly."),
        ]
    elif "instant pot lowcountry shrimp boil" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1 1/2-cup thin-liquid base and four-minute potato cycle are calibrated for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several shrimp for 145°F during their brief post-pressure finish instead of guessing from color alone."),
            ("long stainless steel kitchen tongs", "Long stainless-steel tongs", "A secure reach moves hot corn, sausage and shrimp from the seasoned broth without crowding the platter."),
        ]
    elif "instant pot québec-style yellow split pea soup" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The liquid, half-full limit, pressurizing allowance and natural release are written for this common family size."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Fine mesh contains small split peas while you rinse away dust and sort out any debris before pressure cooking."),
            ("glass meal prep containers locking lids", "Glass meal-prep containers", "Shallow lidded containers help the thick soup cool promptly and make portioned refrigerator or freezer storage practical."),
        ]
    elif "instant pot saffron shrimp risotto" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The four-cup thin-liquid ratio, five-minute cycle and controlled release are calibrated for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several shrimp for 145°F during the brief Sauté finish instead of pressure-cooking them until rubbery."),
            ("microplane zester grater stainless", "Fine zester and grater", "One fine tool handles the lemon zest and Parmesan that brighten and finish the creamy rice."),
        ]
    elif "instant pot smoky black bean soup" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The six-cup thin-liquid ratio, half-full limit and long natural release are written for this common family size."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Fine mesh keeps dry black beans contained while you rinse away dust and check carefully for small stones."),
            ("immersion blender stainless steel", "Immersion blender", "A few controlled pulses thicken the soup while leaving plenty of whole beans for texture."),
        ]
    elif "instant pot chicken cacciatore" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The deglazed wine-and-broth base, ten-minute cycle and staged release are calibrated for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check every bone-in chicken piece away from bone for at least 165°F before serving."),
            ("stainless steel pasta pot colander", "Pasta pot and colander", "Boiling the egg noodles separately keeps them springy while the chicken and tomato sauce pressure-cook."),
        ]
    elif "instant pot dal makhani" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The five-cup thin-water base, half-full bean limit and long natural release are written for this capacity."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Fine mesh keeps whole black gram and kidney beans contained while you rinse and inspect them carefully."),
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad dry surface warms six naan quickly while the finished dal rests off heat."),
        ]
    elif "instant pot hawaiian-style kālua pork" in haystack or "instant pot hawaiian-style kalua pork" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The four equal pork chunks, 1 1/4-cup thin-liquid base and staged release are calibrated for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Temperature plus easy fork-twisting confirms that pork shoulder is both safe and ready to shred."),
            ("stainless steel rice cooker family", "Family-size rice cooker", "It cooks and holds the separate medium-grain rice while pork pressure-cooks and cabbage finishes in the juices."),
        ]
    elif "instant pot thai-style massaman chicken" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1 1/2-cup thin-broth base, six-minute cycle and staged release are calibrated for this common family capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check chicken pieces from several parts of the pot for 165°F before the coconut finish."),
            ("stainless steel rice cooker family", "Family-size rice cooker", "It cooks and holds the jasmine rice separately while the curry pressure-cooks and its coconut sauce reduces."),
        ]
    elif "instant pot lebanese-style mujaddara" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The divided 3 3/4-cup thin-broth ratio, half-full grain limit and two natural releases are written for this capacity."),
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad surface gives three onions room to lose moisture and caramelize while the lentils and rice cook."),
            ("stainless steel mesh colander strainer", "Fine-mesh strainer", "Fine mesh contains lentils and brown rice while you rinse away dust and excess surface starch."),
        ]
    elif "instant pot southern chicken & flat dumplings" in haystack or "instant pot southern chicken and flat dumplings" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The four-cup thin-broth base, eight-minute cycle and staged release are calibrated for this common family capacity."),
            ("wood rolling pin 18 inch", "Wooden rolling pin", "A smooth pin rolls the rested dumpling dough evenly to the thin one-eighth-inch sheet needed for flat strips."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several thigh pieces for 165°F and the finished creamy soup for a safe 165°F reheat."),
        ]
    elif "instant pot ecuadorian-style locro de queso" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The four-cup thin-broth base, potato load and controlled release are written for this capacity."),
            ("stainless steel potato masher", "Stainless-steel potato masher", "Coarse mashing thickens the locro naturally while leaving enough visible potato pieces for texture."),
            ("stainless steel ladle soup", "Stainless-steel soup ladle", "A deep ladle portions the thick potato soup cleanly before avocado, cheese and cilantro are added."),
        ]
    elif "polish potato & cheese pierogi" in haystack or "polish potato and cheese pierogi" in haystack:
        products = [
            ("wood rolling pin 18 inch", "Wooden rolling pin", "A long smooth pin rolls rested dough into an even thin sheet for clean three-inch rounds."),
            ("3 inch round cookie cutter", "3-inch round cutter", "A consistent cutter makes wrappers that take the stated tablespoon of filling and seal at the same rate."),
            ("stainless steel spider strainer", "Spider strainer", "A broad wire basket lifts delicate boiled pierogi without piercing their sealed edges."),
        ]
    elif "sichuan-style mapo tofu" in haystack:
        products = [
            ("14 inch carbon steel wok flat bottom", "Flat-bottom carbon-steel wok", "A broad responsive pan browns pork, blooms chile-bean paste and simmers tofu with minimal stirring."),
            ("silicone wok spatula wide", "Wide silicone wok spatula", "A broad edge folds the sauce around soft tofu cubes with less breakage than a narrow spoon."),
            ("stainless steel rice cooker family", "Family-size rice cooker", "It cooks and holds jasmine rice while the quick tofu-and-pork sauce comes together on the stove."),
        ]
    elif "mexican-style tres leches cake" in haystack:
        products = [
            ("9 by 13 metal baking pan", "9-by-13-inch metal baking pan", "Straight sides support the foam sponge and contain the full three-milk soak during its long chill."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "A 200 to 205°F center confirms the egg-rich sponge is set and ready to absorb milk."),
            ("electric hand mixer stainless beaters", "Electric hand mixer", "Clean beaters build stable egg-white foam for the sponge and medium peaks for the whipped topping."),
        ]
    elif "instant pot ethiopian doro wat" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The 1 1/2-cup thin-broth base, ten-minute cycle and staged release are written for this capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several chicken pieces beside the bone for 165°F before reducing the onion-rich sauce."),
            ("silicone tipped kitchen tongs", "Silicone-tipped tongs", "A secure gentle grip moves hot chicken pieces and hard-cooked eggs without tearing them."),
        ]
    elif "instant pot portuguese caldo verde" in haystack:
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The five-cup thin-broth base, potato load and staged release are calibrated for this family-size pot."),
            ("stainless steel potato masher", "Stainless-steel potato masher", "Coarse mashing thickens the soup while preserving the rustic potato pieces that distinguish caldo verde."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the returned fully cooked chouriço reaches 165°F during the kale-finishing simmer."),
        ]
    elif "hanoi-style bún chả" in haystack or "hanoi-style bun cha" in haystack:
        products = [
            ("12 inch cast iron grill pan", "12-inch grill pan", "A broad ridged surface gives the thin pork patties browned edges without crowding them."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Side-entry readings confirm patties reach 160°F and pork slices reach 145°F before their three-minute rest."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Fine mesh contains thin rice vermicelli while cool water removes excess starch."),
        ]
    elif "sicilian caponata" in haystack:
        products = [
            ("12 inch enameled cast iron skillet", "12-inch enameled skillet", "A broad nonreactive surface browns eggplant in batches and safely handles the vinegar finish."),
            ("stainless steel slotted spoon", "Stainless-steel slotted spoon", "It lifts browned eggplant cleanly while leaving measured oil in the skillet for the aromatics."),
            ("glass food storage containers", "Glass storage containers", "Nonreactive glass suits the acidic make-ahead relish and makes chilled leftovers easy to inspect."),
        ]
    elif "canadian nanaimo bars" in haystack:
        products = [
            ("8 inch square metal baking pan", "8-inch square metal pan", "Straight metal sides form even layers and chill faster for clean sixteen-square portions."),
            ("small offset spatula", "Small offset spatula", "A slim blade levels the custard buttercream and chocolate cap into distinct layers."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "The cocoa-egg base has an explicit 160°F target before the crumb ingredients are added."),
        ]
    elif recipe.get("collection") == "instant-pot":
        products = [
            ("6 quart electric pressure cooker", "6-quart electric pressure cooker", "The recipe timing, minimum liquid, and family-size yield are written around this common capacity."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify chicken, pork, meatballs, and meatloaf safely instead of relying only on programmed pressure time."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Dry, secure grip matters when lifting a hot pot-in-pot bowl, trivet, or foil sling."),
        ]
    elif "chilean-style pastel de choclo" in haystack:
        products = [
            ("9 by 13 baking dish casserole", "9-by-13-inch baking dish", "High sides contain the juicy beef filling beneath the thick basil-corn topping as it bubbles."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify chicken at 165°F, ground beef at 160°F and the assembled casserole at 165°F."),
            ("heavy gauge aluminum half sheet pan", "Rimmed half sheet pan", "Set the filled casserole on a rimmed pan to catch any bubbling juices before they reach the oven floor."),
        ]
    elif "gujarati khaman dhokla" in haystack:
        products = [
            ("stainless steel steamer pot rack", "Steamer pot with rack", "An elevated rack keeps the cake pan above simmering water while steam circulates around it."),
            ("8 inch round cake pan", "8-inch round cake pan", "This diameter gives the chickpea batter the intended depth and fits inside many covered steamers."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Dry secure mitts protect your hands when lifting the hot pan and rack out of the steamer."),
        ]
    elif "indonesian-style gado-gado" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A broad hot surface browns pressed tofu in one layer instead of steaming crowded cubes."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Drain cabbage, sprouts and beans thoroughly so residual blanching water cannot thin the peanut sauce."),
            ("stainless steel saucepan 2 quart", "2-quart saucepan", "Gentle, even heat makes it easier to whisk the peanut-coconut sauce smooth without boiling or splitting it."),
        ]
    elif "ecuadorian-style shrimp ceviche" in haystack:
        products = [
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several shrimp through the thickest part for 145°F before chilling them in the citrus broth."),
            ("stainless steel mixing bowls nesting", "Nonreactive mixing bowls", "Stainless steel safely holds the acidic lime-tomato marinade without absorbing flavors or reacting with citrus."),
            ("stainless steel citrus juicer press", "Citrus press", "Fresh lime and orange juice form the bright brothy base, and a press speeds the measured quantity."),
        ]
    elif "salvadoran-style bean & cheese pupusas" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad heat-steady surface cooks several thick pupusas evenly and develops browned griddle patches."),
            ("countertop blender glass jar", "Countertop blender", "It turns tomato, onion and garlic into the smooth salsa roja served beside the filled masa cakes."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Separate nonreactive bowls keep vinegary curtido, masa dough and bean-cheese filling organized."),
        ]
    elif "austrian wiener schnitzel" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A wide heavy pan holds a stable half-inch layer of frying fat so each thin cutlet can float and ripple."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check each thin veal cutlet from its edge for 145°F followed by the required three-minute rest."),
            ("wire cooling rack half sheet", "Wire rack and sheet pan", "Draining above a rimmed pan preserves the airy crust instead of trapping steam beneath the schnitzel."),
        ]
    elif "egyptian-style basbousa" in haystack:
        products = [
            ("9 by 13 baking dish casserole", "9-by-13-inch metal baking pan", "The broad rectangular pan gives the semolina cake enough surface area for golden edges and sixteen syrup-ready squares."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighing coarse semolina keeps the butter, yogurt and syrup ratio repeatable across brands."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "A center reading near 205°F confirms the yogurt-semolina crumb is set before syrup is poured."),
        ]
    elif "afghan-style potato & scallion bolani" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad heat-steady surface crisps each thin filled flatbread without crowding or hot spots."),
            ("wood rolling pin 18 inch", "Wooden rolling pin", "A long smooth pin rolls each rested dough ball into the thin ten-inch circle needed for a crisp wrapper."),
            ("stainless steel potato masher", "Stainless-steel potato masher", "Coarse mashing leaves enough texture in the dry potato-scallion filling without large pieces that tear dough."),
        ]
    elif "nagasaki-style honey castella" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighed sugar and bread flour keep the foam-leavened sponge repeatable when small errors matter."),
            ("stand mixer balloon whisk", "Stand mixer with whisk", "Steady high-speed whipping builds the whole-egg ribbon before a low-speed finish refines its bubbles."),
            ("8.5 x 4.5 metal loaf pan", "8½-by-4½-inch metal loaf pan", "Check the inside dimensions at the top. A wider 9-by-5-inch pan makes a shorter cake that can finish sooner."),
        ]
    elif "malaysian-style char kway teow" in haystack:
        products = [
            ("14 inch carbon steel wok flat bottom", "14-inch flat-bottom wok", "A broad, fast-heating surface gives noodles and proteins room to sear instead of steaming."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify chicken at 165°F and prawns at 145°F during their separate, brief cooking stages."),
            ("wide stainless steel wok spatula", "Wide wok spatula", "A broad edge lifts and folds fragile flat noodles without chopping them into short pieces."),
        ]
    elif "colombian-style ajiaco" in haystack:
        products = [
            ("heavy bottom stockpot 8 quart", "Heavy 8-quart stockpot", "The wide, steady pot gives ten cups of broth, three potato textures and corn room to simmer without boiling over."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several thighs away from bone for 165°F before shredding them into the soup."),
            ("stainless steel fine mesh skimmer", "Fine-mesh skimmer", "A shallow fine mesh removes foam cleanly while leaving the poaching aromatics and chicken in place."),
        ]
    elif "filipino-style bibingkang galapong" in haystack:
        products = [
            ("jumbo muffin pan 6 cup nonstick", "Jumbo muffin pan", "Deep individual wells support folded banana-leaf liners and reproduce the small wrapped cakes in the photograph."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "A center reading confirms the egg-rich batter is safely set without overbaking the rice-flour crumb."),
            ("stainless steel kitchen tongs long", "Long stainless-steel tongs", "A secure reach makes briefly softening banana leaves over a skillet or low flame safer and more controlled."),
        ]
    elif "nigerian-style party jollof rice" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "A rigid rimmed pan gives six chicken thighs room to brown while containing their seasoned juices."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check every chicken thigh away from bone for at least 165°F instead of relying on color alone."),
            ("heavy bottom dutch oven 5 quart", "Heavy Dutch oven", "A tight lid and steady low heat help the concentrated pepper base steam parboiled rice evenly."),
        ]
    elif "venezuelan cachapas" in haystack:
        products = [
            ("electric nonstick griddle large", "Large nonstick griddle", "A broad moderate-temperature surface cooks two tender corn cakes at once without crowding."),
            ("wide flexible silicone spatula", "Wide flexible spatula", "Full support under each soft cake makes the delicate first turn cleaner and less likely to tear."),
            ("countertop blender glass jar", "Countertop blender", "Brief pulses release enough corn starch to bind the batter while leaving visible kernels for texture."),
        ]
    elif "romanian papanași" in haystack:
        products = [
            ("5 quart heavy dutch oven", "Heavy 5-quart Dutch oven", "Deep sides and steady heat leave safe headroom while keeping two cheese doughnuts submerged without crowding."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "Track oil near 350°F and confirm a test doughnut reaches about 190°F through its cheese center."),
            ("wire cooling rack half sheet", "Wire cooling rack", "Draining above a sheet pan preserves crisp edges better than letting the hot doughnuts sit in absorbed oil."),
        ]
    elif "mumbai-style pav bhaji" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad heat-steady surface reduces the vegetable mash and then griddles the buttered rolls in uncrowded batches."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp controllable blade makes the onion, pepper, cauliflower and garnish prep faster and more even."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Separate bowls keep cooked vegetables, chopped garnishes and split rolls organized before the final mash and toast."),
        ]
    elif "tunisian-style brik" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A wide heavy skillet holds a shallow, temperature-stable layer of oil for crisping one filled pastry at a time."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "Track frying oil near 350°F and verify 160°F when a fully set egg center is needed."),
            ("silicone fish spatula turner", "Thin flexible spatula", "A broad flexible turner supports the delicate filled wrapper when it enters, flips in and leaves the hot oil."),
        ]
    elif "thai mango sticky rice" in haystack:
        products = [
            ("stainless steel mesh colander strainer", "Fine-mesh strainer", "Fine mesh contains small glutinous-rice grains through repeated rinsing and the long soak."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "A quick check around 170°F prevents the sweet coconut syrup from boiling and separating."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp controllable blade peels and slices ripe mangoes cleanly without crushing their soft flesh."),
        ]
    elif "mexican chiles en nogada" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "A rigid rimmed surface contains poblano juices while the skins blister evenly under the broiler."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the ground pork at 160°F and the reheated stuffed chiles at 165°F instead of judging only by color."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Separate bowls keep the walnut soak, roasted poblanos and cooling picadillo organized without absorbing odors."),
        ]
    elif "burmese-style tea leaf salad" in haystack:
        products = [
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "A wide nonreactive bowl gives cabbage, fermented tea dressing and crunchy toppings room to combine without bruising."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp blade produces the very fine cabbage, onion and garlic slices that make the salad easy to toss and eat."),
            ("stainless steel mesh colander strainer", "Fine-mesh strainer", "Fine mesh catches the garlic chips cleanly while preserving the aromatic oil used in the dressing."),
        ]
    elif "dutch stroopwafels" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Equal dough portions press to a consistent thickness, cook evenly and match the recipe's yield."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "A 225 to 230°F syrup target helps the cinnamon caramel stay chewy instead of becoming brittle."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Sturdy bowls handle the yeasted dough, proofing and small-batch ingredient prep without retaining aromas."),
        ]
    elif "senegalese-style chicken yassa" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "A rigid rimmed pan gives bone-in chicken room to brown while containing its lemon-mustard juices."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check every thigh and drumstick away from bone for at least 165°F before arranging the family platter."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "A nonreactive bowl safely holds the citrus marinade and sliced onions without absorbing flavors."),
        ]
    elif "turkish imam bayildi" in haystack or "turkish i̇mam bayıldı" in haystack:
        products = [
            ("9 by 13 baking dish casserole", "9-by-13-inch baking dish", "A snug, deep-sided dish holds four filled eggplants upright and contains their olive-oil tomato braising juices."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp controllable blade stripes and slits the eggplants while handling onions, tomatoes and herbs cleanly."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "It frees the stovetop and keeps the parsley rice warm while the filled eggplants finish braising and rest."),
        ]
    elif "brazilian brigadeiros" in haystack:
        products = [
            ("heavy bottom 2 quart saucepan", "Heavy 2-quart saucepan", "Even heat and visible corners make it easier to scrape condensed milk continuously and spot the clean-path stage."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Portioning about 18 grams per candy produces 24 even brigadeiros with consistent chilling and serving estimates."),
            ("digital probe meat thermometer", "Digital cooking thermometer", "The 220 to 225°F reference gives a second doneness check while the visual clean-path cue remains primary."),
        ]
    elif "novi pazar-style ćevapi" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad, heavy surface holds steady high heat for a browned crust when outdoor grilling is not practical."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check the compact ground-meat centers for 160°F instead of judging doneness only from the browned exterior."),
            ("long stainless steel kitchen tongs", "Long stainless-steel tongs", "Frequent, secure turns brown all sides without piercing or breaking the short sausages."),
        ]
    elif "georgian beet pkhali" in haystack:
        products = [
            ("food processor 8 cup", "8-cup food processor", "Short pulses grind the walnuts and beets to a shapeable texture without turning the mixture oily or smooth."),
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "Even retained heat gives the mchadi corn cakes a crisp golden crust while their centers set."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp blade handles roasted beets, herbs and garnish cleanly while preserving the composed presentation."),
        ]
    elif "norwegian kvæfjordkake" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "The weighed sponge, sugar and almonds make the delicate cake-and-meringue layers repeatable."),
            ("stand mixer balloon whisk", "Stand mixer with whisk", "Steady whipping builds glossy meringue and medium-peak cream without warming either mixture."),
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "The 13-by-18-inch surface keeps the sponge thin enough to bake through beneath its almond meringue."),
        ]
    elif "south african-style lamb bobotie" in haystack:
        products = [
            ("9 by 13 baking dish casserole", "9-by-13-inch baking dish", "The broad dish keeps the lamb layer even so the egg custard sets into a distinct golden cap."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the ground lamb and the finished custard reach 160°F without guessing from color alone."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "It frees the stovetop and keeps the turmeric-raisin rice warm while the bobotie rests after baking."),
        ]
    elif "jamaican ackee & saltfish" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A wide cooking surface softens the peppers and lets saltfish heat evenly before delicate ackee is folded in."),
            ("stainless steel mesh colander strainer", "Fine-mesh colander", "Drain tender canned ackee without losing small pieces, and rinse the slaw vegetables cleanly."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp controllable blade makes even pepper, cabbage, scallion and tomato cuts for the composed platter."),
        ]
    elif "classic passionfruit & berry pavlova" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Exact egg-white and sugar weights give the meringue a repeatable structure and balanced sweetness."),
            ("stand mixer balloon whisk", "Stand mixer with whisk", "Steady medium-high whipping builds a glossy foam while the sugar is added gradually over several minutes."),
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "A flat, rigid pan supports the nine-inch meringue through its long low bake and gentle oven cooling."),
        ]
    elif "palestinian-style musakhan" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "A sturdy rimmed pan gives six chicken pieces room to brown while containing the sumac-spiced juices used to finish the flatbread."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check every thigh and drumstick away from bone for at least 165°F; dark meat is most tender around 175 to 185°F."),
            ("long stainless steel kitchen tongs", "Long stainless-steel tongs", "A secure reach moves hot chicken between the roasting pan and flatbread platter without piercing the crisp skin."),
        ]
    elif "flaky chinese scallion pancakes" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad heat-steady surface browns each eight-inch pancake evenly while leaving enough room to turn it cleanly."),
            ("roomy ceramic mixing bowl", "Roomy mixing bowl", "A heat-safe bowl handles the boiling-water dough, with enough room to stir safely as the hot water meets the flour."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the flour and water ratio consistent so the dough rolls thin without becoming sticky or stiff."),
        ]
    elif "classic canadian butter tarts" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Precise pastry and filling weights keep twelve shells flaky and prevent the fluid brown-sugar custard from overflowing."),
            ("roomy ceramic mixing bowl", "Roomy mixing bowl", "A broad bowl gives the cold pastry mixture space for cutting in butter and later holds the gently whisked maple filling."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection matters when moving a hot metal muffin pan on its supporting sheet pan at 400°F."),
        ]
    elif "indonesian beef rendang" in haystack:
        products = [
            ("enameled cooking pot with lid", "Enameled cooking pot", "A broad heavy pot holds a gentle uncovered braise, then gives the coconut sauce room to reduce and fry without spilling."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade handles the chuck, shallots, chiles, ginger, galangal and garnishes with consistent, controllable cuts."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the chuck has reached the 195 to 205°F range where collagen-rich cubes become fork-tender."),
        ]
    elif "crispy sicilian arancini" in haystack:
        products = [
            ("enameled cooking pot with lid", "Enameled cooking pot", "High sides contain three inches of frying oil and help its temperature recover steadily between batches."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Track the oil near 350°F and verify a test arancino reaches 165°F at its molten center."),
            ("roomy ceramic mixing bowl", "Roomy mixing bowl", "Separate bowls keep the flour, egg wash and panko breading station orderly and complete."),
        ]
    elif "austrian kaiserschmarrn" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad heat-steady skillet browns one tall pancake evenly and provides room to tear and caramelize the pieces."),
            ("roomy ceramic mixing bowl", "Roomy mixing bowl", "Separate clean bowls make it easier to whisk the yolk batter and whip stable egg-white peaks."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the flour and fruit balanced so the pancake stays fluffy and the compote remains spoonable."),
        ]
    elif "classic new england clam chowder" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad, heavy pot renders the bacon evenly and keeps the flour-thickened dairy chowder at a gentle, steady heat."),
            ("immersion blender stainless steel", "Stainless immersion blender", "A few short pulses can thicken the chowder by breaking down part of the cooked potatoes without puréeing every clam and vegetable."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade makes uniform potato, onion, celery and bacon pieces that cook at the same rate."),
        ]
    elif "peruvian lomo saltado" in haystack:
        products = [
            ("cast iron skillet", "12-inch cast-iron skillet", "A wide, thoroughly heated skillet sears the sirloin in uncrowded batches and chars the onion and tomato without steaming them."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "A rice cooker handles the fluffy white rice while the fries roast and the fast beef stir-fry comes together."),
            ("long stainless steel kitchen tongs", "Long stainless-steel tongs", "A secure reach makes it easy to turn the steak strips quickly and toss the vegetables through the glossy sauce."),
        ]
    elif "irish brown soda bread" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the whole-wheat flour, bran and buttermilk balanced so the quick loaf is hearty without becoming dry."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Separate roomy bowls keep the dry mixture and buttermilk mixture organized before the brief final fold."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection matters when reducing the oven temperature and removing a hot metal loaf pan and sheet pan."),
        ]
    elif "cottage cheese frittata" in haystack:
        products = [
            ("cast iron skillet", "Oven-safe cast-iron skillet", "A well-seasoned oven-safe skillet softens the vegetables, sets the egg edges and moves directly into a 375°F oven."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check the center for 160°F so the eggs are safely set while the cottage-cheese frittata remains tender."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "A roomy nonreactive bowl makes it easy to whisk ten eggs and cottage cheese without splashing."),
        ]
    elif "moroccan-style vegetarian harira" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad heavy pot gives lentils room to simmer and keeps the flour-thickened tomato broth at steady heat."),
            ("stainless steel mesh colander strainer", "Stainless mesh colander", "Fine mesh keeps small lentils contained while you rinse away dust and inspect them before cooking."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade makes the fine onion, celery and herb cuts that melt evenly into the soup."),
        ]
    elif "nepali-style spinach vegetable momos" in haystack:
        products = [
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Separate bowls keep the green wrapper dough, cooled vegetable filling and tomato-sesame achar organized."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp blade makes the finely shredded cabbage and tiny mushroom pieces that fit without puncturing thin wrappers."),
            ("large nonslip cutting board", "Large nonslip cutting board", "A stable roomy surface supports vegetable prep, dough portioning and pleating twenty-four dumplings."),
        ]
    elif "hungarian chicken paprikash" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A wide heavy pot browns the chicken in batches and holds a gentle, even braise without crowding the bone-in pieces."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check the thickest chicken away from bone and confirm every piece reaches at least 165°F before it returns to the finished sauce."),
            ("long stainless steel kitchen tongs", "Long stainless-steel tongs", "A secure reach makes it easier to turn browned chicken and move cooked pieces without piercing the meat or splashing hot sauce."),
        ]
    elif "sicilian pasta alla norma" in haystack:
        products = [
            ("stainless steel mesh colander strainer", "Stainless mesh colander", "A roomy mesh colander drains the rigatoni quickly while you preserve the starchy cooking water that gives the sauce its cling."),
            ("chef knife kitchen", "Chef’s knife", "A sharp all-purpose blade makes even eggplant half-moons and thin garlic slices that brown and soften at the same rate."),
            ("large nonslip cutting board", "Large nonslip cutting board", "A stable, roomy surface keeps the broad eggplant slices organized and gives you space to chop the roasted pieces safely."),
        ]
    elif "honey-pistachio baklava" in haystack:
        products = [
            ("9 by 13 baking dish casserole", "9-by-13-inch baking dish", "Straight sides support thirty delicate phyllo layers, while a clear glass dish makes it easy to monitor browning at the edges."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Accurate pistachio, butter and syrup weights keep the filling generous without making the finished diamonds greasy or heavy."),
            ("heat resistant oven mitts", "Heat-resistant oven mitts", "Secure hand protection is essential when moving a hot glass dish and pouring syrup around a freshly baked 350°F pastry."),
        ]
    elif "british beer-battered fish & chips" in haystack:
        products = [
            ("digital probe meat thermometer", "Digital probe thermometer", "Check that the thickest fish reaches 145°F and monitor the frying oil between batches so the coating stays crisp instead of greasy."),
            ("stainless steel bowl colander set", "Stainless bowl-and-colander set", "The bowl mixes cold beer batter while the fitted colander rinses potatoes and helps drain them thoroughly before frying."),
            ("large nonslip cutting board", "Large nonslip cutting board", "A stable, roomy surface makes it easier to cut the potatoes into even chips; sanitize it before using it for cooked food."),
        ]
    elif "weeknight beef bibimbap" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad heat-steady surface cooks the vegetables in quick separate batches, browns the ground beef and fries four eggs without requiring multiple pans."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "It keeps the short-grain rice hot and ready while the individually seasoned beef, vegetables and eggs move through the skillet."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several pieces of ground beef for 160°F and verify fully cooked eggs reach 160°F when pasteurized eggs are not used for soft yolks."),
        ]
    elif "korean beef japchae" in haystack:
        products = [
            ("stainless steel mesh colander strainer", "Stainless mesh colander", "A roomy mesh colander drains the slippery sweet-potato noodles quickly so they stay springy and do not dilute the sesame dressing."),
            ("long stainless steel kitchen tongs", "Long stainless-steel tongs", "Tongs toss the noodles, beef and separately cooked vegetables evenly without chopping the long glass noodles."),
            ("chef knife kitchen", "Chef’s knife", "A sharp all-purpose blade makes uniform carrot, onion, mushroom and beef strips that cook quickly and evenly."),
        ]
    elif "french cherry clafoutis" in haystack:
        products = [
            ("oven safe baking dish", "Oven-safe baking dish", "A shallow three-quart dish gives the custard room to brown at the rim while keeping the cherries visible across the surface."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the flour and cherries precise so the batter sets softly instead of turning cakey or watery."),
            ("heat resistant oven mitts", "Heat-resistant oven mitts", "Secure hand protection is essential when moving a heavy ceramic baking dish and its sheet pan into and out of a 350°F oven."),
        ]
    elif "jamaican-style whole jerk chicken" in haystack:
        products = [
            ("stainless steel kitchen tongs silicone tip", "Long kitchen tongs", "A secure grip lets you rotate and brown the whole bird while keeping your hands clear of direct heat and flare-ups."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check several spots and confirm the breast reaches 165°F and the inner thigh at least 165°F without touching bone."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "A nonreactive bowl contains the citrus-and-chile marinade and keeps raw poultry separate from clean carving and serving tools."),
        ]
    elif "egyptian koshari" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A wide, heavy pot holds a steady 350°F for crisp onion batches and provides room to combine the finished pantry components."),
            ("stainless steel pasta pot colander", "Pasta pot with colander", "A fitted colander makes draining the macaroni and parcooked lentils fast and thorough, which protects the layered dish from excess water."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade turns three onions into even thin slices that fry at the same rate instead of burning at the edges."),
        ]
    elif "classic black forest cake" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Equal gram weights produce level chocolate layers, while precise flour and cocoa measurements keep the sponge moist enough for cherry syrup."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Separate heat-safe bowls keep the cocoa batter, cold stabilized cream and thick cherry filling organized for clean assembly."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection matters when rotating and removing three hot metal cake pans from a 350°F oven."),
        ]
    elif "polish gołąbki" in haystack or "polish golabki" in haystack:
        products = [
            ("9 by 13 baking dish casserole", "9-by-13-inch baking dish", "Close-fitting rows keep the cabbage rolls seam-side down while the covered dish traps the steam that tenderizes every leaf."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp blade cores the cabbage, shaves the thick leaf ribs and makes the fine, even onion pieces needed for the filling and sauce."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check a roll in the middle of the dish and confirm the ground-beef filling reaches 160°F without guessing from color."),
        ]
    elif "vietnamese bánh xèo" in haystack or "vietnamese banh xeo" in haystack:
        products = [
            ("stainless steel kitchen tongs silicone tip", "Long kitchen tongs", "Tongs move the thin pork and shrimp safely between the hot pan and clean plates without piercing or tearing either filling."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowls", "Separate bowls keep the rested rice batter, raw seafood and clean cooked filling organized without cross-contamination."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the pork reaches 145°F and the shrimp 145°F before either filling goes into the fast-cooking crêpes."),
        ]
    elif "bakery-style lemon bars" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the flour-to-butter ratio and thick lemon filling consistent for clean, sturdy layers."),
            ("microplane zester grater stainless", "Fine citrus zester", "A fine zester removes the fragrant yellow peel while leaving the bitter white pith on the lemon."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection matters when pouring filling into a hot metal pan and moving it from a 350°F oven."),
        ]
    elif "san francisco-style cioppino" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad, heavy pot gives the tomato broth room to simmer and the shellfish space to open without crowding."),
            ("stainless steel kitchen tongs silicone tip", "Long kitchen tongs", "Use a secure grip to turn crab clusters, transfer opened shellfish and keep hands clear of the steaming broth."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the thickest fish and shrimp reach 145°F before the seafood becomes dry or rubbery."),
        ]
    elif "provençal ratatouille" in haystack or "provencal ratatouille" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad, heavy pot reduces the tomatoes evenly and holds all the vegetables without crushing their distinct pieces."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade makes consistent eggplant, zucchini, pepper and onion pieces that finish at the same rate."),
            ("large nonslip cutting board", "Large nonslip cutting board", "A stable, roomy surface keeps four kinds of chopped vegetables organized and makes batch prep safer."),
        ]
    elif "molten dark chocolate cakes" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the chocolate, butter and small flour quantity precise so the cakes set outside while staying molten inside."),
            ("stainless steel mixing bowls nesting", "Heat-safe mixing bowls", "Separate bowls simplify melting chocolate, whipping the batter and tempering the vanilla custard without cross-contamination."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection matters when removing four small, very hot ramekins from a 425°F oven and turning out the cakes."),
        ]
    elif "taiwanese-style red-braised beef noodle soup" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A heavy, tight-lidded pot browns the beef evenly and holds a steady low simmer while the chuck becomes fork-tender."),
            ("stainless steel pasta pot colander", "Pasta pot with colander", "Cooking and draining the wheat noodles separately keeps the red-braised broth clear and prevents leftover noodles from swelling."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the beef is safely above 145°F and near the 195 to 205°F range where collagen-rich chuck turns tender."),
        ]
    elif "greek spanakorizo" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad, heavy pot gives the spinach room to wilt and keeps the rice at a gentle, even simmer."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose knife makes quick work of the onion, scallions, spinach and generous handful of fresh dill."),
            ("microplane zester grater stainless", "Fine citrus zester", "A fine zester captures fragrant lemon peel without the bitter white pith before the juice brightens the finished rice."),
        ]
    elif "pastéis de nata" in haystack or "pasteis de nata" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the flour slurry, sugar syrup and twelve portions of puff pastry consistent."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowl set", "Heat-safe bowls make it easier to temper and strain the warm custard without spills or scrambled yolk."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection matters when rotating and removing a metal muffin pan from a fully preheated 500°F oven."),
        ]
    elif "green chicken pozole" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad heavy pot holds the chicken, hominy and green broth comfortably while maintaining a gentle, even simmer."),
            ("immersion blender stainless steel", "Immersion blender", "Blend the roasted tomatillos, chiles, herbs and pepitas into a cohesive green sauce with less transfer and cleanup."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the thickest chicken pieces reach 165°F before shredding without cutting every piece open."),
        ]
    elif "adjarian khachapuri" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "A sturdy inverted pan preheated to 500°F gives both cheese-filled bread boats a strongly browned, crisp underside."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the supple dough and two equal cheese fillings consistent without adding excess flour."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand and forearm protection matters when working around a preheated metal pan at 500°F."),
        ]
    elif "lemon posset" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Accurate cream, sugar and lemon measurements protect the acid-to-dairy balance that lets posset set without gelatin."),
            ("microplane zester grater stainless", "Fine citrus zester", "A fine zester removes fragrant yellow peel while leaving the bitter white pith behind."),
            ("stainless steel mixing bowls nesting", "Heat-safe mixing bowls", "A stable bowl makes straining and portioning the hot lemon cream into six ramekins cleaner and safer."),
        ]
    elif "shrimp étouffée" in haystack or "shrimp etouffee" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad heavy pot cooks the roux and Cajun trinity evenly, then holds the shrimp in a shallow layer for gentle, even poaching."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "A rice cooker can handle the long-grain and wild-rice pilaf hands-off while the étouffée gravy develops."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the thickest shrimp reach 145°F, then stop cooking before their texture turns firm and rubbery."),
        ]
    elif "okonomiyaki" in haystack and "pork" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad, heat-steady surface builds crisp golden bases on two cabbage pancakes without crowding."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowl set", "A broad bowl gives five packed cups of cabbage room to fold into the light batter without crushing the shreds."),
            ("stainless steel mandoline slicer", "Mandoline slicer", "Uniform fine cabbage shreds steam tender on schedule; always use the slicer's included hand guard near the blade."),
        ]
    elif "panna cotta" in haystack and "vanilla" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Precise dairy, sugar and gelatin measurements protect the delicate balance between a clean unmold and a tender wobble."),
            ("digital probe meat thermometer", "Instant-read thermometer", "A quick temperature check makes it easy to stop heating the vanilla dairy at 170 to 180°F, safely below a boil."),
            ("stainless steel mixing bowls nesting", "Heat-safe mixing bowls", "A medium bowl gives the gelatin room to bloom evenly before the hot vanilla cream is whisked in."),
        ]
    elif "beef stew" in haystack and "mushroom" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A heavy, tight-lidded pot holds steady heat through the long 325°F braise and gives two pounds of beef room to brown in batches."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp all-purpose blade makes consistent beef, potato, carrot, celery and mushroom pieces that become tender at the same rate."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Check that the chuck is safely above 145°F and near the 195 to 205°F range where collagen-rich cubes become fork-tender."),
        ]
    elif "halloumi" in haystack and "crispy chickpea" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "Direct contact with a rigid preheated surface dries and browns two cans of chickpeas without crowding."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowl set", "A broad bowl leaves enough room to dress delicate greens and tomatoes without crushing them beneath the warm toppings."),
            ("stainless steel kitchen tongs silicone tip", "Silicone-tip kitchen tongs", "Tongs turn the halloumi cubes neatly so multiple sides brown before the cheese firms."),
        ]
    elif "chia pudding" in haystack and "almond butter" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighing chia seeds and toppings keeps four meal-prep portions equally creamy and satisfying."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowl set", "A medium bowl gives the chia mixture enough surface area for the essential second whisk that prevents clumps."),
            ("glass meal prep containers locking lids", "Lidded meal-prep containers", "Individual covered containers keep the pudding safely chilled and make the four breakfasts genuinely grab-and-go."),
        ]
    elif "butter chicken" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "A rigid rimmed pan carries the yogurt-marinated chicken safely beneath the broiler without warping or spilling hot drips."),
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A broad heavy pot softens the onion evenly and keeps the tomato-cream sauce at a gentle, steady simmer."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the thickest chicken pieces reach 165°F without cutting through the browned yogurt coating."),
        ]
    elif "spinach" in haystack and "feta lattice pie" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Accurate spinach, feta and pastry weights keep the filling substantial without overwhelming the crisp lattice crust."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowl set", "A roomy bowl makes it easier to distribute feta, herbs and eggs through four packed cups of dry spinach without crushing the cheese."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection helps when rotating and lifting the hot, deep pan without damaging its crisp lattice top."),
        ]
    elif "sticky toffee pudding" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighing the sticky dates and flour keeps eight individual puddings moist and consistent."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowl set", "Separate bowls keep the date soak and dry ingredients organized before the quick batter is folded together."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "A secure grip matters when moving a sheet pan filled with eight hot ramekins and turning out the warm puddings."),
        ]
    elif "salmon piccata" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A broad, heat-steady surface browns four salmon portions cleanly and leaves room to emulsify the lemon-caper sauce."),
            ("stainless steel pasta pot colander", "Pasta pot and colander", "Drain linguine quickly while reserving the starchy water needed to bind the pan sauce."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the thickest part of each salmon fillet reaches 145°F without cutting open its golden surface."),
        ]
    elif "sweet potato" in haystack and "mushroom" in haystack and "fajita" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pans", "Two preheated rimmed pans give sweet potatoes and mushrooms enough hot surface to brown instead of steam."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp, controllable blade makes even sweet-potato sticks, mushroom slices and pepper strips that roast at the same rate."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip and forearm coverage matter when loading and rotating sheet pans preheated to 450°F."),
        ]
    elif "pumpkin mini muffins" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep the flour and sugar accurate for a tender mini-muffin crumb."),
            ("stainless steel mixing bowls nesting", "Stainless mixing bowl set", "Separate bowls keep the dry mix, pumpkin batter, melted butter and cinnamon sugar organized."),
            ("stainless steel measuring scoops set", "Stainless measuring scoops", "A small scoop portions 24 wells evenly so the mini muffins bake and brown together."),
        ]
    elif "chicken pho" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A heavy pot holds the chicken and aromatics comfortably while maintaining the gentle simmer needed for clear broth."),
            ("stainless steel pasta pot colander", "Stainless-steel colander", "Drain rice noodles thoroughly and keep their excess starch out of the finished broth."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp blade handles ginger, onions, herbs and chile cleanly without bruising the garnishes."),
        ]
    elif "french onion soup" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A wide heavy pot gives three pounds of onions room to caramelize evenly and holds the finished broth."),
            ("microplane zester grater stainless", "Fine cheese grater", "Finely grated Gruyère and Parmesan melt into an even bubbling cap instead of heavy clumps."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection is essential when moving a sheet pan loaded with extremely hot soup crocks."),
        ]
    elif "coconut-lemon meringue pie" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Accurate crumb and coconut weights keep the crust cohesive without becoming greasy."),
            ("stainless steel mixing bowls nesting", "Heat-safe mixing bowls", "A clean heat-safe bowl is necessary for warming and whipping the Swiss meringue over simmering water."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "A secure grip helps when handling the hot crust, toasted coconut and saucepan during assembly."),
        ]
    elif "margherita pizza" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pan", "Preheating a sturdy inverted pan gives the pizza a broad, intensely hot surface for a crisper underside."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure hand protection matters when transferring the pizza around a sheet pan held at 500°F."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighing the dough and cheese keeps the topping ratio balanced and the center from becoming overloaded."),
        ]
    elif "kimchi fried rice" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A broad heat-steady surface lets cold rice fry in a thin layer instead of steaming into clumps."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "Cook and cool the rice ahead, then use the cooker again when doubling the batch for meal prep."),
            ("large nonslip cutting board", "Large nonslip cutting board", "A stable board contains kimchi brine while leaving room to separate scallion whites from their green garnish."),
        ]
    elif "pear frangipane tart" in haystack:
        products = [
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "A secure grip helps when lifting the hot tart pan without pressing against its removable base."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Gram weights keep both flours and the frangipane ratio precise for a crisp shell and tender filling."),
            ("stainless steel mixing bowls nesting", "Nesting mixing bowls", "Separate bowls keep the frangipane, sliced pears and warm glaze organized without crowding the counter."),
        ]
    elif "thai basil beef" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch cast-iron skillet", "A wide, heat-steady skillet browns the beef quickly and leaves room to fry crisp-edged eggs."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "Hands-off jasmine rice can cook while the sauce is mixed and the basil beef comes together."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Confirm the ground beef reaches 160°F without cooking away all of its moisture."),
        ]
    elif "eggplant parmesan" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy half-sheet pans", "Two broad rimmed pans let the breaded eggplant bake in one uncrowded layer for a crisper crust."),
            ("9 by 13 baking dish casserole", "9-by-13-inch baking dish", "Straight sides hold the layered eggplant, tomato sauce, and cheese neatly for clean square portions."),
            ("microplane zester grater stainless", "Fine cheese grater", "Finely grated Parmesan distributes evenly through the breading and over the finished casserole."),
        ]
    elif "orange-almond cake" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weights keep the almond-flour and orange-purée ratios precise in this flourless batter."),
            ("stainless steel mixing bowls nesting", "Nesting mixing bowls", "Separate bowls make it easy to whisk the dry ingredients, eggs, and citrus syrup without crowding."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "A secure grip helps when moving the hot springform pan and its supporting sheet pan."),
        ]
    elif "pork adobo" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A heavy, tight-lidded pot browns the pork evenly and holds the gentle simmer needed for tender shoulder and belly."),
            ("rice cooker family stainless inner pot", "Family-size rice cooker", "Reliable steamed rice can finish hands-off while the adobo braises and its sauce reduces."),
            ("stainless steel kitchen tongs silicone tip", "Kitchen tongs", "Turn browned pork and glaze the braised pieces without crushing the tender meat."),
        ]
    elif "herb falafel" in haystack:
        products = [
            ("food processor 12 cup", "12-cup food processor", "Short pulses create the coarse chickpea-and-herb texture that holds together without becoming dense."),
            ("stainless steel mixing bowls nesting", "Nesting mixing bowls", "Separate bowls keep the soaked chickpeas, falafel mixture, and lemon-tahini sauce organized."),
            ("stainless steel kitchen tongs silicone tip", "Long kitchen tongs", "A long, secure grip helps manage pita and the draining rack while keeping hands clear of hot oil."),
        ]
    elif "cinnamon rolls" in haystack:
        products = [
            ("stand mixer tilt head", "Stand mixer", "A mixer fitted with its dough hook provides steady kneading while the butter is added gradually."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weight measurements keep the high-hydration dough soft instead of accidentally flour-heavy."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "A secure grip matters when rotating and lifting the hot 9-by-13-inch pan."),
        ]
    elif "lamb tagine" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "6-quart Dutch oven", "A heavy, tight-lidded pot maintains the gentle, even simmer that turns lamb shoulder fork-tender."),
            ("digital probe meat thermometer", "Digital probe thermometer", "Check that the largest lamb pieces reach the collagen-melting braising range without repeatedly cutting them."),
            ("stainless steel kitchen tongs silicone tip", "Kitchen tongs", "Turn and transfer browned lamb cleanly while keeping hands clear of hot oil."),
        ]
    elif "shrimp summer rolls" in haystack:
        products = [
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp, controllable blade makes even vegetable matchsticks and cleanly halves poached shrimp."),
            ("large nonslip cutting board", "Large nonslip cutting board", "A stable, roomy surface keeps herbs, vegetables, noodles, and cooked shrimp organized for rolling."),
            ("stainless steel mixing bowls nesting", "Nesting mixing bowls", "Separate bowls simplify cooling shrimp, holding noodles, and mixing the peanut-hoisin sauce."),
        ]
    elif "tiramisu cups" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weight measurements keep the yolk, sugar, mascarpone, and ladyfinger ratios precise."),
            ("stainless steel mixing bowls nesting", "Heat-safe mixing bowls", "Separate bowls are useful for the cooked yolk base, mascarpone, and whipped cream."),
            ("stainless steel measuring scoops set", "Stainless measuring scoops", "Consistent small measures keep the espresso, vanilla, and cocoa balanced across six cups."),
        ]
    elif "seafood paella" in haystack:
        products = [
            ("12 inch cast iron skillet", "Wide 12-inch skillet", "A broad, heat-steady cooking surface keeps the rice shallow enough to cook evenly and form socarrat."),
            ("stainless steel kitchen tongs", "Stainless-steel kitchen tongs", "Lift and place hot shellfish without crushing shells or disturbing the rice bed."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip matters when rotating and carrying a heavy skillet filled with hot rice and seafood."),
        ]
    elif "croque madame" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A broad, heat-steady skillet crisps two sandwiches at a time and then fries the eggs evenly."),
            ("8 inch chef knife kitchen", "8-inch chef’s knife", "A sharp, controllable knife handles the shallot, trims bread, and halves crisp sandwiches cleanly."),
            ("stainless steel mixing bowls nesting", "Nesting mixing bowls", "Separate bowls keep grated cheese, salad greens, and vinaigrette organized for fast assembly."),
        ]
    elif "chocolate-walnut layer cake" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weight measurements keep the cocoa batter even and divide it accurately among three pans."),
            ("stainless steel mixing bowls nesting", "Roomy mixing bowls", "Use separate heat-safe bowls for the batter, ganache, and whipped walnut filling."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip and forearm coverage help when rotating three hot cake pans."),
        ]
    elif "katsu" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A heavy skillet holds steady heat for crisp, even shallow-frying."),
            ("digital probe meat thermometer", "Digital probe thermometer", "Verify the chicken reaches 165°F without cutting through the crust."),
            ("stainless steel kitchen tongs silicone tip", "Kitchen tongs", "Turn breaded cutlets with control while keeping hands clear of hot oil."),
        ]
    elif "red lentil soup" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "Dutch oven", "A wide, heavy pot gives vegetables room to soften and lentils a steady simmer."),
            ("immersion blender stainless steel", "Immersion blender", "Purée the soup in its pot with less transfer and cleanup."),
            ("8 inch chef knife kitchen", "Chef’s knife", "A sharp, comfortable knife makes quick work of the onion, carrot, and potato."),
        ]
    elif "pad thai-style" in haystack:
        products = [
            ("stainless steel pasta pot colander", "Stainless colander", "Drain soaked rice noodles completely so the sauce clings instead of turning watery."),
            ("stainless steel kitchen tongs silicone tip", "Kitchen tongs", "Lift and turn delicate rice noodles without chopping or crushing them."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify shrimp reach 145°F and the egg reaches 160°F without overcooking the seafood."),
        ]
    elif "butter beans" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A wide cooking surface reduces the tomato sauce quickly while giving large beans room to stay whole."),
            ("8 inch chef knife kitchen", "Chef’s knife", "A sharp, controllable knife handles the fine onion dice and thin garlic slices cleanly."),
            ("large nonslip cutting board", "Large cutting board", "A stable prep surface keeps the onion, garlic, and toasted bread organized."),
        ]
    elif "carrot snacking cake" in haystack:
        products = [
            ("stainless steel measuring scoops set", "Stainless measuring scoops", "Measure flour, spices, sugar, vanilla, and lemon consistently for a reliable crumb and frosting."),
            ("stainless steel mixing bowls nesting", "Roomy mixing bowl", "Extra room makes it easier to fold in finely grated carrots without overmixing the batter."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip and forearm coverage help when turning out a hot 9-inch cake pan."),
        ]
    elif "palak paneer" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A wide, heat-steady skillet browns paneer without crowding and gives the tomato masala room to reduce."),
            ("immersion blender stainless steel", "Immersion blender", "Purée the cooled spinach in a tall container with less transfer and cleanup."),
            ("8 inch chef knife kitchen", "Chef’s knife", "A sharp, controllable knife handles the fine aromatics and uniform paneer cubes cleanly."),
        ]
    elif "shish tawook" in haystack:
        products = [
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the largest chicken pieces reach 165°F without cutting every skewer open."),
            ("stainless steel kitchen tongs silicone tip", "Long kitchen tongs", "Turn hot skewers and oil the grill grate while keeping hands clear of direct heat."),
            ("stainless steel mixing bowls nesting", "Nesting mixing bowls", "Use separate bowls for raw-chicken marinade and the finished garlic yogurt to avoid cross-contamination."),
        ]
    elif "cinnamon-apple tart" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weight measurements keep the shortcrust flour and sugar ratio precise and repeatable."),
            ("stainless steel mixing bowls nesting", "Roomy mixing bowl", "A broad bowl makes cutting cold butter into flour and tossing delicate apple slices easier."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip helps when moving the hot removable-bottom tart pan on its supporting sheet pan."),
        ]
    elif "shrimp" in haystack and "grits" in haystack:
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A wide, heat-steady skillet sears the shrimp quickly and reduces the smoky tomato sauce without crowding."),
            ("digital probe meat thermometer", "Instant-read thermometer", "Verify the shrimp reach 145°F before they turn firm and rubbery."),
            ("stainless steel measuring scoops set", "Stainless measuring scoops", "Keep the grits-to-liquid ratio and small seasoning quantities consistent."),
        ]
    elif "mushroom risotto" in haystack:
        products = [
            ("enameled dutch oven 6 quart", "Wide Dutch oven", "A heavy, broad pot gives mushrooms room to brown and Arborio rice a steady simmer."),
            ("microplane zester grater stainless", "Fine grater", "Finely grated Parmesan melts smoothly into the risotto instead of clumping."),
            ("stainless steel kitchen tongs silicone tip", "Kitchen tongs", "Turn and transfer browned mushroom slices without crushing them."),
        ]
    elif "basque cheesecake" in haystack:
        products = [
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weight measurements keep the sugar and flour ratio precise for a custardy set."),
            ("stainless steel mixing bowls nesting", "Roomy mixing bowl", "A large, stable bowl gives the dairy and eggs space to blend smoothly without splashing."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip matters when moving a tall parchment-lined pan on a hot sheet pan."),
        ]
    elif "sheet pan" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Half-sheet pans", "Heavy-gauge, rimmed pans give food room to roast."),
            ("digital probe meat thermometer", "Digital probe thermometer", "Check food safely without cutting into every piece."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Grip and forearm coverage matter when moving a loaded pan."),
        ]
    elif "karelian pies" in haystack or "karjalanpiirakat" in haystack:
        products = [
            ("heavy gauge aluminum half sheet pan", "Heavy rimmed sheet pan", "Preheating the pan upside down creates a flat, heat-steady deck that sets the thin rye bottoms before the rice filling dries."),
            ("french rolling pin tapered", "Tapered rolling pin", "A slim tapered pin gives precise pressure control when rolling twelve small rye ovals to an even 1/16 inch."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Weighing 25-gram dough portions and 55-gram filling portions keeps every pleated pie on the same baking schedule."),
        ]
    elif "afghan firni" in haystack or "firnee" in haystack:
        products = [
            ("3 quart heavy bottom saucepan", "3-quart heavy saucepan", "A heavy, pale-interior pan distributes gentle heat and makes scorching or brown flecks easy to spot while the milk thickens."),
            ("stainless steel balloon whisk", "Balloon whisk", "A full-size whisk reaches the pan corners and keeps the cornstarch slurry moving as it gels."),
            ("fine mesh sieve 6 inch", "Fine-mesh sieve", "Straining the hot pudding removes any stubborn starch beads before the firni sets in its serving bowls."),
        ]
    elif "sri lankan egg hoppers" in haystack or "bittara appa" in haystack:
        products = [
            ("7 inch hopper pan with lid", "7-inch hopper pan with lid", "The small rounded bowl and close lid create the deep center, crisp lacy rim and trapped steam that distinguish a hopper from a flat pancake."),
            ("large glass mixing bowl with lid", "Large covered mixing bowl", "A transparent, nonreactive bowl makes the one-third rise and fine fermentation bubbles easy to judge without disturbing the batter."),
            ("thin edge silicone spatula heat resistant", "Thin-edge silicone spatula", "A flexible heat-safe edge releases the fragile crisp rim from two points without scratching a seasoned or nonstick hopper pan."),
        ]
    elif "ukrainian vinegret" in haystack or "vinehret beet" in haystack:
        products = [
            ("4 quart stainless steel saucepan with lid", "4-quart covered saucepan", "A measured, lidded saucepan gives whole roots enough water and headroom for an even simmer without crowding or boilover."),
            ("8 inch chef knife kitchen", "8-inch chef's knife", "A sharp, balanced blade turns fully chilled beets, potatoes and carrots into the clean 3/8-inch dice that define this salad."),
            ("large nonslip cutting board", "Large nonslip cutting board", "A stable washable surface keeps the root-vegetable prep controlled and provides enough room to cut the beets last without staining the other vegetables."),
        ]
    elif "trinidadian doubles" in haystack or "trini doubles" in haystack:
        products = [
            ("4 quart heavy dutch oven deep frying", "Heavy 4-quart frying pot", "A stable heavy pot holds a controlled 1-inch oil depth and recovers heat quickly between the twelve thin bara."),
            ("clip on deep fry thermometer 400 degrees", "Clip-on frying thermometer", "Continuous temperature feedback keeps the oil in the 350 to 365°F window that cooks bara through while preserving a soft, flexible finish."),
            ("stainless steel spider strainer frying", "Stainless-steel spider strainer", "A wide wire basket lifts each delicate bara quickly, drains excess oil and keeps hands farther from the hot surface."),
        ]
    elif "osso buco" in haystack or "ossobuco" in haystack:
        products = [
            ("wide 6 quart enameled dutch oven braiser", "Wide 6-quart Dutch oven", "A broad, heavy vessel browns four shanks in batches, holds them in one layer and maintains the quiet covered braise that turns connective tissue tender."),
            ("4 quart heavy saucepan risotto", "Heavy 4-quart risotto saucepan", "A responsive, heavy-bottomed pan gives the rice room to move while keeping hot stock additions at a steady simmer."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe confirms the veal has cleared the 145°F safety minimum while the separate skewer test determines whether collagen has softened."),
        ]
    elif "pad see ew" in haystack:
        products = [
            ("14 inch flat bottom carbon steel wok", "14-inch flat-bottom wok", "A broad, responsive surface restores heat quickly between batches and gives the wide rice noodles direct contact for caramelized edges."),
            ("wide stainless steel wok spatula", "Wide wok spatula", "A broad, thin edge lifts fragile noodle ribbons from underneath so they turn without being chopped or stirred into clumps."),
            ("instant read food thermometer thin probe", "Thin-probe instant-read thermometer", "A slim probe verifies the thickest chicken strip reaches 165°F without relying on browning or cutting every piece."),
        ]
    elif any(term in haystack for term in ["soup", "chili", "stew"]):
        products = [
            ("enameled dutch oven 6 quart", "Dutch oven", "A wide, heavy pot for browning and steady simmering."),
            ("immersion blender stainless steel", "Immersion blender", "Blend soups in the pot with less transfer and cleanup."),
            ("digital probe meat thermometer", "Digital probe thermometer", "Verify doneness instead of guessing."),
        ]
    elif any(term in haystack for term in ["pasta", "orzo", "noodle"]):
        products = [
            ("stainless steel pasta pot colander", "Pasta pot and colander", "Choose stable handles and a size that fits the dinners you actually cook."),
            ("microplane zester grater stainless", "Fine grater", "Useful for citrus, hard cheese, garlic and finishing details."),
            ("stainless steel kitchen tongs silicone tip", "Kitchen tongs", "A dependable tool for tossing, turning and serving."),
        ]
    elif any(term in haystack for term in ["eggplant", "aubergine"]):
        products = [
            ("8 inch chef knife kitchen", "Chef’s knife", "A sharp, comfortable knife makes scoring eggplant and chopping herbs easier."),
            ("large nonslip cutting board", "Nonslip cutting board", "A roomy, stable prep surface keeps large vegetables under control."),
            ("stainless steel mixing bowls nesting", "Mixing bowls", "Useful for salting vegetables, whisking glaze, and holding toppings."),
        ]
    elif any(term in haystack for term in ["salad", "slaw"]):
        products = [
            ("8 inch chef knife kitchen", "Chef’s knife", "A sharp, comfortable knife makes quick work of vegetables and herbs."),
            ("large nonslip cutting board", "Nonslip cutting board", "A roomy, stable prep surface keeps chopping organized."),
            ("stainless steel mixing bowls nesting", "Mixing bowls", "A large bowl gives salads room to toss without bruising the ingredients."),
        ]
    elif any(term in haystack for term in ["pie", "cobbler", "pastry", "dessert"]):
        products = [
            ("stainless steel measuring scoops set", "Stainless measuring scoops", "A nested set keeps flour, cornmeal and sugar measurements consistent."),
            ("stainless steel mixing bowls nesting", "Mixing bowls", "Use separate bowls for fillings and pastry or cobbler topping."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Secure grip and forearm coverage help when moving hot bakeware."),
        ]
    elif any(term in haystack for term in ["roast", "baked", "oven"]):
        products = [
            ("heavy gauge aluminum half sheet pan", "Half-sheet pans", "Heavy-gauge, rimmed pans give food room to roast."),
            ("digital probe meat thermometer", "Digital probe thermometer", "Check food safely without cutting into every piece."),
            ("silicone oven mitts heat resistant", "Heat-safe oven mitts", "Grip and forearm coverage matter when moving a loaded pan."),
        ]
    elif any(term in haystack for term in ["rice", "bowl", "meal prep"]):
        products = [
            ("rice cooker family stainless inner pot", "Rice cooker", "Compare capacity, cleanup and a simple keep-warm function."),
            ("glass meal prep containers locking lids", "Glass storage containers", "A small matching system stacks better than forty mystery lids."),
            ("digital kitchen scale grams ounces", "Digital kitchen scale", "Fast, repeatable portions and better baking accuracy."),
        ]
    elif any(term in haystack for term in ["skillet", "frittata", "egg", "breakfast"]):
        products = [
            ("12 inch cast iron skillet", "12-inch skillet", "A versatile size for browning, baking and family portions."),
            ("silicone fish spatula turner", "Thin flexible spatula", "Slides under eggs and delicate food without a wrestling match."),
            ("stainless steel mixing bowls nesting", "Nesting mixing bowls", "One sturdy set handles prep without multiplying cabinet clutter."),
        ]
    else:
        products = [
            ("digital probe meat thermometer", "Digital probe thermometer", "Replace doneness guesses with a clear temperature reading."),
            ("8 inch chef knife kitchen", "8-inch chef's knife", "Prioritize comfortable grip, controllable weight and easy maintenance."),
            ("large nonslip cutting board", "Large cutting board", "Enough stable workspace makes prep faster and safer."),
        ]
    cards = "".join(amazon_link(*product) for product in products)
    guide_links = ""
    if recipe.get("slug") == "nagasaki-style-honey-castella-cake":
        guide_links = f'''<p>Compare features before replacing gear you already have: <a href="{href('/guides/stand-mixer-size-guide/')}">stand mixer size guide</a> and <a href="{href('/guides/digital-kitchen-scale-guide/')}">digital kitchen scale guide</a>.</p>'''
    return f'''<div class="recipe-panel recipe-shop" id="recipe-equipment" style="scroll-margin-top:100px"><p class="eyebrow">Useful kitchen gear</p><h2>Tools that make this easier.</h2>
      <p>Compare the function and specifications first; skip anything your kitchen already handles well.</p>
      <div class="disclosure-box"><strong>Paid links:</strong> As an Amazon Associate I earn from qualifying purchases. You pay no additional cost.</div>
      <div class="shop-grid">{cards}</div>
      {guide_links}
    </div>'''

def newsletter_block() -> str:
    return f'''<section class="section-tight">
      <div class="wrap">
        <div class="newsletter">
          <div class="newsletter-grid">
            <div><p class="eyebrow">The useful email</p><h2>Dinner ideas worth opening.</h2><p>New recipes, a five-night shortcut, and one useful kitchen idea. No daily inbox ambush.</p></div>
            <form class="newsletter-form" action="https://formsubmit.co/{esc(FORM_EMAIL)}" method="POST">
              <input type="email" name="email" required placeholder="you@example.com" aria-label="Email address">
              <input class="honeypot" type="text" name="_honey" tabindex="-1" autocomplete="off">
              <input type="hidden" name="_subject" value="DishGal newsletter signup">
              <button class="btn btn-primary" type="submit">Join free</button>
            </form>
          </div>
        </div>
      </div>
    </section>'''

def recipe_schema(recipe) -> dict:
    instructions = [
        {"@type": "HowToStep", "name": step.get("name", f"Step {i+1}"), "text": step.get("text", "")}
        for i, step in enumerate(recipe.get("instructions", []))
    ]
    total = int(recipe.get("total_minutes", int(recipe.get("prep_minutes", 0)) + int(recipe.get("cook_minutes", 0))))
    tags = [str(tag) for tag in recipe.get("tags", [])]
    diet_map = {
        "vegetarian": "https://schema.org/VegetarianDiet",
        "vegan": "https://schema.org/VeganDiet",
        "gluten-free": "https://schema.org/GlutenFreeDiet",
    }
    suitable_diets = [diet_map[tag] for tag in tags if tag in diet_map]
    schema = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": recipe.get("title", ""),
        "description": recipe.get("dek", ""),
        "image": [recipe.get("image", "")],
        "author": {"@type": "Organization", "name": "DishGal"},
        "datePublished": recipe.get("date_published", "2026-08-17"),
        "dateModified": recipe.get("date_modified", recipe.get("date_published", "2026-08-17")),
        "prepTime": f"PT{int(recipe.get('prep_minutes',0))}M",
        "cookTime": f"PT{int(recipe.get('cook_minutes',0))}M",
        "totalTime": f"PT{total}M",
        "recipeYield": f"{recipe.get('servings',4)} servings",
        "recipeCategory": COLLECTION_META.get(
            recipe.get("collection", ""),
            (pretty_slug(recipe.get("collection", "recipe")), "", ""),
        )[0],
        "keywords": ", ".join(tags),
        "recipeIngredient": recipe.get("ingredients", []),
        "recipeInstructions": instructions,
        "nutrition": {"@type": "NutritionInformation", "calories": f"{recipe.get('calories','')} calories"},
        "url": canonical("/recipes/" + recipe["slug"] + "/"),
        "mainEntityOfPage": canonical("/recipes/" + recipe["slug"] + "/"),
        "isPartOf": {"@type": "WebSite", "name": "DishGal", "url": SITE_URL},
    }
    if suitable_diets:
        schema["suitableForDiet"] = suitable_diets
    return schema

def collection_schema(title: str, description: str, path: str, recipes) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": title,
        "description": description,
        "url": canonical(path),
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(recipes),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": index + 1,
                    "url": canonical("/recipes/" + recipe["slug"] + "/"),
                    "name": recipe.get("title", "Recipe"),
                }
                for index, recipe in enumerate(recipes)
            ],
        },
    }

def related_recipes(recipe, limit=4):
    recipe_tags = {str(tag).lower() for tag in recipe.get("tags", [])}
    recipe_protein_set = set(recipe_proteins(recipe))
    scored = []
    for candidate in RECIPES:
        if candidate["slug"] == recipe["slug"]:
            continue
        candidate_tags = {str(tag).lower() for tag in candidate.get("tags", [])}
        score = 0
        if candidate.get("collection") == recipe.get("collection"):
            score += 5
        score += 2 * len(recipe_tags.intersection(candidate_tags))
        score += 3 * len(recipe_protein_set.intersection(recipe_proteins(candidate)))
        tie_break = hashlib.sha256(candidate["slug"].encode("utf-8")).hexdigest()
        scored.append((-score, tie_break, candidate))
    return [candidate for _, _, candidate in sorted(scored)[:limit]]

def build_home():
    mixed_recipes = stable_recipe_mix(RECIPES)
    featured = mixed_recipes[:8]
    hero = mixed_recipes[0]
    collections = {r.get("collection", "") for r in RECIPES if r.get("collection")}
    groups = [
        ("By time and cooking method", ["30-minute", "quick", "one-pot", "sheet-pan", "instant-pot", "slow-cooker", "air-fryer"]),
        ("By dinner need", ["budget", "family", "vegetarian", "vegan", "high-protein", "weeknight", "weekend"]),
        ("By main ingredient", ["chicken", "beef", "ground-beef", "ribeye", "pork", "seafood"]),
        ("Breakfast, baking and more", ["breakfast", "brunch", "baking", "dessert", "desserts"]),
    ]
    grouped = {slug for _, slugs in groups for slug in slugs}
    remaining = sorted(collections - grouped)
    if remaining:
        groups.append(("More recipe collections", remaining))
    collection_html = []
    for heading, slugs in groups:
        cards = []
        for slug in slugs:
            ingredient_group = heading == "By main ingredient"
            if ingredient_group and slug not in dict(active_ingredient_hubs()):
                continue
            if not ingredient_group and slug not in collections:
                continue
            title, _, icon = COLLECTION_META.get(slug, (pretty_slug(slug), "", "🍴"))
            if slug == "dessert":
                title = "Dessert recipes"
            elif slug == "desserts":
                title = "More dessert recipes"
            count = sum(1 for r in RECIPES if r.get("collection") == slug)
            destination = "/collections/" + slug + "/"
            if ingredient_group:
                title = INGREDIENT_HUBS[slug]["title"]
                count = len(recipes_for_ingredient(slug))
                destination = "/ingredients/" + slug + "/"
            noun = "recipe" if count == 1 else "recipes"
            cards.append(f'<a class="collection-pill" href="{href(destination)}"><strong>{esc(title)}</strong><small>{count} {noun}</small><span class="collection-arrow" aria-hidden="true">→</span></a>')
        if cards:
            collection_html.append(f'<div class="browse-group"><h3>{esc(heading)}</h3><div class="collection-grid">{"".join(cards)}</div></div>')
    newest = sorted(RECIPES, key=lambda r: (r.get("date_published", ""), r["slug"]), reverse=True)[:4]
    body = f'''
    <style>
      .hero{{padding:clamp(2.5rem,5vw,5rem) 0}}
      .hero::before{{display:none}}
      .hero-grid{{align-items:center;gap:clamp(2rem,5vw,5rem)}}
      .hero-media{{overflow:hidden;background:var(--paper);border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow-sm)}}
      .hero .hero-image{{display:block;aspect-ratio:4/3;border:0;border-radius:0;box-shadow:none;width:100%;object-fit:cover}}
      .hero-caption{{padding:1.25rem 1.5rem}}
      .hero-caption .eyebrow{{margin-bottom:.5rem}}
      .hero-caption h2{{font-size:clamp(1.3rem,2vw,1.8rem);line-height:1.2;margin:0 0 .65rem}}
      .hero-caption a{{color:var(--ink);text-decoration:none}}
      .hero-caption a:hover{{color:var(--tomato)}}
      .hero-caption p:last-child{{margin:0;color:var(--ink-soft);font-size:.9rem}}
      .browse-group{{padding:1.5rem;border:1px solid var(--line);border-radius:16px;background:var(--paper)}}
      .browse-group h3{{margin:0 0 .75rem;font-size:1.25rem}}
      #browse-recipes .browse-directory{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;margin-top:1.5rem}}
      #browse-recipes .collection-grid{{display:block}}
      #browse-recipes .collection-pill{{display:grid;grid-template-columns:minmax(0,1fr) auto 20px;align-items:center;gap:.75rem;padding:.85rem 0;min-height:0;border:0;border-bottom:1px solid var(--line);border-radius:0;box-shadow:none;background:transparent}}
      #browse-recipes .collection-pill:last-child{{border-bottom:0}}
      #browse-recipes .collection-pill strong{{font-family:inherit;font-size:.95rem;line-height:1.35}}
      #browse-recipes .collection-pill small{{margin:0;white-space:nowrap;color:var(--ink-soft)}}
      #browse-recipes .collection-pill:hover{{transform:none;color:var(--tomato);background:transparent}}
      #browse-recipes .collection-arrow{{color:var(--tomato)}}
      @media(max-width:700px){{#browse-recipes .browse-directory{{grid-template-columns:1fr}}#browse-recipes .browse-group{{padding:1.1rem}}}}
      .home-shortcuts{{display:flex;flex-wrap:wrap;gap:.6rem;margin-top:1.5rem}}
      .home-shortcuts a{{padding:.55rem .85rem;border:1px solid var(--line);border-radius:999px;text-decoration:none;color:var(--ink)}}
      #browse-recipes{{scroll-margin-top:100px}}
      @media(max-width:560px){{.hero-caption{{padding:1rem}}}}
    </style>
    <section class="hero">
      <div class="wrap hero-grid">
        <div class="hero-copy">
          <p class="eyebrow">Dinner, decided.</p>
          <h1>Good food for <span>real nights.</span></h1>
          <p class="lede">DishGal gives you practical weeknight recipes, a dinner picker, pantry rescue, and a five-night planner—without turning dinner into a personality test.</p>
          <div class="button-row"><a class="btn btn-primary" href="{href('/dinner-decider/')}">Decide dinner</a><a class="btn btn-outline" href="{href('/recipes/')}">Browse recipes</a></div>
          <div class="hero-proof"><span>{len(RECIPES)} complete recipes</span><span>Real prep + cook times</span><span>Cost per serving</span></div>
          <div class="home-shortcuts" aria-label="Quick recipe choices"><a href="{href('/collections/30-minute/')}">30-minute dinners</a><a href="{href('/collections/budget/')}">Budget meals</a><a href="{href('/collections/instant-pot/')}">Instant Pot</a><a href="{href('/collections/breakfast/')}">Breakfast</a></div>
        </div>
        <div class="hero-media"><a href="{href('/recipes/' + hero['slug'] + '/')}"><img class="hero-image" src="{esc(hero.get('image',''))}" alt="{esc(hero.get('image_alt','Weeknight dinner'))}" width="800" height="600" fetchpriority="high" decoding="async"></a><div class="hero-caption"><p class="eyebrow">From the recipe library</p><h2><a href="{href('/recipes/' + hero['slug'] + '/')}">{esc(hero['title'])}</a></h2><p>Full ingredients, step-by-step directions, and practical cooking notes.</p></div></div>
      </div>
    </section>
    <section class="section section-paper" id="browse-recipes">
      <div class="wrap">
        <div class="section-heading"><div><p class="eyebrow">Pick your lane</p><h2>Find recipes your way</h2></div><a class="btn btn-outline" href="{href('/recipes/')}">Search all recipes</a></div>
        <div class="topic-links" aria-label="Browse recipes by main ingredient">
          <strong>Cook by ingredient:</strong>
          {''.join(f'<a href="{href("/ingredients/" + slug + "/")}">{esc(meta["title"])}</a>' for slug, meta in active_ingredient_hubs())}
        </div>
        <div class="browse-directory">{''.join(collection_html)}</div>
      </div>
    </section>
    <section class="section">
      <div class="wrap">
        <div class="section-heading"><div><p class="eyebrow">Dinner inspiration</p><h2>Recipes to try next</h2></div><a class="btn btn-outline" href="{href('/recipes/')}">See all recipes</a></div>
        <div class="recipe-grid">{''.join(recipe_card(r) for r in featured)}</div>
      </div>
    </section>
    <section class="section section-paper">
      <div class="wrap">
        <div class="section-heading"><div><p class="eyebrow">Fresh from DishGal</p><h2>Recently added recipes</h2></div><a class="btn btn-outline" href="{href('/feed.xml')}">Follow new recipes</a></div>
        <div class="recipe-grid">{''.join(recipe_card(r) for r in newest)}</div>
      </div>
    </section>
    <section class="section section-plum">
      <div class="wrap">
        <div class="section-heading"><div><p class="eyebrow">Use the tools</p><h2>Less deciding. More eating.</h2></div><p>Three tiny tools for the three most annoying dinner questions.</p></div>
        <div class="tool-strip"><div class="tool-grid">
          <a class="tool-card" href="{href('/dinner-decider/')}"><span class="icon">🎯</span><h3>Dinner Decider</h3><p>Choose your time and vibe. Get one answer.</p></a>
          <a class="tool-card" href="{href('/pantry-rescue/')}"><span class="icon">🧺</span><h3>Pantry Rescue</h3><p>Tell us what you have. We rank the best recipe matches.</p></a>
          <a class="tool-card" href="{href('/meal-planner/')}"><span class="icon">🗓</span><h3>5-Night Planner</h3><p>Build a varied week and turn it into a grocery checklist.</p></a>
        </div></div>
      </div>
    </section>
    <section class="section section-paper">
      <div class="wrap">
        <div class="section-heading"><div><p class="eyebrow">Kitchen brain</p><h2>Kitchen picks</h2></div><a class="btn btn-outline" href="{href('/guides/')}">All {len(ARTICLES)} guides</a></div>
        <div class="article-grid">{''.join(article_card(a) for a in ARTICLES[:6])}</div>
      </div>
    </section>
    {newsletter_block()}
    '''
    schema = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "DishGal",
        "url": SITE_URL,
        "description": "Practical recipes, dinner-planning tools, and kitchen guides for real weeknights."
    }
    write_page("/", page("Dinner, Decided", "Practical weeknight recipes, dinner-planning tools, and useful kitchen guides built to answer the question: what are we eating tonight?", "/", body, schema=schema))

def build_recipe_index():
    display_recipes = stable_recipe_mix(RECIPES)
    collections = sorted({r.get("collection","") for r in RECIPES if r.get("collection")})
    options = "".join(f'<option value="{esc(c)}">{esc(COLLECTION_META.get(c,(pretty_slug(c),"",""))[0])}</option>' for c in collections)
    proteins = sorted({protein for recipe in RECIPES for protein in recipe_proteins(recipe)}, key=lambda item: PROTEIN_META.get(item, pretty_slug(item)))
    protein_options = "".join(f'<option value="{esc(protein)}">{esc(PROTEIN_META.get(protein, pretty_slug(protein)))}</option>' for protein in proteins)
    ingredient_links = "".join(
        f'<a href="{href("/ingredients/" + slug + "/")}">{esc(meta["title"])} <span>{len(recipes_for_ingredient(slug))}</span></a>'
        for slug, meta in active_ingredient_hubs()
    )
    body = f'''<style>[data-library-pagination][hidden],[data-library-more][hidden]{{display:none!important}}</style><section class="page-hero"><div class="wrap"><p class="eyebrow">Recipe library</p><h1>Find tonight’s dinner.</h1><p class="lede">Filter by time, meat or protein, collection, or diet. Every recipe includes full directions, substitutions, storage notes, FAQs, and realistic timing.</p></div></section>
    <section class="ingredient-nav"><div class="wrap"><p class="eyebrow">Browse by ingredient</p><div class="ingredient-links">{ingredient_links}</div></div></section>
    <section class="section-tight"><div class="wrap">
      <form class="filter-panel" data-recipe-filters>
        <div class="filter-row">
          <div class="field"><label for="q">Search</label><input id="q" name="q" placeholder="chicken, ribeye, pasta…"></div>
          <div class="field"><label for="time">Max time</label><select id="time" name="time"><option value="">Any</option><option value="25">25 min</option><option value="30">30 min</option><option value="45">45 min</option><option value="60">60 min</option></select></div>
          <div class="field"><label for="protein">Meat / protein</label><select id="protein" name="protein"><option value="">All</option>{protein_options}</select></div>
          <div class="field"><label for="collection">Collection</label><select id="collection" name="collection"><option value="">All</option>{options}</select></div>
          <div class="field"><label for="diet">Diet</label><select id="diet" name="diet"><option value="">Any</option><option value="vegetarian">Vegetarian</option><option value="vegan">Vegan</option><option value="gluten-free">Gluten-free</option></select></div>
          <button class="btn btn-outline" type="button" data-reset-filters>Reset</button>
        </div>
      </form>
      <p class="result-count" data-result-count>{len(display_recipes)} recipes</p>
      <div class="recipe-grid">{''.join(recipe_card(r) for r in display_recipes)}</div>
      <div class="empty-state" data-empty-state><h3>No matching dinners</h3><p>Try fewer filters or a broader search.</p></div>
    </div></section>'''
    page_size = 24
    page_count = (len(display_recipes) + page_size - 1) // page_size
    for number in range(1, page_count + 1):
        path = "/recipes/" if number == 1 else f"/recipes/page/{number}/"
        subset = display_recipes[(number - 1) * page_size:number * page_size]
        links = []
        for target in range(1, page_count + 1):
            target_path = "/recipes/" if target == 1 else f"/recipes/page/{target}/"
            current = ' aria-current="page"' if target == number else ""
            links.append(f'<a class="btn btn-outline btn-sm" href="{href(target_path)}"{current}>{target}</a>')
        pagination = f'<nav class="button-row" aria-label="Recipe library pages" data-library-pagination style="margin-top:2rem;flex-wrap:wrap">{"".join(links)}</nav>'
        page_body = body.replace(
            '<div class="recipe-grid">' + ''.join(recipe_card(r) for r in display_recipes) + '</div>',
            '<div class="recipe-grid" data-library-grid>' + ''.join(recipe_card(r) for r in subset) + '</div>' + pagination,
        ).replace('data-recipe-filters', f'data-recipe-filters data-library-page="{number}"')
        page_body = page_body.replace(f'{len(display_recipes)} recipes</p>', f'{len(display_recipes)} recipes · Page {number} of {page_count}</p>')
        page_title = "Easy Dinner Recipes" if number == 1 else f"Easy Dinner Recipes — Page {number}"
        description = "Browse complete, practical dinner recipes by time, main ingredient, cooking method, or dietary preference. Every recipe includes clear directions and swaps."
        schema = collection_schema("DishGal Recipe Library", "Practical recipes with complete ingredients, directions, timing, substitutions, and storage notes.", path, subset)
        write_page(path, page(page_title, description, path, page_body, schema=schema))


CURATED_RECIPE_CLUSTERS = {
    "quick-hoppin-john-black-eyed-peas-smoked-ham-rice": {
        "slugs": ["ghanaian-red-red-black-eyed-pea-stew-fried-plantains", "instant-pot-brazilian-style-feijoada-collards-farofa"],
        "eyebrow": "Bean dinners by time and serving style",
        "title": "Choose brothy peas over rice, tomato stew, or a full bean platter",
        "copy": "For a quick dinner, simmer canned black-eyed peas and spoon them over separately cooked rice. For plantains instead of rice, turn black-eyed peas into Ghanaian red red with tomato and chile. For a longer pressure-cooker project, make Brazilian-style feijoada with black beans, collards and farofa.",
    },
    "norwegian-krumkake-crisp-cardamom-wafer-cones": {
        "slugs": ["norwegian-kvaefjordkake-vanilla-cream-almond-meringue", "norwegian-skolebrod-cardamom-custard-coconut"],
        "eyebrow": "Norwegian desserts by equipment and timing",
        "title": "Choose crisp wafers, an almond-meringue cake, or a custard bun",
        "copy": "Krumkake needs a shallow iron and quick shaping but can be made ahead and stored dry. Kvæfjordkake needs an oven and refrigerator space for its cream layer. Skolebrød needs time for yeast to rise and is best served the day it is baked.",
    },
    "romanian-salata-de-vinete-roasted-eggplant-spread": {
        "slugs": ["instant-pot-romanian-sarmale-beef-pork-rice", "romanian-mamaliga-sour-cream-brined-cheese"],
        "eyebrow": "Romanian make-ahead starter and mains",
        "title": "Build a Romanian meal that doesn’t all need the oven",
        "copy": "Roast and chill the eggplant spread the day before. Serve it cool while sarmale finish in the pressure cooker. If you prefer a meatless main or want a starch for the cabbage rolls, cook mămăligă near serving time; it’s creamiest hot.",
    },
    "greek-shrimp-saganaki-tomatoes-feta-flatbread": {
        "slugs": ["brazilian-seafood-moqueca-shrimp-fish-coconut-milk","weeknight-greek-fasolada-white-bean-soup-tomato-olive-oil"],
        "eyebrow": "Greek tomato dinners and seafood",
        "title": "Choose shrimp in a thick sauce or a spoonable stew",
        "copy": "Saganaki reduces two kinds of tomatoes before the shrimp go in; spoon it onto flatbread. For a softer coconut broth with fish and shrimp, make Brazilian moqueca and serve it with rice. If you want a meatless Greek dinner, keep the tomatoes and olive oil and simmer white beans for fasolada.",
    },
    "brazilian-seafood-moqueca-shrimp-fish-coconut-milk": {
        "slugs": ["greek-shrimp-saganaki-tomatoes-feta-flatbread","instant-pot-brazilian-style-feijoada-collards-farofa"],
        "eyebrow": "Seafood and Brazilian dinner routes",
        "title": "When to choose moqueca, saganaki or feijoada",
        "copy": "Moqueca’s coconut-and-dendê broth calls for rice and a spoon. For a thicker shellfish sauce that clings to flatbread, reduce the tomatoes first for Greek saganaki. If you’re planning a Brazilian bean platter rather than a seafood dinner, make feijoada, with collards and farofa ready to serve beside it.",
    },
    "weeknight-greek-fasolada-white-bean-soup-tomato-olive-oil": {
        "slugs": ["greek-shrimp-saganaki-tomatoes-feta-flatbread"],
        "eyebrow": "Two Greek tomato dinners",
        "title": "From pantry white beans to a shrimp skillet",
        "copy": "Fasolada starts with canned beans and makes a forgiving reheatable lunch. If you have raw shrimp instead, use the same tomatoes-and-olive-oil pantry starting point for saganaki, but reduce the sauce before adding seafood and serve it right away.",
    },
    "instant-pot-brazilian-style-feijoada-collards-farofa": {
        "slugs": ["brazilian-seafood-moqueca-shrimp-fish-coconut-milk", "quick-hoppin-john-black-eyed-peas-smoked-ham-rice"],
        "eyebrow": "Brazilian dinner planning",
        "title": "Choose a make-ahead bean platter or a last-minute fish stew",
        "copy": "Feijoada makes sense when you can cook the beans ahead and finish collards and farofa near serving time. For a shorter Brazilian dinner, use the stovetop and choose moqueca: start the rice early, then poach the seafood only when everyone is ready to eat. For a faster meal built around canned black-eyed peas rather than pressure-cooked black beans, make Hoppin’ John and cook the rice separately.",
    },
    "ghanaian-kelewele-ginger-chile-fried-plantains": {
        "slugs": ["ghanaian-red-red-black-eyed-pea-stew-fried-plantains", "instant-pot-ghanaian-style-chicken-peanut-stew-sweet-potatoes"],
        "eyebrow": "Ghanaian snacks and dinners",
        "title": "Choose a ginger-spiced snack or build a Ghanaian dinner",
        "copy": "Fry ginger-and-chile plantain bites to eat right away, or use plain ripe plantain slices to balance the heat of red red. For a main dish with a different kind of richness, choose chicken and sweet potatoes simmered in peanut sauce, and serve the kelewele separately so the browned edges stay firm.",
    },
    "stovetop-japanese-purin-caramel-custard": {
        "slugs": ["nagasaki-style-honey-castella-cake","japanese-dorayaki-sweet-red-bean-filling"],
        "eyebrow": "Japanese desserts by technique",
        "title": "Choose a chilled custard, sliceable sponge, or griddled sweet",
        "copy": "Serve caramel purin cold when you want individual desserts and no oven. Choose honey castella if you want a cake that travels, or griddle dorayaki when you want a hand-held sweet with red bean filling.",
    },
    "mexican-molletes-refried-pinto-beans-melted-cheese": {
        "slugs": ["instant-pot-egyptian-style-ful-medames-breakfast-platter","chicken-chilaquiles-verdes-cotija-red-onion"],
        "eyebrow": "Savory breakfasts",
        "title": "Choose toast, a bean bowl, or salsa-softened tortillas",
        "copy": "Toast bolillos for a crisp base and mash canned pinto beans for a quick meal. If starting with dried favas, choose the make-ahead ful medames bowl instead. To use up tortilla chips and cooked chicken, make green chilaquiles and toss the chips only at the end.",
    },
    "french-duchess-potatoes-crisp-piped-rosettes": {
        "slugs": ["instant-pot-french-style-coq-au-vin-mushrooms","garlic-butter-cast-iron-ribeye-steakhouse-mash","individual-beef-cottage-pies-golden-potato-swirls"],
        "eyebrow": "Potatoes for roast dinners",
        "title": "When to pipe the potatoes and when to leave them mashed",
        "copy": "Bake duchess rosettes separately when you want crisp edges alongside a saucy coq au vin. Serve spoonable mash with ribeye if the oven is occupied, or pipe the mash onto individual cottage pies when the potatoes need to cap a filling.",
    },
    "instant-pot-french-style-coq-au-vin-mushrooms": {
        "slugs": ["french-duchess-potatoes-crisp-piped-rosettes"],
        "eyebrow": "French dinner pairing",
        "title": "Give the chicken sauce a crisp-edged side",
        "copy": "Pipe duchess potatoes a day ahead and bake them while the pressure cooker runs. Set the rosettes beside the chicken rather than under the sauce if you want their ridges to stay crisp.",
    },
    "garlic-butter-cast-iron-ribeye-steakhouse-mash": {
        "slugs": ["french-duchess-potatoes-crisp-piped-rosettes"],
        "eyebrow": "Steakhouse potato sides",
        "title": "Trade creamy mash for crisp rosettes",
        "copy": "Keep the spoonable mash for a fast skillet dinner. For a holiday steak dinner, pipe duchess potatoes ahead of time and start frying the steaks as the baked rosettes finish, so both arrive warm without sharing a pan.",
    },
    "polish-barszcz-czerwony-mushroom-uszka": {
        "slugs": ["instant-pot-polish-bigos-pork-kielbasa-sauerkraut","polish-potato-cheese-pierogi","instant-pot-ukrainian-beet-borscht-white-beans-dill"],
        "eyebrow": "Polish holiday cooking",
        "title": "Build a Polish winter menu, or choose a different beet soup",
        "copy": "Serve clear barszcz as a meatless Christmas Eve starter. For another meal, choose potato-cheese pierogi or a hearty bigos with pork and kielbasa. Prefer a full bowl of vegetables and beans? Choose the chunky Ukrainian-style borscht instead.",
    },
    "instant-pot-polish-bigos-pork-kielbasa-sauerkraut": {
        "slugs": ["polish-barszcz-czerwony-mushroom-uszka","polish-potato-cheese-pierogi"],
        "eyebrow": "Polish holiday cooking",
        "title": "Choose between hunter’s stew, clear beet soup and pierogi",
        "copy": "At a holiday table, serve barszcz and mushroom uszka as a small meatless first course; save pork-and-kielbasa bigos for a separate main meal. If cooking both, chill the finished bigos and strained broth separately the day before, and boil the uszka only when ready to serve.",
    },
    "lao-sua-gai-shredded-chicken-roasted-shallots-toasted-rice": {
        "slugs": ["thai-style-shrimp-som-tam-green-papaya-peanuts", "hanoi-style-bun-cha-grilled-pork-noodles-herbs", "burmese-style-tea-leaf-salad-cabbage-peanuts-dried-shrimp"],
        "eyebrow": "Southeast Asian herb-forward salad guide",
        "title": "Compare four bright, savory salads by protein, texture and defining dressing",
        "copy": "Compare Lao shredded-chicken sua gai with shrimp som tam, grilled-pork bún chả and fermented tea-leaf salad by main protein, fresh-herb profile, toasted or crunchy component, active work and make-ahead limits.",
    },
    "thai-style-shrimp-som-tam-green-papaya-peanuts": {
        "slugs": ["lao-sua-gai-shredded-chicken-roasted-shallots-toasted-rice", "hanoi-style-bun-cha-grilled-pork-noodles-herbs", "burmese-style-tea-leaf-salad-cabbage-peanuts-dried-shrimp"],
        "eyebrow": "Southeast Asian herb-forward salad guide",
        "title": "Choose a bright Southeast Asian salad by protein and crunch",
        "copy": "Compare pounded green-papaya som tam with Lao shredded-chicken sua gai, Vietnamese grilled-pork bún chả and Burmese tea-leaf salad by protein, dressing, crisp component, cook method and leftover texture.",
    },
    "hanoi-style-bun-cha-grilled-pork-noodles-herbs": {
        "slugs": ["lao-sua-gai-shredded-chicken-roasted-shallots-toasted-rice", "thai-style-shrimp-som-tam-green-papaya-peanuts", "burmese-style-tea-leaf-salad-cabbage-peanuts-dried-shrimp"],
        "eyebrow": "Southeast Asian herb-forward salad guide",
        "title": "Compare an herb-heavy noodle plate with three crisp, savory salads",
        "copy": "Compare grilled-pork bún chả with Lao shredded-chicken sua gai, green-papaya som tam and Burmese tea-leaf salad by starch, protein, fresh-herb role, sauce structure and make-ahead strategy.",
    },
    "burmese-style-tea-leaf-salad-cabbage-peanuts-dried-shrimp": {
        "slugs": ["lao-sua-gai-shredded-chicken-roasted-shallots-toasted-rice", "thai-style-shrimp-som-tam-green-papaya-peanuts", "hanoi-style-bun-cha-grilled-pork-noodles-herbs"],
        "eyebrow": "Southeast Asian herb-forward salad guide",
        "title": "Compare fermented tea-leaf salad with three protein-forward alternatives",
        "copy": "Compare laphet thoke with Lao shredded-chicken sua gai, shrimp som tam and Vietnamese grilled-pork bún chả by defining fermented or fish-sauce element, crunch, protein, active work and holding time.",
    },
    "ethiopian-misir-wot-gomen-besiga-injera": {
        "slugs": ["instant-pot-ethiopian-doro-wat-eggs-injera"],
        "eyebrow": "Ethiopian injera-table guide",
        "title": "Compare a two-stew injera platter with pressure-cooked doro wat",
        "copy": "Compare berbere-spiced misir wot with lamb-and-collard gomen besiga against chicken doro wat by main protein, lentil or egg component, cook method, active work and make-ahead strategy.",
    },
    "instant-pot-ethiopian-doro-wat-eggs-injera": {
        "slugs": ["ethiopian-misir-wot-gomen-besiga-injera"],
        "eyebrow": "Ethiopian injera-table guide",
        "title": "Choose an Ethiopian platter by stew, protein and cook method",
        "copy": "Compare pressure-cooked chicken doro wat with a stovetop platter of red-lentil misir wot and lamb-and-collard gomen besiga by protein, pot setup, finishing texture, active work and make-ahead strategy.",
    },
    "egyptian-feteer-meshaltet-honey-cream-feta": {
        "slugs": ["instant-pot-egyptian-style-ful-medames-breakfast-platter", "egyptian-koshari-crispy-onions-garlic-vinegar-sauce", "egyptian-molokhia-golden-chicken-rice", "egyptian-macarona-bechamel-spiced-beef", "egyptian-style-basbousa-yogurt-lemon-syrup-pine-nuts"],
        "eyebrow": "Egyptian breakfast and home-cooking guide",
        "title": "Build an Egyptian table from flaky breakfast pastry to ful, koshari, molokhia, pasta bake and syrup cake",
        "copy": "Compare hand-layered feteer meshaltet with pressure-cooked ful medames, pantry-driven koshari, chicken-broth molokhia, macarona béchamel and syrup-soaked basbousa by meal role, defining technique, primary base, active work and make-ahead limits.",
    },
    "passover-chicken-matzo-ball-soup-carrots-celery": {
        "slugs": ["instant-pot-chicken-noodle-soup", "instant-pot-lemon-chicken-orzo-soup", "instant-pot-southern-chicken-flat-dumplings"],
        "eyebrow": "Chicken soup and dumpling comfort",
        "title": "Compare matzo-ball soup with three practical chicken comfort soups",
        "copy": "Compare clear from-scratch chicken broth with matzo balls, classic pressure-cooked noodles, lemony orzo and Southern flat dumplings by broth style, starch, active work and make-ahead strategy.",
    },
    "instant-pot-chicken-noodle-soup": {
        "slugs": ["passover-chicken-matzo-ball-soup-carrots-celery", "instant-pot-lemon-chicken-orzo-soup", "instant-pot-southern-chicken-flat-dumplings"],
        "eyebrow": "Chicken soup and dumpling comfort",
        "title": "Choose a chicken soup by noodle, grain or dumpling",
        "copy": "Compare familiar chicken noodle soup with clear Passover matzo-ball soup, lemony chicken orzo and Southern chicken with flat dumplings by cook method, starch, broth character and make-ahead limits.",
    },
    "instant-pot-lemon-chicken-orzo-soup": {
        "slugs": ["passover-chicken-matzo-ball-soup-carrots-celery", "instant-pot-chicken-noodle-soup", "instant-pot-southern-chicken-flat-dumplings"],
        "eyebrow": "Chicken soup and dumpling comfort",
        "title": "Compare lemon-orzo soup with noodle and dumpling alternatives",
        "copy": "Compare bright chicken orzo with clear Passover matzo-ball soup, classic chicken noodles and Southern flat dumplings by acidity, starch, cook method and leftover texture.",
    },
    "instant-pot-southern-chicken-flat-dumplings": {
        "slugs": ["passover-chicken-matzo-ball-soup-carrots-celery", "instant-pot-chicken-noodle-soup", "instant-pot-lemon-chicken-orzo-soup"],
        "eyebrow": "Chicken soup and dumpling comfort",
        "title": "Compare Southern flat dumplings with three chicken-soup styles",
        "copy": "Compare creamy Southern chicken and flat dumplings with clear Passover matzo-ball soup, classic chicken noodles and lemony orzo by dumpling structure, broth body, pressure timing and storage.",
    },
    "welsh-buck-rarebit-fried-egg-mustard-cabbage-slaw": {
        "slugs": ["british-beer-battered-fish-chips-mushy-peas", "smoked-haddock-kedgeree-eggs-peas", "warm-sticky-toffee-pudding-pecan-sauce"],
        "eyebrow": "British café, pub and pudding traditions",
        "title": "Compare a Welsh brunch plate with British pub, breakfast and dessert classics",
        "copy": "Compare broiled Welsh buck rarebit with fried egg, beer-battered fish and chips, curried smoked-haddock kedgeree and warm sticky toffee pudding by meal role, defining technique, primary protein, active time and make-ahead limits.",
    },
    "british-beer-battered-fish-chips-mushy-peas": {
        "slugs": ["welsh-buck-rarebit-fried-egg-mustard-cabbage-slaw", "smoked-haddock-kedgeree-eggs-peas", "warm-sticky-toffee-pudding-pecan-sauce"],
        "eyebrow": "British café, pub and pudding traditions",
        "title": "Build a British pub-style menu from fried fish to rarebit and pudding",
        "copy": "Compare beer-battered fish and chips with broiled Welsh buck rarebit, curried smoked-haddock kedgeree and warm sticky toffee pudding by meal role, defining technique, primary protein, active time and make-ahead limits.",
    },
    "smoked-haddock-kedgeree-eggs-peas": {
        "slugs": ["welsh-buck-rarebit-fried-egg-mustard-cabbage-slaw", "british-beer-battered-fish-chips-mushy-peas", "warm-sticky-toffee-pudding-pecan-sauce"],
        "eyebrow": "British café, pub and pudding traditions",
        "title": "Compare kedgeree with three British and Welsh menu roles",
        "copy": "Compare curried smoked-haddock kedgeree with broiled Welsh buck rarebit, beer-battered fish and chips and warm sticky toffee pudding by meal role, defining technique, primary protein, active time and make-ahead limits.",
    },
    "warm-sticky-toffee-pudding-pecan-sauce": {
        "slugs": ["welsh-buck-rarebit-fried-egg-mustard-cabbage-slaw", "british-beer-battered-fish-chips-mushy-peas", "smoked-haddock-kedgeree-eggs-peas"],
        "eyebrow": "British café, pub and pudding traditions",
        "title": "Finish a British menu with sticky toffee pudding",
        "copy": "Compare warm sticky toffee pudding with broiled Welsh buck rarebit, beer-battered fish and chips and curried smoked-haddock kedgeree by meal role, defining technique, primary protein, active time and make-ahead limits.",
    },
    "jamaican-rice-and-peas-coconut-kidney-beans": {
        "slugs": ["instant-pot-jamaican-style-oxtail-butter-beans", "jamaican-style-whole-jerk-chicken-scotch-bonnet-allspice", "jamaican-ackee-saltfish-lime-slaw-tomatoes"],
        "eyebrow": "Jamaican menu roles and methods",
        "title": "Pair coconut rice and peas with three distinct Jamaican mains",
        "copy": "Compare this stovetop coconut-and-kidney-bean side with pressure-cooked oxtail and butter beans, whole jerk chicken and skillet ackee with saltfish by meal role, primary protein, pepper handling, cooking vessel and make-ahead value.",
    },
    "instant-pot-jamaican-style-oxtail-butter-beans": {
        "slugs": ["jamaican-rice-and-peas-coconut-kidney-beans", "jamaican-style-whole-jerk-chicken-scotch-bonnet-allspice", "jamaican-ackee-saltfish-lime-slaw-tomatoes"],
        "eyebrow": "Jamaican menu roles and methods",
        "title": "Complete the oxtail plate with rice and peas, then compare Jamaican mains",
        "copy": "Pair the pressure-cooked oxtail and butter beans with a separate coconut rice-and-peas side, or compare it with whole jerk chicken and skillet ackee with saltfish by primary protein, pepper handling, cooking vessel and make-ahead value.",
    },
    "jamaican-style-whole-jerk-chicken-scotch-bonnet-allspice": {
        "slugs": ["jamaican-rice-and-peas-coconut-kidney-beans", "instant-pot-jamaican-style-oxtail-butter-beans", "jamaican-ackee-saltfish-lime-slaw-tomatoes"],
        "eyebrow": "Jamaican menu roles and methods",
        "title": "Build a Jamaican menu around whole jerk chicken",
        "copy": "Pair whole jerk chicken with coconut rice and peas, or compare it with pressure-cooked oxtail and skillet ackee with saltfish by meal role, primary protein, Scotch bonnet handling, cooking vessel and make-ahead value.",
    },
    "jamaican-ackee-saltfish-lime-slaw-tomatoes": {
        "slugs": ["jamaican-rice-and-peas-coconut-kidney-beans", "instant-pot-jamaican-style-oxtail-butter-beans", "jamaican-style-whole-jerk-chicken-scotch-bonnet-allspice"],
        "eyebrow": "Jamaican menu roles and methods",
        "title": "Compare ackee and saltfish with a classic side and two Jamaican mains",
        "copy": "Compare skillet ackee with saltfish, stovetop coconut rice and peas, pressure-cooked oxtail and whole jerk chicken by meal role, primary protein, pepper handling, cooking vessel and make-ahead value.",
    },
    "taiwanese-three-cup-chicken-thai-basil-ginger-garlic": {
        "slugs": ["taiwanese-style-red-braised-beef-noodle-soup", "soupy-sichuan-style-dan-dan-noodles-pork-sesame", "sichuan-style-mapo-tofu-pork-rice", "flaky-chinese-scallion-pancakes"],
        "eyebrow": "Chinese and Taiwanese pantry techniques",
        "title": "Compare a saucy chicken braise with soups, noodles, tofu and layered pancakes",
        "copy": "Compare Taiwanese three-cup chicken simmered with rice wine, soy, sesame oil and basil; long-simmered red-braised beef noodle soup; broth-loosened sesame dan dan noodles; glossy chile-bean mapo tofu; and crisp scallion pancakes by sauce structure, primary protein, cooking vessel and hands-on time.",
    },
    "german-konigsberger-klopse-caper-cream-sauce-potatoes-green-beans": {
        "slugs": ["classic-black-forest-cake-cherries-whipped-cream", "german-bienenstich-vanilla-cream-almond-caramel"],
        "eyebrow": "German menu guide by meal role",
        "title": "Build a German menu from poached meatballs to layered cakes",
        "copy": "Compare broth-poached Königsberger Klopse with caper cream sauce, a cherry-and-chocolate Black Forest celebration cake and yeast-raised Bienenstich with vanilla cream by meal role, defining technique, active work, make-ahead value and serving temperature.",
    },
    "classic-black-forest-cake-cherries-whipped-cream": {
        "slugs": ["german-konigsberger-klopse-caper-cream-sauce-potatoes-green-beans", "german-bienenstich-vanilla-cream-almond-caramel"],
        "eyebrow": "German menu guide by meal role",
        "title": "Build a German menu from cherry layer cake to a savory main",
        "copy": "Compare a cherry-and-chocolate Black Forest celebration cake with broth-poached Königsberger Klopse and yeast-raised Bienenstich by meal role, defining technique, active work, make-ahead value and serving temperature.",
    },
    "german-bienenstich-vanilla-cream-almond-caramel": {
        "slugs": ["german-konigsberger-klopse-caper-cream-sauce-potatoes-green-beans", "classic-black-forest-cake-cherries-whipped-cream"],
        "eyebrow": "German menu guide by meal role",
        "title": "Build a German menu from almond yeast cake to a savory main",
        "copy": "Compare yeast-raised Bienenstich with vanilla cream, broth-poached Königsberger Klopse and a cherry-and-chocolate Black Forest celebration cake by meal role, defining technique, active work, make-ahead value and serving temperature.",
    },
    "provencal-pissaladiere-caramelized-onions-anchovies-olives": {
        "slugs": ["provencal-ratatouille-green-olives-basil"],
        "eyebrow": "Provençal cooking by structure",
        "title": "Compare a crisp onion tart with a saucy vegetable braise",
        "copy": "Choose yeast-raised pissaladière for a crisp, anchovy-and-olive appetizer or chunky ratatouille for a vegan stovetop main or side; compare active work, moisture control, olive use, serving temperature and make-ahead texture.",
    },
    "provencal-ratatouille-green-olives-basil": {
        "slugs": ["provencal-pissaladiere-caramelized-onions-anchovies-olives"],
        "eyebrow": "Provençal cooking by structure",
        "title": "Compare a saucy vegetable braise with a crisp onion tart",
        "copy": "Choose chunky ratatouille for a vegan stovetop main or side or yeast-raised pissaladière for a crisp, anchovy-and-olive appetizer; compare active work, moisture control, olive use, serving temperature and make-ahead texture.",
    },
    "ukrainian-meat-filled-deruny-sour-cream": {
        "slugs": ["instant-pot-ukrainian-beet-borscht-white-beans-dill"],
        "eyebrow": "Ukrainian comfort food by technique",
        "title": "Compare crisp filled deruny with a make-ahead beet borscht",
        "copy": "Choose skillet-fried grated potato pancakes with a thermometer-checked beef center for a crisp weekend dinner, or pressure-cooked beet borscht with white beans and dill for a budget-friendly soup that improves after chilling; compare active work, primary vegetable, protein, texture and reheating strategy.",
    },
    "instant-pot-ukrainian-beet-borscht-white-beans-dill": {
        "slugs": ["polish-barszcz-czerwony-mushroom-uszka", "ukrainian-meat-filled-deruny-sour-cream"],
        "eyebrow": "Ukrainian comfort food by technique",
        "title": "Compare make-ahead beet borscht with crisp filled deruny",
        "copy": "Choose pressure-cooked beet borscht with white beans and dill for a budget-friendly soup that improves after chilling, or skillet-fried grated potato pancakes with a thermometer-checked beef center for a crisp weekend dinner; compare active work, primary vegetable, protein, texture and reheating strategy. For a lighter beet starter without beans or cabbage, see Polish barszcz with separately boiled mushroom uszka.",
    },
    "egyptian-molokhia-golden-chicken-rice": {
        "slugs": ["egyptian-feteer-meshaltet-honey-cream-feta", "egyptian-koshari-crispy-onions-garlic-vinegar-sauce", "egyptian-macarona-bechamel-spiced-beef", "egyptian-style-basbousa-yogurt-lemon-syrup-pine-nuts"],
        "eyebrow": "Egyptian menu guide by meal role and method",
        "title": "Build an Egyptian menu from green soup to street-food bowl, pasta bake and syrup cake",
        "copy": "Compare chicken-broth molokhia with browned whole chicken and rice, pantry-driven vegan koshari, layered macarona béchamel with spiced beef, and syrup-soaked basbousa by meal role, core starch, active work, serving temperature and make-ahead strategy.",
    },
    "egyptian-koshari-crispy-onions-garlic-vinegar-sauce": {
        "slugs": ["egyptian-feteer-meshaltet-honey-cream-feta", "egyptian-molokhia-golden-chicken-rice", "egyptian-macarona-bechamel-spiced-beef", "egyptian-style-basbousa-yogurt-lemon-syrup-pine-nuts"],
        "eyebrow": "Egyptian menu guide by meal role and method",
        "title": "Build an Egyptian menu from street-food bowl to green soup, pasta bake and syrup cake",
        "copy": "Compare pantry-driven vegan koshari with crisp onions and garlic vinegar, chicken-broth molokhia, layered macarona béchamel with spiced beef, and syrup-soaked basbousa by meal role, core starch, active work, serving temperature and make-ahead strategy.",
    },
    "egyptian-macarona-bechamel-spiced-beef": {
        "slugs": ["egyptian-feteer-meshaltet-honey-cream-feta", "egyptian-koshari-crispy-onions-garlic-vinegar-sauce", "egyptian-molokhia-golden-chicken-rice", "egyptian-style-basbousa-yogurt-lemon-syrup-pine-nuts"],
        "eyebrow": "Egyptian menu guide by meal role and method",
        "title": "Build an Egyptian menu from family pasta bake to street food, green soup and syrup cake",
        "copy": "Compare layered macarona béchamel with spiced beef, pantry-driven vegan koshari, chicken-broth molokhia and syrup-soaked basbousa by meal role, core starch, active work, serving temperature and make-ahead strategy.",
    },
    "egyptian-style-basbousa-yogurt-lemon-syrup-pine-nuts": {
        "slugs": ["egyptian-feteer-meshaltet-honey-cream-feta", "egyptian-molokhia-golden-chicken-rice", "egyptian-koshari-crispy-onions-garlic-vinegar-sauce", "egyptian-macarona-bechamel-spiced-beef"],
        "eyebrow": "Egyptian menu guide by meal role and method",
        "title": "Build an Egyptian menu from syrup cake to green soup, street-food bowl and pasta bake",
        "copy": "Compare syrup-soaked basbousa, chicken-broth molokhia, pantry-driven vegan koshari and layered macarona béchamel with spiced beef by meal role, core starch, active work, serving temperature and make-ahead strategy.",
    },
    "persian-style-kuku-sabzi-walnuts-barberries": {
        "slugs": ["spanish-tortilla-espanola-potato-onion", "cottage-cheese-frittata-tomatoes-green-peppers"],
        "eyebrow": "Egg cakes by structure and pan technique",
        "title": "Compare herb-packed kuku, potato tortilla and tender cottage-cheese frittata",
        "copy": "Compare Persian kuku sabzi built from five packed cups of herbs, Spanish tortilla structured with sliced potato and onion, and a cottage-cheese frittata lightened with dairy by egg ratio, moisture control, stovetop-to-oven technique, safe center cue and make-ahead texture.",
    },
    "singapore-style-kaya-toast-soft-boiled-eggs": {
        "slugs": ["instant-pot-hainanese-style-chicken-rice-ginger-scallion-sauce", "singapore-chilli-crab-sweet-spicy-tomato-egg-sauce", "malaysian-hainanese-chicken-chop-brown-gravy-fries"],
        "eyebrow": "Singapore and kopitiam favorites by meal role",
        "title": "Compare kaya toast, chicken rice, chilli crab and Malaysian chicken chop",
        "copy": "Compare crisp kaya-and-butter toast with safely handled soft eggs, pressure-cooked Hainanese-style chicken rice, sweet-spicy Singapore chilli crab with tomato-egg sauce, and Malaysian kopitiam-style chicken chop by meal role, primary protein, cooking vessel, safety cue, active work and make-ahead strategy.",
    },
    "instant-pot-hainanese-style-chicken-rice-ginger-scallion-sauce": {
        "slugs": ["singapore-style-kaya-toast-soft-boiled-eggs", "singapore-chilli-crab-sweet-spicy-tomato-egg-sauce", "malaysian-hainanese-chicken-chop-brown-gravy-fries"],
        "eyebrow": "Singapore and kopitiam favorites by meal role",
        "title": "Compare chicken rice, kaya toast, chilli crab and Malaysian chicken chop",
        "copy": "Compare pressure-cooked Hainanese-style chicken rice, crisp kaya-and-butter toast with safely handled soft eggs, sweet-spicy Singapore chilli crab with tomato-egg sauce, and Malaysian kopitiam-style chicken chop by meal role, primary protein, cooking vessel, safety cue, active work and make-ahead strategy.",
    },
    "singapore-chilli-crab-sweet-spicy-tomato-egg-sauce": {
        "slugs": ["instant-pot-hainanese-style-chicken-rice-ginger-scallion-sauce", "singapore-style-kaya-toast-soft-boiled-eggs", "malaysian-hainanese-chicken-chop-brown-gravy-fries"],
        "eyebrow": "Singapore and kopitiam favorites by meal role",
        "title": "Compare chilli crab, chicken rice, kaya toast and Malaysian chicken chop",
        "copy": "Compare sweet-spicy Singapore chilli crab finished with tomato-egg sauce, pressure-cooked Hainanese-style chicken rice, crisp kaya-and-butter toast with safely handled soft eggs, and Malaysian kopitiam-style chicken chop by meal role, primary protein, cooking vessel, safety cue, active work and make-ahead strategy.",
    },
    "malaysian-hainanese-chicken-chop-brown-gravy-fries": {
        "slugs": ["instant-pot-hainanese-style-chicken-rice-ginger-scallion-sauce", "singapore-style-kaya-toast-soft-boiled-eggs", "singapore-chilli-crab-sweet-spicy-tomato-egg-sauce"],
        "eyebrow": "Singapore and kopitiam favorites by meal role",
        "title": "Compare Malaysian chicken chop, chicken rice, kaya toast and chilli crab",
        "copy": "Compare Malaysian kopitiam-style chicken chop with brown gravy, pressure-cooked Hainanese-style chicken rice, crisp kaya-and-butter toast with safely handled soft eggs, and sweet-spicy Singapore chilli crab with tomato-egg sauce by meal role, primary protein, cooking vessel, safety cue, active work and make-ahead strategy.",
    },
    "afghan-style-aushak-leek-dumplings-tomato-garlic-yogurt": {
        "slugs": ["afghan-style-potato-scallion-bolani-yogurt", "nepali-style-spinach-vegetable-momos-tomato-sesame-achar", "polish-potato-cheese-pierogi"],
        "eyebrow": "Filled doughs by cooking method",
        "title": "Compare boiled, griddled and steamed filled doughs",
        "copy": "Compare boiled leek-filled aushak with tomato and yogurt, skillet-crisp Afghan bolani with potato and scallion, steamed spinach momos with tomato-sesame achar, and boiled-then-sautéed potato-cheese pierogi by wrapper, moisture control, sealing method and make-ahead strategy.",
    },
    "afghan-style-potato-scallion-bolani-yogurt": {
        "slugs": ["afghan-style-aushak-leek-dumplings-tomato-garlic-yogurt", "nepali-style-spinach-vegetable-momos-tomato-sesame-achar", "polish-potato-cheese-pierogi"],
        "eyebrow": "Filled doughs by cooking method",
        "title": "Compare boiled, griddled and steamed filled doughs",
        "copy": "Compare skillet-crisp Afghan bolani with potato and scallion, boiled leek-filled aushak with tomato and yogurt, steamed spinach momos with tomato-sesame achar, and boiled-then-sautéed potato-cheese pierogi by wrapper, moisture control, sealing method and make-ahead strategy.",
    },
    "nepali-style-spinach-vegetable-momos-tomato-sesame-achar": {
        "slugs": ["afghan-style-aushak-leek-dumplings-tomato-garlic-yogurt", "afghan-style-potato-scallion-bolani-yogurt", "polish-potato-cheese-pierogi"],
        "eyebrow": "Filled doughs by cooking method",
        "title": "Compare boiled, griddled and steamed filled doughs",
        "copy": "Compare steamed spinach momos with tomato-sesame achar, boiled leek-filled aushak with tomato and yogurt, skillet-crisp Afghan bolani with potato and scallion, and boiled-then-sautéed potato-cheese pierogi by wrapper, moisture control, sealing method and make-ahead strategy.",
    },
    "brazilian-pao-de-queijo-parmesan-mozzarella": {
        "slugs": ["venezuelan-cachapas-queso-de-mano", "filipino-bibingkang-galapong-salted-egg-coconut", "gujarati-khaman-dhokla-green-tamarind-chutneys"],
        "eyebrow": "Naturally gluten-free breads and savory cakes",
        "title": "Compare cassava, corn, rice and chickpea batters by heat and texture",
        "copy": "Compare baked tapioca-starch pão de queijo, griddled fresh-corn cachapas, banana-leaf-lined rice-flour bibingka and steamed chickpea-flour khaman dhokla by starch source, hydration, leavener, shaping, cooking heat and make-ahead behavior.",
    },
    "venezuelan-cachapas-queso-de-mano": {
        "slugs": ["venezuelan-reina-pepiada-arepas-chicken-avocado", "brazilian-pao-de-queijo-parmesan-mozzarella", "filipino-bibingkang-galapong-salted-egg-coconut", "gujarati-khaman-dhokla-green-tamarind-chutneys"],
        "eyebrow": "Venezuelan corn cakes by grain and structure",
        "title": "Compare fresh-corn cachapas with filled masarepa arepas",
        "copy": "Choose sweet fresh-corn cachapas folded around queso de mano or thick precooked-cornmeal arepas split for cool chicken-avocado salad; compare corn form, dough texture, griddle timing, filling temperature, portability and make-ahead behavior, then explore related gluten-free breads and savory cakes.",
    },
    "venezuelan-reina-pepiada-arepas-chicken-avocado": {
        "slugs": ["venezuelan-cachapas-queso-de-mano"],
        "eyebrow": "Venezuelan corn cakes by grain and structure",
        "title": "Compare filled masarepa arepas with fresh-corn cachapas",
        "copy": "Choose thick precooked-cornmeal arepas split for cool chicken-avocado salad or sweet fresh-corn cachapas folded around queso de mano; compare corn form, dough texture, griddle timing, filling temperature, portability and make-ahead behavior.",
    },
    "filipino-bibingkang-galapong-salted-egg-coconut": {
        "slugs": ["brazilian-pao-de-queijo-parmesan-mozzarella", "venezuelan-cachapas-queso-de-mano", "gujarati-khaman-dhokla-green-tamarind-chutneys"],
        "eyebrow": "Naturally gluten-free breads and savory cakes",
        "title": "Compare cassava, corn, rice and chickpea batters by heat and texture",
        "copy": "Compare banana-leaf-lined rice-flour bibingka, baked tapioca-starch pão de queijo, griddled fresh-corn cachapas and steamed chickpea-flour khaman dhokla by starch source, hydration, leavener, shaping, cooking heat and make-ahead behavior.",
    },
    "gujarati-khaman-dhokla-green-tamarind-chutneys": {
        "slugs": ["brazilian-pao-de-queijo-parmesan-mozzarella", "venezuelan-cachapas-queso-de-mano", "filipino-bibingkang-galapong-salted-egg-coconut"],
        "eyebrow": "Naturally gluten-free breads and savory cakes",
        "title": "Compare cassava, corn, rice and chickpea batters by heat and texture",
        "copy": "Compare steamed chickpea-flour khaman dhokla, baked tapioca-starch pão de queijo, griddled fresh-corn cachapas and banana-leaf-lined rice-flour bibingka by starch source, hydration, leavener, shaping, cooking heat and make-ahead behavior.",
    },
    "dark-roux-shrimp-crab-gumbo-steamed-rice": {
        "slugs": ["louisiana-shrimp-etouffee-wild-rice-pilaf", "san-francisco-cioppino-crab-mussels-sourdough", "skillet-seafood-paella-shrimp-clams-crab"],
        "eyebrow": "Seafood pots by broth and thickener",
        "title": "Choose a seafood dinner by roux, broth and rice method",
        "copy": "Compare dark-roux shrimp and crab gumbo, butter-roux shrimp étouffée, tomato-wine cioppino and saffron seafood paella by thickener, liquid ratio, seafood timing, rice placement and make-ahead limits.",
    },
    "louisiana-shrimp-etouffee-wild-rice-pilaf": {
        "slugs": ["dark-roux-shrimp-crab-gumbo-steamed-rice", "san-francisco-cioppino-crab-mussels-sourdough", "skillet-seafood-paella-shrimp-clams-crab"],
        "eyebrow": "Seafood pots by broth and thickener",
        "title": "Choose a seafood dinner by roux, broth and rice method",
        "copy": "Compare butter-roux shrimp étouffée, dark-roux shrimp and crab gumbo, tomato-wine cioppino and saffron seafood paella by thickener, liquid ratio, seafood timing, rice placement and make-ahead limits.",
    },
    "san-francisco-cioppino-crab-mussels-sourdough": {
        "slugs": ["dark-roux-shrimp-crab-gumbo-steamed-rice", "louisiana-shrimp-etouffee-wild-rice-pilaf", "skillet-seafood-paella-shrimp-clams-crab"],
        "eyebrow": "Seafood pots by broth and thickener",
        "title": "Choose a seafood dinner by roux, broth and rice method",
        "copy": "Compare tomato-wine cioppino, dark-roux shrimp and crab gumbo, butter-roux shrimp étouffée and saffron seafood paella by thickener, liquid ratio, seafood timing, rice placement and make-ahead limits.",
    },
    "skillet-seafood-paella-shrimp-clams-crab": {
        "slugs": ["dark-roux-shrimp-crab-gumbo-steamed-rice", "louisiana-shrimp-etouffee-wild-rice-pilaf", "san-francisco-cioppino-crab-mussels-sourdough"],
        "eyebrow": "Seafood pots by broth and thickener",
        "title": "Choose a seafood dinner by roux, broth and rice method",
        "copy": "Compare saffron seafood paella, dark-roux shrimp and crab gumbo, butter-roux shrimp étouffée and tomato-wine cioppino by thickener, liquid ratio, seafood timing, rice placement and make-ahead limits.",
    },
    "individual-beef-cottage-pies-golden-potato-swirls": {
        "slugs": ["french-duchess-potatoes-crisp-piped-rosettes", "chilean-pastel-de-choclo-beef-corn-casserole", "greek-style-lamb-moussaka-eggplant-bechamel", "south-african-lamb-bobotie-raisin-rice-chutney"],
        "eyebrow": "Baked meat pies and casseroles",
        "title": "Choose a baked meat dinner by topping, shell and make-ahead method",
        "copy": "Compare individual beef cottage pies with pastry and piped potato, Chilean pastel de choclo with a basil-corn cap, Greek lamb moussaka with eggplant and béchamel, and South African bobotie with a savory egg custard by topping structure, moisture control, portioning and freezer suitability. For a standalone side that keeps its ridges crisp away from the filling, pipe and bake French duchess potatoes separately.",
    },
    "chilean-pastel-de-choclo-beef-corn-casserole": {
        "slugs": ["individual-beef-cottage-pies-golden-potato-swirls", "greek-style-lamb-moussaka-eggplant-bechamel", "south-african-lamb-bobotie-raisin-rice-chutney"],
        "eyebrow": "Baked meat pies and casseroles",
        "title": "Choose a baked meat dinner by topping, shell and make-ahead method",
        "copy": "Compare Chilean pastel de choclo with a basil-corn cap, individual beef cottage pies with pastry and piped potato, Greek lamb moussaka with eggplant and béchamel, and South African bobotie with a savory egg custard by topping structure, moisture control, portioning and freezer suitability.",
    },
    "greek-style-lamb-moussaka-eggplant-bechamel": {
        "slugs": ["albanian-tave-kosi-lamb-yogurt-custard", "novi-pazar-style-cevapi-somun-onions-kajmak", "balkan-style-meat-burek-beef-yogurt"],
        "eyebrow": "Balkan meat dinners by structure",
        "title": "Compare moussaka, tavë kosi, ćevapi and meat burek",
        "copy": "Compare Greek lamb moussaka layered with roasted eggplant and béchamel, Albanian bone-in lamb baked with rice and yogurt-egg custard, grilled Novi Pazar beef-and-lamb ćevapi with somun, and spiral phyllo meat burek by cooking vessel, meat form, dairy role, safe doneness cue and make-ahead value.",
    },
    "novi-pazar-style-cevapi-somun-onions-kajmak": {
        "slugs": ["albanian-tave-kosi-lamb-yogurt-custard", "greek-style-lamb-moussaka-eggplant-bechamel", "balkan-style-meat-burek-beef-yogurt"],
        "eyebrow": "Balkan meat dinners by structure",
        "title": "Compare ćevapi, tavë kosi, moussaka and meat burek",
        "copy": "Compare grilled Novi Pazar beef-and-lamb ćevapi with somun, Albanian bone-in lamb baked with rice and yogurt-egg custard, Greek lamb moussaka layered with roasted eggplant and béchamel, and spiral phyllo meat burek by cooking vessel, meat form, dairy role, safe doneness cue and make-ahead value.",
    },
    "balkan-style-meat-burek-beef-yogurt": {
        "slugs": ["albanian-tave-kosi-lamb-yogurt-custard", "novi-pazar-style-cevapi-somun-onions-kajmak", "greek-style-lamb-moussaka-eggplant-bechamel"],
        "eyebrow": "Balkan meat dinners by structure",
        "title": "Compare meat burek, tavë kosi, ćevapi and moussaka",
        "copy": "Compare spiral phyllo meat burek, Albanian bone-in lamb baked with rice and yogurt-egg custard, grilled Novi Pazar beef-and-lamb ćevapi with somun, and Greek lamb moussaka layered with roasted eggplant and béchamel by cooking vessel, meat form, dairy role, safe doneness cue and make-ahead value.",
    },
    "albanian-tave-kosi-lamb-yogurt-custard": {
        "slugs": ["novi-pazar-style-cevapi-somun-onions-kajmak", "greek-style-lamb-moussaka-eggplant-bechamel", "balkan-style-meat-burek-beef-yogurt"],
        "eyebrow": "Balkan meat dinners by structure",
        "title": "Compare tavë kosi, ćevapi, moussaka and meat burek",
        "copy": "Compare Albanian bone-in lamb baked with rice and yogurt-egg custard, grilled Novi Pazar beef-and-lamb ćevapi with somun, Greek lamb moussaka layered with roasted eggplant and béchamel, and spiral phyllo meat burek by cooking vessel, meat form, dairy role, safe doneness cue and make-ahead value.",
    },
    "south-african-lamb-bobotie-raisin-rice-chutney": {
        "slugs": ["south-african-milk-tart-melktert-cinnamon", "durban-chicken-curry-bunny-chow-potatoes", "south-african-style-malva-puddings-cream-sauce-ice-cream"],
        "eyebrow": "South African menu guide by meal role",
        "title": "Compare bobotie, bunny chow, melktert and malva pudding",
        "copy": "Compare savory lamb bobotie with baked egg custard, chicken-curry bunny chow served in a bread loaf, chilled cinnamon milk tart in crisp pastry, and warm malva pudding soaked with cream sauce by meal role, defining vessel, active work, safe doneness cue, serving temperature and make-ahead value.",
    },
    "south-african-style-malva-puddings-cream-sauce-ice-cream": {
        "slugs": ["south-african-milk-tart-melktert-cinnamon", "south-african-lamb-bobotie-raisin-rice-chutney", "durban-chicken-curry-bunny-chow-potatoes"],
        "eyebrow": "South African menu guide by meal role",
        "title": "Compare malva pudding, melktert, bobotie and bunny chow",
        "copy": "Compare warm malva pudding soaked with cream sauce, chilled cinnamon milk tart in crisp pastry, savory lamb bobotie with baked egg custard, and chicken-curry bunny chow served in a bread loaf by meal role, defining vessel, active work, safe doneness cue, serving temperature and make-ahead value.",
    },
    "durban-chicken-curry-bunny-chow-potatoes": {
        "slugs": ["south-african-lamb-bobotie-raisin-rice-chutney", "south-african-milk-tart-melktert-cinnamon", "south-african-style-malva-puddings-cream-sauce-ice-cream"],
        "eyebrow": "South African menu guide by meal role",
        "title": "Compare bunny chow, bobotie, melktert and malva pudding",
        "copy": "Compare chicken-curry bunny chow served in a bread loaf, savory lamb bobotie with baked egg custard, chilled cinnamon milk tart in crisp pastry, and warm malva pudding soaked with cream sauce by meal role, defining vessel, active work, safe doneness cue, serving temperature and make-ahead value.",
    },
    "south-african-milk-tart-melktert-cinnamon": {
        "slugs": ["south-african-style-malva-puddings-cream-sauce-ice-cream", "south-african-lamb-bobotie-raisin-rice-chutney", "durban-chicken-curry-bunny-chow-potatoes"],
        "eyebrow": "South African menu guide by meal role",
        "title": "Compare melktert, malva pudding, bobotie and bunny chow",
        "copy": "Compare chilled cinnamon milk tart in crisp pastry with warm cream-soaked malva pudding, savory lamb bobotie capped with baked egg custard, and chicken-curry bunny chow served in a bread loaf by meal role, defining vessel, active work, safe doneness cue, serving temperature and make-ahead value.",
    },
    "grilled-turmeric-chicken-satay-peanut-sauce-cucumber-salad": {
        "slugs": ["indonesian-gado-gado-tofu-eggs-peanut-sauce", "vietnamese-shrimp-summer-rolls-peanut-hoisin-sauce", "instant-pot-ghanaian-style-chicken-peanut-stew-sweet-potatoes"],
        "eyebrow": "Peanut sauce dinner methods",
        "title": "Choose a peanut-based dinner by texture and cooking method",
        "copy": "Compare grilled chicken skewers with a warm peanut dip, gado-gado with pourable peanut dressing, fresh shrimp rolls with peanut-hoisin sauce and pressure-cooked chicken stew with peanuts by heat source, sauce consistency, fresh components and make-ahead limits.",
    },
    "indonesian-gado-gado-tofu-eggs-peanut-sauce": {
        "slugs": ["grilled-turmeric-chicken-satay-peanut-sauce-cucumber-salad", "vietnamese-shrimp-summer-rolls-peanut-hoisin-sauce", "instant-pot-ghanaian-style-chicken-peanut-stew-sweet-potatoes"],
        "eyebrow": "Peanut sauce dinner methods",
        "title": "Choose a peanut-based dinner by texture and cooking method",
        "copy": "Compare gado-gado with pourable peanut dressing, grilled chicken skewers with a warm peanut dip, fresh shrimp rolls with peanut-hoisin sauce and pressure-cooked chicken stew with peanuts by heat source, sauce consistency, fresh components and make-ahead limits.",
    },
    "vietnamese-shrimp-summer-rolls-peanut-hoisin-sauce": {
        "slugs": ["grilled-turmeric-chicken-satay-peanut-sauce-cucumber-salad", "indonesian-gado-gado-tofu-eggs-peanut-sauce", "instant-pot-ghanaian-style-chicken-peanut-stew-sweet-potatoes"],
        "eyebrow": "Peanut sauce dinner methods",
        "title": "Choose a peanut-based dinner by texture and cooking method",
        "copy": "Compare fresh shrimp rolls with peanut-hoisin sauce, grilled chicken skewers with a warm peanut dip, gado-gado with pourable peanut dressing and pressure-cooked chicken stew with peanuts by heat source, sauce consistency, fresh components and make-ahead limits.",
    },
    "instant-pot-ghanaian-style-chicken-peanut-stew-sweet-potatoes": {
        "slugs": ["grilled-turmeric-chicken-satay-peanut-sauce-cucumber-salad", "indonesian-gado-gado-tofu-eggs-peanut-sauce", "vietnamese-shrimp-summer-rolls-peanut-hoisin-sauce", "ghanaian-kelewele-ginger-chile-fried-plantains"],
        "eyebrow": "Peanut sauce dinner methods",
        "title": "Choose a peanut-based dinner by texture and cooking method",
        "copy": "Compare pressure-cooked chicken stew with peanuts, grilled chicken skewers with a warm peanut dip, gado-gado with pourable peanut dressing and fresh shrimp rolls with peanut-hoisin sauce by heat source, sauce consistency, fresh components and make-ahead limits. For a Ghanaian side with a contrast in texture, serve ginger-chile kelewele on a separate plate so the fried edges stay firm rather than softening in the stew.",
    },
    "stuffed-acorn-squash-wheat-berries-lentils-walnuts": {
        "slugs": ["turkey-taco-stuffed-sweet-potatoes", "saucy-ground-beef-rice-stuffed-peppers", "instant-pot-romanian-sarmale-beef-pork-rice"],
        "eyebrow": "Filled vegetable dinner methods",
        "title": "Choose a stuffed vegetable by shell, filling and cooking method",
        "copy": "Compare roasted acorn squash with a grain-legume filling, sweet potatoes with turkey taco filling, bell peppers with beef and rice, and pressure-cooked cabbage rolls by vessel preparation, moisture control, total time and dependable doneness cue.",
    },
    "turkey-taco-stuffed-sweet-potatoes": {
        "slugs": ["stuffed-acorn-squash-wheat-berries-lentils-walnuts", "saucy-ground-beef-rice-stuffed-peppers", "instant-pot-romanian-sarmale-beef-pork-rice"],
        "eyebrow": "Filled vegetable dinner methods",
        "title": "Choose a stuffed vegetable by shell, filling and cooking method",
        "copy": "Compare baked sweet potatoes with turkey taco filling, roasted acorn squash with grains and lentils, bell peppers with beef and rice, and pressure-cooked cabbage rolls by vessel preparation, moisture control, total time and dependable doneness cue.",
    },
    "saucy-ground-beef-rice-stuffed-peppers": {
        "slugs": ["stuffed-acorn-squash-wheat-berries-lentils-walnuts", "turkey-taco-stuffed-sweet-potatoes", "instant-pot-romanian-sarmale-beef-pork-rice"],
        "eyebrow": "Filled vegetable dinner methods",
        "title": "Choose a stuffed vegetable by shell, filling and cooking method",
        "copy": "Compare bell peppers with beef and rice, roasted acorn squash with grains and lentils, baked sweet potatoes with turkey taco filling, and pressure-cooked cabbage rolls by vessel preparation, moisture control, total time and dependable doneness cue.",
    },
    "instant-pot-romanian-sarmale-beef-pork-rice": {
        "slugs": ["romanian-mamaliga-sour-cream-brined-cheese", "stuffed-acorn-squash-wheat-berries-lentils-walnuts", "turkey-taco-stuffed-sweet-potatoes", "saucy-ground-beef-rice-stuffed-peppers", "romanian-salata-de-vinete-roasted-eggplant-spread"],
        "eyebrow": "Romanian table and filled dinner methods",
        "title": "Pair Romanian cabbage rolls with mămăligă, or compare another filled vegetable",
        "copy": "Use soft mămăligă with sour cream and brined cheese as the traditional cornmeal partner for sarmale, then compare the pressure-cooked cabbage rolls with roasted acorn squash, taco-stuffed sweet potatoes and saucy beef-and-rice peppers by vessel and cooking method. For a make-ahead starter that won’t compete for the pressure cooker, roast eggplant the day before and serve the spread cool with sliced tomatoes.",
    },
    "romanian-papanasi-sour-cream-blueberry-preserves": {
        "slugs": ["romanian-mamaliga-sour-cream-brined-cheese", "instant-pot-romanian-sarmale-beef-pork-rice"],
        "eyebrow": "Romanian comfort-food guide",
        "title": "Choose a savory cornmeal meal or a cheese-doughnut dessert",
        "copy": "Compare hot mămăligă with cool sour cream and salty brined cheese against fried papanași with sour cream and blueberry preserves by course, cornmeal versus cheese dough, active time and make-ahead limits; sarmale completes the savory Romanian table.",
    },
    "romanian-mamaliga-sour-cream-brined-cheese": {
        "slugs": ["instant-pot-romanian-sarmale-beef-pork-rice", "romanian-papanasi-sour-cream-blueberry-preserves", "romanian-salata-de-vinete-roasted-eggplant-spread"],
        "eyebrow": "Romanian comfort-food guide",
        "title": "Build a Romanian meal around hot cornmeal, cabbage rolls or papanași",
        "copy": "Serve soft mămăligă with sour cream and brined cheese as a budget vegetarian meal or beside sarmale, then compare the savory cornmeal method with pressure-cooked cabbage rolls and fried papanași by course, active time, dairy finish and storage. If you are serving a crowd, make the roasted eggplant starter the day before so you only need to stir the cornmeal near serving time.",
    },
    "thai-style-red-curry-fish-cakes-sweet-chili-dip": {
        "slugs": ["crispy-corn-zucchini-fritters-jalapeno-lime-yogurt", "korean-tteokbokki-fish-cakes-scallions", "malaysian-char-kway-teow-prawns-chicken-bean-sprouts"],
        "eyebrow": "Crisp seafood and fritter methods",
        "title": "Choose a crisp cake or seafood bite by binder and cooking method",
        "copy": "Compare processed white-fish cakes with a sticky protein binder, flour-bound vegetable fritters, simmered Korean fish-cake sheets and sliced fish cake in smoky noodles by shaping method, heat source and reliable doneness cue.",
    },
    "crispy-corn-zucchini-fritters-jalapeno-lime-yogurt": {
        "slugs": ["thai-style-red-curry-fish-cakes-sweet-chili-dip", "korean-tteokbokki-fish-cakes-scallions", "malaysian-char-kway-teow-prawns-chicken-bean-sprouts"],
        "eyebrow": "Crisp seafood and fritter methods",
        "title": "Choose a crisp cake or seafood bite by binder and cooking method",
        "copy": "Compare flour-bound vegetable fritters with processed white-fish cakes, simmered Korean fish-cake sheets and sliced fish cake in smoky noodles by moisture control, shaping method, heat source and reliable doneness cue.",
    },
    "korean-tteokbokki-fish-cakes-scallions": {
        "slugs": ["thai-style-red-curry-fish-cakes-sweet-chili-dip", "crispy-corn-zucchini-fritters-jalapeno-lime-yogurt", "malaysian-char-kway-teow-prawns-chicken-bean-sprouts"],
        "eyebrow": "Crisp seafood and fritter methods",
        "title": "Choose a crisp cake or seafood bite by binder and cooking method",
        "copy": "Compare simmered Korean fish-cake sheets with processed white-fish cakes, flour-bound vegetable fritters and sliced fish cake in smoky noodles by product form, moisture control, heat source and reliable doneness cue.",
    },
    "malaysian-char-kway-teow-prawns-chicken-bean-sprouts": {
        "slugs": ["thai-style-red-curry-fish-cakes-sweet-chili-dip", "crispy-corn-zucchini-fritters-jalapeno-lime-yogurt", "korean-tteokbokki-fish-cakes-scallions"],
        "eyebrow": "Crisp seafood and fritter methods",
        "title": "Choose a crisp cake or seafood bite by binder and cooking method",
        "copy": "Compare sliced fish cake in smoky noodles with processed white-fish cakes, flour-bound vegetable fritters and simmered Korean fish-cake sheets by product form, heat source and reliable doneness cue.",
    },
    "honey-walnut-baked-pears-cinnamon": {
        "slugs": ["pear-frangipane-tart-almond-shortcrust", "french-tarte-tatin-caramelized-apples", "blackberry-blueberry-cornmeal-cobbler"],
        "eyebrow": "Fruit dessert method guide",
        "title": "Choose a fruit dessert by structure and baking method",
        "copy": "Compare stuffed roasted pear halves with a structured pear-almond tart, caramelized upside-down apple tart and juicy berry cobbler by fruit preparation, crust, texture and make-ahead limits.",
    },
    "pear-frangipane-tart-almond-shortcrust": {
        "slugs": ["honey-walnut-baked-pears-cinnamon", "french-tarte-tatin-caramelized-apples", "blackberry-blueberry-cornmeal-cobbler"],
        "eyebrow": "Fruit dessert method guide",
        "title": "Choose a fruit dessert by structure and baking method",
        "copy": "Compare a structured pear-almond tart with stuffed roasted pear halves, caramelized upside-down apple tart and juicy berry cobbler by fruit preparation, crust, texture and make-ahead limits.",
    },
    "french-tarte-tatin-caramelized-apples": {
        "slugs": ["honey-walnut-baked-pears-cinnamon", "pear-frangipane-tart-almond-shortcrust", "blackberry-blueberry-cornmeal-cobbler"],
        "eyebrow": "Fruit dessert method guide",
        "title": "Choose a fruit dessert by structure and baking method",
        "copy": "Compare caramelized upside-down apple tart with stuffed roasted pear halves, a structured pear-almond tart and juicy berry cobbler by fruit preparation, crust, texture and make-ahead limits.",
    },
    "blackberry-blueberry-cornmeal-cobbler": {
        "slugs": ["honey-walnut-baked-pears-cinnamon", "pear-frangipane-tart-almond-shortcrust", "french-tarte-tatin-caramelized-apples"],
        "eyebrow": "Fruit dessert method guide",
        "title": "Choose a fruit dessert by structure and baking method",
        "copy": "Compare juicy berry cobbler with stuffed roasted pear halves, a structured pear-almond tart and caramelized upside-down apple tart by fruit preparation, crust, texture and make-ahead limits.",
    },
    "miso-savory-oats-poached-eggs-sesame-chive-crunch": {
        "slugs": ["apple-cinnamon-baked-oatmeal", "instant-pot-egyptian-style-ful-medames-breakfast-platter", "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "costa-rican-gallo-pinto-eggs-cheese-tortillas"],
        "eyebrow": "Breakfast base and egg guide",
        "title": "Choose a savory or sweet breakfast by base and method",
        "copy": "Compare creamy stovetop miso oats with sweet baked oatmeal, pressure-cooked fava beans, poached eggs over garlicky yogurt and skillet-finished gallo pinto by base, texture, active time and make-ahead limits.",
    },
    "apple-cinnamon-baked-oatmeal": {
        "slugs": ["miso-savory-oats-poached-eggs-sesame-chive-crunch", "instant-pot-egyptian-style-ful-medames-breakfast-platter", "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "costa-rican-gallo-pinto-eggs-cheese-tortillas"],
        "eyebrow": "Breakfast base and egg guide",
        "title": "Choose a savory or sweet breakfast by base and method",
        "copy": "Compare sweet baked apple oatmeal with creamy stovetop miso oats, pressure-cooked fava beans, poached eggs over garlicky yogurt and skillet-finished gallo pinto by base, texture, active time and make-ahead limits.",
    },
    "instant-pot-egyptian-style-ful-medames-breakfast-platter": {
        "slugs": ["mexican-molletes-refried-pinto-beans-melted-cheese", "egyptian-feteer-meshaltet-honey-cream-feta", "miso-savory-oats-poached-eggs-sesame-chive-crunch", "apple-cinnamon-baked-oatmeal", "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "costa-rican-gallo-pinto-eggs-cheese-tortillas"],
        "eyebrow": "Breakfast base and egg guide",
        "title": "Choose a savory or sweet breakfast by base and method",
        "copy": "Compare pressure-cooked fava beans with creamy stovetop miso oats, sweet baked oatmeal, poached eggs over garlicky yogurt and skillet-finished gallo pinto by base, texture, active time and make-ahead limits. If you want breakfast from canned pinto beans in 25 minutes, choose molletes: mash the beans into a thick spread and bake them on crisp rolls instead of serving them in a bowl.",
    },
    "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter": {
        "slugs": ["miso-savory-oats-poached-eggs-sesame-chive-crunch", "apple-cinnamon-baked-oatmeal", "instant-pot-egyptian-style-ful-medames-breakfast-platter", "costa-rican-gallo-pinto-eggs-cheese-tortillas"],
        "eyebrow": "Breakfast base and egg guide",
        "title": "Choose a savory or sweet breakfast by base and method",
        "copy": "Compare poached eggs over garlicky yogurt with creamy stovetop miso oats, sweet baked oatmeal, pressure-cooked fava beans and skillet-finished gallo pinto by base, texture, active time and make-ahead limits.",
    },
    "costa-rican-gallo-pinto-eggs-cheese-tortillas": {
        "slugs": ["miso-savory-oats-poached-eggs-sesame-chive-crunch", "apple-cinnamon-baked-oatmeal", "instant-pot-egyptian-style-ful-medames-breakfast-platter", "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter"],
        "eyebrow": "Breakfast base and egg guide",
        "title": "Choose a savory or sweet breakfast by base and method",
        "copy": "Compare skillet-finished gallo pinto with creamy stovetop miso oats, sweet baked oatmeal, pressure-cooked fava beans and poached eggs over garlicky yogurt by base, texture, active time and make-ahead limits.",
    },
    "smoky-warm-lentils-red-pepper-parsley-lemon": {
        "slugs": ["spanish-style-tomato-butter-beans-smoked-paprika", "instant-pot-turkish-kuru-fasulye-white-bean-stew", "pantry-chickpea-coconut-curry", "georgian-lobio-skillet-mchadi-corn-cakes"],
        "eyebrow": "Budget pulse method guide",
        "title": "Choose a budget bean or lentil meal by texture and method",
        "copy": "Compare glossy skillet lentils, tomato butter beans, pressure-cooked white-bean stew, coconut chickpea curry and partly crushed Georgian lobio with mchadi by pulse, texture, cookware, bean-safety step and make-ahead strategy.",
    },
    "spanish-style-tomato-butter-beans-smoked-paprika": {
        "slugs": ["smoky-warm-lentils-red-pepper-parsley-lemon", "instant-pot-turkish-kuru-fasulye-white-bean-stew", "pantry-chickpea-coconut-curry", "georgian-lobio-skillet-mchadi-corn-cakes"],
        "eyebrow": "Budget pulse method guide",
        "title": "Choose a budget bean or lentil meal by texture and method",
        "copy": "Compare saucy tomato butter beans with glossy skillet lentils, pressure-cooked white-bean stew, coconut chickpea curry and partly crushed Georgian lobio with mchadi by pulse, texture, cookware, bean-safety step and make-ahead strategy.",
    },
    "instant-pot-turkish-kuru-fasulye-white-bean-stew": {
        "slugs": ["smoky-warm-lentils-red-pepper-parsley-lemon", "spanish-style-tomato-butter-beans-smoked-paprika", "pantry-chickpea-coconut-curry", "georgian-lobio-skillet-mchadi-corn-cakes"],
        "eyebrow": "Budget pulse method guide",
        "title": "Choose a budget bean or lentil meal by texture and method",
        "copy": "Compare pressure-cooked white-bean stew with glossy skillet lentils, tomato butter beans, coconut chickpea curry and partly crushed Georgian lobio with mchadi by pulse, texture, cookware, bean-safety step and make-ahead strategy.",
    },
    "pantry-chickpea-coconut-curry": {
        "slugs": ["smoky-warm-lentils-red-pepper-parsley-lemon", "spanish-style-tomato-butter-beans-smoked-paprika", "instant-pot-turkish-kuru-fasulye-white-bean-stew", "georgian-lobio-skillet-mchadi-corn-cakes"],
        "eyebrow": "Budget pulse method guide",
        "title": "Choose a budget bean or lentil meal by texture and method",
        "copy": "Compare a simmered coconut chickpea curry with glossy skillet lentils, tomato butter beans, pressure-cooked white-bean stew and partly crushed Georgian lobio with mchadi by pulse, texture, cookware, bean-safety step and make-ahead strategy.",
    },
    "georgian-lobio-skillet-mchadi-corn-cakes": {
        "slugs": ["smoky-warm-lentils-red-pepper-parsley-lemon", "spanish-style-tomato-butter-beans-smoked-paprika", "instant-pot-turkish-kuru-fasulye-white-bean-stew", "pantry-chickpea-coconut-curry"],
        "eyebrow": "Budget pulse method guide",
        "title": "Choose a budget bean or lentil meal by texture and method",
        "copy": "Compare partly crushed Georgian kidney-bean lobio with mchadi against glossy skillet lentils, tomato butter beans, pressure-cooked white-bean stew and coconut chickpea curry by pulse, texture, cookware, bean-safety step and make-ahead strategy.",
    },
    "crispy-fried-beef-empanadas-paprika-cumin": {
        "slugs": ["polish-potato-cheese-pierogi", "salvadoran-style-bean-cheese-pupusas-curtido-salsa-roja", "filipino-lumpiang-sariwa-garlic-peanut-sauce"],
        "eyebrow": "Filled-dough method guide",
        "title": "Choose a filled-dough dinner by wrapper and cooking method",
        "copy": "Compare fried fork-sealed wheat empanadas, boiled-and-seared pierogi, griddled masa pupusas and soft fresh lumpia by wrapper, filling moisture, sealing method and make-ahead strategy.",
    },
    "polish-potato-cheese-pierogi": {
        "slugs": ["polish-barszcz-czerwony-mushroom-uszka", "afghan-style-aushak-leek-dumplings-tomato-garlic-yogurt", "afghan-style-potato-scallion-bolani-yogurt", "nepali-style-spinach-vegetable-momos-tomato-sesame-achar"],
        "eyebrow": "Filled doughs by cooking method",
        "title": "Compare boiled, griddled and steamed filled doughs",
        "copy": "Compare boiled-then-sautéed potato-cheese pierogi, boiled leek-filled aushak with tomato and yogurt, skillet-crisp Afghan bolani with potato and scallion, and steamed spinach momos with tomato-sesame achar by wrapper, moisture control, sealing method and make-ahead strategy. For a smaller Polish dumpling served in soup, see the square-cut mushroom uszka and their make-ahead instructions.",
    },
    "salvadoran-style-bean-cheese-pupusas-curtido-salsa-roja": {
        "slugs": ["crispy-fried-beef-empanadas-paprika-cumin", "polish-potato-cheese-pierogi", "filipino-lumpiang-sariwa-garlic-peanut-sauce"],
        "eyebrow": "Filled-dough method guide",
        "title": "Choose a filled-dough dinner by wrapper and cooking method",
        "copy": "Compare griddled masa pupusas, fried fork-sealed wheat empanadas, boiled-and-seared pierogi and soft fresh lumpia by wrapper, filling moisture, sealing method and make-ahead strategy.",
    },
    "filipino-lumpiang-sariwa-garlic-peanut-sauce": {
        "slugs": ["filipino-tortang-talong-eggplant-omelet-rice"],
        "eyebrow": "Filipino vegetable meals by wrapper and egg",
        "title": "Compare soft fresh lumpia with smoky eggplant omelet",
        "copy": "Choose soft crepe-wrapped vegetables with garlic-peanut sauce or a whole charred eggplant fanned into seasoned egg and pan-fried; compare vegetable prep, protein, wrapper or binder, active work, serving temperature and make-ahead limits.",
    },
    "filipino-tortang-talong-eggplant-omelet-rice": {
        "slugs": ["filipino-lumpiang-sariwa-garlic-peanut-sauce"],
        "eyebrow": "Filipino vegetable meals by wrapper and egg",
        "title": "Compare smoky eggplant omelet with soft fresh lumpia",
        "copy": "Choose a whole charred eggplant fanned into seasoned egg and pan-fried or soft crepe-wrapped vegetables with garlic-peanut sauce; compare vegetable prep, protein, wrapper or binder, active work, serving temperature and make-ahead limits.",
    },
    "soupy-sichuan-style-dan-dan-noodles-pork-sesame": {
        "slugs": ["sichuan-style-mapo-tofu-pork-rice", "taiwanese-style-red-braised-beef-noodle-soup", "flaky-chinese-scallion-pancakes", "taiwanese-three-cup-chicken-thai-basil-ginger-garlic"],
        "eyebrow": "Chinese pantry and texture guide",
        "title": "Choose a Chinese-inspired dinner by sauce and texture",
        "copy": "Compare broth-loosened sesame dan dan noodles, glossy chile-bean mapo tofu, long-simmered red-braised beef noodle soup and pan-fried layered scallion pancakes alongside saucy Taiwanese three-cup chicken by sauce structure, pantry ingredients, texture and hands-on time.",
    },
    "sichuan-style-mapo-tofu-pork-rice": {
        "slugs": ["soupy-sichuan-style-dan-dan-noodles-pork-sesame", "taiwanese-style-red-braised-beef-noodle-soup", "flaky-chinese-scallion-pancakes", "taiwanese-three-cup-chicken-thai-basil-ginger-garlic"],
        "eyebrow": "Chinese pantry and texture guide",
        "title": "Choose a Chinese-inspired dinner by sauce and texture",
        "copy": "Compare glossy chile-bean mapo tofu, broth-loosened sesame dan dan noodles, long-simmered red-braised beef noodle soup and pan-fried layered scallion pancakes alongside saucy Taiwanese three-cup chicken by sauce structure, pantry ingredients, texture and hands-on time.",
    },
    "taiwanese-style-red-braised-beef-noodle-soup": {
        "slugs": ["soupy-sichuan-style-dan-dan-noodles-pork-sesame", "sichuan-style-mapo-tofu-pork-rice", "flaky-chinese-scallion-pancakes", "taiwanese-three-cup-chicken-thai-basil-ginger-garlic"],
        "eyebrow": "Chinese pantry and texture guide",
        "title": "Choose a Chinese-inspired dinner by sauce and texture",
        "copy": "Compare long-simmered red-braised beef noodle soup, broth-loosened sesame dan dan noodles, glossy chile-bean mapo tofu and pan-fried layered scallion pancakes alongside saucy Taiwanese three-cup chicken by sauce structure, pantry ingredients, texture and hands-on time.",
    },
    "flaky-chinese-scallion-pancakes": {
        "slugs": ["soupy-sichuan-style-dan-dan-noodles-pork-sesame", "sichuan-style-mapo-tofu-pork-rice", "taiwanese-style-red-braised-beef-noodle-soup", "taiwanese-three-cup-chicken-thai-basil-ginger-garlic"],
        "eyebrow": "Chinese pantry and texture guide",
        "title": "Choose a Chinese-inspired dinner by sauce and texture",
        "copy": "Compare pan-fried layered scallion pancakes, broth-loosened sesame dan dan noodles, glossy chile-bean mapo tofu and long-simmered red-braised beef noodle soup alongside saucy Taiwanese three-cup chicken by sauce structure, pantry ingredients, texture and hands-on time.",
    },
    "weeknight-aloo-gobi-tomato-cumin-cilantro": {
        "slugs": ["weeknight-palak-paneer-toasted-cumin-ginger", "mumbai-style-pav-bhaji-buttered-rolls-lime", "instant-pot-indian-vegetable-biryani-pomegranate-raita"],
        "eyebrow": "Indian vegetarian method guide",
        "title": "Choose an Indian-inspired vegetable dinner by technique",
        "copy": "Compare dry-sautéed aloo gobi, blended spinach paneer, griddled vegetable mash and pressure-steamed vegetable biryani by texture, cookware, hands-on time and make-ahead strategy.",
    },
    "weeknight-palak-paneer-toasted-cumin-ginger": {
        "slugs": ["weeknight-aloo-gobi-tomato-cumin-cilantro", "mumbai-style-pav-bhaji-buttered-rolls-lime", "instant-pot-indian-vegetable-biryani-pomegranate-raita"],
        "eyebrow": "Indian vegetarian method guide",
        "title": "Choose an Indian-inspired vegetable dinner by technique",
        "copy": "Compare blended spinach paneer, dry-sautéed aloo gobi, griddled vegetable mash and pressure-steamed vegetable biryani by texture, cookware, hands-on time and make-ahead strategy.",
    },
    "mumbai-style-pav-bhaji-buttered-rolls-lime": {
        "slugs": ["weeknight-aloo-gobi-tomato-cumin-cilantro", "weeknight-palak-paneer-toasted-cumin-ginger", "instant-pot-indian-vegetable-biryani-pomegranate-raita"],
        "eyebrow": "Indian vegetarian method guide",
        "title": "Choose an Indian-inspired vegetable dinner by technique",
        "copy": "Compare griddled vegetable mash, dry-sautéed aloo gobi, blended spinach paneer and pressure-steamed vegetable biryani by texture, cookware, hands-on time and make-ahead strategy.",
    },
    "instant-pot-indian-vegetable-biryani-pomegranate-raita": {
        "slugs": ["weeknight-aloo-gobi-tomato-cumin-cilantro", "weeknight-palak-paneer-toasted-cumin-ginger", "mumbai-style-pav-bhaji-buttered-rolls-lime"],
        "eyebrow": "Indian vegetarian method guide",
        "title": "Choose an Indian-inspired vegetable dinner by technique",
        "copy": "Compare pressure-steamed vegetable biryani, dry-sautéed aloo gobi, blended spinach paneer and griddled vegetable mash by texture, cookware, hands-on time and make-ahead strategy.",
    },
    "weeknight-beef-bibimbap-sesame-vegetables-fried-egg": {
        "slugs": ["kimchi-fried-rice-crispy-fried-egg-scallions", "korean-beef-japchae-spinach-shiitakes-sesame", "korean-bbq-ribeye-bowls-crunchy-cucumber"],
        "eyebrow": "Korean dinner method guide",
        "title": "Choose a Korean-inspired dinner by component and technique",
        "copy": "Compare separately seasoned bibimbap components, one-pan kimchi fried rice, separately sautéed japchae vegetables and quick-marinated bulgogi-style ribeye by rice or noodle base, vegetable treatment, beef cut and make-ahead strategy.",
    },
    "kimchi-fried-rice-crispy-fried-egg-scallions": {
        "slugs": ["weeknight-beef-bibimbap-sesame-vegetables-fried-egg", "korean-beef-japchae-spinach-shiitakes-sesame", "korean-bbq-ribeye-bowls-crunchy-cucumber"],
        "eyebrow": "Korean dinner method guide",
        "title": "Choose a Korean-inspired dinner by component and technique",
        "copy": "Compare one-pan kimchi fried rice, separately seasoned bibimbap components, separately sautéed japchae vegetables and quick-marinated bulgogi-style ribeye by rice or noodle base, vegetable treatment, beef cut and make-ahead strategy.",
    },
    "korean-beef-japchae-spinach-shiitakes-sesame": {
        "slugs": ["weeknight-beef-bibimbap-sesame-vegetables-fried-egg", "kimchi-fried-rice-crispy-fried-egg-scallions", "korean-bbq-ribeye-bowls-crunchy-cucumber"],
        "eyebrow": "Korean dinner method guide",
        "title": "Choose a Korean-inspired dinner by component and technique",
        "copy": "Compare separately sautéed japchae vegetables, separately seasoned bibimbap components, one-pan kimchi fried rice and quick-marinated bulgogi-style ribeye by rice or noodle base, vegetable treatment, beef cut and make-ahead strategy.",
    },
    "korean-bbq-ribeye-bowls-crunchy-cucumber": {
        "slugs": ["weeknight-beef-bibimbap-sesame-vegetables-fried-egg", "kimchi-fried-rice-crispy-fried-egg-scallions", "korean-beef-japchae-spinach-shiitakes-sesame"],
        "eyebrow": "Korean dinner method guide",
        "title": "Choose a Korean-inspired dinner by component and technique",
        "copy": "Compare quick-marinated bulgogi-style ribeye, separately seasoned bibimbap components, one-pan kimchi fried rice and separately sautéed japchae vegetables by rice or noodle base, vegetable treatment, beef cut and make-ahead strategy.",
    },
    "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter": {
        "slugs": ["cottage-cheese-protein-pancakes", "eastern-european-syrniki-sour-cream-fruit", "cottage-cheese-frittata-tomatoes-green-peppers", "freezer-breakfast-burritos", "berry-almond-chia-pudding-toasted-seeds"],
        "eyebrow": "Breakfast planning",
        "title": "Build a fast and make-ahead breakfast rotation",
        "copy": "Compare fresh-poached çılbır, hot protein pancakes, farmer-cheese syrniki, a vegetable-packed frittata, freezer-ready burritos and no-cook chia cups by total time, cost, storage and morning effort.",
    },
    "creamy-lemon-parmesan-farfalle-cherry-tomatoes-basil": {
        "slugs": ["garlic-butter-shrimp-pasta", "roasted-garlic-primavera-linguine", "one-pot-creamy-tomato-orzo"],
        "eyebrow": "Pasta sauce technique",
        "title": "Choose a weeknight pasta by sauce-building method",
        "copy": "Compare off-heat Parmesan emulsification for creamy farfalle, garlic-butter pan sauce for shrimp spaghetti, roasted-vegetable purée for primavera linguine and one-pot starch release for tomato orzo by how each sauce gains body and when its finishing ingredients are added.",
    },
    "garlic-butter-shrimp-pasta": {
        "slugs": ["creamy-lemon-parmesan-farfalle-cherry-tomatoes-basil", "roasted-garlic-primavera-linguine", "one-pot-creamy-tomato-orzo"],
        "eyebrow": "Pasta sauce technique",
        "title": "Choose a weeknight pasta by sauce-building method",
        "copy": "Compare garlic-butter pan sauce for shrimp spaghetti, off-heat Parmesan emulsification for creamy farfalle, roasted-vegetable purée for primavera linguine and one-pot starch release for tomato orzo by how each sauce gains body and when its finishing ingredients are added.",
    },
    "roasted-garlic-primavera-linguine": {
        "slugs": ["creamy-lemon-parmesan-farfalle-cherry-tomatoes-basil", "garlic-butter-shrimp-pasta", "one-pot-creamy-tomato-orzo"],
        "eyebrow": "Pasta sauce technique",
        "title": "Choose a weeknight pasta by sauce-building method",
        "copy": "Compare roasted-vegetable purée for primavera linguine, off-heat Parmesan emulsification for creamy farfalle, garlic-butter pan sauce for shrimp spaghetti and one-pot starch release for tomato orzo by how each sauce gains body and when its finishing ingredients are added.",
    },
    "one-pot-creamy-tomato-orzo": {
        "slugs": ["creamy-lemon-parmesan-farfalle-cherry-tomatoes-basil", "garlic-butter-shrimp-pasta", "roasted-garlic-primavera-linguine"],
        "eyebrow": "Pasta sauce technique",
        "title": "Choose a weeknight pasta by sauce-building method",
        "copy": "Compare one-pot starch release for tomato orzo, off-heat Parmesan emulsification for creamy farfalle, garlic-butter pan sauce for shrimp spaghetti and roasted-vegetable purée for primavera linguine by how each sauce gains body and when its finishing ingredients are added.",
    },
    "skillet-chicken-meatballs-tomato-basil-sauce-garlic-toast": {
        "slugs": ["harissa-lamb-meatballs-herbed-couscous", "thai-chili-turkey-meatball-noodle-bowls", "instant-pot-turkey-meatballs-penne"],
        "eyebrow": "Meatball method guide",
        "title": "Choose a meatball dinner by cooking method and texture",
        "copy": "Compare skillet-browned chicken finished in tomato sauce, oven-roasted lamb with couscous, baked turkey with rice noodles and pressure-cooked turkey with penne by binder, heat source, safe center temperature and sauce timing.",
    },
    "harissa-lamb-meatballs-herbed-couscous": {
        "slugs": ["skillet-chicken-meatballs-tomato-basil-sauce-garlic-toast", "thai-chili-turkey-meatball-noodle-bowls", "instant-pot-turkey-meatballs-penne"],
        "eyebrow": "Meatball method guide",
        "title": "Choose a meatball dinner by cooking method and texture",
        "copy": "Compare high-heat roasted lamb with skillet-browned chicken finished in tomato sauce, baked turkey with rice noodles and pressure-cooked turkey with penne by binder, heat source, safe center temperature and sauce timing.",
    },
    "thai-chili-turkey-meatball-noodle-bowls": {
        "slugs": ["skillet-chicken-meatballs-tomato-basil-sauce-garlic-toast", "harissa-lamb-meatballs-herbed-couscous", "instant-pot-turkey-meatballs-penne"],
        "eyebrow": "Meatball method guide",
        "title": "Choose a meatball dinner by cooking method and texture",
        "copy": "Compare ginger-scallion turkey baked for rice-noodle bowls with skillet-browned chicken finished in tomato sauce, high-heat roasted lamb and pressure-cooked turkey with penne by binder, heat source, safe center temperature and sauce timing.",
    },
    "instant-pot-turkey-meatballs-penne": {
        "slugs": ["skillet-chicken-meatballs-tomato-basil-sauce-garlic-toast", "harissa-lamb-meatballs-herbed-couscous", "thai-chili-turkey-meatball-noodle-bowls"],
        "eyebrow": "Meatball method guide",
        "title": "Choose a meatball dinner by cooking method and texture",
        "copy": "Compare pressure-cooked turkey layered with penne and marinara with skillet-browned chicken finished in tomato sauce, high-heat roasted lamb and ginger-scallion turkey baked for rice noodles by binder, heat source, safe center temperature and sauce timing.",
    },
    "spinach-feta-stuffed-portobellos-lemon-herb-pearl-couscous": {
        "slugs": ["sheet-pan-sweet-potato-mushroom-fajitas-guacamole", "miso-glazed-eggplant-herby-white-bean-tahini-seed-crunch", "warm-halloumi-crispy-chickpea-salad-herb-toasts"],
        "eyebrow": "Meatless dinner structure",
        "title": "Choose a vegetable-forward dinner by moisture-control method",
        "copy": "Compare pre-roasted stuffed portobellos, spread-out sheet-pan mushrooms, salted glazed eggplant and crisped chickpeas by where moisture is removed, how richness is balanced and which starch completes the plate.",
    },
    "sheet-pan-sweet-potato-mushroom-fajitas-guacamole": {
        "slugs": ["spinach-feta-stuffed-portobellos-lemon-herb-pearl-couscous", "miso-glazed-eggplant-herby-white-bean-tahini-seed-crunch", "warm-halloumi-crispy-chickpea-salad-herb-toasts"],
        "eyebrow": "Meatless dinner structure",
        "title": "Choose a vegetable-forward dinner by moisture-control method",
        "copy": "Compare spread-out sheet-pan mushrooms with pre-roasted stuffed portobellos, salted glazed eggplant and crisped chickpeas by where moisture is removed, how richness is balanced and which starch completes the plate.",
    },
    "miso-glazed-eggplant-herby-white-bean-tahini-seed-crunch": {
        "slugs": ["spinach-feta-stuffed-portobellos-lemon-herb-pearl-couscous", "sheet-pan-sweet-potato-mushroom-fajitas-guacamole", "warm-halloumi-crispy-chickpea-salad-herb-toasts"],
        "eyebrow": "Meatless dinner structure",
        "title": "Choose a vegetable-forward dinner by moisture-control method",
        "copy": "Compare salted glazed eggplant with pre-roasted stuffed portobellos, spread-out sheet-pan mushrooms and crisped chickpeas by where moisture is removed, how richness is balanced and which starch completes the plate.",
    },
    "warm-halloumi-crispy-chickpea-salad-herb-toasts": {
        "slugs": ["spinach-feta-stuffed-portobellos-lemon-herb-pearl-couscous", "sheet-pan-sweet-potato-mushroom-fajitas-guacamole", "miso-glazed-eggplant-herby-white-bean-tahini-seed-crunch"],
        "eyebrow": "Meatless dinner structure",
        "title": "Choose a vegetable-forward dinner by moisture-control method",
        "copy": "Compare crisped chickpeas and seared halloumi with pre-roasted stuffed portobellos, spread-out sheet-pan mushrooms and salted glazed eggplant by where moisture is removed, how richness is balanced and which starch completes the plate.",
    },
    "air-fryer-chili-lime-shrimp-avocado-toasts": {
        "slugs": ["air-fryer-salmon-bites", "air-fryer-chicken-parmesan", "air-fryer-crispy-potato-wedges"],
        "eyebrow": "Air-fryer technique",
        "title": "Choose an air-fryer recipe by coating and doneness cue",
        "copy": "Compare uncoated chili-lime shrimp, salmon cubes, breaded chicken cutlets and soaked potato wedges by food type, basket temperature, turning point and reliable doneness cue.",
    },
    "air-fryer-salmon-bites": {
        "slugs": ["air-fryer-chili-lime-shrimp-avocado-toasts", "air-fryer-chicken-parmesan", "air-fryer-crispy-potato-wedges"],
        "eyebrow": "Air-fryer technique",
        "title": "Choose an air-fryer recipe by coating and doneness cue",
        "copy": "Compare salmon cubes with uncoated chili-lime shrimp, breaded chicken cutlets and soaked potato wedges by food type, basket temperature, turning point and reliable doneness cue.",
    },
    "air-fryer-chicken-parmesan": {
        "slugs": ["air-fryer-chili-lime-shrimp-avocado-toasts", "air-fryer-salmon-bites", "air-fryer-crispy-potato-wedges"],
        "eyebrow": "Air-fryer technique",
        "title": "Choose an air-fryer recipe by coating and doneness cue",
        "copy": "Compare breaded chicken cutlets with uncoated chili-lime shrimp, salmon cubes and soaked potato wedges by food type, basket temperature, turning point and reliable doneness cue.",
    },
    "air-fryer-crispy-potato-wedges": {
        "slugs": ["air-fryer-chili-lime-shrimp-avocado-toasts", "air-fryer-salmon-bites", "air-fryer-chicken-parmesan"],
        "eyebrow": "Air-fryer technique",
        "title": "Choose an air-fryer recipe by coating and doneness cue",
        "copy": "Compare soaked potato wedges with uncoated chili-lime shrimp, salmon cubes and breaded chicken cutlets by food type, basket temperature, turning point and reliable doneness cue.",
    },
    "roasted-pumpkin-cardamom-soup-pepitas-lime-crema": {
        "slugs": ["roasted-sweet-potato-ginger-soup", "instant-pot-vegan-corn-potato-chowder-chives", "instant-pot-broccoli-cheddar-soup"],
        "eyebrow": "Blended soup methods",
        "title": "Choose a cozy soup by base and blending method",
        "copy": "Compare silky oven-roasted pumpkin with warm spices, roasted sweet potato with ginger, a partially blended vegan corn-potato chowder and pressure-cooked broccoli-cheddar soup by vegetable base, texture and richness.",
    },
    "roasted-sweet-potato-ginger-soup": {
        "slugs": ["roasted-pumpkin-cardamom-soup-pepitas-lime-crema", "instant-pot-vegan-corn-potato-chowder-chives", "instant-pot-broccoli-cheddar-soup"],
        "eyebrow": "Blended soup methods",
        "title": "Choose a cozy soup by base and blending method",
        "copy": "Compare roasted sweet potato with ginger, silky oven-roasted pumpkin with warm spices, a partially blended vegan corn-potato chowder and pressure-cooked broccoli-cheddar soup by vegetable base, texture and richness.",
    },
    "instant-pot-vegan-corn-potato-chowder-chives": {
        "slugs": ["roasted-pumpkin-cardamom-soup-pepitas-lime-crema", "roasted-sweet-potato-ginger-soup", "instant-pot-broccoli-cheddar-soup"],
        "eyebrow": "Blended soup methods",
        "title": "Choose a cozy soup by base and blending method",
        "copy": "Compare a partially blended vegan corn-potato chowder with silky oven-roasted pumpkin and warm spices, roasted sweet potato with ginger and pressure-cooked broccoli-cheddar soup by vegetable base, texture and richness.",
    },
    "instant-pot-broccoli-cheddar-soup": {
        "slugs": ["roasted-pumpkin-cardamom-soup-pepitas-lime-crema", "roasted-sweet-potato-ginger-soup", "instant-pot-vegan-corn-potato-chowder-chives"],
        "eyebrow": "Blended soup methods",
        "title": "Choose a cozy soup by base and blending method",
        "copy": "Compare pressure-cooked broccoli-cheddar soup with silky oven-roasted pumpkin and warm spices, roasted sweet potato with ginger and a partially blended vegan corn-potato chowder by vegetable base, texture and richness.",
    },
    "chicken-chilaquiles-verdes-cotija-red-onion": {
        "slugs": ["mexican-molletes-refried-pinto-beans-melted-cheese", "rotisserie-chicken-enchilada-casserole", "instant-pot-mexican-beef-birria-tacos-consomme", "weeknight-beef-taco-skillet"],
        "eyebrow": "Mexican-inspired tortilla formats",
        "title": "Choose a tortilla dinner by texture and method",
        "copy": "Compare salsa-folded chilaquiles with a layered enchilada casserole, pressure-braised birria tacos and a one-pan beef-and-rice taco skillet by tortilla format, active time and texture. If you have firm rolls instead of tortillas, make bean-and-cheese molletes and put the salsa on the side to keep the bread crisp.",
    },
    "rotisserie-chicken-enchilada-casserole": {
        "slugs": ["chicken-chilaquiles-verdes-cotija-red-onion", "instant-pot-mexican-beef-birria-tacos-consomme", "weeknight-beef-taco-skillet"],
        "eyebrow": "Mexican-inspired tortilla formats",
        "title": "Choose a tortilla dinner by texture and method",
        "copy": "Compare a layered enchilada casserole with salsa-folded chilaquiles, pressure-braised birria tacos and a one-pan beef-and-rice taco skillet by tortilla format, active time and texture.",
    },
    "instant-pot-mexican-beef-birria-tacos-consomme": {
        "slugs": ["chicken-chilaquiles-verdes-cotija-red-onion", "rotisserie-chicken-enchilada-casserole", "weeknight-beef-taco-skillet"],
        "eyebrow": "Mexican-inspired tortilla formats",
        "title": "Choose a tortilla dinner by texture and method",
        "copy": "Compare crisp pressure-braised birria tacos with salsa-folded chilaquiles, a layered enchilada casserole and a one-pan beef-and-rice taco skillet by tortilla format, active time and texture.",
    },
    "weeknight-beef-taco-skillet": {
        "slugs": ["chicken-chilaquiles-verdes-cotija-red-onion", "rotisserie-chicken-enchilada-casserole", "instant-pot-mexican-beef-birria-tacos-consomme"],
        "eyebrow": "Mexican-inspired tortilla formats",
        "title": "Choose a tortilla dinner by texture and method",
        "copy": "Compare a one-pan beef-and-rice taco skillet with salsa-folded chilaquiles, a layered enchilada casserole and crisp pressure-braised birria tacos by tortilla format, active time and texture.",
    },
    "breton-buckwheat-galettes-smoked-salmon-dill-creme-fraiche": {
        "slugs": ["bistro-croque-madame-gruyere-bechamel-greens", "smoky-roasted-pepper-shakshuka-feta", "spanish-tortilla-espanola-potato-onion"],
        "eyebrow": "Savory brunch techniques",
        "title": "Choose a savory brunch by pan method",
        "copy": "Compare thin buckwheat galettes with cool smoked-salmon toppings, a griddled croque madame, eggs poached in pepper-tomato sauce and a deep potato-onion tortilla by active time, pan technique and make-ahead potential.",
    },
    "bistro-croque-madame-gruyere-bechamel-greens": {
        "slugs": ["breton-buckwheat-galettes-smoked-salmon-dill-creme-fraiche", "smoky-roasted-pepper-shakshuka-feta", "spanish-tortilla-espanola-potato-onion"],
        "eyebrow": "Savory brunch techniques",
        "title": "Choose a savory brunch by pan method",
        "copy": "Compare a griddled croque madame with thin buckwheat galettes and cool smoked-salmon toppings, eggs poached in pepper-tomato sauce and a deep potato-onion tortilla by active time, pan technique and make-ahead potential.",
    },
    "smoky-roasted-pepper-shakshuka-feta": {
        "slugs": ["breton-buckwheat-galettes-smoked-salmon-dill-creme-fraiche", "bistro-croque-madame-gruyere-bechamel-greens", "spanish-tortilla-espanola-potato-onion"],
        "eyebrow": "Savory brunch techniques",
        "title": "Choose a savory brunch by pan method",
        "copy": "Compare eggs poached in pepper-tomato sauce with thin buckwheat galettes and cool smoked-salmon toppings, a griddled croque madame and a deep potato-onion tortilla by active time, pan technique and make-ahead potential.",
    },
    "spanish-tortilla-espanola-potato-onion": {
        "slugs": ["persian-style-kuku-sabzi-walnuts-barberries", "breton-buckwheat-galettes-smoked-salmon-dill-creme-fraiche", "bistro-croque-madame-gruyere-bechamel-greens", "smoky-roasted-pepper-shakshuka-feta"],
        "eyebrow": "Savory brunch techniques",
        "title": "Choose a savory brunch by pan method",
        "copy": "Compare a deep potato-onion tortilla with thin buckwheat galettes and cool smoked-salmon toppings, a griddled croque madame and eggs poached in pepper-tomato sauce by active time, pan technique and make-ahead potential.",
    },
    "slow-cooker-apple-cider-pulled-pork-sandwiches-mustard-slaw": {
        "slugs": ["slow-cooker-salsa-verde-chicken", "slow-cooker-white-chicken-chili", "slow-cooker-beef-mushroom-ragu"],
        "eyebrow": "Slow-cooker dinner methods",
        "title": "Choose a slow-cooker dinner by cut and finish",
        "copy": "Compare shreddable cider-braised pork sandwiches, bright salsa-verde chicken, creamy white chicken chili and beef-mushroom ragu by protein, finishing step and serving style.",
    },
    "slow-cooker-salsa-verde-chicken": {
        "slugs": ["slow-cooker-apple-cider-pulled-pork-sandwiches-mustard-slaw", "slow-cooker-white-chicken-chili", "slow-cooker-beef-mushroom-ragu"],
        "eyebrow": "Slow-cooker dinner methods",
        "title": "Choose a slow-cooker dinner by cut and finish",
        "copy": "Compare bright salsa-verde chicken with shreddable cider-braised pork sandwiches, creamy white chicken chili and beef-mushroom ragu by protein, finishing step and serving style.",
    },
    "slow-cooker-white-chicken-chili": {
        "slugs": ["slow-cooker-apple-cider-pulled-pork-sandwiches-mustard-slaw", "slow-cooker-salsa-verde-chicken", "slow-cooker-beef-mushroom-ragu"],
        "eyebrow": "Slow-cooker dinner methods",
        "title": "Choose a slow-cooker dinner by cut and finish",
        "copy": "Compare creamy white chicken chili with shreddable cider-braised pork sandwiches, bright salsa-verde chicken and beef-mushroom ragu by protein, finishing step and serving style.",
    },
    "slow-cooker-beef-mushroom-ragu": {
        "slugs": ["slow-cooker-apple-cider-pulled-pork-sandwiches-mustard-slaw", "slow-cooker-salsa-verde-chicken", "slow-cooker-white-chicken-chili"],
        "eyebrow": "Slow-cooker dinner methods",
        "title": "Choose a slow-cooker dinner by cut and finish",
        "copy": "Compare beef-mushroom ragu with shreddable cider-braised pork sandwiches, bright salsa-verde chicken and creamy white chicken chili by protein, finishing step and serving style.",
    },
    "no-knead-tomato-olive-red-onion-focaccia": {
        "slugs": ["homemade-margherita-pizza-no-cook-tomato-sauce", "irish-brown-soda-bread-buttermilk-oats", "adjarian-khachapuri-feta-mozzarella-jammy-egg"],
        "eyebrow": "Bread-making techniques",
        "title": "Choose a homemade bread project by technique",
        "copy": "Compare high-hydration no-knead focaccia, hand-stretched pizza, quick soda bread and an enriched cheese-filled bread boat by leavening, shaping and total time.",
    },
    "homemade-margherita-pizza-no-cook-tomato-sauce": {
        "slugs": ["no-knead-tomato-olive-red-onion-focaccia", "irish-brown-soda-bread-buttermilk-oats", "adjarian-khachapuri-feta-mozzarella-jammy-egg"],
        "eyebrow": "Bread-making techniques",
        "title": "Choose a homemade bread project by technique",
        "copy": "Compare hand-stretched pizza, high-hydration no-knead focaccia, quick soda bread and an enriched cheese-filled bread boat by leavening, shaping and total time.",
    },
    "irish-brown-soda-bread-buttermilk-oats": {
        "slugs": ["no-knead-tomato-olive-red-onion-focaccia", "homemade-margherita-pizza-no-cook-tomato-sauce", "adjarian-khachapuri-feta-mozzarella-jammy-egg"],
        "eyebrow": "Bread-making techniques",
        "title": "Choose a homemade bread project by technique",
        "copy": "Compare quick soda bread with high-hydration no-knead focaccia, hand-stretched pizza and an enriched cheese-filled bread boat by leavening, shaping and total time.",
    },
    "adjarian-khachapuri-feta-mozzarella-jammy-egg": {
        "slugs": ["no-knead-tomato-olive-red-onion-focaccia", "homemade-margherita-pizza-no-cook-tomato-sauce", "irish-brown-soda-bread-buttermilk-oats"],
        "eyebrow": "Bread-making techniques",
        "title": "Choose a homemade bread project by technique",
        "copy": "Compare an enriched cheese-filled bread boat with high-hydration no-knead focaccia, hand-stretched pizza and quick soda bread by leavening, shaping and total time.",
    },
    "turkish-mercimek-koftesi-lemon-fresh-herbs": {
        "slugs": ["syrian-style-muhammara-roasted-pepper-walnut-dip", "crispy-herb-falafel-pita-lemon-tahini-sauce", "georgian-beet-pkhali-mchadi-pomegranate"],
        "eyebrow": "Plant-based mezze",
        "title": "Build a varied plant-based sharing table",
        "copy": "Pair no-fry lentil-and-bulgur kofta with roasted-pepper walnut dip, crisp chickpea falafel, and beet-walnut pkhali to compare four distinct bases, textures, and make-ahead strategies.",
    },
    "syrian-style-muhammara-roasted-pepper-walnut-dip": {
        "slugs": ["turkish-mercimek-koftesi-lemon-fresh-herbs", "crispy-herb-falafel-pita-lemon-tahini-sauce", "georgian-beet-pkhali-mchadi-pomegranate"],
        "eyebrow": "Plant-based mezze",
        "title": "Build a varied plant-based sharing table",
        "copy": "Pair roasted-pepper walnut dip with no-fry lentil-and-bulgur kofta, crisp chickpea falafel, and beet-walnut pkhali to compare four distinct bases, textures, and make-ahead strategies.",
    },
    "georgian-beet-pkhali-mchadi-pomegranate": {
        "slugs": ["turkish-mercimek-koftesi-lemon-fresh-herbs", "syrian-style-muhammara-roasted-pepper-walnut-dip", "crispy-herb-falafel-pita-lemon-tahini-sauce"],
        "eyebrow": "Plant-based mezze",
        "title": "Build a varied plant-based sharing table",
        "copy": "Pair beet-walnut pkhali with no-fry lentil-and-bulgur kofta, roasted-pepper walnut dip, and crisp chickpea falafel to compare four distinct bases, textures, and make-ahead strategies.",
    },
    "palestinian-style-musakhan-sumac-chicken-onion-flatbread": {
        "slugs": ["lebanese-style-chicken-shish-tawook-pita-garlic-yogurt", "crispy-herb-falafel-pita-lemon-tahini-sauce", "creamy-stovetop-butter-chicken-garlic-naan"],
        "eyebrow": "Flatbread dinners",
        "title": "Choose a flatbread-centered dinner by technique",
        "copy": "Compare sumac-roasted chicken over onion-soaked bread, grilled yogurt-marinated skewers, crisp falafel with tahini, and tomato-cream chicken with naan by cooking method and weeknight effort.",
    },
    "lebanese-style-chicken-shish-tawook-pita-garlic-yogurt": {
        "slugs": ["palestinian-style-musakhan-sumac-chicken-onion-flatbread", "crispy-herb-falafel-pita-lemon-tahini-sauce", "creamy-stovetop-butter-chicken-garlic-naan"],
        "eyebrow": "Flatbread dinners",
        "title": "Choose a flatbread-centered dinner by technique",
        "copy": "Compare sumac-roasted chicken over onion-soaked bread, grilled yogurt-marinated skewers, crisp falafel with tahini, and tomato-cream chicken with naan by cooking method and weeknight effort.",
    },
    "crispy-herb-falafel-pita-lemon-tahini-sauce": {
        "slugs": ["palestinian-style-musakhan-sumac-chicken-onion-flatbread", "lebanese-style-chicken-shish-tawook-pita-garlic-yogurt", "creamy-stovetop-butter-chicken-garlic-naan"],
        "eyebrow": "Flatbread dinners",
        "title": "Choose a flatbread-centered dinner by technique",
        "copy": "Compare sumac-roasted chicken over onion-soaked bread, grilled yogurt-marinated skewers, crisp falafel with tahini, and tomato-cream chicken with naan by cooking method and weeknight effort.",
    },
    "creamy-stovetop-butter-chicken-garlic-naan": {
        "slugs": ["palestinian-style-musakhan-sumac-chicken-onion-flatbread", "lebanese-style-chicken-shish-tawook-pita-garlic-yogurt", "crispy-herb-falafel-pita-lemon-tahini-sauce"],
        "eyebrow": "Flatbread dinners",
        "title": "Choose a flatbread-centered dinner by technique",
        "copy": "Compare sumac-roasted chicken over onion-soaked bread, grilled yogurt-marinated skewers, crisp falafel with tahini, and tomato-cream chicken with naan by cooking method and weeknight effort.",
    },
    "indonesian-beef-rendang-coconut-toasted-spices": {
        "slugs": ["moroccan-lamb-tagine-prunes-almonds-quail-eggs", "filipino-style-pork-adobo-eggs-steamed-rice", "oven-braised-beef-stew-potatoes-mushrooms-peas"],
        "eyebrow": "Braising technique",
        "title": "Compare four paths to tender, deeply flavored meat",
        "copy": "See how uncovered coconut reduction, a covered fruit-and-spice tagine, soy-vinegar adobo and a red-wine oven braise use different liquids and finishing methods to transform collagen-rich cuts.",
    },
    "moroccan-lamb-tagine-prunes-almonds-quail-eggs": {
        "slugs": ["indonesian-beef-rendang-coconut-toasted-spices", "filipino-style-pork-adobo-eggs-steamed-rice", "oven-braised-beef-stew-potatoes-mushrooms-peas"],
        "eyebrow": "Braising technique",
        "title": "Compare four paths to tender, deeply flavored meat",
        "copy": "See how uncovered coconut reduction, a covered fruit-and-spice tagine, soy-vinegar adobo and a red-wine oven braise use different liquids and finishing methods to transform collagen-rich cuts.",
    },
    "filipino-style-pork-adobo-eggs-steamed-rice": {
        "slugs": ["indonesian-beef-rendang-coconut-toasted-spices", "moroccan-lamb-tagine-prunes-almonds-quail-eggs", "oven-braised-beef-stew-potatoes-mushrooms-peas"],
        "eyebrow": "Braising technique",
        "title": "Compare four paths to tender, deeply flavored meat",
        "copy": "See how uncovered coconut reduction, a covered fruit-and-spice tagine, soy-vinegar adobo and a red-wine oven braise use different liquids and finishing methods to transform collagen-rich cuts.",
    },
    "oven-braised-beef-stew-potatoes-mushrooms-peas": {
        "slugs": ["indonesian-beef-rendang-coconut-toasted-spices", "moroccan-lamb-tagine-prunes-almonds-quail-eggs", "filipino-style-pork-adobo-eggs-steamed-rice"],
        "eyebrow": "Braising technique",
        "title": "Compare four paths to tender, deeply flavored meat",
        "copy": "See how uncovered coconut reduction, a covered fruit-and-spice tagine, soy-vinegar adobo and a red-wine oven braise use different liquids and finishing methods to transform collagen-rich cuts.",
    },
    "classic-new-england-clam-chowder-potatoes-saltines": {
        "slugs": ["moroccan-style-vegetarian-harira-lentils-chickpeas", "classic-french-onion-soup-gruyere-toasts", "turkish-red-lentil-soup-aleppo-butter"],
        "eyebrow": "Soup technique",
        "title": "Compare four ways to build a satisfying soup",
        "copy": "Move between a creamy potato-thickened chowder, flour-finished harira, long-caramelized onion broth, and smoothly blended red lentils by matching the thickening method to the result you want.",
    },
    "moroccan-style-vegetarian-harira-lentils-chickpeas": {
        "slugs": ["classic-new-england-clam-chowder-potatoes-saltines", "classic-french-onion-soup-gruyere-toasts", "turkish-red-lentil-soup-aleppo-butter"],
        "eyebrow": "Soup technique",
        "title": "Compare four ways to build a satisfying soup",
        "copy": "Move between a creamy potato-thickened chowder, flour-finished harira, long-caramelized onion broth, and smoothly blended red lentils by matching the thickening method to the result you want.",
    },
    "classic-french-onion-soup-gruyere-toasts": {
        "slugs": ["classic-new-england-clam-chowder-potatoes-saltines", "moroccan-style-vegetarian-harira-lentils-chickpeas", "turkish-red-lentil-soup-aleppo-butter"],
        "eyebrow": "Soup technique",
        "title": "Compare four ways to build a satisfying soup",
        "copy": "Move between a creamy potato-thickened chowder, flour-finished harira, long-caramelized onion broth, and smoothly blended red lentils by matching the thickening method to the result you want.",
    },
    "turkish-red-lentil-soup-aleppo-butter": {
        "slugs": ["classic-new-england-clam-chowder-potatoes-saltines", "moroccan-style-vegetarian-harira-lentils-chickpeas", "classic-french-onion-soup-gruyere-toasts"],
        "eyebrow": "Soup technique",
        "title": "Compare four ways to build a satisfying soup",
        "copy": "Move between a creamy potato-thickened chowder, flour-finished harira, long-caramelized onion broth, and smoothly blended red lentils by matching the thickening method to the result you want.",
    },
    "cottage-cheese-protein-pancakes": {
        "slugs": ["turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "eastern-european-syrniki-sour-cream-fruit", "cottage-cheese-frittata-tomatoes-green-peppers", "freezer-breakfast-burritos", "berry-almond-chia-pudding-toasted-seeds"],
        "eyebrow": "Breakfast planning",
        "title": "Build a fast and make-ahead breakfast rotation",
        "copy": "Compare fresh-poached çılbır, hot protein pancakes, farmer-cheese syrniki, a vegetable-packed frittata, freezer-ready burritos and no-cook chia cups by total time, cost, storage and morning effort.",
    },
    "cottage-cheese-frittata-tomatoes-green-peppers": {
        "slugs": ["persian-style-kuku-sabzi-walnuts-barberries", "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "cottage-cheese-protein-pancakes", "eastern-european-syrniki-sour-cream-fruit", "freezer-breakfast-burritos", "berry-almond-chia-pudding-toasted-seeds"],
        "eyebrow": "Breakfast planning",
        "title": "Build a fast and make-ahead breakfast rotation",
        "copy": "Compare fresh-poached çılbır, hot protein pancakes, farmer-cheese syrniki, a vegetable-packed frittata, freezer-ready burritos and no-cook chia cups by total time, cost, storage and morning effort.",
    },
    "freezer-breakfast-burritos": {
        "slugs": ["turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "cottage-cheese-protein-pancakes", "eastern-european-syrniki-sour-cream-fruit", "cottage-cheese-frittata-tomatoes-green-peppers", "berry-almond-chia-pudding-toasted-seeds"],
        "eyebrow": "Breakfast planning",
        "title": "Build a fast and make-ahead breakfast rotation",
        "copy": "Compare fresh-poached çılbır, hot protein pancakes, farmer-cheese syrniki, a vegetable-packed frittata, freezer-ready burritos and no-cook chia cups by total time, cost, storage and morning effort.",
    },
    "berry-almond-chia-pudding-toasted-seeds": {
        "slugs": ["turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "cottage-cheese-protein-pancakes", "eastern-european-syrniki-sour-cream-fruit", "cottage-cheese-frittata-tomatoes-green-peppers", "freezer-breakfast-burritos"],
        "eyebrow": "Breakfast planning",
        "title": "Build a fast and make-ahead breakfast rotation",
        "copy": "Compare fresh-poached çılbır, hot protein pancakes, farmer-cheese syrniki, a vegetable-packed frittata, freezer-ready burritos and no-cook chia cups by total time, cost, storage and morning effort.",
    },
    "eastern-european-syrniki-sour-cream-fruit": {
        "slugs": ["turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "cottage-cheese-protein-pancakes", "cottage-cheese-frittata-tomatoes-green-peppers", "freezer-breakfast-burritos", "berry-almond-chia-pudding-toasted-seeds"],
        "eyebrow": "Breakfast planning",
        "title": "Build a fast and make-ahead breakfast rotation",
        "copy": "Compare fresh-poached çılbır, hot protein pancakes, farmer-cheese syrniki, a vegetable-packed frittata, freezer-ready burritos and no-cook chia cups by total time, cost, storage and morning effort.",
    },
    "ghanaian-red-red-black-eyed-pea-stew-fried-plantains": {
        "slugs": ["nigerian-party-jollof-rice-fried-chicken-coleslaw", "ghanaian-kelewele-ginger-chile-fried-plantains", "quick-hoppin-john-black-eyed-peas-smoked-ham-rice"],
        "eyebrow": "West African tomato-and-chile meals by structure",
        "title": "Compare creamy Ghanaian red red with smoky Nigerian party jollof",
        "copy": "Choose Ghanaian red red for a budget plant-based black-eyed pea stew with fried ripe plantains, or Nigerian party jollof for a celebratory tomato-pepper rice platter with fried chicken; compare primary starch, protein, heat source, texture, active work and make-ahead strategy. For a stand-alone snack, fry bite-size plantain pieces with ginger and chile rather than salting plain slices for the stew. For another way to use black-eyed peas, make Southern Hoppin’ John: simmer them with smoked ham and serve over rice rather than frying plantains.",
    },
    "nigerian-party-jollof-rice-fried-chicken-coleslaw": {
        "slugs": ["ghanaian-red-red-black-eyed-pea-stew-fried-plantains"],
        "eyebrow": "West African tomato-and-chile meals by structure",
        "title": "Compare smoky Nigerian party jollof with creamy Ghanaian red red",
        "copy": "Choose Nigerian party jollof for a celebratory tomato-pepper rice platter with fried chicken, or Ghanaian red red for a budget plant-based black-eyed pea stew with fried ripe plantains; compare primary starch, protein, heat source, texture, active work and make-ahead strategy.",
    },
    "czech-svickova-beef-cream-sauce-bread-dumplings": {
        "slugs": ["hungarian-chicken-paprikash-nokedli-dumplings", "polish-golabki-beef-rice-tomato-sauce"],
        "eyebrow": "Central European comfort-food methods",
        "title": "Compare three Central European beef, sauce and dumpling traditions",
        "copy": "Choose Czech svíčková for sliced braised beef with root-vegetable cream sauce and bread dumplings, Hungarian paprikash for paprika-rich chicken with tiny nokedli, or Polish gołąbki for beef-and-rice cabbage rolls in tomato sauce; compare braise, sauce base, starch and hands-on work.",
    },
    "hungarian-chicken-paprikash-nokedli-dumplings": {
        "slugs": ["czech-svickova-beef-cream-sauce-bread-dumplings", "polish-golabki-beef-rice-tomato-sauce"],
        "eyebrow": "Central European sauce and dumpling guide",
        "title": "Choose paprika chicken, Czech cream-sauce beef or cabbage rolls",
        "copy": "Compare Hungarian chicken paprikash and its quick nokedli with Czech svíčková's long beef braise and sliced bread dumplings; Polish gołąbki adds a baked cabbage-roll route with beef, rice and tomato sauce.",
    },
    "polish-golabki-beef-rice-tomato-sauce": {
        "slugs": ["czech-svickova-beef-cream-sauce-bread-dumplings", "hungarian-chicken-paprikash-nokedli-dumplings"],
        "eyebrow": "Central European make-ahead dinners",
        "title": "Compare cabbage rolls, paprika chicken and Czech braised beef",
        "copy": "Choose Polish gołąbki for portioned beef-and-rice cabbage rolls, Hungarian paprikash for a faster paprika chicken dinner, or Czech svíčková for a celebratory sliced-beef braise with root-vegetable cream sauce and bread dumplings.",
    },
    "dominican-mangu-queso-frito-salami": {
        "slugs": ["instant-pot-dominican-style-sancocho-chicken-pork-root-vegetables", "puerto-rican-mofongo-garlic-shrimp"],
        "eyebrow": "Dominican and Caribbean plantain guide",
        "title": "Compare boiled mangú, fried mofongo and Dominican sancocho",
        "copy": "Choose mangú for a 45-minute Dominican breakfast built on boiled green-plantain mash, Puerto Rican mofongo for fried green plantains pounded with garlic and paired with shrimp, or pressure-cooked Dominican sancocho for a root-vegetable family stew.",
    },
    "instant-pot-dominican-style-sancocho-chicken-pork-root-vegetables": {
        "slugs": ["dominican-mangu-queso-frito-salami", "puerto-rican-mofongo-garlic-shrimp"],
        "eyebrow": "Dominican meal planning",
        "title": "Choose Dominican breakfast or a pressure-cooked family stew",
        "copy": "Compare buttery green-plantain mangú with fried cheese and salami against chicken-and-pork sancocho with root vegetables by meal, cooking time, plantain treatment, protein and make-ahead value; Puerto Rican mofongo shows a distinct fried-and-pounded plantain method.",
    },
    "puerto-rican-mofongo-garlic-shrimp": {
        "slugs": ["dominican-mangu-queso-frito-salami", "instant-pot-dominican-style-sancocho-chicken-pork-root-vegetables"],
        "eyebrow": "Caribbean green-plantain methods",
        "title": "Choose fried-and-pounded mofongo or boiled Dominican mangú",
        "copy": "Compare Puerto Rican mofongo's twice-fried green plantains, garlic and shrimp with Dominican mangú's boiled plantain mash, queso frito and salami; Dominican sancocho adds a pressure-cooked stew route for a larger family meal.",
    },
    "norwegian-creamy-salmon-cod-fish-soup": {
        "slugs": ["finnish-lohikeitto-salmon-potatoes-dill", "norwegian-kvaefjordkake-vanilla-cream-almond-meringue", "norwegian-skolebrod-cardamom-custard-coconut"],
        "eyebrow": "Scandinavian menu guide",
        "title": "Compare two Nordic fish soups, then choose a Norwegian bake",
        "copy": "Choose this Norwegian bowl for salmon and cod or Finnish lohikeitto for salmon, potatoes and dill; finish with make-ahead Kvæfjordkake for a celebration or individual cardamom skolebrød for a bakery-style coffee break.",
    },
    "finnish-lohikeitto-salmon-potatoes-dill": {
        "slugs": ["norwegian-creamy-salmon-cod-fish-soup", "norwegian-kvaefjordkake-vanilla-cream-almond-meringue"],
        "eyebrow": "Scandinavian soup comparison",
        "title": "Choose Finnish salmon-potato soup or Norwegian mixed fish soup",
        "copy": "Compare lohikeitto's salmon, potatoes and dill with a Norwegian-style combination of salmon, cod, celeriac and chives by fish mix, starch, broth body, active time and make-ahead strategy; Kvæfjordkake completes a Norwegian menu.",
    },
    "norwegian-kvaefjordkake-vanilla-cream-almond-meringue": {
        "slugs": ["norwegian-skolebrod-cardamom-custard-coconut", "norwegian-creamy-salmon-cod-fish-soup", "norwegian-krumkake-crisp-cardamom-wafer-cones"],
        "eyebrow": "Norwegian baking guide",
        "title": "Choose a Norwegian celebration cake or individual custard bun",
        "copy": "Compare layered Kvæfjordkake's vanilla cream and almond meringue with cardamom skolebrød's baked custard center, icing and coconut by format, proofing, assembly, portability and make-ahead value; the creamy fish soup adds a savory Norwegian menu route. For a crisp make-ahead option that needs no refrigerator space, press thin krumkake wafers and roll them while warm.",
    },
    "norwegian-skolebrod-cardamom-custard-coconut": {
        "slugs": ["norwegian-kvaefjordkake-vanilla-cream-almond-meringue", "norwegian-creamy-salmon-cod-fish-soup", "norwegian-krumkake-crisp-cardamom-wafer-cones"],
        "eyebrow": "Norwegian baking guide",
        "title": "Choose an individual custard bun or a layered celebration cake",
        "copy": "Compare cardamom skolebrød with a baked vanilla-custard center, white icing and coconut against Kvæfjordkake's vanilla cream and almond-meringue layers by active time, proofing, serving format and storage; the fish soup supplies a savory Norwegian pairing. For a dessert without dough proofing or custard, make iron-pressed krumkake and store the cooled cones in a tin.",
    },
    "japanese-anpan-sweet-red-bean-paste-poppy-seeds": {
        "slugs": ["nagasaki-style-honey-castella-cake", "japanese-dorayaki-sweet-red-bean-filling"],
        "eyebrow": "Japanese baking and anko guide",
        "title": "Choose a filled yeast bun, foam-leavened cake or griddled sandwich",
        "copy": "Compare soft anpan wrapped around a measured anko center with Nagasaki castella's honeyed foam-leavened loaf and dorayaki's two griddled honey pancakes around red bean paste by leavening, filling, active time, portability and storage.",
    },
    "nagasaki-style-honey-castella-cake": {
        "slugs": ["stovetop-japanese-purin-caramel-custard", "japanese-anpan-sweet-red-bean-paste-poppy-seeds", "japanese-dorayaki-sweet-red-bean-filling"],
        "eyebrow": "Japanese baking methods",
        "title": "Choose between honey castella, caramel custard and filled sweets",
        "copy": "Choose Nagasaki castella for a honeyed whole-egg sponge with a dark caramelized cap, anpan for a soft yeast bun enclosing anko, or dorayaki for griddled honey pancakes with red bean paste; compare leavening, equipment, active time and serving format. For a no-oven alternative, chill individual caramel purin overnight: custard needs gentle water-bath heat and no whipped foam, while castella needs a stable egg foam to rise.",
    },
    "japanese-dorayaki-sweet-red-bean-filling": {
        "slugs": ["stovetop-japanese-purin-caramel-custard", "japanese-anpan-sweet-red-bean-paste-poppy-seeds", "nagasaki-style-honey-castella-cake"],
        "eyebrow": "Japanese anko and baking guide",
        "title": "Choose griddled dorayaki, filled anpan or honey castella",
        "copy": "Compare dorayaki's paired griddled honey pancakes and anko filling with anpan's soft yeast-bread wrapper and Nagasaki castella's foam-leavened loaf by cooking surface, leavening, filling, portability and make-ahead value. If you would rather make dessert the night before than griddle in batches, choose stovetop caramel purin and unmold it just before serving.",
    },
    "japanese-tamago-sando-creamy-egg-salad": {
        "slugs": ["japanese-oyakodon-chicken-egg-steamed-rice"],
        "eyebrow": "Japanese egg meals by format",
        "title": "Choose a chilled sandwich or a hot rice bowl",
        "copy": "Compare creamy tamago sando on soft white bread with savory chicken-and-egg oyakodon over rice by temperature, active time, portability, make-ahead value and defining egg texture.",
    },
    "japanese-oyakodon-chicken-egg-steamed-rice": {
        "slugs": ["japanese-tamago-sando-creamy-egg-salad"],
        "eyebrow": "Japanese egg meals by format",
        "title": "Choose a hot rice bowl or a chilled sandwich",
        "copy": "Compare savory chicken-and-egg oyakodon over rice with creamy tamago sando on soft white bread by temperature, active time, portability, make-ahead value and defining egg texture.",
    },
    "turkish-menemen-tomatoes-green-peppers-white-cheese": {
        "slugs": ["turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter", "turkish-spinach-feta-gozleme-lemon"],
        "eyebrow": "Turkish breakfast and brunch guide",
        "title": "Choose soft skillet eggs, poached eggs or stuffed flatbread",
        "copy": "Compare tomato-pepper menemen with white cheese, garlicky-yogurt çılbır and spinach-feta gözleme by egg method, bread component, active time, texture and make-ahead value.",
    },
    "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter": {
        "slugs": ["turkish-menemen-tomatoes-green-peppers-white-cheese", "turkish-spinach-feta-gozleme-lemon"],
        "eyebrow": "Turkish breakfast and brunch guide",
        "title": "Choose poached eggs, soft skillet eggs or stuffed flatbread",
        "copy": "Compare garlicky-yogurt çılbır with tomato-pepper menemen and spinach-feta gözleme by egg method, bread component, active time, texture and make-ahead value.",
    },
    "turkish-spinach-feta-gozleme-lemon": {
        "slugs": ["turkish-menemen-tomatoes-green-peppers-white-cheese", "turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter"],
        "eyebrow": "Turkish breakfast and brunch guide",
        "title": "Choose stuffed flatbread, soft skillet eggs or poached eggs",
        "copy": "Compare spinach-feta gözleme with tomato-pepper menemen and garlicky-yogurt çılbır by egg method, bread component, active time, texture and make-ahead value.",
    },
}

def recipe_topic_cluster(recipe) -> str:
    cluster = CURATED_RECIPE_CLUSTERS.get(recipe.get("slug", ""))
    if not cluster:
        return ""
    recipes_by_slug = {candidate["slug"]: candidate for candidate in RECIPES}
    linked = [recipes_by_slug[slug] for slug in cluster["slugs"] if slug in recipes_by_slug]
    if not linked:
        return ""
    return f'''<section class="section-tight section-paper related-section" aria-labelledby="recipe-cluster-heading"><div class="wrap">
      <div class="section-heading"><div><p class="eyebrow">{esc(cluster["eyebrow"])}</p><h2 id="recipe-cluster-heading">{esc(cluster["title"])}</h2></div><p>{esc(cluster["copy"])}</p></div>
      <div class="recipe-grid">{''.join(recipe_card(candidate) for candidate in linked)}</div>
    </div></section>'''

def build_recipe_pages():
    for recipe in RECIPES:
        slug = recipe["slug"]
        minutes = int(recipe.get("total_minutes", int(recipe.get("prep_minutes",0)) + int(recipe.get("cook_minutes",0))))
        ingredients = "".join(f'''<li><label><input type="checkbox"><span data-ingredient data-original="{esc(item)}">{esc(item)}</span></label></li>''' for item in recipe.get("ingredients",[]))
        steps = "".join(f'''<li><div><h3>{esc(step.get("name", f"Step {i+1}"))}</h3><p>{esc(step.get("text",""))}</p></div></li>''' for i, step in enumerate(recipe.get("instructions",[])))
        tips = "".join(f'<div class="tip-card"><strong>Why it works</strong>{esc(t)}</div>' for t in recipe.get("why_it_works",[]))
        swaps = "".join(f"<li>{esc(x)}</li>" for x in recipe.get("swaps",[]))
        notes = "".join(f"<li>{esc(x)}</li>" for x in recipe.get("notes",[]))
        faqs = "".join(f'''<details><summary>{esc(x.get("q","Question"))}</summary><p>{esc(x.get("a",""))}</p></details>''' for x in recipe.get("faqs",[]))
        cook_steps = "".join(f'''<div class="cook-step"><strong>{i+1}. {esc(step.get("name", "Step"))}</strong>{esc(step.get("text",""))}</div>''' for i, step in enumerate(recipe.get("instructions",[])))
        collection_slug = recipe.get("collection", "")
        collection_title = COLLECTION_META.get(collection_slug, (pretty_slug(collection_slug or "recipe"), "", ""))[0]
        topic_links = []
        if collection_slug:
            topic_links.append(f'<a href="{href("/collections/" + collection_slug + "/")}">{esc(collection_title)}</a>')
        for hub_slug in ingredient_hubs_for_recipe(recipe)[:2]:
            topic_links.append(f'<a href="{href("/ingredients/" + hub_slug + "/")}">{esc(INGREDIENT_HUBS[hub_slug]["title"])}</a>')
        if slug == "nagasaki-style-honey-castella-cake":
            topic_links.append('<a href="#recipe-equipment">Equipment</a>')
        related = related_recipes(recipe)
        photo_credit = ""
        if recipe.get("image_credit") and recipe.get("image_credit_url") and recipe.get("image_license") and recipe.get("image_license_url"):
            photo_credit = f'''<p class="recipe-photo-credit" style="margin:.55rem .15rem 0;font-size:.75rem;color:var(--ink-soft)">Photo: <a href="{esc(recipe['image_credit_url'])}" target="_blank" rel="noopener noreferrer">{esc(recipe['image_credit'])}</a> · <a href="{esc(recipe['image_license_url'])}" target="_blank" rel="noopener noreferrer">{esc(recipe['image_license'])}</a></p>'''
        related_html = f'''<section class="section-tight section-paper related-section"><div class="wrap">
          <div class="section-heading"><div><p class="eyebrow">Cook next</p><h2>More recipes you’ll like</h2></div><a class="btn btn-outline" href="{href('/recipes/')}">All recipes</a></div>
          <div class="recipe-grid">{''.join(recipe_card(candidate) for candidate in related)}</div>
        </div></section>'''
        cluster_html = recipe_topic_cluster(recipe)
        body = f'''<section class="recipe-hero" data-recipe-page data-servings="{int(recipe.get('servings',4))}">
          <div class="wrap">{breadcrumbs([("Recipes","/recipes/"),(recipe.get("title","Recipe"),None)])}
          <div class="recipe-hero-grid">
            <div><img class="recipe-hero-image" src="{esc(recipe.get('image',''))}" alt="{esc(recipe.get('image_alt', recipe.get('title','Recipe')))}" width="900" height="968" fetchpriority="high" decoding="async">{photo_credit}</div>
            <div><p class="eyebrow">{esc(collection_title)}</p>
              <h1>{esc(recipe.get('title','Recipe'))}</h1><p class="lede">{esc(recipe.get('dek',''))}</p>
              <p class="recipe-byline">Developed for DishGal · Updated {esc(recipe.get('date_modified','2026-08-17'))}</p>
              <div class="recipe-topic-links" aria-label="Recipe topics">{''.join(topic_links)}</div>
              <div class="recipe-meta-grid">
                <div class="recipe-meta-item"><small>Prep</small><strong>{int(recipe.get('prep_minutes',0))} min</strong></div>
                <div class="recipe-meta-item"><small>Cook</small><strong>{int(recipe.get('cook_minutes',0))} min</strong></div>
                <div class="recipe-meta-item"><small>Total</small><strong>{minutes} min</strong></div>
                <div class="recipe-meta-item"><small>Cost</small><strong>{esc(recipe.get('cost_per_serving','—'))}</strong></div>
              </div>
              <div class="button-row">
                <button class="btn btn-primary" type="button" data-open-cook>Start cook mode</button>
                <button class="btn btn-outline" type="button" data-print>Print</button>
                <button class="btn btn-outline" type="button" data-save-recipe="{esc(slug)}"><span data-save-label>Save recipe</span></button>
              </div>
            </div>
          </div></div>
        </section>
        <section class="section-tight"><div class="wrap recipe-main">
          <aside>
            <div class="recipe-panel sticky-panel"><div class="serving-control"><strong>Ingredients</strong><div class="serving-buttons"><button type="button" data-serving-minus>−</button><span><span data-servings-output>{int(recipe.get('servings',4))}</span> servings</span><button type="button" data-serving-plus>+</button></div></div><ul class="ingredient-list">{ingredients}</ul></div>
          </aside>
          <div>
            <div class="recipe-panel"><h2>Directions</h2><ol class="step-list">{steps}</ol></div>
            <div class="recipe-panel"><h2>Why this works</h2><div class="tip-grid">{tips}</div></div>
            {recipe_shop(recipe)}
            {recipe_guide_link(recipe)}
            <div class="recipe-panel"><h2>Swaps & notes</h2><h3>Easy swaps</h3><ul class="dot-list">{swaps}</ul><h3>Cook notes</h3><ul class="dot-list">{notes}</ul><h3>Storage</h3><p>{esc(recipe.get('storage','Store covered in the refrigerator and reheat until hot.'))}</p></div>
            <div class="recipe-panel"><h2>Questions</h2><div class="faq-list">{faqs}</div></div>
          </div>
        </div></section>
        {cluster_html}
        {related_html}
        <div class="cook-mode" data-cook-mode><div class="cook-mode-inner"><div class="cook-mode-head"><div><strong>{esc(recipe.get('title','Recipe'))}</strong><div class="muted">Screen stays awake when supported.</div></div><button class="btn btn-dark" type="button" data-close-cook>Exit cook mode</button></div>{cook_steps}</div></div>'''
        schema = [
            recipe_schema(recipe),
            breadcrumb_schema([("Recipes", "/recipes/"), (recipe.get("title", "Recipe"), None)]),
        ]
        write_page(f"/recipes/{slug}/", page(
            recipe_seo_title(recipe),
            recipe_meta_description(recipe),
            f"/recipes/{slug}/",
            body,
            schema=schema,
            image=recipe.get("image"),
            page_type="article",
            published=recipe.get("date_published"),
            modified=recipe.get("date_modified", recipe.get("date_published")),
        ))

def build_collections():
    collections = sorted({r.get("collection","") for r in RECIPES if r.get("collection")})
    for slug in collections:
        recipes = stable_recipe_mix([r for r in RECIPES if r.get("collection") == slug])
        title, desc, _ = COLLECTION_META.get(slug, (pretty_slug(slug), f"Browse DishGal's {pretty_slug(slug).lower()} recipes.", "🍴"))
        seo_title = title if "recipe" in title.lower() else f"{title} Recipes"
        full_description = f"{desc} Browse {len(recipes)} complete recipes with timing, cost, substitutions, and storage notes."
        collection_intro = ""
        collection_faq = ""
        if slug in dict(active_ingredient_hubs()):
            hub_count = len(recipes_for_ingredient(slug))
            collection_intro = f'''<section class="section-tight section-paper"><div class="wrap"><p>This collection is a smaller selection. <a href="{href('/ingredients/' + slug + '/')}">Browse all {hub_count} {esc(slug)} recipes</a> for the complete ingredient library.</p></div></section>'''
        if slug == "instant-pot":
            collection_intro = f'''<section class="section-tight section-paper"><div class="wrap">
              <div class="section-heading"><div><p class="eyebrow">Built for the 6-quart pot</p><h2>Pressure-cooker recipes that tell the whole truth about time.</h2></div><p>Every total includes a realistic allowance for coming to pressure and releasing pressure—not just the programmed cook time on the display.</p></div>
              <div class="tip-grid">
                <div class="tip-card"><strong>Protect against the burn warning</strong>Thin liquid goes in first. Tomato sauce, salsa, and other thick ingredients stay on top unless the directions specifically say to stir.</div>
                <div class="tip-card"><strong>Keep family dinner mild</strong>The base recipes are kid-manageable. Hot sauce, jalapeños, and crushed pepper are finishing options for the adults who want them.</div>
                <div class="tip-card"><strong>Use the right release</strong>Each recipe states natural, quick, or controlled release. Never force the lid; wait until the float valve drops completely.</div>
              </div>
              <div class="recipe-panel" style="margin-top:1.5rem">
                <p class="eyebrow">DishGal quick reference</p><h3>Match the pressure release to the food—not the clock.</h3>
                <div class="tip-grid">
                  <div class="tip-card"><strong>Natural release</strong>Best for beans, split peas, large roasts and other foods that foam or keep cooking as pressure falls. Wait the recipe's full time; do not force the lid.</div>
                  <div class="tip-card"><strong>Controlled release</strong>Use short venting pulses for rice, pasta and starchy dishes. Pause immediately if liquid or foam sputters, and resume only when the vent is quiet.</div>
                  <div class="tip-card"><strong>Quick release</strong>Useful for delicate vegetables and seafood when the recipe calls for it. Keep hands and face away from steam and never cover the valve with a towel.</div>
                  <div class="tip-card"><strong>Fill-limit check</strong>Stay below the half-full line for beans, grains, pasta and foods that expand or foam. Other foods must remain below the model's maximum-fill line.</div>
                </div>
                <h3 style="margin-top:1.5rem">Busy-night pressure-cooker chooser</h3>
                <p>Compare total time, release style and the work left after pressure falls. The programmed cycle is only one part of the clock.</p>
                <div style="overflow-x:auto">
                  <table style="width:100%;border-collapse:collapse;text-align:left">
                    <thead><tr><th style="padding:.65rem;border-bottom:2px solid var(--line)">Recipe</th><th style="padding:.65rem;border-bottom:2px solid var(--line)">Total</th><th style="padding:.65rem;border-bottom:2px solid var(--line)">Release</th><th style="padding:.65rem;border-bottom:2px solid var(--line)">After pressure</th><th style="padding:.65rem;border-bottom:2px solid var(--line)">Best fit</th></tr></thead>
                    <tbody>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-filipino-chicken-arroz-caldo-ginger-calamansi/')}">Chicken arroz caldo</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">65 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Shred chicken; loosen porridge</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Gentle breakfast or supper</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-polish-bigos-pork-kielbasa-sauerkraut/')}">Polish-style bigos</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">100 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Reduce; reheat kielbasa</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Make-ahead freezer braise</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-cuban-ropa-vieja-yellow-rice-plantains/')}">Cuban-style ropa vieja</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">100 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Shred and reduce; finish sides</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Complete family platter</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-ukrainian-beet-borscht-white-beans-dill/')}">Beet borscht with white beans</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">55 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Simmer cabbage and beans</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Budget meatless meal prep</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-lowcountry-shrimp-boil-corn-potatoes/')}">Lowcountry shrimp boil</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">40 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Controlled quick</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Sauté shrimp 3–5 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Fast shareable seafood</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-korean-galbijjim-pear-chestnuts/')}">Korean galbijjim</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">100 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Defat and reduce 8–10 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Special family braise</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-smoky-black-bean-soup-lime-crema/')}">Smoky black bean soup</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">90 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Partially blend</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Vegetarian meal prep</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-chicken-cacciatore-mushrooms-egg-noodles/')}">Chicken cacciatore</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">65 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then quick</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Reduce sauce; add noodles</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Saucy family dinner</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-louisiana-red-beans-rice-andouille/')}">Louisiana-style red beans</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">95 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mash; reheat andouille; add rice</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Smoky budget family meal</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-persian-chicken-fesenjan-walnut-pomegranate/')}">Chicken fesenjan</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">75 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Reduce walnut-pomegranate sauce</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Sweet-tart family braise</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-quebec-yellow-split-pea-soup-ham/')}">Yellow split pea soup</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">65 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Shred ham; adjust body</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Budget freezer meal</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-saffron-shrimp-risotto-lemon-chives/')}">Saffron shrimp risotto</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">40 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Controlled quick</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Sauté shrimp; enrich rice</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Fast seafood dinner</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-japanese-beef-curry-potatoes-carrots/')}">Japanese-style beef curry</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">80 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">5-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Whisk in curry roux; add rice</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mild family comfort food</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-rajma-masala-warm-roti/')}">Rajma masala</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">65 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mash and reduce; warm roti</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Budget vegetarian busy night</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-teriyaki-chicken-rice-bowls/')}">Teriyaki chicken rice bowls</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">40 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then quick</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Glaze chicken; fluff rice</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">All-in-one rice bowl</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-taiwanese-lu-rou-fan-braised-pork-rice/')}">Taiwanese-style lu rou fan</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">80 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Reduce gravy; add rice</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Savory pork rice bowls</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-swedish-meatballs-mashed-potatoes-lingonberries/')}">Swedish-style meatballs</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">85 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">5-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Thicken gravy; finish mash</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Classic family comfort food</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-dal-makhani-garlic-naan/')}">Dal makhani with garlic naan</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">95 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Finish tomato-cream sauce; warm naan</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Meatless bean supper</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-hawaiian-style-kalua-pork-cabbage-rice/')}">Hawaiian-style kālua pork</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">110 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Shred pork; sauté cabbage; add rice</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Smoky family platter</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-thai-style-massaman-chicken-potatoes/')}">Thai-style Massaman chicken</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">65 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Add coconut milk; simmer sauce</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mild chicken curry night</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-lebanese-style-mujaddara-caramelized-onions/')}">Lebanese-style mujaddara</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">90 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Two 10-min natural releases</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Fold in onions; rest grains</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Budget meatless pantry meal</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-vietnamese-style-bo-kho-carrots-noodles/')}">Vietnamese-style bò kho</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">95 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled; second controlled quick</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Cook noodles; garnish bowls</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Aromatic beef noodle supper</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-egyptian-style-ful-medames-breakfast-platter/')}">Egyptian-style ful medames</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">100 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mash; season; build platter</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Vegan breakfast meal prep</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-dominican-style-sancocho-chicken-pork-root-vegetables/')}">Dominican-style sancocho</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">115 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Two 10-min natural releases, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Check meats; mash vegetables</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Weekend family stew</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-italian-creamy-polenta-mushrooms-parmesan/')}">Creamy polenta with mushrooms</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">55 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Whisk polenta; add mushrooms</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Meatless pot-in-pot supper</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-hainanese-style-chicken-rice-ginger-scallion-sauce/')}">Hainanese-style chicken rice</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">55 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Verify chicken; crisp skin; mix sauces</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">All-in-one mild family bowl</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-greek-beef-stifado-pearl-onions/')}">Greek beef stifado</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">110 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Simmer onions; balance sauce</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Make-ahead beef braise</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-jamaican-style-oxtail-butter-beans/')}">Jamaican-style oxtail</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">120 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Defat; add beans; reduce</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Special make-ahead beef braise</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-ghanaian-style-chicken-peanut-stew-sweet-potatoes/')}">Ghanaian-style chicken peanut stew</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">65 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Whisk in peanut butter; wilt spinach</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Weeknight chicken one-bowl stew</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-brazilian-style-feijoada-collards-farofa/')}">Brazilian-style feijoada</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">125 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Add sausage; mash beans; cook collards</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Complete pork-and-bean platter</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-uzbek-style-lamb-plov-carrots/')}">Uzbek-style lamb plov</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">100 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Two 10-min natural releases, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Fold in garlic; fluff and rest rice</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Celebration-style one-pot rice</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-southern-chicken-flat-dumplings/')}">Southern chicken &amp; flat dumplings</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">70 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Shred chicken; simmer dumplings; add dairy</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Comfort-food family supper</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-ecuadorian-locro-de-queso-avocado/')}">Ecuadorian-style locro de queso</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">50 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Controlled quick</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mash potatoes; add dairy and garnishes</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Meatless potato-soup night</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-mexican-beef-birria-tacos-consomme/')}">Mexican-style beef birria tacos</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">115 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Shred beef; skim broth; crisp tacos</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Freezer-friendly taco night</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-indian-vegetable-biryani-pomegranate-raita/')}">Indian-style vegetable biryani</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">70 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Steam peas; fluff rice; mix raita</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Meatless celebration-style rice</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-french-style-coq-au-vin-mushrooms/')}">French-style coq au vin</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">80 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Verify chicken; finish vegetables and sauce</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Make-ahead chicken braise</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-vegan-corn-potato-chowder-chives/')}">Vegan corn &amp; potato chowder</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">50 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">5-min rest, then controlled quick</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Partially blend; add oat milk</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Budget vegan freezer meal</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-korean-dakbokkeumtang-chicken-potatoes/')}">Korean-style dakbokkeumtang</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">70 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Verify chicken; finish glass noodles</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mild-first chicken stew</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-romanian-sarmale-beef-pork-rice/')}">Romanian-style sarmale</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">110 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Verify roll centers; finish polenta</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Make-ahead stuffed-cabbage platter</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-turkish-kuru-fasulye-white-bean-stew/')}">Turkish kuru fasulye</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">95 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Check bean centers; adjust broth</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Budget meatless pantry stew</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-norwegian-farikal-lamb-cabbage-potatoes/')}">Norwegian fårikål</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">90 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">15-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Check lamb tenderness; finish broth</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Autumn lamb-and-cabbage braise</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-ethiopian-doro-wat-eggs-injera/')}">Ethiopian-style doro wat</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">65 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Verify chicken; reduce sauce; warm eggs</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Chicken-and-injera family platter</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/instant-pot-portuguese-caldo-verde-chourico-kale/')}">Portuguese-style caldo verde</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">50 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">10-min natural, then controlled</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Mash potatoes; wilt kale; reheat sausage</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Fast soup-and-bread night</td></tr>
                      <tr><td style="padding:.65rem"><a href="{href('/recipes/instant-pot-pork-carnitas/')}">Pork carnitas</a></td><td style="padding:.65rem">75 min</td><td style="padding:.65rem">15-min natural, then quick</td><td style="padding:.65rem">Shred and broil</td><td style="padding:.65rem">Cook once, repurpose twice</td></tr>
                    </tbody>
                  </table>
                </div>
                <h3 style="margin-top:1.5rem">What belongs near the heating plate?</h3>
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>Ingredient type</th><th>Where it goes</th><th>Why</th></tr></thead>
                    <tbody>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)">Water, broth or another recipe-approved thin liquid</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">First, against a clean deglazed base</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">This is the free-flowing liquid the cooker needs to generate steam.</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)">Meat and water-rich vegetables</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Above the thin liquid; stir only when the recipe directs</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">They release moisture, but should not replace the measured minimum liquid for the model.</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)">Tomato paste, thick tomato sauce, nut butter or another concentrated sauce</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Diluted and floated on top, or added after pressure, exactly as directed</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Thick or sugary mixtures can settle and scorch before enough steam develops.</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)">Beans, rice, pasta and other expanding foods</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">In the recipe's measured liquid and below the half-full line</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">They absorb liquid, expand and can foam; improvised ratios change both texture and safety margins.</td></tr>
                      <tr><td style="padding:.65rem">Dairy, cheese and cornstarch slurry</td><td style="padding:.65rem">Usually after pressure unless a tested recipe specifically says otherwise</td><td style="padding:.65rem">Adding them during the finishing stage reduces scorching, curdling and over-thickening.</td></tr>
                    </tbody>
                  </table>
                </div>
                <h3 style="margin-top:1.5rem">Five-point preflight before you press Start</h3>
                <ol class="dot-list">
                  <li>Confirm the sealing ring is seated, the float valve and steam-release path move freely, and the anti-block shield is clean.</li>
                  <li>Check that the outside of the inner pot and the cooker heating plate are clean and dry before inserting the pot.</li>
                  <li>Scrape the base completely smooth after browning; thick sauce, dairy and starch belong where the recipe layers them.</li>
                  <li>Measure the stated thin liquid and stay below the half-full line for grains, beans, pasta and other expanding foods.</li>
                  <li>Match the valve position and release method to the exact recipe, keeping hands and face away from escaping steam.</li>
                </ol>
                <h3 style="margin-top:1.5rem">Stop-and-check signals during release</h3>
                <ul class="dot-list">
                  <li><strong>Liquid sputters from the valve:</strong> close it, wait 2 minutes and resume in shorter controlled pulses; never cover the vent with a towel.</li>
                  <li><strong>The float valve is still raised:</strong> pressure remains inside. Keep the lid locked and wait—never twist or force it open.</li>
                  <li><strong>The recipe contains beans, grains or other foaming food:</strong> respect the half-full limit and the specified natural-release interval before any venting.</li>
                </ul>
                <h3 style="margin-top:1.5rem">Pressure-release recovery guide</h3>
                <div class="table-wrap">
                  <table>
                    <thead><tr><th>What you observe</th><th>Safe next move</th><th>What not to do</th></tr></thead>
                    <tbody>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)">Only clear steam exits during a controlled release</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Continue the recipe's short pulses while keeping hands and face away</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Do not lean over the valve or touch it with bare hands</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)">Foam, starch or food sputters from the valve</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Close the valve, wait at least 2 minutes, then retry more slowly; repeat as needed</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Do not hold the valve open or cover it with a towel</td></tr>
                      <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)">The float valve stays raised after the stated natural release</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Treat the cooker as pressurized and follow the recipe's controlled-release direction</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Never twist, pry or force the lid</td></tr>
                      <tr><td style="padding:.65rem">The cooker displays a burn warning before pressure</td><td style="padding:.65rem">Cancel, let pressure dissipate, then follow the model manual before opening and inspecting the base, liquid and layering</td><td style="padding:.65rem">Do not bypass the warning, add liquid through the vent or move a pressurized cooker</td></tr>
                    </tbody>
                  </table>
                </div>
                <h3 style="margin-top:1.5rem">Where to measure doneness after pressure</h3>
                <div class="tip-grid">
                  <div class="tip-card"><strong>Bone-in poultry: 165°F</strong>Probe the thickest meat beside—but not touching—the bone. Check more than one piece because sizes and positions in the pot vary.</div>
                  <div class="tip-card"><strong>Ground-meat rolls: 160°F</strong>Insert the probe through the wrapper into the very center of several rolls. Hot broth or tender cabbage does not prove the filling is done.</div>
                  <div class="tip-card"><strong>Whole pork or beef: 145°F + rest</strong>Use the recipe's stated rest and target; do not substitute this rule for ground meat, poultry or a recipe that intentionally cooks a tough cut further for tenderness.</div>
                  <div class="tip-card"><strong>Below target?</strong>Return the food to hot liquid and use Sauté or the recipe's finishing step until every checked portion reaches its safe temperature; never rely on color alone.</div>
                </div>
                <p class="muted" style="margin-top:1rem">Safety method: confirm the minimum liquid, fill limits, pre-use inspection, warning response and venting procedure in the <a href="https://instantpot.com/pages/product-manuals" target="_blank" rel="noopener noreferrer">manufacturer manual for your model</a>. DishGal's doneness targets follow the <a href="https://www.fsis.usda.gov/food-safety/safe-food-handling-and-preparation/food-safety-basics/safe-temperature-chart" target="_blank" rel="noopener noreferrer">USDA safe-temperature chart</a>. Comparison, layering and pressure-release recovery guides reviewed October 12, 2026.</p>
              </div>
              <p class="muted" style="margin-top:1rem">Instant Pot is a trademark of its owner. DishGal is not affiliated with or endorsed by the brand; these recipes also work in comparable 6-quart electric pressure cookers when the manufacturer permits the stated method.</p>
            </div></section>'''
            collection_faq = f'''<section class="section-tight"><div class="narrow recipe-panel"><p class="eyebrow">Before you start</p><h2>Three rules for safer, better pressure cooking</h2><div class="faq-list">
              <details><summary>Can I double these recipes?</summary><p>Do not automatically double the liquid or exceed your cooker's maximum-fill line. Beans, grains, pasta, and other expanding foods should remain below the half-full line. Keep the programmed cook time the same only when piece size stays the same, and allow more time for the fuller pot to reach pressure.</p></details>
              <details><summary>Why does the total time exceed the pressure-cook time?</summary><p>The display countdown begins only after the cooker reaches pressure. A full family meal commonly needs 10 to 20 minutes to pressurize, plus the stated release time, so DishGal includes those stages in the total.</p></details>
              <details><summary>Which Instant Pot size are these written for?</summary><p>These recipes are developed around a 6-quart electric pressure cooker. An 8-quart model may need additional thin liquid according to its manual. Always follow the minimum-liquid, fill-limit, and release instructions for your exact model.</p></details>
            </div></div></section>'''
        elif slug == "breakfast":
            collection_intro = f'''<section class="section-tight section-paper"><div class="wrap">
              <div class="section-heading"><div><p class="eyebrow">DishGal morning chooser</p><h2>Match breakfast to the time, cost and texture you want.</h2></div><p>These are complete recipes, not serving suggestions. Compare hands-on method, realistic total time, estimated cost and what can be made ahead.</p></div>
              <div class="table-wrap">
                <table>
                  <thead><tr><th>Breakfast</th><th>Total time</th><th>Est. cost</th><th>Main method</th><th>Make-ahead fit</th></tr></thead>
                  <tbody>
                    <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/turkish-cilbir-poached-eggs-garlicky-yogurt-aleppo-butter/')}">Turkish çılbır</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">$2.25/serving</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Quiet poach + warm spiced butter</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Prep yogurt and butter; poach eggs fresh</td></tr>
                    <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/cottage-cheese-protein-pancakes/')}">Cottage-cheese protein pancakes</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">20 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">$1.35/serving</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Blend + griddle</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Freeze cooked pancakes up to 2 months</td></tr>
                    <tr><td style="padding:.65rem;border-bottom:1px solid var(--line)"><a href="{href('/recipes/freezer-breakfast-burritos/')}">Freezer breakfast burritos</a></td><td style="padding:.65rem;border-bottom:1px solid var(--line)">40 min</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">$1.90/serving</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Skillet + batch assembly</td><td style="padding:.65rem;border-bottom:1px solid var(--line)">Purpose-built for freezing</td></tr>
                    <tr><td style="padding:.65rem"><a href="{href('/recipes/apple-cinnamon-baked-oatmeal/')}">Apple-cinnamon baked oatmeal</a></td><td style="padding:.65rem">50 min</td><td style="padding:.65rem">$1.05/serving</td><td style="padding:.65rem">Mix + bake</td><td style="padding:.65rem">Refrigerate slices 4 days or freeze</td></tr>
                  </tbody>
                </table>
              </div>
              <p class="muted" style="margin-top:1rem">Cost estimates reflect the ingredient quantities used when each recipe was published and vary by store and season. Food-safety timing and temperature guidance appears on each recipe page. Comparison reviewed October 22, 2026.</p>
            </div></section>'''
        body = f'''<section class="page-hero"><div class="wrap">{breadcrumbs([("Recipes","/recipes/"),(title,None)])}<p class="eyebrow">Dinner collection</p><h1>{esc(seo_title)}</h1><p class="lede">{esc(full_description)}</p></div></section>
        {collection_intro}
        <section class="section-tight"><div class="wrap"><div class="recipe-grid">{''.join(recipe_card(r) for r in recipes)}</div></div></section>
        {collection_faq}'''
        path = f"/collections/{slug}/"
        schema = [
            collection_schema(seo_title, full_description, path, recipes),
            breadcrumb_schema([("Recipes", "/recipes/"), (title, None)]),
        ]
        write_page(path, page(seo_title, truncate_description(full_description), path, body, schema=schema))

def build_ingredient_hubs():
    for slug, meta in INGREDIENT_HUBS.items():
        recipes = recipes_for_ingredient(slug)
        if len(recipes) < 3:
            continue
        title = meta["title"]
        description = f'{meta["description"]} Browse {len(recipes)} complete DishGal recipes with realistic timing, substitutions, and storage notes.'
        path = f"/ingredients/{slug}/"
        collection_link = ""
        if any(recipe.get("collection") == slug for recipe in RECIPES):
            collection_link = f'<p class="muted">Looking for the smaller original selection? <a href="{href("/collections/" + slug + "/")}">View the {esc(slug)} collection</a>.</p>'
        authority_panel = ""
        if slug == "seafood":
            authority_panel = f'''<section class="section-tight section-paper"><div class="wrap"><div class="recipe-panel"><p class="eyebrow">Seafood safety desk reference</p><h2>Doneness cues that replace guesswork</h2><p>Use a clean food thermometer when thickness makes the visual cue uncertain. These minimums and appearance checks come from current U.S. government food-safety guidance.</p><div class="table-wrap"><table><thead><tr><th>Seafood</th><th>Ready when</th></tr></thead><tbody><tr><td>Fin fish</td><td>145°F (63°C), or opaque flesh that separates easily with a fork</td></tr><tr><td>Shrimp, lobster, crab, scallops</td><td>Flesh is pearly or milky white, opaque and firm</td></tr><tr><td>Clams, oysters, mussels</td><td>Shells open during cooking; discard any that stay closed</td></tr><tr><td>Leftover seafood dishes</td><td>Reheat the center to 165°F (74°C)</td></tr></tbody></table></div><ul><li>Thaw frozen seafood in the refrigerator, in cold water in a sealed bag, or in the microwave only when cooking immediately.</li><li>Marinate seafood in the refrigerator—not on the counter.</li><li>Refrigerate cooked seafood within 2 hours, or within 1 hour above 90°F (32°C).</li></ul><p class="muted">Primary references: <a href="https://www.fda.gov/food/buy-store-serve-safe-food/safe-food-handling" rel="noopener noreferrer">FDA Safe Food Handling</a> and <a href="https://www.foodsafety.gov/food-safety-charts/safe-minimum-internal-temperatures" rel="noopener noreferrer">FoodSafety.gov temperature chart</a>. Reviewed December 10, 2026.</p></div></div></section>'''
        elif slug == "beans":
            authority_panel = f'''<section class="section-tight section-paper"><div class="wrap"><div class="recipe-panel"><p class="eyebrow">Dry-bean planning reference</p><h2>Convert, soak and cook without guesswork</h2><p>Bean variety, age and water chemistry change exact timing, but these planning yields and safety steps give recipes a dependable starting point.</p><div class="table-wrap"><table><thead><tr><th>Starting amount</th><th>Useful planning yield</th></tr></thead><tbody><tr><td>1 cup dry beans</td><td>About 2 to 3 cups cooked beans</td></tr><tr><td>1 pound dry beans</td><td>About 5 to 6 cups cooked beans</td></tr><tr><td>1 cup dry beans for soaking</td><td>Cover with about 3 cups water; drain and rinse before cooking</td></tr><tr><td>Slow-cooker plan, especially kidney beans</td><td>Soak 12 hours, rinse, then boil on the stovetop at least 10 minutes before slow cooking</td></tr></tbody></table></div><ul><li>Cook dried beans until fully tender before combining them with an acidic tomato base; acid can slow softening.</li><li>Use fully cooked canned beans when a recipe’s published timing does not include soaking and a separate tenderizing simmer.</li><li>Freeze cooked beans in recipe-size portions with a little cooking liquid to reduce split skins and dry edges.</li></ul><p class="muted">Planning references: <a href="https://extension.psu.edu/legumes" rel="noopener noreferrer">Penn State Extension bean yields</a>, <a href="https://extension.umn.edu/food/preparing/cooking-at-home" rel="noopener noreferrer">University of Minnesota Extension bean safety</a>, and <a href="https://www.ers.usda.gov/data-products/fruit-and-vegetable-prices/documentation" rel="noopener noreferrer">USDA preparation-yield documentation</a>. Reviewed December 11, 2026.</p></div></div></section>'''
        body = f'''<section class="page-hero"><div class="wrap">{breadcrumbs([("Recipes", "/recipes/"), (title, None)])}<p class="eyebrow">Recipes by ingredient</p><h1>{esc(title)}</h1><p class="lede">{esc(description)}</p></div></section>
        {authority_panel}
        <section class="section-tight"><div class="wrap">{collection_link}<div class="recipe-grid">{''.join(recipe_card(recipe) for recipe in recipes)}</div></div></section>'''
        schema = [
            collection_schema(title, description, path, recipes),
            breadcrumb_schema([("Recipes", "/recipes/"), (title, None)]),
        ]
        write_page(path, page(title, truncate_description(description), path, body, schema=schema))

def build_saved():
    body = f'''<section class="page-hero"><div class="wrap"><p class="eyebrow">Your shortlist</p><h1>Saved recipes</h1><p class="lede">Recipes you heart are stored in this browser on this device. No account required.</p></div></section>
    <section class="section-tight"><div class="wrap"><div class="recipe-grid" data-saved-grid></div></div></section>'''
    write_page("/saved/", page("Saved Recipes", "Keep a browser-based shortlist of DishGal recipes without creating an account or sharing personal information.", "/saved/", body, noindex=True, needs_recipe_data=True))

def build_decider():
    collections = sorted({r.get("collection","") for r in RECIPES if r.get("collection")})
    coll_chips = "".join(f'<button class="option-chip" type="button" data-choice="collection" data-value="{esc(c)}">{esc(COLLECTION_META.get(c,(pretty_slug(c),"",""))[0])}</button>' for c in collections)
    body = f'''<section class="page-hero"><div class="narrow"><p class="eyebrow">Decision tool</p><h1>Tell us the night. Get one dinner.</h1><p class="lede">Pick what matters. DishGal chooses a recipe. You can reroll if the first answer gets vetoed.</p></div></section>
    <section class="tool-page"><div class="narrow"><div class="tool-shell" data-decider>
      <div class="option-group"><h3>How much time?</h3><div class="option-chips"><button class="option-chip" type="button" data-choice="time" data-value="25">25 minutes</button><button class="option-chip" type="button" data-choice="time" data-value="30">30 minutes</button><button class="option-chip" type="button" data-choice="time" data-value="45">45 minutes</button><button class="option-chip" type="button" data-choice="time" data-value="60">An hour</button></div></div>
      <div class="option-group"><h3>What kind of dinner?</h3><div class="option-chips">{coll_chips}</div></div>
      <div class="option-group"><h3>Any preference?</h3><div class="option-chips"><button class="option-chip" type="button" data-choice="tag" data-value="vegetarian">Vegetarian</button><button class="option-chip" type="button" data-choice="tag" data-value="family">Family-friendly</button><button class="option-chip" type="button" data-choice="tag" data-value="budget">Budget</button><button class="option-chip" type="button" data-choice="tag" data-value="high-protein">High protein</button></div></div>
      <button class="btn btn-primary" type="button" data-decide>Decide dinner</button>
      <div class="tool-results" data-decider-result></div>
    </div></div></section>'''
    write_page("/dinner-decider/", page("Dinner Decider", "Choose your available time and dinner preferences, then let DishGal pick one practical recipe for tonight.", "/dinner-decider/", body, needs_recipe_data=True))

def build_pantry():
    pantry_terms = ["chicken","beef","pork","eggs","pasta","rice","potatoes","beans","tomatoes","broccoli","spinach","cheese","tortillas","lemon","onion"]
    items = "".join(f'<label class="pantry-item"><input type="checkbox" value="{esc(x)}"> {esc(x.title())}</label>' for x in pantry_terms)
    body = f'''<section class="page-hero"><div class="narrow"><p class="eyebrow">Use what you have</p><h1>Pantry Rescue</h1><p class="lede">Check a few ingredients. We rank DishGal recipes by overlap so you can start with what is already in the kitchen.</p></div></section>
    <section class="tool-page"><div class="wrap"><div class="tool-shell" data-pantry-tool>
      <div class="pantry-grid">{items}</div>
      <div class="field" style="margin-top:1rem"><label for="extras">Anything else?</label><input id="extras" name="extras" placeholder="mushrooms, feta, zucchini"></div>
      <div class="button-row" style="margin-top:1rem"><button class="btn btn-primary" type="button" data-match-pantry>Find matches</button></div>
      <div class="tool-results" data-pantry-results></div>
    </div></div></section>'''
    write_page("/pantry-rescue/", page("Pantry Rescue", "Select ingredients you already have and DishGal will rank recipes by ingredient overlap to help reduce waste and dinner indecision.", "/pantry-rescue/", body, needs_recipe_data=True))

def build_planner():
    body = f'''<section class="page-hero"><div class="narrow"><p class="eyebrow">Five nights, handled</p><h1>Weeknight meal planner</h1><p class="lede">Build five varied dinners, then turn them into a checkable grocery list. Reroll until the week feels right.</p></div></section>
    <section class="tool-page"><div class="wrap"><div class="tool-shell" data-planner>
      <div class="filter-row" style="grid-template-columns:1fr 1fr auto">
        <div class="field"><label for="planner-time">Max weeknight time</label><select id="planner-time" name="planner-time"><option value="30">30 minutes</option><option value="45" selected>45 minutes</option><option value="60">60 minutes</option><option value="999">No limit</option></select></div>
        <label class="pantry-item" style="align-self:end;min-height:45px"><input type="checkbox" name="planner-vegetarian"> Vegetarian week</label>
        <button class="btn btn-primary" type="button" data-build-plan>Build my week</button>
      </div>
      <div class="planner-grid" data-plan-grid></div>
      <div class="button-row" style="margin-top:1.25rem"><button class="btn btn-outline" type="button" data-build-plan>Reroll week</button><button class="btn btn-dark" type="button" data-build-list>Make grocery list</button></div>
      <div data-shopping-wrap hidden style="margin-top:2rem"><h2>Grocery checklist</h2><ul class="shopping-list" data-shopping-list></ul></div>
    </div></div></section>'''
    write_page("/meal-planner/", page("5-Night Meal Planner", "Build a five-night DishGal dinner plan based on your available cooking time, then generate a practical grocery checklist.", "/meal-planner/", body, needs_recipe_data=True))

def build_guides():
    category_cards = []
    for slug, (name, desc, icon) in GUIDE_CATEGORY_META.items():
        count = sum(1 for article in ARTICLES if article.get("category", "").lower().replace(" ", "-") == slug)
        if count:
            category_cards.append(f'''<a class="collection-pill" href="{href('/guides/category/' + slug + '/')}"><span class="collection-icon">{icon}</span><strong>{esc(name)}</strong><small>{count} guides</small></a>''')
    affiliate_count = sum(1 for article in ARTICLES if article.get("affiliate"))
    body = f'''<section class="page-hero"><div class="wrap"><p class="eyebrow">DishGal Kitchen Picks</p><h1>Buy less. Choose better. Cook more.</h1><p class="lede">{len(ARTICLES)} practical guides—including {affiliate_count} product-focused picks—built around capacity, materials, cleanup, storage, and the jobs your kitchen actually needs done.</p></div></section>
    <section class="section-tight section-paper"><div class="wrap"><div class="collection-grid">{''.join(category_cards)}</div></div></section>
    <section class="section-tight"><div class="wrap"><div class="section-heading"><div><p class="eyebrow">The complete library</p><h2>Kitchen picks & planning guides</h2></div><p>No invented tests, star ratings, or universal winners—just clear criteria and tradeoffs.</p></div><div class="article-grid">{''.join(article_card(a) for a in ARTICLES)}</div></div></section>'''
    hub_schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "DishGal Kitchen Picks",
        "description": "Practical kitchen gear and meal-planning guides based on function, capacity, materials, cleanup, and storage.",
        "url": canonical("/guides/"),
        "mainEntity": {"@type": "ItemList", "numberOfItems": len(ARTICLES), "itemListElement": [
            {"@type": "ListItem", "position": index + 1, "url": canonical('/guides/' + article['slug'] + '/'), "name": article.get("title", "Guide")}
            for index, article in enumerate(ARTICLES)
        ]},
    }
    write_page("/guides/", page("Kitchen Picks & Buying Guides", "Practical DishGal kitchen buying guides covering cookware, appliances, prep tools, storage, and meal-planning systems.", "/guides/", body, schema=hub_schema))
    for article in ARTICLES:
        sections = "".join(f"<h2>{esc(sec[0])}</h2><p>{esc(sec[1])}</p>" for sec in article.get("sections",[]))
        comparison = ""
        comparison_rows = article.get("comparison", [])
        if comparison_rows:
            header = "".join(f"<th scope=\"col\">{esc(cell)}</th>" for cell in comparison_rows[0])
            rows = "".join("<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>" for row in comparison_rows[1:])
            comparison = f'''<h2>Job-by-job comparison</h2><div class="comparison-scroll"><table class="comparison-table"><thead><tr>{header}</tr></thead><tbody>{rows}</tbody></table></div>'''
        recipe_examples = ""
        recipe_links = article.get("recipe_links", [])
        if recipe_links:
            recipe_cards = "".join(
                f'''<a class="guide-recipe-card" href="{href('/recipes/' + slug + '/')}"><strong>{esc(label)}</strong><span>{esc(note)}</span></a>'''
                for slug, label, note in recipe_links
                if any(recipe.get("slug") == slug for recipe in RECIPES)
            )
            if recipe_cards:
                recipe_examples = f'''<h2>See the cuts in real recipes</h2><div class="guide-recipe-grid">{recipe_cards}</div>'''
        article_published = article.get("date_published", "2026-08-24")
        article_modified = article.get("date_modified", article_published)
        try:
            article_modified_label = datetime.strptime(article_modified, "%Y-%m-%d").strftime("%B %d, %Y").replace(" 0", " ")
        except ValueError:
            article_modified_label = article_modified
        disclosure = '<div class="disclosure-box"><strong>Paid links:</strong> As an Amazon Associate I earn from qualifying purchases. You pay no additional cost.</div>' if article.get("affiliate") else ""
        shop = ""
        if article.get("affiliate"):
            shop_items = article.get("shop_items", [])
            if not shop_items and article.get("shop_query"):
                shop_items = [[article["shop_query"], "Compare current options", "Use the guide criteria before choosing."]]
            if shop_items:
                cards = "".join(amazon_link(*item) for item in shop_items)
                shop = f'''<div class="shop-box"><h3>Compare the useful options</h3><p>Use the criteria above first. These links open current Amazon category results, so you can compare specifications, availability, and price.</p><div class="shop-grid">{cards}</div></div>'''
        related = [candidate for candidate in ARTICLES if candidate["slug"] != article["slug"] and candidate.get("category") == article.get("category")][:3]
        if len(related) < 3:
            related_slugs = {candidate["slug"] for candidate in related}
            related.extend(candidate for candidate in ARTICLES if candidate["slug"] != article["slug"] and candidate["slug"] not in related_slugs) 
            related = related[:3]
        related_html = f'''<section class="section section-paper"><div class="wrap"><div class="section-heading"><div><p class="eyebrow">Keep choosing well</p><h2>Related kitchen guides</h2></div><a class="btn btn-outline" href="{href('/guides/')}">All Kitchen Picks</a></div><div class="article-grid">{''.join(article_card(candidate) for candidate in related)}</div></div></section>'''
        body = f'''<section class="page-hero"><div class="narrow">{breadcrumbs([("Kitchen Picks","/guides/"),(article.get("title","Guide"),None)])}<p class="eyebrow">{esc(article.get("category","Guide"))}</p><h1>{esc(article.get("title","Guide"))}</h1><p class="lede">{esc(article.get("dek",""))}</p><p class="muted">{int(article.get("read_minutes",5))} minute read · Updated {esc(article_modified_label)}</p></div></section>
        <div class="wrap"><img class="article-hero-image" src="{esc(article.get('image',''))}" alt="{esc(article.get('image_alt', article.get('title','Guide')))}" width="1080" height="675" fetchpriority="high" decoding="async"></div>
        <section class="section-tight"><article class="narrow prose">{disclosure}<p>{esc(article.get("dek",""))}</p>{comparison}{sections}{recipe_examples}{shop}</article></section>
        {related_html}
        {newsletter_block()}'''
        article_schema = {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": article.get("title", "Guide"),
            "description": article.get("dek", ""),
            "image": [article.get("image", "")],
            "datePublished": article_published,
            "dateModified": article_modified,
            "author": {"@type": "Organization", "name": "DishGal"},
            "publisher": {"@type": "Organization", "name": "DishGal"},
            "mainEntityOfPage": canonical('/guides/' + article['slug'] + '/'),
        }
        path = f"/guides/{article['slug']}/"
        schema = [
            article_schema,
            breadcrumb_schema([("Kitchen Picks", "/guides/"), (article.get("title", "Guide"), None)]),
        ]
        write_page(path, page(
            article.get("title", "Guide"),
            article.get("dek", "Practical kitchen and meal-planning guidance from DishGal."),
            path,
            body,
            schema=schema,
            image=article.get("image"),
            page_type="article",
            published=article_published,
            modified=article_modified,
        ))

def build_category_indexes():
    for slug, (name, desc, _) in GUIDE_CATEGORY_META.items():
        matches = [a for a in ARTICLES if a.get("category","").lower().replace(" ","-") == slug]
        path = f"/guides/category/{slug}/"
        body = f'''<section class="page-hero"><div class="wrap">{breadcrumbs([("Kitchen Picks", "/guides/"), (name, None)])}<p class="eyebrow">DishGal guides</p><h1>{esc(name)}</h1><p class="lede">{esc(desc)}</p></div></section>
        <section class="section-tight"><div class="wrap"><div class="article-grid">{''.join(article_card(a) for a in matches) if matches else '<div class="empty-state is-visible"><h3>More guides coming</h3><p>Browse all current guides while this section grows.</p></div>'}</div></div></section>'''
        schema = [
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": name,
                "description": desc,
                "url": canonical(path),
                "mainEntity": {
                    "@type": "ItemList",
                    "numberOfItems": len(matches),
                    "itemListElement": [
                        {"@type": "ListItem", "position": index + 1, "url": canonical('/guides/' + article['slug'] + '/'), "name": article.get("title", "Guide")}
                        for index, article in enumerate(matches)
                    ],
                },
            },
            breadcrumb_schema([("Kitchen Picks", "/guides/"), (name, None)]),
        ]
        write_page(path, page(name, f"{desc} Browse DishGal's current {name.lower()} guides.", path, body, schema=schema))

def simple_page(path, title, eyebrow, lede, sections):
    content = "".join(f"<h2>{esc(h)}</h2><p>{esc(p)}</p>" for h,p in sections)
    body = f'''<section class="page-hero"><div class="narrow"><p class="eyebrow">{esc(eyebrow)}</p><h1>{esc(title)}</h1><p class="lede">{esc(lede)}</p></div></section><section class="section-tight"><article class="narrow prose"><p>{esc(lede)}</p>{content}</article></section>'''
    write_page(path, page(title, lede, path, body))

def build_utility_pages():
    simple_page("/about/","About DishGal","Why this exists","DishGal is built for the nightly question, not the food-influencer audition.",[
        ("Dinner first","Useful information comes before storytelling. Recipes show timing, cost, substitutions, storage, and common questions."),
        ("Tools, not pressure","The Dinner Decider, Pantry Rescue, saved recipes, and meal planner are designed to reduce decisions without requiring an account."),
        ("Editorial independence","Commercial relationships are disclosed. DishGal does not invent testing claims, ratings, or personal experience.")
    ])
    simple_page("/editorial-policy/","Editorial Policy","How DishGal publishes","Our standard is useful, specific, transparent cooking information that a reader can actually act on.",[
        ("Recipe standard","Recipes include full ingredient lists, numbered directions, timing, serving size, substitutions, storage guidance, and FAQs."),
        ("Corrections","Material errors are corrected when found. Dates may be updated when a page is substantially revised."),
        ("Commercial content","Affiliate relationships do not determine editorial conclusions. Buying guides explain criteria and tradeoffs.")
    ])
    simple_page("/affiliate-disclosure/","Affiliate Disclosure","Commercial transparency","As an Amazon Associate I earn from qualifying purchases. DishGal may earn commissions from qualifying purchases made through clearly labeled outbound product links.",[
        ("No extra cost","Affiliate commissions do not increase the price you pay."),
        ("No invented testing","A commercial link does not mean DishGal personally tested a product unless a page explicitly and truthfully says so."),
        ("Editorial separation","Product recommendations should be grounded in the criteria discussed on the page, not commission rate.")
    ])
    simple_page("/privacy/","Privacy Policy","Plain-language privacy","DishGal is designed to work with very little personal data and no account requirement.",[
        ("Saved recipes","Saved recipes are stored in your browser's local storage unless and until a future account feature is explicitly introduced."),
        ("Forms","If you submit an email or contact form, the information is used to respond or deliver the requested communication."),
        ("Analytics and advertising","The site may use privacy-conscious analytics and advertising technology. Those providers may process technical information under their own policies.")
    ])
    simple_page("/terms/","Terms of Use","Site terms","DishGal provides general cooking, meal-planning, and kitchen information for personal use.",[
        ("Food safety","Use appropriate food-safety practices and verify safe internal temperatures for meat, poultry, seafood, and leftovers."),
        ("No warranty","Recipes, timing, nutrition estimates, and cost estimates vary with ingredients, equipment, location, and technique."),
        ("Content use","DishGal content may not be republished wholesale without permission.")
    ])
    simple_page("/image-credits/","Image Credits","Visual sourcing","DishGal uses properly sourced editorial photography and original site design assets.",[
        ("Editorial images","Recipe and guide images are sourced from Unsplash, Pexels, Pixabay, and Wikimedia Commons under their applicable licenses."),
        ("Attribution","Photographers retain rights under the applicable source license and platform terms. Wikimedia recipe pages display the creator and license beside the photograph."),
        ("Future images","DishGal may replace launch imagery with original photography or licensed assets over time.")
    ])
    body = f'''<section class="page-hero"><div class="narrow"><p class="eyebrow">Say hello</p><h1>Contact DishGal</h1><p class="lede">Corrections, recipe questions, partnerships, and useful feedback can all come through here.</p></div></section>
    <section class="section-tight"><div class="wrap contact-grid"><div><h2>What belongs here</h2><p>Found a recipe issue? Have a substitution question? Want to discuss a relevant partnership? Send it.</p></div>
    <form class="contact-form" action="https://formsubmit.co/{esc(FORM_EMAIL)}" method="POST">
      <div class="field"><label for="name">Name</label><input id="name" name="name" required></div>
      <div class="field"><label for="email">Email</label><input id="email" type="email" name="email" required></div>
      <div class="field"><label for="message">Message</label><textarea id="message" name="message" required></textarea></div>
      <input class="honeypot" type="text" name="_honey" tabindex="-1" autocomplete="off"><button class="btn btn-primary" type="submit">Send message</button>
    </form></div></section>'''
    write_page("/contact/", page("Contact", "Contact DishGal with recipe questions, corrections, partnership inquiries, or useful feedback about the site.", "/contact/", body))
    body = f'''<section class="page-hero"><div class="narrow"><p class="eyebrow">The useful email</p><h1>Dinner ideas worth opening.</h1><p class="lede">Join for new recipes, planning shortcuts, and useful kitchen guidance without daily inbox clutter.</p></div></section>{newsletter_block()}'''
    write_page("/newsletter/", page("Newsletter", "Join the DishGal newsletter for practical recipes, meal-planning shortcuts, and useful kitchen guidance.", "/newsletter/", body))

def build_404():
    body = f'''<section class="page-hero"><div class="narrow"><p class="eyebrow">404</p><h1>This dinner went missing.</h1><p class="lede">The page is not here, but the recipe library is.</p><div class="button-row" style="justify-content:center;margin-top:1.5rem"><a class="btn btn-primary" href="{href('/recipes/')}">Browse recipes</a><a class="btn btn-outline" href="{href('/')}">Go home</a></div></div></section>'''
    write_page("/404.html", page("Page Not Found", "The requested DishGal page could not be found. Browse the current recipe library or return to the homepage.", "/404.html", body, noindex=True))

def copy_assets():
    ensure_dir(PUBLIC / "assets" / "css")
    ensure_dir(PUBLIC / "assets" / "js")
    shutil.copy2(ROOT / "assets" / "css" / "styles.css", PUBLIC / "assets" / "css" / "styles.css")
    shutil.copy2(ROOT / "assets" / "dishgal-brand.webp", PUBLIC / "assets" / "dishgal-brand.webp")
    source_js = (ROOT / "assets" / "js" / "site.js").read_text(encoding="utf-8")
    source_js = source_js.replace('href="/recipes/', 'href="${window.DISHGAL_BASE || ""}/recipes/')
    (PUBLIC / "assets" / "js" / "site.js").write_text(source_js, encoding="utf-8")
    tool_fields = ("slug", "title", "dek", "image", "image_alt", "collection", "tags", "prep_minutes", "cook_minutes", "total_minutes", "cost_per_serving", "ingredients", "pantry")
    tool_recipes = [{**{key: recipe[key] for key in tool_fields if key in recipe}, "protein": recipe_proteins(recipe)} for recipe in stable_recipe_mix(RECIPES)]
    tool_json = json.dumps(tool_recipes, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (PUBLIC / "assets" / "js" / "recipes.js").write_text("window.DISHGAL_RECIPES=" + tool_json + ";", encoding="utf-8")
    social = ROOT / "assets" / "social-card.png"
    if social.exists():
        shutil.copy2(social, PUBLIC / "assets" / "social-card.png")

def build_machine_files():
    html_paths = []
    for file in sorted(PUBLIC.rglob("*.html")):
        rel = file.relative_to(PUBLIC).as_posix()
        if rel == "404.html":
            continue
        if '<meta name="robots" content="noindex' in file.read_text(encoding="utf-8"):
            continue
        if rel == "index.html":
            url_path = "/"
        elif rel.endswith("/index.html"):
            url_path = "/" + rel[:-10]
        else:
            url_path = "/" + rel
        html_paths.append(url_path)
    recipe_dates = {f"/recipes/{recipe['slug']}/": recipe.get("date_modified", recipe.get("date_published", "2026-08-17")) for recipe in RECIPES}
    article_dates = {f"/guides/{article['slug']}/": article.get("date_modified", article.get("date_published", "2026-08-24")) for article in ARTICLES}
    latest_recipe_date = max(recipe_dates.values(), default="2026-08-17")
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for path in html_paths:
        if path in recipe_dates:
            lastmod = recipe_dates[path]
        elif path.startswith("/guides/"):
            lastmod = article_dates.get(path, "2026-08-24")
        else:
            lastmod = latest_recipe_date
        sitemap.append(f"  <url><loc>{esc(canonical(path))}</loc><lastmod>{esc(lastmod)}</lastmod></url>")
    sitemap.append("</urlset>")
    (PUBLIC / "sitemap.xml").write_text("\n".join(sitemap), encoding="utf-8")
    (PUBLIC / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    feed_items = []
    newest_recipes = sorted(RECIPES, key=lambda recipe: recipe.get("date_published", ""), reverse=True)[:30]
    for recipe in newest_recipes:
        recipe_url = canonical('/recipes/' + recipe['slug'] + '/')
        published = recipe.get("date_published", "2026-08-17")
        feed_items.append(f"<item><title>{esc(recipe.get('title','Recipe'))}</title><link>{esc(recipe_url)}</link><guid>{esc(recipe_url)}</guid><pubDate>{esc(rss_date(published))}</pubDate><description>{esc(recipe.get('dek',''))}</description></item>")
    for article in ARTICLES[:10]:
        article_url = canonical('/guides/' + article['slug'] + '/')
        feed_items.append(f"<item><title>{esc(article.get('title','Guide'))}</title><link>{esc(article_url)}</link><guid>{esc(article_url)}</guid><description>{esc(article.get('dek',''))}</description></item>")
    (PUBLIC / "feed.xml").write_text(f'''<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>DishGal</title><link>{SITE_URL}</link><description>Dinner, decided.</description>{''.join(feed_items)}</channel></rss>''', encoding="utf-8")
    ads = f"google.com, {ADSENSE_PUBLISHER_ID}, DIRECT, f08c47fec0942fa0\n" if ADSENSE_PUBLISHER_ID else "# DishGal.com advertising inventory is not yet configured.\n"
    (PUBLIC / "ads.txt").write_text(ads, encoding="utf-8")
    (PUBLIC / "CNAME").write_text("dishgal.com\n", encoding="utf-8")
    (PUBLIC / ".nojekyll").write_text("", encoding="utf-8")
    manifest = {
        "name": "DishGal",
        "short_name": "DishGal",
        "start_url": href("/"),
        "display": "standalone",
        "background_color": "#fbf6ee",
        "theme_color": "#e94f37",
        "description": "Dinner, decided."
    }
    (PUBLIC / "site.webmanifest").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

def main():
    if PUBLIC.exists() and os.environ.get("DISHGAL_NO_CLEAN") != "1":
        shutil.rmtree(PUBLIC)
    ensure_dir(PUBLIC)
    copy_assets()
    build_home()
    build_recipe_index()
    build_recipe_pages()
    build_collections()
    build_ingredient_hubs()
    build_saved()
    build_decider()
    build_pantry()
    build_planner()
    build_guides()
    build_category_indexes()
    build_utility_pages()
    build_404()
    build_machine_files()
    count = len(list(PUBLIC.rglob("*.html")))
    print(f"Built DishGal: {count} HTML pages, {len(RECIPES)} recipes, {len(ARTICLES)} guides, base={BASE or '/'}")

if __name__ == "__main__":
    main()



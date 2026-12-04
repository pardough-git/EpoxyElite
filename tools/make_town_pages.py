#!/usr/bin/env python3
"""Build the service-area pages (one per town) from tools/content/towns.json.

Usage: python3 -I tools/make_town_pages.py <repo-root>
Uses the site's header, footer and the quote-form section from the garage page so the
pages match the rest of the site. Run tools/seo_pass.py afterwards.
"""
import sys, re, json, html
from pathlib import Path

REPO = Path(sys.argv[1]); PUB = REPO / 'public'
TOWNS = json.loads((REPO / 'tools/content/towns.json').read_text())
ref = (PUB / 'services/garage-epoxy-coatings/index.html').read_text()
head_assets = re.search(r'(<link rel="icon".*?)</head>', ref, re.S).group(1)
body_top = re.search(r'(<body.*?<main id="main">)', ref, re.S).group(1)
body_end = re.search(r'(</main>.*)$', ref, re.S).group(1)
cta = re.search(r'<section class="cta-section">.*?</section>', ref, re.S).group(0)

SERVICES = [
    ('/services/garage-epoxy-coatings/', 'Garage floor epoxy', 'Flake and solid-color coatings that stand up to cars, tools and spills.'),
    ('/services/residential-epoxy-flooring/', 'Residential epoxy floors', 'Patios, basements, laundry rooms and living spaces.'),
    ('/services/decorative-epoxy-flooring/', 'Commercial epoxy floors', 'Shops, warehouses, offices, gyms and retail spaces.'),
    ('/services/custom-epoxy-solutions/', 'Custom and decorative epoxy', 'Your colors, logos and designs.'),
    ('/type-of-epoxy/polymer-flake-epoxy-flooring/', 'Polymer flake epoxy', 'Textured, slip-resistant and forgiving of everyday wear.'),
    ('/type-of-epoxy/metallic-flooring/', 'Metallic epoxy', 'High-gloss swirls with a one-of-a-kind look.'),
    ('/type-of-epoxy/resin-quartz-epoxy-flooring/', 'Resin quartz flooring', 'Heavy-duty texture for commercial and industrial floors.'),
]

def page(t):
    town = t['town']; url = f"/epoxy-flooring-{t['slug']}-tx/"
    e = lambda s: html.escape(s, quote=True)
    others = ''.join(f'<li><a href="/epoxy-flooring-{o["slug"]}-tx/">Epoxy flooring in {o["town"]}</a></li>' for o in TOWNS if o is not t)
    services = ''.join(f'<li><a href="{u}"><strong>{n}</strong></a>: {d}</li>' for u, n, d in SERVICES)
    paras = ''.join(f'<p>{p}</p>' for p in t['body'])
    local = ''.join(f'<p>{p}</p>' for p in t['local'])
    my_cta = cta.replace(re.search(r'<h2 class="cta-section__heading">.*?</h2>', cta).group(0),
                         f'<h2 class="cta-section__heading">Get a Free Epoxy Floor Quote in {town}</h2>')
    my_cta = re.sub(r'<p class="cta-section__description">.*?</p>',
                    f'<p class="cta-section__description">Tell us about your garage, home or business in {e(town)} and we will get back to you with a free, no-obligation quote. Prefer to talk? Call <a href="tel:+18303354347">(830) 335-4347</a>.</p>', my_cta, flags=re.S)
    service_ld = {"@context": "https://schema.org", "@type": "Service", "serviceType": "Epoxy flooring installation",
                  "name": f"Epoxy flooring in {town}, TX", "url": f"https://epoxyelitellc.com{url}",
                  "provider": {"@id": "https://epoxyelitellc.com/#business"},
                  "areaServed": {"@type": "City", "name": f"{town}, TX"}}
    return url, f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t['title'])}</title>
<meta name="description" content="{e(t['description'])}">
<link rel="canonical" href="https://epoxyelitellc.com{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Epoxy Elite">
<meta property="og:title" content="{e(t['title'])}">
<meta property="og:description" content="{e(t['description'])}">
<meta property="og:url" content="https://epoxyelitellc.com{url}">
<meta property="og:image" content="https://epoxyelitellc.com{t['og']}">
{head_assets.strip()}
<script type="application/ld+json">{json.dumps(service_ld, separators=(',', ':'))}</script>
</head>
{body_top}
<section class="other-hero-section"><figure class="other-hero-section__img"><img alt="" decoding="async" height="{t['hero_h']}" loading="lazy" src="{t['hero']}" width="{t['hero_w']}"/></figure><div class="other-hero-section__container"><div class="other-hero-section__container-info"><div class="other-hero-section__inner-container-info inner-container-info"><div class="inner-container-info__tagline"><p><strong>{e(t['tagline'])}</strong></p></div><h1 class="other-hero-section__heading inner-container-info__heading">Epoxy Flooring in {town}, TX</h1><div class="other-hero-section__description inner-container-info__description"><p>{t['intro']}</p></div></div></div><a class="other-hero-section__btn btn--primary" href="/contact-us/">Get Your Free Quote</a></div></section>
<section class="town-page"><div class="wrap">
<h2>Epoxy floors for {town} homes and businesses</h2>
{paras}
<h2>What we install in {town}</h2>
<ul class="town-page__services">{services}</ul>
<h2>{e(t['local_heading'])}</h2>
{local}
<h2>How it works</h2>
<ol class="town-page__steps">
<li><strong>Free quote.</strong> Send us a few details or call <a href="tel:+18303354347">(830) 335-4347</a>. We will talk through the space, the look you want and your timeline.</li>
<li><strong>Pick your finish.</strong> Browse the <a href="/epoxy-flake-colors/">flake colors</a> and <a href="/flooring-gallery/">gallery</a>, or ask us for samples.</li>
<li><strong>Prep and install.</strong> We prepare and repair the concrete, then apply the coating system you chose.</li>
<li><strong>Enjoy it.</strong> We let you know when the floor is ready for foot traffic and vehicles, and how to keep it looking new.</li>
</ol>
<p>Have questions first? Read our <a href="/epoxy-faq/">epoxy flooring FAQ</a>.</p>
<h2>Other areas we serve</h2>
<ul class="town-page__others">{others}</ul>
</div></section>
{my_cta}
{body_end}'''

for t in TOWNS:
    url, doc = page(t)
    out = PUB / url.strip('/') / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)
    print('wrote', out.relative_to(REPO))

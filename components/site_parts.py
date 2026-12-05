"""Original small HTML components. Pass verified, rights-cleared data."""
from html import escape


def e(value):
    return escape(str(value), quote=True)


def nav(brand, routes, current, skin):
    def current_attr(path):
        if path == current:
            return ' aria-current="page"'
        if path != "/" and path.endswith("/") and current.startswith(path):
            return ' aria-current="location"'
        return ""
    links = "".join(f'<a href="{e(path)}"{current_attr(path)}>{e(label)}</a>' for path, label in routes)
    return f'''<a class="skip" href="#main">Skip to content</a><header class="site-header">
      <div class="header-inner"><a href="/" class="wordmark"><span class="mark" aria-hidden="true">{e(brand["mark"])}</span>
      <span>{e(brand["name"])}<small>{e(brand["tagline"])}</small></span></a>
      <nav aria-label="Primary">{links}</nav><a class="header-cta" href="{e(brand["contact"])}">{e(brand["cta"])} <span aria-hidden="true">↗</span></a></div>
      </header>'''


def figure(image, alt, caption, width=960, height=630):
    return f'<figure class="visual"><img src="{e(image)}" alt="{e(alt)}" width="{width}" height="{height}"><figcaption>{e(caption)}</figcaption></figure>'


def hero(eyebrow, title, description, cta, href, visual, variant="split"):
    return f'''<section class="hero hero-{e(variant)}"><div class="hero-copy">
    <p class="eyebrow">{e(eyebrow)}</p><h1>{e(title)}</h1><p class="intro">{e(description)}</p>
    <a class="primary" href="{e(href)}">{e(cta)} <span aria-hidden="true">↗</span></a></div>{visual}</section>'''


def service_rows(services, heading="What we do", variant="index"):
    items = "".join(f'<li><span class="number" aria-hidden="true">{i:02}</span><div><h3>{e(s["title"])}</h3><p>{e(s["description"])}</p></div>'
                    + (f'<a class="text-link" href="{e(s["href"])}">View {e(s["title"])} <span aria-hidden="true">↗</span></a>' if s.get("href") else "")
                    + "</li>" for i, s in enumerate(services, 1))
    return f'<section class="services services-{e(variant)}" id="services"><div class="section-heading"><p class="eyebrow">Capabilities</p><h2>{e(heading)}</h2></div><ol>{items}</ol></section>'


def process(items, heading, intro=""):
    steps = "".join(f'<li><strong>{e(title)}</strong><p>{e(text)}</p></li>' for title, text in items)
    return f'<section class="process"><p class="eyebrow">The approach</p><h2>{e(heading)}</h2><p>{e(intro)}</p><ol>{steps}</ol></section>'


def estimate_panel(options):
    choices = "".join(f'<option>{e(option)}</option>' for option in options)
    return f'''<section class="estimate-panel" id="estimate"><div><p class="eyebrow">Private concept</p><h2>Project inquiry</h2>
    <p>Try the inquiry flow with a preset example. This demonstration does not request personal information or send anything.</p></div>
    <div class="estimate-controls"><label for="project-type">Example project type</label><select id="project-type">{choices}</select>
    <button id="estimate-action" class="primary" type="button">Preview next step <span aria-hidden="true">↗</span></button>
    <p id="estimate-status" role="status" aria-live="polite"></p></div></section>'''


def cta(title, body, label, href):
    return f'<section class="cta"><div><p class="eyebrow">Next step</p><h2>{e(title)}</h2><p>{e(body)}</p></div><a class="primary" href="{e(href)}">{e(label)} <span aria-hidden="true">↗</span></a></section>'


def footer(brand, routes):
    links = "".join(f'<a href="{e(path)}">{e(label)}</a>' for path, label in routes)
    return f'''<footer class="footer"><div class="footer-inner"><div><strong>{e(brand["name"])}</strong><p>{e(brand["tagline"])}</p></div><nav aria-label="Footer">{links}</nav></div>
    <p class="disclosure">Fictional agency design example · Demo only · Illustrations are not photographs of company work. No live inquiry delivery.</p></footer>'''


def page(brand, routes, current, title, description, content, skin):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>{e(title)}</title><meta name="description" content="{e(description)}">
<link rel="icon" type="image/svg+xml" href="/assets/mark.svg"><link rel="stylesheet" href="/assets/base.css"><link rel="stylesheet" href="/assets/{e(skin)}.css"><script defer src="/assets/estimate.js"></script></head>
<body class="{e(skin)}">{nav(brand, routes, current, skin)}<main id="main" tabindex="-1">{content}</main>{footer(brand, routes)}</body></html>'''



def starter_proof(text, visual=""):
    """Compact verified job context for a one-page site, not a dedicated gallery."""
    return ('<section class="assembly-section starter-proof" aria-labelledby="starter-proof-title">'
            '<div><p class="eyebrow">Company proof</p><h2 id="starter-proof-title">From the field</h2>'
            f'<p>{e(text)}</p></div>{visual}</section>')


def starter_call_panel(phone, *, href=""):
    """Show verified contact in demos without triggering or simulating a real call."""
    if href:
        action = f'<a class="primary" href="{e(href)}">Call the team <span>{e(phone)}</span></a>'
    else:
        action = (f'<p class="starter-phone">{e(phone)}</p>'
                  '<p>Contact example only. This demo does not place calls.</p>')
    return ('<section class="assembly-section starter-contact" id="estimate">'
            '<p class="eyebrow">Next step</p><h2>Call the team</h2>'
            f'{action}</section>')

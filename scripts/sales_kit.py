#!/usr/bin/env python3
"""Render a private, static sales packet from a reviewed prospect evidence record."""
import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse

if __package__ in (None, ""):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import commercial_packages

ROOT = Path(__file__).resolve().parents[1]
E = lambda value: html.escape(str(value), quote=True)
STAGES = ('internal', 'presentation', 'agreement', 'launch')
STATUSES = {'pass', 'partial', 'blocked', 'unknown'}


def url(value):
    if not value:
        return ''
    p = urlparse(value)
    if p.scheme != 'https' or not p.hostname or p.username or p.password:
        raise ValueError('Expected a credential-free HTTPS URL')
    return value


def validate(d):
    if not d['business'].strip() or not d['reviewed_on'] or not d['release']:
        raise ValueError('Identity, date and release required')
    url(d['original_url']); url(d['preview_url'])
    project_kind = d.get('project_kind', 'existing')
    if project_kind not in {'new', 'existing'}:
        raise ValueError('Unknown project kind')
    if d.get('package'):
        commercial_packages.specification(d['package'])
    captures = d.get('captures', [])
    if project_kind == 'new' and (d['original_url'] or d['comparisons']):
        raise ValueError('A first website cannot claim an original site or before-and-after evidence')
    for item in captures:
        if (not all(isinstance(item.get(key), str) and item[key] for key in ('viewport','file','sha256','release','preview_url'))
                or not re.fullmatch(r'[a-f0-9]{64}', item['sha256'])
                or item['release'] != d['release'] or item['preview_url'] != d['preview_url']):
            raise ValueError('Capture requires viewport, exact release, preview URL and image digest')
        url(item['preview_url'])
    if set(d['readiness']) != set(STAGES) or set(d['readiness'].values()) - STATUSES:
        raise ValueError('Four explicit readiness gates required')
    for item in d['improvements']:
        if not all(item.get(k) for k in ('category','finding','change','benefit','evidence','status','verification')):
            raise ValueError('Improvement needs evidence and verification status')
        if item['status'] not in ('observed','measured','reported','pending'):
            raise ValueError('Invalid evidence status')
    research = d.get('business_evidence', [])
    changes = {i['change'] for i in d['improvements'] if i['status'] != 'pending'}
    if len(research) > 5:
        raise ValueError('Select at most five relevant research-backed changes')
    for item in research:
        if not all(isinstance(item.get(k), str) and item[k].strip() for k in ('change','source_title','source_url','year','population','finding','application','limitation')):
            raise ValueError('Research requires source, finding, applicability and limitation')
        if item['change'] not in changes:
            raise ValueError('Research must match an implemented improvement')
        url(item['source_url'])
    if len({i['change'] for i in research}) != len(research):
        raise ValueError('Select distinct improvements for research evidence')
    if d['readiness']['presentation'] == 'pass' and not research:
        raise ValueError('Presentation pass requires research-backed business evidence')
    if d['readiness']['presentation'] == 'pass' and project_kind == 'existing' and not d['comparisons']:
        raise ValueError('Presentation pass requires matched comparisons')
    if d['readiness']['presentation'] == 'pass' and project_kind == 'new' and {item['viewport'] for item in captures} != {'1440x900', '390x844'}:
        raise ValueError('First website presentation requires desktop and mobile captures')
    if d['readiness']['presentation'] == 'pass' and not d['preview_url']:
        raise ValueError('Presentation pass requires preview URL')
    for c in d['comparisons']:
        if not all(c.get(k) for k in ('title','before','after','viewport','captured_on','before_url','after_url')):
            raise ValueError('Comparison provenance missing')
        url(c['before_url']); url(c['after_url'])


def render(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    d = json.loads(source.read_text()); validate(d)
    output.mkdir(parents=True, exist_ok=True)
    template = (ROOT/'templates/sales-presentation.html').read_text()
    assets = {}
    def asset(name, expected=None):
        p = (source.parent/name).resolve()
        if not p.is_relative_to(source.parent) or p.suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):
            raise ValueError('Invalid screenshot path')
        data = p.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if expected and digest != expected:
            raise ValueError('Screenshot does not match recorded digest')
        dest = f'capture-{digest[:20]}{p.suffix.lower()}'
        assets[dest] = digest
        target = output/dest
        if not target.exists() or target.read_bytes() != data:
            target.write_bytes(data)
        return dest
    def write(name, content):
        p = output/name
        if not p.exists() or p.read_text() != content:
            p.write_text(content)
    def page(title, body):
        return re.sub(r'\{\{(TITLE|BODY)\}\}', lambda m: E(title) if m[1]=='TITLE' else body, template)
    def bullets(items):
        return '<ul>'+''.join(f'<li>{E(x)}</li>' for x in items)+'</ul>'
    def link(value, label):
        return f'<a href="{E(url(value))}">{E(label)}</a>' if value else 'Unavailable'
    name = d['business']; title = f'{name} | Website opportunity'
    strengths = bullets(d['strengths']); approvals = bullets(d['approvals'])
    readiness = ''.join(f'<div class="badge"><strong>{E(x.title())}</strong><br>{E(d["readiness"][x].upper())}</div>' for x in STAGES)
    cards = ''.join(f'<article><small>{E(i["category"])} • {E(i["status"])}</small><h3>{E(i["change"])}</h3><p>{E(i["benefit"])}</p><details><summary>Evidence and remaining verification</summary><p>{E(i["finding"])}</p><p>{E(i["evidence"])}</p><p>{E(i["verification"])}</p></details></article>' for i in d['improvements'])
    comparisons = ''.join(f'<article><h3>{E(c["title"])}</h3><p>{E(c["viewport"])} • {E(c["captured_on"])}</p><div class="compare"><figure><img src="{asset(c["before"])}" alt="Original {E(c["title"])}"><figcaption>{link(c["before_url"],"Original")}</figcaption></figure><figure><img src="{asset(c["after"])}" alt="Redesigned {E(c["title"])}"><figcaption>{link(c["after_url"],"Redesign")}</figcaption></figure></div><label>Reveal redesign <input type="range" min="0" max="100" value="50" oninput="this.closest(\'article\').querySelector(\'.overlay\').style.setProperty(\'--reveal\',this.value+\'%\')"></label><div class="overlay"><img src="{asset(c["before"])}" alt="Original"><img src="{asset(c["after"])}" alt="Redesign"></div></article>' for c in d['comparisons']) or '<p>Matched screenshots are not yet available. No visual comparison is asserted.</p>'
    perf = bullets(d['performance']) or ''
    if d.get('project_kind') == 'new':
        captures = ''.join(f'<figure><img src="{asset(item["file"], item["sha256"])}" alt="Website preview at {E(item["viewport"])}">'
                           f'<figcaption>{E(item["viewport"])}</figcaption></figure>' for item in d.get('captures', []))
        comparisons = captures or '<p>Approved desktop and mobile captures are pending.</p>'
    heading = f'<header><small>PRIVATE • UNOFFICIAL • DRAFT</small><h1>{E(name)}</h1><p>Preserve what works. Improve what helps customers.</p><p>Reviewed {E(d["reviewed_on"])} • Release {E(d["release"])}</p><nav>{link(d["original_url"],"Existing site")} · {link(d["preview_url"],"Protected concept")} · <a href="proposal.html">Draft proposal</a></nav></header>'
    visual_title = 'Desktop and mobile preview' if d.get('project_kind') == 'new' else 'Before and after'
    body = heading+f'<section><h2>Sales readiness</h2><div class="grid">{readiness}</div></section><section><h2>What already works</h2>{strengths}</section><section><h2>Business improvements</h2><div class="grid">{cards}</div></section><section><h2>{visual_title}</h2>{comparisons}</section><section><h2>Performance evidence</h2>{perf}</section>'
    research = d.get('business_evidence', [])
    # Only the two owner-approved survey sources, and only when selected for an implemented improvement.
    approved_surveys = {
        'https://www.dreamhost.com/blog/dreamhost-2026-local-business-trust-index/': ('66%', 'Surveyed consumers said a website would make them more likely to hire a contractor or home service provider.', 'DreamHost 2026 Local Business Trust Index'),
        'https://www.brightlocal.com/research/local-consumer-review-survey/': ('54%', 'Surveyed consumers said visiting the business website was a likely next step after positive reviews.', 'BrightLocal 2026 Local Consumer Review Survey'),
    }
    stats = []
    seen = set()
    for item in research:
        source_url = item['source_url'].rstrip('/') + '/'
        if source_url in approved_surveys and source_url not in seen and item['year'] == '2026':
            number, finding, label = approved_surveys[source_url]
            if number not in item['finding']:
                continue
            seen.add(source_url)
            stats.append(f'<article><h3>{E(number)}</h3><p>{E(finding)}</p><p>{E(item["application"])}</p><small>{link(source_url,label)} • survey, not a measured result for this business.</small></article>')
    if stats:
        body += '<section><h2>Why a website matters</h2><div class="grid">'+''.join(stats)+'</div></section>'
    body += f'<section><h2>What we would confirm together</h2>{approvals}<p>Next step: a short conversation with {E(d["contact"])}. No commitment required.</p></section>'
    write('index.html',page(title,body))
    price=d['pricing']; money=lambda x: 'To be agreed' if x is None else f'${float(x):,.2f} (proposed)'
    package_scope = ''
    if d.get('package'):
        scope = commercial_packages.specification(d['package'])
        package_scope = f'<p>{E(scope["name"])} includes up to {scope["max_pages"]} substantive page(s), {scope["revision_rounds"]} revision rounds and {scope["support_days"]} days of agreed-scope defect correction.</p>'
    proposal=f'<header><small>PRIVATE DRAFT • NOT A CONTRACT</small><h1>{E(name)}</h1><p>Website improvement proposal</p></header><section><h2>Scope</h2><p>{E(price["scope"])}</p>{bullets([i["change"] for i in d["improvements"]])}<h2>Investment</h2><p>{money(price["investment"])}; monthly care: {money(price["monthly"])}</p><p>{E(price["care"])}</p><h2>Launch and ownership</h2><p>Agree scope, payment milestones and revisions before work. Confirm content and rights, preserve domain ownership and business email, verify form delivery and redirect plan, obtain release approval. Third-party fees, new work and guaranteed results excluded unless specifically agreed.</p>{approvals}<p>Next: discuss and approve a written scope. No binding terms yet.</p></section>'
    write('proposal.html',page('Draft proposal',proposal.replace('<h2>Investment</h2>', package_scope + '<h2>Investment</h2>', 1)))
    matrix='\n'.join(f'- {i["category"]}: {i["finding"]} → {i["change"]} → {i["benefit"]}. Evidence ({i["status"]}): {i["evidence"]}. Verify: {i["verification"]}.' for i in d['improvements'])
    research_report='\n\n'.join(f'### {i["change"]}\n\n- Research: {i["finding"]}\n- Application: {i["application"]}\n- Source: [{i["source_title"]}]({i["source_url"]}), {i["year"]}. {i["population"]}\n- Limitation: {i["limitation"]}' for i in research) or 'Relevant empirical research not yet verified.'
    write('report.md',f'# {name} — private transformation report\n\nDate: {d["reviewed_on"]}; release: {d["release"]}\n\n## Existing strengths\n'+ '\n'.join('- '+x for x in d['strengths'])+'\n\n## Improvement matrix\n'+matrix+'\n\n## Why these changes can help win customers\n\nPublished research, not measured customer outcomes or guaranteed gains.\n\n'+research_report+'\n\n## Readiness\n'+json.dumps(d['readiness'],indent=2)+'\n\n## Performance\n'+'\n'.join('- '+x for x in d['performance'])+'\n\n## Before launch\n'+'\n'.join('- '+x for x in d['approvals'])+'\n')
    top = [i['change'] for i in d['improvements'] if i['status'] in ('observed','measured')][:3]
    write('outreach-meeting-video.md',f'# {name} — drafts only\n\n## Email\nHi, I’m {d["contact"]}. I’ve been looking at your website and appreciate what you already have. I put together a private concept with a few practical improvements: '+ '; '.join(top)+'. Would you be open to a 15-minute look? No obligation.\n\n## Text / phone / in person\nHi, I’m '+d['contact']+'. Is there a good time to show you a private website concept that preserves your brand and improves the customer experience?\n\n## Follow-up 1\nJust checking whether a short walkthrough would be helpful. Happy to work around your schedule.\n\n## Follow-up 2\nI’ll leave it here for now. If you ever want to revisit the website, I’d be glad to help.\n\n## 15-minute meeting\n0–3: ask how leads arrive, valuable jobs, current issues. 3–8: show strengths and top three documented changes. 8–11: show mobile and offline estimate; discuss relevant published customer-behavior evidence and its applicability. 11–13: discuss proposed scope and care. 13–15: ask what matters, agree a next step.\n\n## Objections\nCurrent site works: preserve strengths. Existing provider: collaborate or leave unchanged. Branding: retain it. Rankings: plan redirects and monitor, no guarantee. Email: preserve mail records. Price: agree scope and options. Hosting: explain care and ownership. Leads: measure after launch; no guarantee.\n\n## Video fallback (not a recording)\n0–10s: existing homepage and strengths. 10–30s: matched navigation and service improvements. 30–45s: mobile and credibility. 45–65s: offline estimate qualification; do not submit. 65–80s: invitation to discuss. Narrate actual evidence; omit inaccessible shots and capture only authorized previews.\n')
    files=['index.html','proposal.html','report.md','outreach-meeting-video.md']
    write('manifest.json',json.dumps({'input_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'outputs':{x:hashlib.sha256((output/x).read_bytes()).hexdigest() for x in files},'screenshots':assets,'private':True},indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('output'); a=p.parse_args(); render(a.source,a.output)

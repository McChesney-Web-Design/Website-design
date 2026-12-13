#!/usr/bin/env python3
"""Offline, selective, rights-gated reuse. No network, paid services or runtime dependencies."""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

try:
    from . import project_workflow as project
except ImportError:
    import project_workflow as project

ROOT = project.ROOT
PUBLIC = ROOT / 'components/catalog.json'
STATES = {'candidate', 'approved', 'verified', 'deprecated', 'rejected'}
USABLE = {'approved', 'verified'}
MAX_BYTES = 2 * 1024 * 1024
SAFE_ID = re.compile(r'^[a-z0-9][a-z0-9-]*$')
VERSION = re.compile(r'^\d+\.\d+\.\d+$')
PRIVATE_FIELDS = {'client', 'client_name', 'client_id', 'project_id', 'credentials', 'personal_data', 'private_evidence'}
DEMO_CONTACT = re.compile(
    r'Demo only · hello@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.example(?![a-z0-9._%+@-])',
    re.I,
)
SENSITIVE = re.compile(r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b|\b(?:\+1[ .-]?)?\d{3}[ .-]\d{3}[ .-]\d{4}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk_live_)[A-Za-z0-9_]+', re.I)


def load(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('schema_version') != 1 or not isinstance(data.get('resources'), list):
        raise ValueError(f'Invalid catalog: {path}')
    return data


def asset_path(root, rel):
    p = project.within(root.resolve(), rel)
    if any(x.startswith('.') or x.lower() in {'clients', 'prospects', 'credentials', 'private'} for x in Path(rel).parts):
        raise ValueError(f'Prohibited resource location: {rel}')
    return p


def validate_entry(entry, root, check_files=True):
    if not isinstance(entry, dict):
        raise ValueError('Resource must be an object')
    for k in ('id', 'version', 'name', 'type', 'description', 'source', 'license', 'rights_evidence',
              'accessibility', 'performance', 'limitations', 'recommended', 'avoid'):
        if not isinstance(entry.get(k), str) or not entry[k].strip():
            raise ValueError(f'Missing resource metadata: {k}')
    if not SAFE_ID.fullmatch(entry['id']) or not VERSION.fullmatch(entry['version']):
        raise ValueError('Invalid id or semantic version')
    if entry.get('status') not in STATES:
        raise ValueError('Invalid status')
    for k in ('industries', 'tags', 'compatibility', 'dependencies', 'configuration', 'validation'):
        if not isinstance(entry.get(k), list) or any(not isinstance(x, str) or not x.strip() for x in entry[k]):
            raise ValueError(f'Invalid {k}')
    if not entry['tags'] or not entry['industries'] or not entry['compatibility']:
        raise ValueError('Tags, industries and compatibility required')
    if entry.get('commercial_use') is not True or entry.get('redistribution') is not True or entry.get('sanitized') is not True:
        raise ValueError('Commercial use, client vendoring rights and manual sanitization must be confirmed')
    if PRIVATE_FIELDS.intersection(entry) or SENSITIVE.search(json.dumps(entry)):
        raise ValueError('Potential private information in metadata')
    if entry['status'] == 'verified' and not entry['validation']:
        raise ValueError('Verified requires concrete validation evidence')
    if not isinstance(entry.get('files'), list) or not entry['files']:
        raise ValueError('Resource requires files')
    paths = set()
    for file in entry['files']:
        rel, checksum = file['path'], file['sha256']
        p = asset_path(root, rel)
        if rel in paths or not re.fullmatch(r'[a-f0-9]{64}', checksum):
            raise ValueError('Duplicate path or invalid hash')
        paths.add(rel)
        if check_files:
            if not p.is_file() or p.stat().st_size > MAX_BYTES or project.hash_file(p) != checksum:
                raise ValueError(f'Missing, oversized or changed file: {rel}')
            suffix = p.suffix.lower()
            if suffix in {'.html', '.js', '.css', '.json', '.md', '.py', '.svg', '.txt'}:
                content = p.read_text(encoding='utf-8')
                if suffix == '.js':
                    # An explicitly labeled generic mailbox on the RFC 2606 .example TLD is demo copy.
                    content = DEMO_CONTACT.sub('Demo only', content)
                if SENSITIVE.search(content):
                    raise ValueError(f'Potential private information: {rel}')
    if entry.get('preview'):
        preview = asset_path(root, entry['preview'])
        if check_files and not preview.is_file():
            raise ValueError('Broken preview path')


def validate(path, check_files=True):
    data = load(path)
    seen, hashes = set(), {}
    for entry in data['resources']:
        validate_entry(entry, collection_root(path), check_files)
        key = (entry['id'], entry['version'])
        if key in seen:
            raise ValueError(f'Duplicate resource version: {key}')
        seen.add(key)
        for file in entry['files']:
            old = hashes.setdefault(file['sha256'], file['path'])
            if old != file['path']:
                raise ValueError(f'Exact duplicate content: {old} and {file["path"]}')
    return data


def collection_root(path):
    return ROOT if path.resolve() == PUBLIC.resolve() else path.parent.resolve()


def catalogs(private=None):
    paths = [PUBLIC]
    warning = None
    location = private or os.environ.get('AGENCY_RESOURCE_LIBRARY')
    if location:
        p = Path(location).expanduser().resolve() / 'catalog.json'
        if p.is_file():
            paths.append(p)
        else:
            warning = 'Private catalog unavailable; public collection only. Record this limitation; do not scan client repos.'
    else:
        warning = 'Private catalog not configured; public collection only.'
    return paths, warning


def search(paths, query, industry='', compatibility='', limit=5):
    words = set(re.findall(r'[a-z0-9]+', query.casefold()))
    if not words or not 1 <= limit <= 10:
        raise ValueError('Supply a feature query and limit 1–10')
    matches = []
    for path in paths:
        for e in load(path)['resources']:
            if e['status'] not in USABLE or (compatibility and compatibility not in e['compatibility']):
                continue
            if industry and 'general' not in e['industries'] and not any(x in industry.casefold() for x in e['industries']):
                continue
            terms = set(re.findall(r'[a-z0-9]+', ' '.join([e['id'], e['name'], *e['tags']]).casefold()))
            score = len(words & terms)
            if score:
                validate_entry(e, collection_root(path), check_files=False)
                matches.append((score, e, 'public' if path.resolve() == PUBLIC.resolve() else 'private'))
    matches.sort(key=lambda x: (-x[0], x[1]['status'] != 'verified', x[1]['id'], tuple(-int(v) for v in x[1]['version'].split('.'))))
    return [{k: e[k] for k in ('id', 'version', 'name', 'status', 'description', 'compatibility', 'limitations')} | {'collection': c} for _, e, c in matches[:limit]]


def vendor(paths, rid, version, workspace, destination, compatibility):
    workspace = project.private_workspace(workspace)
    matches = [(p, e) for p in paths for e in load(p)['resources'] if (e['id'], e['version']) == (rid, version)]
    if len(matches) != 1:
        raise ValueError('Resource version missing or ambiguous')
    path, entry = matches[0]
    if entry['status'] not in USABLE or compatibility not in entry['compatibility']:
        raise ValueError('Resource not approved or incompatible')
    root = collection_root(path)
    validate_entry(entry, root)
    state = project.read(workspace)
    dest = project.within(workspace, destination)
    bundle = project.within(workspace, (dest / rid / version).relative_to(workspace).as_posix())
    transfers = []
    for file in entry['files']:
        target = project.within(workspace, (bundle / file['path']).relative_to(workspace).as_posix())
        if target.exists() and (not target.is_file() or project.hash_file(target) != file['sha256']):
            raise ValueError(f'Refusing to overwrite changed client file: {target}')
        transfers.append((asset_path(root, file['path']), target, file['sha256']))
    for src, target, _ in transfers:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_bytes(src.read_bytes())
    row = {'id': rid, 'version': version, 'decision': 'reuse', 'collection': 'public' if path.resolve() == PUBLIC.resolve() else 'private', 'license': entry['license'], 'rights_evidence': entry['rights_evidence'], 'files': [{'path': target.relative_to(workspace).as_posix(), 'sha256': sha} for _, target, sha in transfers]}
    reuse = state.setdefault('resource_reuse', {'review': {}, 'selected': []})
    if not any((x['id'], x['version']) == (rid, version) for x in reuse['selected']):
        reuse['selected'].append(row)
    project.save(workspace, state)
    return row


def register(path, entry):
    if path.resolve() == PUBLIC.resolve():
        raise ValueError('Public catalog changes require reviewed toolkit patches')
    if entry.get('status') != 'candidate':
        raise ValueError('Register only candidates; approval/verification is a reviewed catalog change')
    data = validate(path)
    validate_entry(entry, collection_root(path))
    for old in data['resources'] + load(PUBLIC)['resources']:
        if (old['id'], old['version']) == (entry['id'], entry['version']) or {x['sha256'] for x in old['files']} & {x['sha256'] for x in entry['files']}:
            raise ValueError('Duplicate candidate id/version or content')
    data['resources'].append(entry)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def review(workspace, data):
    workspace = project.private_workspace(workspace)
    state = project.read(workspace)
    reuse = state.setdefault('resource_reuse', {'review': {}, 'selected': []})
    if not isinstance(data, dict) or data.get('access') not in {'both', 'private-unavailable'} or not isinstance(data.get('features'), list):
        raise ValueError('Review needs feature decisions and actual catalog access')
    if not data['features'] and not data.get('reason'):
        raise ValueError('Empty review needs explicit reason')
    selected = {(x['id'], x['version']) for x in reuse['selected']}
    for feature in data['features']:
        if not all(isinstance(feature.get(k), str) and feature[k].strip() for k in ('feature', 'query', 'reason')) or feature.get('decision') not in {'reuse', 'adapt', 'create', 'not-needed'}:
            raise ValueError('Feature requires search query, decision and reason')
        if feature['decision'] in {'reuse', 'adapt'} and (feature.get('resource_id'), feature.get('version')) not in selected:
            raise ValueError('Vendor approved version before recording reuse/adaptation')
    reuse['review'] = data
    project.save(workspace, state)
    return reuse


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private', help='Authorized local checkout of private library')
    sub = p.add_subparsers(dest='action', required=True)
    s = sub.add_parser('search'); s.add_argument('query'); s.add_argument('--industry', default=''); s.add_argument('--compatibility', default=''); s.add_argument('--limit', type=int, default=5)
    sub.add_parser('validate')
    v = sub.add_parser('vendor'); v.add_argument('id'); v.add_argument('version'); v.add_argument('--workspace', type=Path, required=True); v.add_argument('--destination', default='vendor/agency'); v.add_argument('--compatibility', required=True)
    r = sub.add_parser('register'); r.add_argument('metadata', type=Path)
    q = sub.add_parser('review'); q.add_argument('--workspace', type=Path, required=True); q.add_argument('--input', required=True)
    report = sub.add_parser('report'); report.add_argument('--workspace', type=Path, required=True)
    a = p.parse_args(); paths, warning = catalogs(a.private)
    try:
        result = {'warning': warning}
        if a.action == 'search': result['matches'] = search(paths, a.query, a.industry, a.compatibility, a.limit)
        elif a.action == 'validate': result['validated'] = {str(x): len(validate(x)['resources']) for x in paths}
        elif a.action == 'vendor': result['selected'] = vendor(paths, a.id, a.version, a.workspace, a.destination, a.compatibility)
        elif a.action == 'register':
            if len(paths) != 2: raise ValueError('Private library unavailable')
            register(paths[1], json.loads(a.metadata.read_text())); result['registered'] = True
        elif a.action == 'review':
            result['review'] = review(a.workspace, json.loads(project.within(project.private_workspace(a.workspace), a.input).read_text()))['review']
        else:
            reuse = project.read(project.private_workspace(a.workspace)).get('resource_reuse', {})
            result['review'] = reuse.get('review', {}); result['selected'] = reuse.get('selected', []); result['resources_reused'] = len(result['selected'])
            result['new_features'] = sum(x['decision'] == 'create' for x in result['review'].get('features', []))
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        p.exit(1, f'Resource operation failed: {exc}\n')


if __name__ == '__main__':
    main()

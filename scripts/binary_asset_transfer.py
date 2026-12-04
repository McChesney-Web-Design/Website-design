#!/usr/bin/env python3
"""Prepare or verify an exact binary transfer without network or credentials."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import textwrap


def fingerprint(data):
    return {
        'bytes': len(data),
        'md5': hashlib.md5(data).hexdigest(),
        'sha256': hashlib.sha256(data).hexdigest(),
        'git_blob_sha': hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest(),
    }


def encode(data):
    return '\n'.join(textwrap.wrap(base64.b64encode(data).decode('ascii'), 128)) + '\n'


def decode(text):
    compact = ''.join(text.split())
    data = base64.b64decode(compact, validate=True)
    if base64.b64encode(data).decode('ascii') != compact:
        raise ValueError('Noncanonical Base64')
    return data


def verify(data, expected):
    actual = fingerprint(data)
    if actual != expected:
        raise ValueError('Binary fingerprint mismatch')
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('source', type=Path)
    p.add_argument('encoded', type=Path)
    p.add_argument('manifest', type=Path)
    v = sub.add_parser('verify')
    v.add_argument('encoded', type=Path)
    v.add_argument('manifest', type=Path)
    args = parser.parse_args()
    if args.command == 'prepare':
        paths = [args.source.resolve(), args.encoded.resolve(), args.manifest.resolve()]
        if len(set(paths)) != 3 or args.encoded.exists() or args.manifest.exists():
            parser.error('Use distinct, new output paths; never overwrite an original')
        data = args.source.read_bytes()
        manifest = fingerprint(data)
        args.encoded.write_text(encode(data), encoding='ascii')
        args.manifest.write_text(json.dumps(manifest, indent=2) + '\n', encoding='ascii')
    else:
        manifest = verify(decode(args.encoded.read_text(encoding='ascii')), json.loads(args.manifest.read_text(encoding='ascii')))
    print(json.dumps(manifest, sort_keys=True))


if __name__ == '__main__':
    main()

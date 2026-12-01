import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

SPEC = importlib.util.spec_from_file_location('check_private_demo', Path(__file__).resolve().parents[1] / 'scripts/check_private_demo.py')
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

BASE = '''<!doctype html><html lang="en"><head><title>Demo</title><meta name="description" content="A concept"><meta name="robots" content="noindex,nofollow"><meta name="viewport" content="width=device-width"></head><body><p>Private redesign concept</p><main id="main"><h1>A demo</h1>{body}</main></body></html>'''


class PrivateDemoTests(unittest.TestCase):
    def test_passes_local_demo(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            (p/'index.html').write_text(BASE.format(body='<a href="#main">Main</a><a href="tel:+17045550123">Call</a><a href="https://example.org/">Evidence</a><label for="topic">Topic</label><select id="topic"><option>Example</option></select>'))
            result = mod.check(p)
            self.assertEqual(result['status'],'pass')
            self.assertEqual(result['counts']['telephone_links'],1)
            self.assertEqual(result['external_links_not_checked'],['https://example.org/'])

    def test_reports_privacy_and_integrity_issues(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            (p/'index.html').write_text(BASE.format(body='<form action="https://example.com"><input name="email"></form><img src="missing.png"><script src="https://example.com/track.js"></script><a href="#not-there">Missing</a>').replace('noindex,nofollow','index'))
            result = mod.check(p)
            self.assertEqual(result['status'],'fail')
            messages=' '.join(x['issue'] for x in result['issues'])
            for expected in ['noindex','form','Free-text','Unlabeled','missing alt','Missing local reference','External resource','Missing target fragment']:
                self.assertIn(expected,messages)

    def test_reports_external_css_and_duplicate_titles(self):
        with TemporaryDirectory() as d:
            p=Path(d)
            (p/'index.html').write_text(BASE.format(body='<a href="other.html">Other</a>'))
            (p/'other.html').write_text(BASE.format(body='<a href="../outside.html">Outside</a>'))
            (p/'site.css').write_text('body {background:url(https://example.com/photo.png)}')
            (p/'form.js').write_text('fetch("/anything")')
            messages=' '.join(x['issue'] for x in mod.check(p)['issues'])
            for expected in ['Duplicate title','escapes demo root','External resource','Network/storage']:
                self.assertIn(expected,messages)

if __name__=='__main__':
    unittest.main()

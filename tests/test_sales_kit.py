import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('sales_kit',ROOT/'scripts/sales_kit.py')
kit=importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)

class SalesKitTest(unittest.TestCase):
    def fixture(self):
        d=json.loads((ROOT/'templates/sales-evidence.json').read_text())
        d['business']='Fictional <garden> service'
        d['improvements']=[dict(category='Navigation',finding='Broken fictional route',change='Corrected route',benefit='Easier discovery',evidence='Fixture only',status='observed',verification='Not real customer data')]
        d['business_evidence']=[dict(change='Corrected route',source_title='Fictional survey',source_url='https://example.com/research',year='2026',population='Synthetic fixture',finding='Fixture finding',application='Clearer routes for fictional customers',limitation='Not empirical evidence; test only')]
        return d

    def test_render_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); source=p/'evidence.json'; source.write_text(json.dumps(self.fixture())); out=p/'out'
            kit.render(source,out); original=(out/'manifest.json').read_bytes(); stamp=(out/'index.html').stat().st_mtime_ns
            kit.render(source,out); self.assertEqual(original,(out/'manifest.json').read_bytes()); self.assertEqual(stamp,(out/'index.html').stat().st_mtime_ns)
            page=(out/'index.html').read_text(); self.assertIn('&lt;garden&gt;',page); self.assertIn('Matched screenshots are not yet available',page)
            self.assertIn('noindex',page); self.assertTrue((out/'proposal.html').exists())
            self.assertNotIn('Why these changes can help win customers',page); self.assertNotIn('https://example.com/research',page)
            self.assertNotIn('Fixture finding',page); self.assertNotIn('Fixture finding',(out/'proposal.html').read_text())
            self.assertIn('https://example.com/research',(out/'report.md').read_text())
            self.assertIn('Fixture finding',(out/'report.md').read_text()); self.assertNotIn('return calculator',page.lower())

    def test_invalid_claim_and_privacy(self):
        d=self.fixture(); d['readiness']['presentation']='pass'
        with self.assertRaises(ValueError): kit.validate(d)
        d=self.fixture(); d['improvements'][0]['evidence']=''
        with self.assertRaises(ValueError): kit.validate(d)
        d=self.fixture(); d['preview_url']='javascript:alert(1)'
        with self.assertRaises(ValueError): kit.validate(d)

    def test_research_must_match_and_be_attributed(self):
        for field, value in [('change','Different feature'),('source_url',''),('limitation',''),('population','')]:
            d=self.fixture(); d['business_evidence'][0][field]=value
            with self.assertRaises(ValueError): kit.validate(d)
        d=self.fixture(); d['business_evidence']=[]; d['roi']=True
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); source=p/'evidence.json'; source.write_text(json.dumps(d)); kit.render(source,p/'out')
            page=(p/'out/index.html').read_text(); self.assertNotIn('Relevant empirical research is not yet verified',page); self.assertIn('Relevant empirical research not yet verified',(p/'out/report.md').read_text()); self.assertNotIn('return calculator',page.lower())

    def test_approved_outreach_statistics_only(self):
        d=self.fixture()
        d['business_evidence'][0].update(source_url='https://www.dreamhost.com/blog/dreamhost-2026-local-business-trust-index/',source_title='DreamHost 2026',finding='66% reported increased hiring likelihood',population='US consumer survey',limitation='Stated intent, not measured client results')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); source=p/'evidence.json'; source.write_text(json.dumps(d)); kit.render(source,p/'out')
            page=(p/'out/index.html').read_text()
            self.assertIn('Why a website matters',page); self.assertIn('66%',page)
            self.assertIn('DreamHost 2026 Local Business Trust Index',page)
            self.assertNotIn('54%',page)

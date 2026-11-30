import importlib.util
import json
import subprocess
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
        return d

    def test_render_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); source=p/'evidence.json'; source.write_text(json.dumps(self.fixture())); out=p/'out'
            kit.render(source,out); original=(out/'manifest.json').read_bytes(); stamp=(out/'index.html').stat().st_mtime_ns
            kit.render(source,out); self.assertEqual(original,(out/'manifest.json').read_bytes()); self.assertEqual(stamp,(out/'index.html').stat().st_mtime_ns)
            page=(out/'index.html').read_text(); self.assertIn('&lt;garden&gt;',page); self.assertIn('Matched screenshots are not yet available',page)
            self.assertIn('noindex',page); self.assertTrue((out/'proposal.html').exists())

    def test_invalid_claim_and_privacy(self):
        d=self.fixture(); d['readiness']['presentation']='pass'
        with self.assertRaises(ValueError): kit.validate(d)
        d=self.fixture(); d['improvements'][0]['evidence']=''
        with self.assertRaises(ValueError): kit.validate(d)
        d=self.fixture(); d['preview_url']='javascript:alert(1)'
        with self.assertRaises(ValueError): kit.validate(d)

    def test_roi(self):
        js=(ROOT/'templates/sales-roi.html').read_text().split('<script>')[1].split('function updateROI')[0]
        result=subprocess.check_output(['node','-e',js+'console.log(JSON.stringify(calculateROI(2000,99,10,20,3000,500)))'],text=True)
        d=json.loads(result); self.assertEqual(d['jobs'],2); self.assertEqual(d['revenue'],6000); self.assertEqual(d['breakEven'],4); self.assertEqual(d['year'],8812)
        self.assertAlmostEqual(d['payback'],2000/901)

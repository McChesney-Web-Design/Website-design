import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts import resource_library as rl, project_workflow as wf


class ReuseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.collection = self.root / 'library'; self.collection.mkdir()
        self.catalog = self.collection / 'catalog.json'
        self.content = self.collection / 'example.html'; self.content.write_text('<h1>Fictional landscape gallery</h1>')
        self.entry = {**copy.deepcopy(rl.load(rl.PUBLIC)['resources'][0]), 'id':'fixture-gallery','version':'1.0.0','name':'Gallery','description':'Fictional example','tags':['gallery'],'industries':['landscaping'],'compatibility':['static-html'],'files':[{'path':'example.html','sha256':wf.hash_file(self.content)}]}
        self.write_catalog([self.entry]); self.workspace = self.root / 'client'; self.workspace.mkdir()
        wf.save(self.workspace, wf.new_state('Fictional','fiction','new','','landscaping','fictional','new',None))

    def write_catalog(self, entries):
        self.catalog.write_text(json.dumps({'schema_version':1,'resources':entries}))

    def test_search_vendor_review_independent(self):
        self.assertEqual(rl.search([self.catalog], 'gallery','landscaping','static-html')[0]['id'],'fixture-gallery')
        self.assertEqual(rl.search([self.catalog], 'unavailable','landscaping'),[])
        self.assertEqual(rl.search([self.catalog], 'gallery','landscaping','react'),[])
        row = rl.vendor([self.catalog],'fixture-gallery','1.0.0',self.workspace,'vendor','static-html')
        rl.vendor([self.catalog],'fixture-gallery','1.0.0',self.workspace,'vendor','static-html')
        review={'access':'both','features':[{'feature':'gallery','query':'gallery','decision':'adapt','reason':'Local brand fit','resource_id':'fixture-gallery','version':'1.0.0'}]}
        rl.review(self.workspace,review)
        self.assertEqual(len(wf.read(self.workspace)['resource_reuse']['selected']),1)
        self.content.unlink()
        self.assertEqual(wf.hash_file(self.workspace/row['files'][0]['path']),row['files'][0]['sha256'])

    def test_duplicate_and_rights(self):
        candidate=copy.deepcopy(self.entry);candidate.update(id='duplicate',status='candidate')
        with self.assertRaisesRegex(ValueError,'Duplicate'):rl.register(self.catalog,candidate)
        candidate['commercial_use']=False
        with self.assertRaisesRegex(ValueError,'Commercial'):rl.validate_entry(candidate,self.collection)

    def test_privacy_and_integrity(self):
        leaked=copy.deepcopy(self.entry);leaked['client_name']='A private client'
        with self.assertRaisesRegex(ValueError,'private'):rl.validate_entry(leaked,self.collection)
        self.content.write_text('Contact client@example.com');leaked=copy.deepcopy(self.entry);leaked['files'][0]['sha256']=wf.hash_file(self.content)
        with self.assertRaisesRegex(ValueError,'private'):rl.validate_entry(leaked,self.collection)
        with self.assertRaisesRegex(ValueError,'changed'):rl.validate_entry(self.entry,self.collection)

    def test_candidate_deprecated_and_no_access(self):
        self.entry['status']='candidate';self.write_catalog([self.entry])
        self.assertEqual(rl.search([self.catalog],'gallery'),[])
        with self.assertRaises(ValueError):rl.vendor([self.catalog],'fixture-gallery','1.0.0',self.workspace,'vendor','static-html')
        self.entry['status']='deprecated';self.write_catalog([self.entry]);self.assertEqual(rl.search([self.catalog],'gallery'),[])
        paths,warning=rl.catalogs(self.root/'missing');self.assertEqual(paths,[rl.PUBLIC]);self.assertIn('unavailable',warning)

    def test_nonduplicate_candidate_registration_and_review(self):
        self.write_catalog([]);candidate=copy.deepcopy(self.entry);candidate['status']='candidate';rl.register(self.catalog,candidate)
        self.assertEqual(rl.load(self.catalog)['resources'][0]['status'],'candidate')
        self.assertEqual(rl.search([self.catalog],'gallery'),[])
        with self.assertRaises(ValueError):rl.review(self.workspace,{'access':'both','features':[]})
        review={'access':'private-unavailable','features':[{'feature':'new','query':'unavailable','decision':'create','reason':'No match'}]};rl.review(self.workspace,review)
        self.assertEqual(wf.read(self.workspace)['resource_reuse']['review'],review)

    def test_public_catalog_valid(self):
        self.assertTrue(rl.validate(rl.PUBLIC)['resources'])

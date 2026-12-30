"""Canonical title-folder integrity without archive duplication."""
import importlib.util, json, os, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('delivery',ROOT/'scripts/package_delivery.py')
delivery=importlib.util.module_from_spec(spec);spec.loader.exec_module(delivery)

class StableDelivery(unittest.TestCase):
 def setUp(self):
  self.work=tempfile.TemporaryDirectory(dir=os.environ.get('SKILL_TEST_TMP'))
  self.project=Path(self.work.name);self.title=self.project/'Clube de Autores'/'Example Book'
  (self.title/'Images').mkdir(parents=True)
  self.source=self.title/'book.json'
  self.source.write_text(json.dumps({'metadata':{'title':'Example Book','language':'pt-BR'}}),encoding='utf8')
  self.product=self.title/'Example-Book.pdf';self.product.write_bytes(b'%PDF fixture original')
  self.data={'schema_version':1,'identity':{'platform':'Clube de Autores','language':'pt-BR','title':'Example Book','author':'Example Author','edition':'1'},'print':{},'covers':{},'template':{},'sources':{'semantic_master':'book.json','required_assets':[]},'approval':{'submission_ready':False,'RTP_READY':False,'physical_proof_reviewed':False},'products':[{'path':'Example-Book.pdf','canonical_path':'Example-Book.pdf','role':'reading_pdf'}],'files':{}}
  self.refresh()
 def tearDown(self):self.work.cleanup()
 def refresh(self):
  self.data['files']={p.relative_to(self.title).as_posix():{'bytes':p.stat().st_size,'sha256':delivery.digest(p)} for p in self.title.rglob('*') if p.is_file() and p.name!='MASTER.json'}
  (self.title/'MASTER.json').write_text(json.dumps(self.data),encoding='utf8')
 def test_repeated_correction_keeps_one_canonical_file_and_no_zip(self):
  for i in range(3):
   self.product.write_bytes(b'%PDF revised '+bytes([i]));self.refresh()
   self.assertEqual(delivery.validate(self.title)[1]['Example-Book.pdf']['sha256'],delivery.digest(self.product))
  report=delivery.deliver(self.title)
  self.assertTrue(report.is_file())
  self.assertEqual(list(self.title.glob('*.pdf')),[self.product])
  self.assertFalse(list(self.project.rglob('*.zip')))
 def test_extra_language_route_is_rejected(self):
  moved=self.project/'Clube de Autores'/'PT-BR'/'Example Book'
  moved.parent.mkdir(parents=True);self.title.rename(moved)
  with self.assertRaisesRegex(ValueError,'directly under Clube de Autores'):
   delivery.validate(moved)
 def test_image_folder_is_required(self):
  (self.title/'Images').rmdir()
  with self.assertRaisesRegex(ValueError,'Images'):
   delivery.validate(self.title)
 def test_semantic_source_and_technical_assets_can_live_in_technical_sibling(self):
  technical=self.title.parent.parent/'Work Files'/'Clube de Autores'/'Technical'/'Example Book'
  assets=technical/'Fontes aprovadas'/'Manuscrito'/'assets'
  assets.mkdir(parents=True)
  source=technical/'Fontes aprovadas'/'Manuscrito'/'book.json'
  source.write_text(json.dumps({'metadata':{'title':'Example Book','language':'pt-BR'}}),encoding='utf8')
  asset=assets/'cover.jpg';asset.write_bytes(b'fixture cover')
  source_rel='../../Work Files/Clube de Autores/Technical/Example Book/Fontes aprovadas/Manuscrito/book.json'
  asset_rel='../../Work Files/Clube de Autores/Technical/Example Book/Fontes aprovadas/Manuscrito/assets/cover.jpg'
  self.data['sources']['semantic_master']=source_rel
  self.data['sources']['required_assets']=[asset_rel]
  self.refresh()
  self.data['files'][source_rel]={'bytes':source.stat().st_size,'sha256':delivery.digest(source)}
  self.data['files'][asset_rel]={'bytes':asset.stat().st_size,'sha256':delivery.digest(asset)}
  (self.title/'MASTER.json').write_text(json.dumps(self.data),encoding='utf8')
  self.assertIn(source_rel,delivery.validate(self.title)[1])
 def test_alternate_product_path_is_rejected(self):
  self.data['products'][0]['canonical_path']='Example-Book.pdf'
  self.data['products'][0]['path']='Example-Book-revisado.pdf';self.refresh()
  with self.assertRaisesRegex(ValueError,'Invalid product reference|canonical_path'):
   delivery.validate(self.title)

if __name__=='__main__':unittest.main()

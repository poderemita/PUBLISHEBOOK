"""Meaningful delivery regressions: stable identities, no snapshot amplification, lock safety."""
import hashlib,importlib.util,json,os,shutil,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT/'scripts'))
spec=importlib.util.spec_from_file_location('delivery',ROOT/'scripts/package_delivery.py');delivery=importlib.util.module_from_spec(spec);spec.loader.exec_module(delivery)
class StableDelivery(unittest.TestCase):
 def setUp(self):
  self.work=tempfile.TemporaryDirectory(dir=os.environ.get('SKILL_TEST_TMP'));self.project=Path(self.work.name)
  from ebook_fixture import create
  self.title,self.source,_,self.data=create(self.project)
  self.product=self.title/'source-art.txt';self.product.write_bytes(b'approved source')
  self.refresh()
 def tearDown(self):self.work.cleanup()
 def refresh(self):
  self.data['files']={p.relative_to(self.title).as_posix():{'bytes':p.stat().st_size,'sha256':delivery.digest(p)} for p in self.title.rglob('*') if p.is_file() and p.name!='MASTER.json'}
  (self.title/'MASTER.json').write_text(json.dumps(self.data),encoding='utf8')
 def test_repeated_correction_replaces_same_archive_without_history(self):
  target=delivery.package(self.title,'example-book.zip')
  for i in range(3):
   self.product.write_bytes(b'%PDF revised '+bytes([i]));self.refresh();self.assertEqual(delivery.package(self.title,'example-book.zip'),target)
  self.assertEqual(list(self.title.parent.glob('*.zip')),[target])
  self.assertFalse((self.project/'Work Files/Previous Versions').exists())
  with zipfile.ZipFile(target) as z:self.assertEqual(z.read('source-art.txt'),self.product.read_bytes())
 def test_alternate_product_path_rejected_in_multiple_formats(self):
  for suffix in ['pdf','docx','png']:
   with self.subTest(suffix=suffix):
    self.data['products'][0].update(path=f'Digital/Example-Book-Revised.{suffix}',canonical_path=f'Digital/Example-Book.{suffix}')
    self.refresh()
    with self.assertRaisesRegex(ValueError,'canonical_path'):delivery.validate(self.title)
 def test_alternate_archive_name_rejected(self):
  with self.assertRaisesRegex(ValueError,'canonical filename'):delivery.package(self.title,'example-book-fixed.zip')
 def test_lock_preserves_archive_and_creates_no_variant(self):
  target=delivery.package(self.title,'example-book.zip');previous=target.read_bytes()
  self.product.write_bytes(b'%PDF pending');self.refresh()
  with patch.object(delivery.os,'replace',side_effect=PermissionError('reader lock')):
   with self.assertRaises(PermissionError):delivery.package(self.title,'example-book.zip')
  self.assertEqual(target.read_bytes(),previous);self.assertEqual(list(self.title.parent.glob('*.zip')),[target])
  self.assertEqual(list((self.project/'Work Files').rglob('delivery-*.zip')),[])
 def test_pdf_and_print_products_are_rejected(self):
  p=self.title/'Book.pdf';p.write_bytes(b'%PDF retired')
  self.data['products'].append({'path':'Book.pdf','canonical_path':'Book.pdf','role':'reading_pdf'})
  self.refresh()
  with self.assertRaisesRegex(ValueError,'PDF'):delivery.validate(self.title)
 def test_epub_upload_replica_is_rejected(self):
  replica=self.title/'Images/duplicate.epub';replica.write_bytes((self.title/self.data['delivery_contract']['epub']['canonical_path']).read_bytes())
  rel=replica.relative_to(self.title).as_posix();self.data['products'].append({'path':rel,'canonical_path':rel,'role':'epub_upload_replica'});self.refresh()
  with self.assertRaisesRegex(ValueError,'one canonical EPUB'):delivery.validate(self.title)
 def test_recorded_approval_requires_one_retained_package(self):
  target=delivery.package(self.title,'example-book.zip');original=target.read_bytes()
  self.data['release_history']={'current_approved':{'version':'1','approved_at':'2026-01-01','package_filename':target.name,'package_sha256':hashlib.sha256(original).hexdigest()},'previous_approved':None,'active_candidate':None};self.refresh()
  with self.assertRaisesRegex(ValueError,'recorded approved ZIP'):delivery.package(self.title,'example-book.zip')
  self.assertEqual(target.read_bytes(),original)
  retained=self.project/'Work Files/Previous Versions/approved/example-book.zip';retained.parent.mkdir(parents=True);retained.write_bytes(original)
  delivery.package(self.title,'example-book.zip');self.assertEqual(retained.read_bytes(),original)
  self.assertEqual(len(list((self.project/'Work Files/Previous Versions').rglob('*'))),2)
if __name__=='__main__':unittest.main()

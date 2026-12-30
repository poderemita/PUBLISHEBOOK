import json,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from ebook_fixture import create
import package_delivery as delivery
from docx_conversion_qa import audit
from docx import Document

class EbookContract(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.title,self.source,self.epub,self.data=create(Path(self.temp.name));self.refresh()
    def tearDown(self):self.temp.cleanup()
    def refresh(self):
        self.data['files']={p.relative_to(self.title).as_posix():{'bytes':p.stat().st_size,'sha256':delivery.digest(p)} for p in self.title.rglob('*') if p.is_file() and p.name!='MASTER.json'}
        (self.title/'MASTER.json').write_text(json.dumps(self.data),encoding='utf-8')
    def test_complete_candidate_passes(self):delivery.validate(self.title)
    def test_missing_docx_rejected(self):
        self.data['products']=[p for p in self.data['products'] if not p['path'].endswith('.docx')];self.refresh()
        with self.assertRaisesRegex(ValueError,'DOCX'):delivery.validate(self.title)
    def test_missing_canonical_epub_rejected(self):
        self.data['products']=[p for p in self.data['products'] if p['path']!=self.epub.relative_to(self.title).as_posix()];self.refresh()
        with self.assertRaisesRegex(ValueError,'one canonical EPUB'):delivery.validate(self.title)
    def test_author_mismatch_rejected(self):
        b=json.loads(self.source.read_text());b['metadata']['author']='Other';self.source.write_text(json.dumps(b));self.refresh()
        with self.assertRaisesRegex(ValueError,'author'):delivery.validate(self.title)
    def test_edition_mismatch_rejected(self):
        self.data['identity']['edition']='2';self.refresh()
        with self.assertRaisesRegex(ValueError,'edition'):delivery.validate(self.title)
    def test_duplicate_epub_product_rejected(self):
        import shutil
        source=self.epub;target=self.title/'Images/Example-Book-duplicate.epub';shutil.copyfile(source,target)
        rel=target.relative_to(self.title).as_posix();self.data['products'].append({'path':rel,'canonical_path':rel,'role':'epub_upload_replica'});self.refresh()
        with self.assertRaisesRegex(ValueError,'one canonical EPUB'):delivery.validate(self.title)
    def test_wrong_global_cover_rejected(self):
        from PIL import Image
        p=self.title/'Images/cover-Global Distribution.jpg';Image.new('RGB',(320,320)).save(p)
        self.data['covers']['images'][1]['pixels']=[320,320];self.refresh()
        with self.assertRaisesRegex(ValueError,'612x792'):delivery.validate(self.title)
    def test_ready_boolean_without_evidence_rejected(self):
        self.data['approval']['RTP_READY']=True;self.refresh()
        with self.assertRaises(ValueError):delivery.validate(self.title)
    def test_stale_cover_metadata_binding_rejected(self):
        self.data['covers']['editorial_binding']={'metadata_snapshot':{'title':'Different Book'},'renders':{}};self.refresh()
        with self.assertRaisesRegex(ValueError,'Cover editorial metadata'):delivery.validate(self.title)
    def test_stale_report_hash_rejected(self):
        from ebook_delivery_contract import evidence_readiness
        path=Path(self.temp.name)/'report.json';path.write_text('{}')
        self.data['validation_evidence']={'epubcheck':{'path':'report.json','sha256':'0'*64}}
        self.assertEqual(evidence_readiness(self.title,self.data)['bookstore']['gates']['epubcheck'],'REPORT_HASH_MISMATCH')
    def test_stale_artifact_hash_rejected(self):
        from ebook_delivery_contract import evidence_readiness
        path=Path(self.temp.name)/'report.json';path.write_text(json.dumps({'gate':'epubcheck','result':{'status':'PASS'},'status':'PASS','artifacts':{}}))
        self.data['validation_evidence']={'epubcheck':{'path':'report.json','sha256':delivery.digest(path)}}
        self.assertEqual(evidence_readiness(self.title,self.data)['bookstore']['gates']['epubcheck'],'ARTIFACT_HASH_MISMATCH')
    def test_readiness_computes_per_channel_and_accepts_complete_evidence(self):
        from ebook_delivery_contract import evidence_readiness,GATES,sha
        artifacts={p['path']:sha(self.title/p['path']) for p in self.data['products']};artifacts[self.data['sources']['semantic_master']]=sha(self.source)
        self.data['validation_evidence']={}
        for gate in (*GATES,'platform_bookstore','platform_global_distribution'):
            report={'gate':gate,'status':'PASS','result':{'status':'PASS'},'artifacts':artifacts,'reviewer':'Fixture Reviewer','reviewed_at':'2026-10-18','review_notes':'Synthetic test only','ace_report_file':'unused'}
            path=Path(self.temp.name)/(gate+'.json');path.write_text(json.dumps(report),encoding='utf-8');self.data['validation_evidence'][gate]={'path':path.name,'sha256':sha(path)}
        with patch('run_ace.ingest_ace_report',return_value={'status':'PASS'}):
            ready=evidence_readiness(self.title,self.data)
            self.assertTrue(ready['bookstore']['ready']);self.assertFalse(ready['global_distribution']['ready'])
            gate='isbn';path=Path(self.temp.name)/'isbn.json';path.write_text(json.dumps({'gate':gate,'status':'PASS','result':{'status':'PASS'},'artifacts':artifacts}),encoding='utf-8');self.data['validation_evidence'][gate]={'path':path.name,'sha256':sha(path)}
            self.assertFalse(evidence_readiness(self.title,self.data)['global_distribution']['ready'])
            book=json.loads(self.source.read_text());book['metadata']['isbn']='9780306406157';self.source.write_text(json.dumps(book),encoding='utf-8')
            artifacts[self.data['sources']['semantic_master']]=sha(self.source)
            for gate,record in self.data['validation_evidence'].items():
                path=Path(self.temp.name)/record['path'];report=json.loads(path.read_text());report['artifacts']=artifacts;path.write_text(json.dumps(report),encoding='utf-8');record['sha256']=sha(path)
            self.assertTrue(evidence_readiness(self.title,self.data)['global_distribution']['ready'])
    def test_converter_heading4_fails_but_editable_is_review(self):
        path=self.title/'Example-Book.docx';doc=Document(path);doc.add_heading('Too deep',4);doc.save(path)
        self.assertEqual(audit(path,'lulu_conversion')['status'],'FAIL');self.assertEqual(audit(path,'editable')['status'],'REVIEW_REQUIRED')
    def test_legacy_ace_import_requires_unchanged_original_reports(self):
        from run_ace import ingest_ace_report
        report=Path(self.temp.name)/'legacy/ace';report.mkdir(parents=True)
        raw=report/'report.json';raw.write_text(json.dumps({'earl:result':{'earl:outcome':'pass'}}),encoding='utf-8')
        (report.parent/'ace-run.json').write_text(json.dumps({'epub_sha256':delivery.digest(self.epub),'report_hashes':{'report.json':delivery.digest(raw)}}),encoding='utf-8')
        self.assertEqual(ingest_ace_report(report.parent,self.epub)['status'],'PASS')
        raw.write_text(json.dumps({'earl:result':{'earl:outcome':'fail'}}),encoding='utf-8')
        self.assertEqual(ingest_ace_report(report.parent,self.epub)['status'],'UNVERIFIED')
    def test_orchestrator_calls_all_components_and_keeps_pending(self):
        import qa_report as q
        passed={'status':'PASS'}
        with patch.object(q,'validate_epub',return_value=([],[])),patch.object(q,'run_epubcheck',return_value=passed),patch.object(q,'audit_epub',return_value=passed) as acc,patch.object(q,'platform_release_qa',return_value={'summary':passed}) as platform,patch.object(q,'typography',return_value=passed) as typo,patch.object(q,'reading_qa',return_value=passed) as reading,patch.object(q,'docx_qa',return_value=passed),patch.object(q,'converter_qa',return_value=passed),patch.object(q,'editorial_parity',return_value=passed) as parity:
            result=q.build_report(self.source,self.epub,self.title/'Example-Book.docx')
            for mock in (acc,typo,reading,parity):mock.assert_called_once()
            self.assertEqual(platform.call_count,2)
            self.assertEqual(result['overall']['status'],'REVIEW_REQUIRED');self.assertEqual(result['checks']['ace']['status'],'REQUIRED')
if __name__=='__main__':unittest.main()

import json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from reportlab.pdfgen import canvas
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'scripts'))
from platform_profile import resolve_print, validate_channels
from clube_qa import pdf_checks, cover_checks, record, evidence_checks, release_status, epub_ace_check
from common import validate_book_schema
from preflight import preflight
from build_all import build
from build_pdf import split_front_matter, front_matter_requires_recto
from build_epub import contents_spine_index

def book():
    return {'metadata':{'title':'Teste de qualidade','author':'Autor exemplo','language':'pt-BR','edition':'1ª edição'},
            'chapters':[{'id':'c1','title':'Capítulo','blocks':[{'type':'paragraph','text':'Uma ideia central preservada.'}]}],
            'distribution':{'distributor':'clube','print':{'format':'A5','binding':'paperback_flaps'}}}

class ClubeChecks(unittest.TestCase):
    def test_frontmatter_author_bio_precedes_contents(self):
        front=[
            {"id":"copyright","role":"copyright","title":"Direitos autorais"},
            {"id":"about-author","role":"about_author","title":"Sobre o autor"},
            {"id":"reader-note","role":"note_to_reader","title":"Nota ao leitor"},
        ]
        before,after=split_front_matter(front)
        self.assertEqual([s["id"] for s in before],["copyright","about-author"])
        self.assertEqual([s["id"] for s in after],["reader-note"])

    def test_reader_note_does_not_add_a_recto_blank(self):
        self.assertFalse(front_matter_requires_recto({"role":"note_to_reader"},0))
        self.assertTrue(front_matter_requires_recto({"role":"preface"},0))

    def test_epub_contents_follows_pre_contents_sections(self):
        records=[
            ("front_matter", {"role":"copyright"}, "rights", "rights.xhtml", "frontmatter"),
            ("front_matter", {"role":"about_author"}, "author", "author.xhtml", "frontmatter"),
            ("front_matter", {"role":"note_to_reader"}, "note", "note.xhtml", "frontmatter"),
        ]
        self.assertEqual(contents_spine_index(False,records),3)
        self.assertEqual(contents_spine_index(True,records),4)

    def test_supported_formats(self):
        expected={'A5':[148,210],'16x23':[160,230],'Pocket':[105,148],'Quadrado':[200,200],'A4':[210,297]}
        for name,dims in expected.items():
            b=book(); b['distribution']['print']['format']=name
            self.assertEqual(resolve_print(b)['trim_mm'],dims)

    def test_old_lulu_geometry_rejected(self):
        b=book(); b['design']={'pdf':{'page_width_in':6,'page_height_in':9}}
        with self.assertRaises(ValueError): resolve_print(b)

    def test_partner_binding_rejected(self):
        b=book(); b['distribution']['print_external_distribution']=True; b['distribution']['print']['binding']='hardcover'
        with self.assertRaises(ValueError): validate_channels(b)

    def test_locale_and_edition_schema(self):
        b=book(); validate_book_schema(b)
        b['metadata']['language']='en-US'
        with self.assertRaises(ValueError): validate_book_schema(b)
        b=book(); del b['metadata']['edition']
        with self.assertRaises(ValueError): validate_book_schema(b)

    def test_unknown_note_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            b=book(); b['chapters'][0]['blocks']=[{'type':'paragraph','content':[{'type':'text','text':'Nota '},{'type':'note_ref','note_id':'missing'}]}]
            p=Path(tmp)/'book.json'; p.write_text(json.dumps(b),encoding='utf-8')
            self.assertTrue(preflight(p)['errors'])

    def test_pdf_geometry_page_count_and_font_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'wrong.pdf'; c=canvas.Canvas(str(p),pagesize=(432,648)); c.drawString(72,500,'Texto'); c.save()
            results={x['rule_id']:x['status'] for x in pdf_checks(p,book(),True)}
            self.assertEqual(results['print.geometry'],'FAIL'); self.assertEqual(results['print.page_count'],'FAIL')
            self.assertEqual(results['pdf.fonts'],'FAIL'); self.assertEqual(results['print.pdfx'],'UNVERIFIED')

    def test_cover_actual_pixels_not_dpi_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'cover.jpg'; Image.new('RGB',(200,300),'white').save(p,dpi=(300,300))
            results={x['rule_id']:x['status'] for x in cover_checks(p,148,210)}
            self.assertEqual(results['cover.effective_dpi'],'FAIL'); self.assertEqual(results['cover.cmyk'],'FAIL')

    def test_missing_and_failed_gates_cannot_be_averaged(self):
        self.assertFalse(release_status([],['pdfx'])['submission_ready'])
        self.assertFalse(release_status([{'rule_id':'pdfx','status':'FAIL'},{'rule_id':'other','status':'PASS'}],['pdfx'])['submission_ready'])

    def test_stale_manual_evidence_rejected(self):
        from clube_qa import digest
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); p=root/'p.pdf'; p.write_bytes(b'candidate'); proof=root/'review.txt'; proof.write_text('reviewed')
            checks=[record('print.visual',p,'UNVERIFIED','pending')]
            e={'checks':[{'rule_id':'print.visual','artifact':'p.pdf','sha256':'stale','status':'PASS','reviewer':'editor','checked_at':'2026-10-07','evidence_file':'review.txt','evidence_sha256':digest(proof)}]}
            ep=root/'e.json'; ep.write_text(json.dumps(e))
            with self.assertRaises(ValueError): evidence_checks(checks,ep)

    def test_exact_candidate_ace_report_is_imported_without_searching_path(self):
        with patch('clube_qa.ingest_ace_report', return_value={'status':'PASS','binding_status':'PASS'}) as ingest, \
             patch('clube_qa.run_ace') as live:
            result=epub_ace_check(Path('candidate.epub'),Path('exact-report-root'))
        self.assertEqual(result['status'],'PASS')
        ingest.assert_called_once_with(Path('exact-report-root'),Path('candidate.epub'))
        live.assert_not_called()

    def test_epub_only_build_has_no_print_pdf_or_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); p=root/'book.json'; p.write_text(json.dumps(book()),encoding='utf-8')
            artifacts,report,stage=build(p,root/'out',('epub',))
            self.assertEqual(set(artifacts),{'epub'}); self.assertFalse(report['RTP_READY'])
            self.assertTrue((stage/'book.epub').is_file())
            self.assertFalse(list(root.rglob('*.zip')))

if __name__=='__main__': unittest.main()

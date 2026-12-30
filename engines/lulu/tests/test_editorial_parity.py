import json,sys,tempfile,unittest,zipfile
from xml.sax.saxutils import escape
from pathlib import Path
from PIL import Image
from docx import Document
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from editorial_parity import audit
class EditorialParity(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.source=self.root/'book.json';self.epub=self.root/'book.epub';self.docx=self.root/'book.docx'
        Image.new('RGB',(30,40),'white').save(self.root/'cover.png')
        self.book={'metadata':{'title':'Example Book','subtitle':'A Test','author':'Example Author','language':'en-US','edition':'1st Edition','cover_image':'cover.png'},'chapters':[{'id':'chapter-1','title':'One','blocks':[{'type':'paragraph','text':'The approved paragraph.'},{'type':'paragraph','text':'Second paragraph.'}]}]}
        self.raw='<section id="chapter-1"><h1>One</h1><p>The approved paragraph.</p><p>Second paragraph.</p></section>'
        self.identifier='urn:uuid:example';self.write()
    def tearDown(self):self.temp.cleanup()
    def write(self):
        self.source.write_text(json.dumps(self.book),encoding='utf-8')
        with zipfile.ZipFile(self.epub,'w') as z:
            z.writestr('META-INF/container.xml','<container><rootfiles><rootfile full-path="EPUB/package.opf"/></rootfiles></container>')
            description='<dc:description>'+escape(self.book['metadata']['description'])+'</dc:description>' if self.book['metadata'].get('description') else ''
            z.writestr('EPUB/package.opf',f'<package xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>Example Book</dc:title><dc:title>A Test</dc:title><dc:creator>Example Author</dc:creator><dc:language>en-US</dc:language><dc:identifier>{self.identifier}</dc:identifier>{description}</metadata><manifest><item id="ch" href="chapter.xhtml"/><item id="cover" href="cover.png" properties="cover-image"/></manifest><spine><itemref idref="ch"/></spine></package>')
            z.writestr('EPUB/chapter.xhtml','<html><body>'+self.raw+'</body></html>');z.write(self.root/'cover.png','EPUB/cover.png')
        doc=Document();doc.core_properties.title='Example Book';doc.core_properties.author='Example Author';doc.core_properties.subject='A Test';doc.core_properties.comments=self.book['metadata'].get('description','');doc.add_heading('One',1);doc.add_paragraph('The approved paragraph.');doc.add_paragraph('Second paragraph.');doc.save(self.docx)
    def run_audit(self):return audit(self.source,self.epub,self.docx)
    def test_complete_parity_no_isbn(self):
        r=self.run_audit();self.assertEqual(r['status'],'PASS',r);self.assertFalse(r['isbn']['assigned'])
    def test_missing_epub_paragraph_rejected(self):
        self.raw=self.raw.replace('<p>Second paragraph.</p>','');self.write();self.assertEqual(self.run_audit()['status'],'FAIL')
    def test_added_epub_prose_rejected(self):
        self.raw=self.raw.replace('</section>','<p>Unexpected text.</p></section>');self.write();self.assertEqual(self.run_audit()['status'],'FAIL')
    def test_reordered_epub_paragraphs_rejected(self):
        self.raw=self.raw.replace('<p>The approved paragraph.</p><p>Second paragraph.</p>','<p>Second paragraph.</p><p>The approved paragraph.</p>');self.write();self.assertEqual(self.run_audit()['status'],'FAIL')
    def test_changed_docx_prose_rejected(self):
        doc=Document(self.docx);doc.paragraphs[1].text='Changed paragraph.';doc.save(self.docx);self.assertEqual(self.run_audit()['status'],'FAIL')
    def test_invented_isbn_rejected(self):
        self.identifier='urn:isbn:9780306406157';self.write();self.assertEqual(self.run_audit()['status'],'FAIL')
    def test_assigned_isbn_missing_from_copyright_rejected(self):
        self.book['metadata']['isbn']='9780306406157';self.identifier='urn:isbn:9780306406157';self.write();self.assertEqual(self.run_audit()['status'],'FAIL')
    def test_internal_cover_source_change_rejected(self):
        Image.new('RGB',(30,40),'red').save(self.root/'cover.png');self.assertEqual(self.run_audit()['status'],'FAIL')
    def test_unhandled_block_requires_review(self):
        self.book['chapters'][0]['blocks'].append({'type':'code','text':'x=1'});self.source.write_text(json.dumps(self.book),encoding='utf-8')
        result=audit(self.source,self.epub,self.docx,validate_schema=False);self.assertEqual(result['status'],'REVIEW_REQUIRED')
    def test_docx_builder_propagates_description_and_preserves_body(self):
        from build_docx import build
        self.book['metadata']['description']='An accurate editorial test description.';self.write();build(self.source,self.docx)
        self.assertEqual(Document(self.docx).core_properties.comments,self.book['metadata']['description'])
        self.assertEqual(self.run_audit()['status'],'PASS')
    def test_stale_description_rejected(self):
        self.book['metadata']['description']='Current editorial description.';self.write();doc=Document(self.docx);doc.core_properties.comments='Stale description';doc.save(self.docx)
        self.assertEqual(self.run_audit()['status'],'FAIL')
if __name__=='__main__':unittest.main()

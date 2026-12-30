import sys,unittest,tempfile,json,zipfile
from pathlib import Path
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from build_docx import build
from docx_numbering import audit
class Numbering(unittest.TestCase):
 def test_independent_lists_have_distinct_numbers_and_restart_at_one(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=root/'book.json';out=root/'book.docx'
   source.write_text(json.dumps({'metadata':{'title':'Example','author':'Author','language':'en-US'},'chapters':[{'id':'one','title':'One','blocks':[{'type':'numbered_list','items':['A','B']},{'type':'paragraph','text':'Separate list follows.'},{'type':'numbered_list','items':['C','D','E']}]}]}),encoding='utf-8');build(source,out)
   with zipfile.ZipFile(out) as z:doc=E.fromstring(z.read('word/document.xml'));numbers=E.fromstring(z.read('word/numbering.xml'))
   ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};ids=doc.xpath('//w:p/w:pPr/w:numPr/w:numId/@w:val',namespaces=ns)
   self.assertEqual(ids[:2],[ids[0]]*2);self.assertEqual(ids[2:],[ids[2]]*3);self.assertNotEqual(ids[0],ids[2])
   for num in set(ids):self.assertEqual(numbers.xpath('//w:num[@w:numId=$num]/w:lvlOverride/w:startOverride/@w:val',num=num,namespaces=ns),['1'])
   self.assertEqual(audit(out)['status'],'PASS')
if __name__=='__main__':unittest.main()

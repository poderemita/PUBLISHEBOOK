"""Inspect converter restrictions without applying them to a direct-upload EPUB."""
import re,zipfile
from xml.etree import ElementTree as ET
from docx import Document

def audit(path,profile='editable'):
    if profile not in {'editable','lulu_conversion'}:raise ValueError('Unknown DOCX profile')
    errors=[];warnings=[];previous=0;doc=Document(path)
    with zipfile.ZipFile(path) as z:
        root=ET.fromstring(z.read('word/document.xml'));ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};styles={s.style_id:s for s in doc.styles}
        for p in root.findall('.//w:p',ns):
            style=p.find('./w:pPr/w:pStyle',ns);name=styles.get(style.get('{'+ns['w']+'}val')) if style is not None else None
            text=''.join(t.text or '' for t in p.findall('.//w:t',ns));match=re.fullmatch(r'Heading\s+(\d+)',name.name if name is not None else '',re.I)
            if match and text.strip():
                level=int(match[1])
                if level>3:errors.append('Converter supports Heading 1-3 only')
                if level>previous+1:errors.append('Heading levels skip a consecutive level')
                previous=level
            if name is not None and re.match(r'TOC\s*\d+',name.name,re.I):warnings.append('Manual TOC style requires converter review')
        unsupported={'txbxContent':'text box','object':'embedded object','altChunk':'embedded HTML','oMath':'math formula','chart':'chart','relIds':'SmartArt'}
        for element in root.iter():
            local=element.tag.rsplit('}',1)[-1]
            if local in unsupported:errors.append('Converter unsupported element: '+unsupported[local])
            if local in {'instrText','fldSimple'} and 'TOC' in ((element.text or '')+' '.join(element.attrib.values())):warnings.append('TOC field should be removed for Lulu conversion')
    if profile=='editable':warnings+=errors;errors=[]
    return {'status':'FAIL' if errors else ('REVIEW_REQUIRED' if warnings else 'PASS'),'profile':profile,'errors':sorted(set(errors)),'warnings':sorted(set(warnings)),'conversion_output_review':'PENDING_IF_USED'}

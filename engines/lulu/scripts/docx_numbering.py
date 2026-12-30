"""Keep independent numbered lists independent in Word and LibreOffice."""
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path
from lxml import etree as E
import zipfile

def restart_list(doc,paragraphs):
    if not paragraphs:return
    root=doc.part.numbering_part.element
    style=doc.styles['List Number'].element
    num_id=style.find('.//'+qn('w:numId')).get(qn('w:val'))
    original=next(n for n in root if n.tag==qn('w:num') and n.get(qn('w:numId'))==num_id)
    abstract=original.find(qn('w:abstractNumId')).get(qn('w:val'))
    next_id=max(int(n.get(qn('w:numId'))) for n in root if n.tag==qn('w:num'))+1
    num=OxmlElement('w:num');num.set(qn('w:numId'),str(next_id));ref=OxmlElement('w:abstractNumId');ref.set(qn('w:val'),abstract);num.append(ref)
    level=OxmlElement('w:lvlOverride');level.set(qn('w:ilvl'),'0');start=OxmlElement('w:startOverride');start.set(qn('w:val'),'1');level.append(start);num.append(level);root.append(num)
    for paragraph in paragraphs:
        props=paragraph._p.get_or_add_pPr();old=props.find(qn('w:numPr'))
        if old is not None:props.remove(old)
        np=OxmlElement('w:numPr');ilvl=OxmlElement('w:ilvl');ilvl.set(qn('w:val'),'0');nid=OxmlElement('w:numId');nid.set(qn('w:val'),str(next_id));np.extend([ilvl,nid]);props.append(np)
    return next_id

def audit(path):
    with zipfile.ZipFile(path) as z:
        doc=E.fromstring(z.read('word/document.xml'));nums=E.fromstring(z.read('word/numbering.xml'));styles=E.fromstring(z.read('word/styles.xml'))
    q=lambda v:qn('w:'+v)
    abstract={n.get(q('abstractNumId')) for n in nums if n.tag==q('abstractNum') and any(e.get(q('val'))=='decimal' for e in n.iter(q('numFmt')))}
    mapping={n.get(q('numId')):n for n in nums if n.tag==q('num')};stylemap={s.get(q('styleId')):(s.find('.//'+q('numId')).get(q('val')) if s.find('.//'+q('numId')) is not None else None) for s in styles}
    groups=[];current=[]
    for p in doc.find(q('body')):
        style=p.find('./'+q('pPr')+'/'+q('pStyle'));explicit=p.find('./'+q('pPr')+'/'+q('numPr')+'/'+q('numId'));nid=explicit.get(q('val')) if explicit is not None else stylemap.get(style.get(q('val'))) if style is not None else None
        isdecimal=nid in mapping and mapping[nid].find(q('abstractNumId')).get(q('val')) in abstract
        if isdecimal:current.append(nid)
        elif current:groups.append(current);current=[]
    if current:groups.append(current)
    errors=[];seen=set()
    for group in groups:
        if len(set(group))!=1:errors.append('One list changes numbering identity within its items');continue
        nid=group[0];start=mapping[nid].find('./'+q('lvlOverride')+'/'+q('startOverride'))
        if nid in seen:errors.append('Independent lists share a numbering identity')
        if start is None or start.get(q('val'))!='1':errors.append('Independent list lacks an explicit restart at 1')
        seen.add(nid)
    return {'status':'FAIL' if errors else 'PASS','lists':len(groups),'items':sum(map(len,groups)),'errors':errors,'scope':'Independent list restart policy; does not alter prose'}

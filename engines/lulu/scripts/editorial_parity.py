"""Compare semantic editorial content with EPUB/DOCX, excluding rendering furniture.

Exact section comparison supports semantic text, lists, quotes and tables. Other
block types produce REVIEW_REQUIRED instead of a false parity PASS. This audit
does not certify factual accuracy or replace human reading/cover inspection.
"""
from pathlib import Path
import argparse,hashlib,json,posixpath,re,unicodedata,zipfile
from lxml import etree as E
from common import load_book,inline_plain_text,block_inlines,item_inlines,xml_id

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFC',s or '')).strip()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def htmltext(e,skip_notes=True):
    if not isinstance(e.tag,str):return ''
    tag=E.QName(e).localname;cls=set(e.get('class','').split())
    if cls&{'cell-label','noteref','note-backlinks'} or e.get('role')=='doc-noteref':return ''
    if skip_notes and ('footnotes' in cls or e.get('role')=='doc-footnote'):return ''
    text=e.text or ''
    for c in e:text+=('\n' if isinstance(c.tag,str) and E.QName(c).localname=='br' else htmltext(c,skip_notes))+(c.tail or '')
    return ' '+text+' ' if tag in {'p','h1','h2','h3','li','td','th','blockquote','cite','div','section','caption'} else text
def wordtext(e):
    tag=E.QName(e).localname
    if tag=='hyperlink' and re.fullmatch(r'note_\d+',e.get('{'+W+'}anchor','')):return ''
    if tag=='t':return e.text or ''
    text=''.join(wordtext(c) for c in e if isinstance(c.tag,str))
    return ' '+text+' ' if tag in {'br','tab','p','tc'} else text
def blocktext(block,*,stack_wide=False):
    typ=block['type']
    if typ in {'paragraph','heading2','heading3','quote','callout'}:
        parts=[]
        if typ=='callout':parts.append(block.get('title') or inline_plain_text(block.get('title_content',[])))
        parts.extend([inline_plain_text(block_inlines(block)),block.get('attribution','')]);return ' '.join(parts)
    if typ in {'bullet_list','numbered_list'}:return ' '.join(inline_plain_text(item_inlines(v)) for v in block.get('items',[]))
    if typ=='table':
        header=block.get('header',[]);rows=block.get('rows',[]);parts=[block.get('caption','')]
        if stack_wide and len(header)>=5:
            parts+=['Field','Details']
            for row in rows:
                for field,value in zip(header,row):parts.extend([inline_plain_text(item_inlines(field)),inline_plain_text(item_inlines(value))])
        else:parts.extend(inline_plain_text(item_inlines(cell)) for row in ([header] if header else [])+rows for cell in row)
        return ' '.join(parts)
    if typ=='page_break':return ''
    if typ=='horizontal_rule':return '* * *' if stack_wide else ''
    raise ValueError('Unsupported semantic block type: '+typ)

def audit(book_json,epub,docx,*,validate_schema=True):
    book,base=load_book(book_json,validate_schema=validate_schema);meta=book['metadata'];errors=[];review=[]
    result={'status':'PASS','inputs':{str(p):sha(p) for p in map(Path,(book_json,epub,docx))},'errors':errors,'review_required':review,'sections_checked':0,'notes_checked':0,'tables_checked':0,'scope':'Editorial text/metadata parity; not factual or visual certification'}
    with zipfile.ZipFile(epub) as z:
        container=E.fromstring(z.read('META-INF/container.xml'));opf=container.xpath('//*[local-name()="rootfile"]/@full-path')[0];package=E.fromstring(z.read(opf))
        docs={n:E.fromstring(z.read(n)) for n in z.namelist() if n.endswith(('.xhtml','.html'))}
        manifest={e.get('id'):posixpath.normpath(posixpath.join(posixpath.dirname(opf),e.get('href'))) for e in package.xpath('//*[local-name()="manifest"]/*')}
        spine=[manifest[e.get('idref')] for e in package.xpath('//*[local-name()="spine"]/*')];spine_roots=[docs[n] for n in spine if n in docs]
        epub_text=norm(' '.join(htmltext(root) for root in spine_roots));epub_urls={a for root in docs.values() for a in root.xpath('//*[local-name()="a"]/@href') if a.startswith(('https:','http:'))}
        metadata=package.xpath('//*[local-name()="metadata"]')[0]
        values=lambda key:[e.text or '' for e in metadata if E.QName(e).localname==key]
        for tag,key in [('creator','author'),('language','language')]:
            if values(tag)!=[meta.get(key)]:errors.append({'metadata_mismatch':key,'format':'epub'})
        titles=values('title');expected_titles=[meta['title']]+([meta['subtitle']] if meta.get('subtitle') else [])
        if titles!=expected_titles:errors.append({'metadata_mismatch':'title/subtitle','format':'epub'})
        if meta.get('description') and values('description')!=[meta['description']]:errors.append({'metadata_mismatch':'description','format':'epub'})
        ids=values('identifier');isbn=str(meta.get('isbn') or '')
        if isbn and ids!=['urn:isbn:'+isbn]:errors.append({'metadata_mismatch':'ISBN identifier','format':'epub'})
        if not isbn and any('isbn' in v.lower() for v in ids):errors.append('Unassigned ISBN cannot be declared in EPUB identifier')
        result['isbn']={'assigned':bool(isbn),'value':isbn or None,'epub_identifiers':ids}
        cover=next((e for e in package.xpath('//*[local-name()="manifest"]/*') if 'cover-image' in e.get('properties','').split()),None)
        if cover is not None and meta.get('cover_image'):
            name=posixpath.normpath(posixpath.join(posixpath.dirname(opf),cover.get('href')));source=(base/meta['cover_image']).resolve()
            if not source.is_file():review.append('Cover source unavailable for exact-byte comparison')
            elif hashlib.sha256(z.read(name)).hexdigest()!=sha(source):errors.append('Internal EPUB cover differs from declared approved source')
        else:review.append('Cover source/manifest declaration missing')
        # Native EPUB footnotes are excluded from section comparisons, but checked separately.
        full_epub=norm(' '.join(htmltext(root,skip_notes=False) for root in spine_roots))
    with zipfile.ZipFile(docx) as z:
        root=E.fromstring(z.read('word/document.xml'));body=root.find('{'+W+'}body');elements=list(body)
        core=E.fromstring(z.read('docProps/core.xml'));corevals=lambda key:core.xpath('//*[local-name()=$key]/text()',key=key)
        for tag,key in [('title','title'),('creator','author'),('subject','subtitle')]:
            if meta.get(key) and corevals(tag)!=[meta[key]]:errors.append({'metadata_mismatch':key,'format':'docx'})
        if meta.get('description') and corevals('description')!=[meta['description']]:errors.append({'metadata_mismatch':'description','format':'docx'})
        docx_urls={e.get('Target') for e in E.fromstring(z.read('word/_rels/document.xml.rels')) if e.get('Type','').endswith('/hyperlink') and e.get('Target','').startswith(('https:','http:'))}
        full_docx=norm(wordtext(root)+' '+' '.join(wordtext(E.fromstring(z.read(n))) for n in ('word/footnotes.xml','word/endnotes.xml') if n in z.namelist()))
        docx_text=norm(wordtext(root))
    if epub_urls!=docx_urls:errors.append({'external_links_mismatch':{'epub_only':sorted(epub_urls-docx_urls),'docx_only':sorted(docx_urls-epub_urls)}})
    result['external_links']=len(epub_urls)
    for fmt,text in [('epub',epub_text),('docx',docx_text)]:
        declared=set(re.findall(r'ISBN\s*:?[ \t]*((?:\d[ -]?){12}\d)',text,re.I));declared={re.sub(r'\D','',v) for v in declared}
        if isbn and declared!={isbn}:errors.append({'copyright_isbn_mismatch':fmt,'found':sorted(declared),'expected':isbn})
        if not isbn and declared:errors.append({'invented_or_stale_isbn':fmt,'found':sorted(declared)})
    cursor=0;epub_cursor=-1
    for group in ('front_matter','chapters','back_matter'):
        for section in book.get(group,[]):
            sid=section['id'];result['sections_checked']+=1;result['tables_checked']+=sum(b['type']=='table' for b in section.get('blocks',[]))
            try:expected=norm(' '.join(blocktext(b) for b in section.get('blocks',[])))
            except ValueError as exc:review.append(str(exc)+' in '+sid);continue
            matches=[(i,node) for i,root in enumerate(spine_roots) for node in root.xpath('//*[local-name()="section"][@id=$sid or @id=$safe]',sid=sid,safe=xml_id(sid))]
            if len(matches)!=1:errors.append({'epub_section_missing_or_duplicated':sid})
            else:
                index,node=matches[0]
                if index<epub_cursor:errors.append({'epub_section_order':sid})
                epub_cursor=index;actual=norm(' '.join(htmltext(e) for e in node if E.QName(e).localname!='h1'))
                if actual!=expected:errors.append({'section_text_mismatch':sid,'format':'epub','expected_length':len(expected),'actual_length':len(actual)})
            start=next((i for i in range(cursor,len(elements)) if norm(wordtext(elements[i]))==norm(section['title'])),None)
            if start is None:errors.append({'docx_section_missing_or_out_of_order':sid});continue
            end=next((i for i in range(start+1,len(elements)) if elements[i].xpath('./*[local-name()="pPr"]/*[local-name()="pStyle"]/@*[local-name()="val"]')==['Heading1']),len(elements));cursor=end
            actual=norm(' '.join(wordtext(e) for e in elements[start+1:end]));plain=norm(' '.join(blocktext(b,stack_wide=True) for b in section.get('blocks',[])))
            # Both native wide tables and the approved Field/Details transform are supported.
            if actual not in {expected,plain}:errors.append({'section_text_mismatch':sid,'format':'docx','expected_length':len(expected),'actual_length':len(actual)})
    for note in book.get('notes',[]):
        value=norm(inline_plain_text(note.get('content',[])));result['notes_checked']+=1
        for fmt,text in [('epub',full_epub),('docx',full_docx)]:
            if value not in text:errors.append({'note_text_mismatch':note['id'],'format':fmt})
    result['status']='FAIL' if errors else ('REVIEW_REQUIRED' if review else 'PASS')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('book_json');p.add_argument('--epub',required=True);p.add_argument('--docx',required=True);p.add_argument('--json-out',required=True);a=p.parse_args();r=audit(a.book_json,a.epub,a.docx);Path(a.json_out).write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(r['status']);raise SystemExit(r['status']=='FAIL')
if __name__=='__main__':main()

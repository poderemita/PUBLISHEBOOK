"""Integrated EPUB/DOCX QA; automated checks do not attest human/platform review."""
from pathlib import Path
import argparse,hashlib,json,zipfile
from xml.etree import ElementTree as ET
from docx import Document
from common import load_book,inline_plain_text
from validate_epub import validate as validate_epub
from run_epubcheck import run_epubcheck
from run_ace import ingest_ace_report,run_ace
from accessibility_preflight import audit_epub
from epub_reading_qa import run as reading_qa
from platform_release_qa import platform_release_qa
from validate_typography_profile import validate as typography
from validate_cover_layout import validate as cover_layout
from docx_conversion_qa import audit as converter_qa
from editorial_parity import audit as editorial_parity
from docx_numbering import audit as numbering_qa
W_NS='http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def docx_qa(docx_path,book_path):
    book,_=load_book(book_path);out={'status':'PASS','errors':[],'warnings':[]}
    try:
        doc=Document(str(docx_path));h1=sum(1 for p in doc.paragraphs if p.style and p.style.name=='Heading 1');expected=sum(len(book.get(g,[]) or []) for g in ('front_matter','chapters','back_matter'))
        out.update(heading1_count=h1,expected_sections=expected,tables=len(doc.tables))
        if h1<expected:out['errors'].append('Heading 1 count lower than semantic section count')
        with zipfile.ZipFile(docx_path) as z:
            root=ET.fromstring(z.read('word/document.xml'))
            if root.findall(f'.//{{{W_NS}}}txbxContent'):out['errors'].append('DOCX contains text boxes')
            bookmarks={e.get('{'+W_NS+'}name') for e in root.iter('{'+W_NS+'}bookmarkStart')}
            links=[e.get('{'+W_NS+'}anchor') for e in root.iter('{'+W_NS+'}hyperlink') if e.get('{'+W_NS+'}anchor')]
            if any(anchor not in bookmarks for anchor in links):out['errors'].append('DOCX has unresolved internal links')
            notes=book.get('notes',[]) or []
            for kind in ('footnote','endnote'):
                requested=[n for n in notes if n.get('kind','footnote')==kind]
                if requested and 'word/'+kind+'s.xml' not in z.namelist():
                    # Approved linked endnotes are ordinary paragraphs with
                    # bookmark targets, not necessarily native Word note parts.
                    targets={b for b in bookmarks if b and __import__('re').fullmatch(r'note_\d+',b)}
                    text=' '.join(''.join(' ' if e.tag in {'{'+W_NS+'}br','{'+W_NS+'}tab'} else (e.text or '') if e.tag=='{'+W_NS+'}t' else '' for e in root.iter()).split())
                    complete=len(targets)>=len(notes) and all(any(a==target for a in links) for target in targets)
                    complete=complete and all(' '.join(inline_plain_text(n.get('content',[])).split()) in text for n in requested)
                    if not complete:out['errors'].append('Requested '+kind+' content/linked targets missing')
                    else:out['linked_endnotes_verified']=len(requested)
    except Exception as exc:out['errors'].append(str(exc))
    numbering=numbering_qa(docx_path);out['numbering']=numbering
    out['errors'].extend(numbering['errors'])
    if out['errors']:out['status']='FAIL'
    return out

def guarded(fn,*args,**kwargs):
    try:return fn(*args,**kwargs)
    except Exception as exc:return {'status':'NOT_AVAILABLE','reason':str(exc)}

def build_report(book_json,epub,docx,*,ace_report_file=None,run_ace_authorized=False,cover_layouts=(),docx_profile='editable'):
    epub=Path(epub);docx=Path(docx)
    try:
        errors,warnings=validate_epub(str(epub));structural={'status':'FAIL' if errors else 'PASS','errors':errors,'warnings':warnings}
    except Exception as exc:structural={'status':'FAIL','errors':[str(exc)]}
    official=guarded(run_epubcheck,epub)
    ace=guarded(ingest_ace_report,ace_report_file,epub) if ace_report_file else (guarded(run_ace,epub) if run_ace_authorized else {'status':'REQUIRED','reason':'Supply exact-candidate evidence or authorize Ace'})
    accessibility=guarded(audit_epub,epub)
    channels={}
    for channel in ('bookstore','global_distribution'):
        value=guarded(platform_release_qa,book_json,epub=epub,epubcheck_result=official,accessibility_result=accessibility,ace_result=ace,distribution_channel=channel)
        if 'summary' in value:value['status']=value['summary']['status']
        channels[channel]=value
    platform={'status':'FAIL' if any(v.get('status')=='FAIL' for v in channels.values()) else ('PASS' if all(v.get('status')=='PASS' for v in channels.values()) else 'REQUIRED'),'channels':channels}
    layouts=[guarded(cover_layout,Path(p)) for p in cover_layouts]
    covers={'status':'REQUIRED','reason':'Supply channel layouts for text geometry review'} if not layouts else {'status':'FAIL' if any(x.get('status')=='FAIL' for x in layouts) else ('PASS' if all(x.get('status')=='PASS' for x in layouts) else 'REQUIRED'),'layouts':layouts}
    checks={'structure':structural,'epubcheck':official,'ace':ace,'accessibility':accessibility,'platform':platform,'docx':guarded(docx_qa,docx,book_json),'docx_conversion':guarded(converter_qa,docx,docx_profile),'typography':guarded(typography,docx,epub,Path(__file__).resolve().parents[1]/'config/editorial_defaults.json'),'reading':guarded(reading_qa,epub),'cover':covers}
    checks['editorial_parity']=guarded(editorial_parity,book_json,epub,docx)
    status='FAIL' if any(c.get('status')=='FAIL' for c in checks.values()) else ('PASS' if all(c.get('status')=='PASS' for c in checks.values()) else 'REVIEW_REQUIRED')
    return {'inputs':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(book_json),epub,docx)},'checks':checks,'overall':{'status':status,'scope':'Automated checks only; human/platform evidence evaluated separately by package_delivery','rtp_ready':False,'platform_preview':'PENDING'}}

def report_markdown(r):return '# eBook QA\n\n'+json.dumps(r,indent=2)+'\n'
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('book_json');ap.add_argument('--epub',required=True);ap.add_argument('--docx',required=True);ap.add_argument('--ace-report-file');ap.add_argument('--run-ace',action='store_true');ap.add_argument('--cover-layout',action='append',default=[]);ap.add_argument('--docx-profile',choices=['editable','lulu_conversion'],default='editable');ap.add_argument('--json-out',required=True)
    a=ap.parse_args();r=build_report(a.book_json,a.epub,a.docx,ace_report_file=a.ace_report_file,run_ace_authorized=a.run_ace,cover_layouts=a.cover_layout,docx_profile=a.docx_profile);Path(a.json_out).write_text(json.dumps(r,indent=2),encoding='utf-8');print(r['overall']);raise SystemExit(1 if r['overall']['status']=='FAIL' else 0)
if __name__=='__main__':main()

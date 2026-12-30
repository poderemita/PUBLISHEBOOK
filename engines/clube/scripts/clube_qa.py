"""Hash-bound structural QA and non-compensatory release decisions."""
from pathlib import Path
import hashlib, json, zipfile
from datetime import datetime, timezone
from pypdf import PdfReader
from PIL import Image
from docx import Document
from common import load_book
from platform_profile import resolve_print, validate_channels
from validate_epub import validate as epub_validate
from run_ace import ingest_ace_report, run_ace

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def record(rule, path, status, detail):
    path = Path(path)
    return {'rule_id':rule,'artifact':path.name,'sha256':digest(path),'status':status,
            'evidence':detail,'checked_at':datetime.now(timezone.utc).isoformat()}

def pdf_checks(path, book, print_mode=False):
    path=Path(path); checks=[]; reader=PdfReader(path)
    profile=resolve_print(book)
    checks.append(record('pdf.no_password',path,'FAIL' if reader.is_encrypted else 'PASS',{'encrypted':reader.is_encrypted}))
    if reader.is_encrypted: return checks
    dims=[[float(p.mediabox.width)*25.4/72,float(p.mediabox.height)*25.4/72] for p in reader.pages]
    if print_mode:
        ok=bool(dims) and all(all(abs(a-b)<.15 for a,b in zip(d,profile['trim_mm'])) for d in dims)
        checks.append(record('print.geometry',path,'PASS' if ok else 'FAIL',{'expected_mm':profile['trim_mm'],'pages_mm':dims}))
        checks.append(record('print.page_count',path,'PASS' if profile['minimum_pages']<=len(dims)<=profile['maximum_pages'] else 'FAIL',{'count':len(dims)}))
        checks.append(record('print.bytes',path,'PASS' if path.stat().st_size<=profile['maximum_interior_bytes'] else 'FAIL',{'bytes':path.stat().st_size}))
        for gate in ('pdfx','color_profile','effective_image_dpi','no_cover','visual','template_preview','platform_rules'):
            checks.append(record('print.'+gate,path,'UNVERIFIED','Requires specialized or contextual exact-artifact review'))
        import pdfplumber
        overflow=[]
        with pdfplumber.open(path) as pdf:
            for i,page in enumerate(pdf.pages,1):
                safe=profile['minimum_safe_margin_mm']/25.4*72
                for word in page.extract_words():
                    if word['x0'] < safe-.5 or word['x1'] > page.width-safe+.5 or word['top'] < safe-.5 or word['bottom'] > page.height-safe+.5:
                        overflow.append({'page':i,'text':word['text']})
        checks.append(record('print.text_safe_area',path,'FAIL' if overflow else 'PASS',{'outside':overflow}))
    else:
        checks.append(record('pdf.text',path,'PASS' if any(p.extract_text().strip() for p in reader.pages) else 'FAIL',{'pages':len(reader.pages)}))
        checks.append(record('pdf.visual',path,'UNVERIFIED','Render and inspect the exact PDF'))
    # Reuse inherited used-font verification (not a PDF/X validation).
    from build_pdf import verify_embedded_fonts
    try:
        verify_embedded_fonts(path)
        checks.append(record('pdf.fonts',path,'PASS','All used font descriptors embedded'))
    except RuntimeError as exc:
        checks.append(record('pdf.fonts',path,'FAIL',str(exc)))
    return checks

def cover_checks(path, width_mm, height_mm, full=True):
    path=Path(path); profile=json.loads((Path(__file__).resolve().parents[1]/'config/platform-clube.json').read_text(encoding='utf-8'))
    with Image.open(path) as im:
        actual_format=im.format; mode=im.mode; pixels=im.size
    dpi=[pixels[0]/(width_mm/25.4), pixels[1]/(height_mm/25.4)]
    limit=profile['full_cover_maximum_bytes' if full else 'component_cover_maximum_bytes']
    return [record('cover.jpeg',path,'PASS' if actual_format=='JPEG' else 'FAIL',actual_format),
            record('cover.cmyk',path,'PASS' if mode=='CMYK' else 'FAIL',mode),
            record('cover.bytes',path,'PASS' if path.stat().st_size<=limit else 'FAIL',path.stat().st_size),
            record('cover.effective_dpi',path,'PASS' if min(dpi)>=299.5 else 'FAIL',dpi),
            record('cover.barcode_absent',path,'UNVERIFIED','Visual review required'),
            record('cover.template_preview',path,'UNVERIFIED','Compare with exact Clube template')]

def evidence_checks(checks, evidence_path):
    if not evidence_path: return checks
    data=json.loads(Path(evidence_path).read_text(encoding='utf-8'))
    allowed={c['rule_id'] for c in checks if c['status'] in ('UNVERIFIED','NOT_AVAILABLE')}
    for item in data.get('checks',[]):
        if item.get('rule_id') not in allowed: continue
        if item.get('status') not in ('PASS','FAIL','NOT_APPLICABLE'): continue
        if not item.get('reviewer') or not item.get('checked_at') or not item.get('evidence_file'):
            raise ValueError('Review evidence requires reviewer, checked_at and evidence_file')
        evidence=(Path(evidence_path).parent/item['evidence_file']).resolve()
        if not evidence.is_file() or not evidence.stat().st_size or digest(evidence)!=item.get('evidence_sha256'):
            raise ValueError('Missing or changed review evidence')
        for c in checks:
            if c['rule_id']==item['rule_id'] and c['artifact']==item.get('artifact'):
                if c['sha256']!=item.get('sha256'): raise ValueError('Stale review: artifact hash mismatch')
                if item['status']=='NOT_APPLICABLE' and not item.get('reason'): raise ValueError('N/A requires applicability reason')
                c.update(status=item['status'],evidence=item)
    return checks

def release_status(checks, required):
    indexed={c['rule_id']:c for c in checks}
    missing=[g for g in required if g not in indexed or indexed[g]['status'] not in ('PASS','NOT_APPLICABLE')]
    # A FAIL cannot be compensated by other passing scores.
    failed=[c['rule_id'] for c in checks if c['status']=='FAIL']
    return {'submission_ready':not missing and not failed,'pending':missing,'failed':failed}

def epub_ace_check(path, report_source=None, report_dir=None):
    if report_source:
        return ingest_ace_report(report_source, path)
    return run_ace(path, report_dir)

def build_report(book_path, artifacts, evidence_path=None, qa_dir=None, ace_reports=None):
    book,_=load_book(book_path); validate_channels(book); checks=[]
    for kind,p in artifacts.items():
        if kind in ('pdf','print'): checks.extend(pdf_checks(p,book,kind=='print'))
        elif kind=='epub':
            errors,warnings=epub_validate(str(p))
            checks.append(record('epub.structure',p,'FAIL' if errors else 'PASS',{'errors':errors,'warnings':warnings}))
            from run_epubcheck import run_epubcheck
            from run_ace import run_ace
            from datetime import datetime, timezone
            candidate_hash=digest(Path(p))
            report_root=Path(qa_dir) if qa_dir else Path(p).parent/'qa'
            report_dir=report_root/'ace'/candidate_hash[:16]/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            report_source=(ace_reports or {}).get(kind)
            for gate,result in [('epub.epubcheck',run_epubcheck(Path(p))),('epub.ace',epub_ace_check(Path(p),report_source,report_dir))]:
                checks.append(record(gate,p,result['status'],result))
            checks.append(record('epub.reading',p,'UNVERIFIED','Device viewport, navigation and notes review'))
        elif kind=='docx':
            doc=Document(p)
            with zipfile.ZipFile(p) as z: bad=z.testzip()
            checks.append(record('docx.structure',p,'FAIL' if bad or not doc.paragraphs else 'PASS',{'paragraphs':len(doc.paragraphs),'crc_error':bad}))
            checks.append(record('docx.visual',p,'UNVERIFIED','Render exact DOCX and inspect'))
    for kind,p in artifacts.items():
        checks.append(record(kind+'.identity',p,'UNVERIFIED','Compare title, author, locale, edition and content with master'))
        checks.append(record(kind+'.copyedit',p,'UNVERIFIED','Contextual PT-BR copyedit must be evidenced'))
    checks=evidence_checks(checks,evidence_path)
    required={
        'pdf':['pdf.text','pdf.fonts','pdf.visual','pdf.identity','pdf.copyedit'],
        'print':['print.geometry','print.page_count','print.bytes','pdf.fonts','print.text_safe_area',
                 'print.pdfx','print.color_profile','print.effective_image_dpi','print.no_cover','print.visual',
                 'print.template_preview','print.platform_rules','print.identity','print.copyedit'],
        'epub':['epub.structure','epub.epubcheck','epub.ace','epub.reading','epub.identity','epub.copyedit'],
        'docx':['docx.structure','docx.visual','docx.identity','docx.copyedit']}
    per_product={kind:release_status([c for c in checks if c['artifact']==Path(p).name],required[kind]) for kind,p in artifacts.items()}
    for status in per_product.values():
        status['technical_candidate_ready']=status['submission_ready']
        status['readiness_scope']='local_document_only'
    return {'version':'1.1.0','book_sha256':digest(book_path),'checks':checks,'products':per_product,
            'structural_status':'FAIL' if any(c['status']=='FAIL' for c in checks) else 'PASS',
            'editorial_complete':all(c['status']=='PASS' for c in checks if c['rule_id'].endswith('.copyedit')),
            'RTP_READY':False,'external_actions_required':False,
            'note':'Local artifact checks only; no site receipt, platform preview or physical proof is required. Cover and ISBN checks must be assessed locally when applicable.'}

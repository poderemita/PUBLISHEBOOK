#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import zipfile
from xml.etree import ElementTree as ET
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from PIL import Image as PILImage

from common import all_sections, block_inlines, inline_plain_text, item_inlines, iter_image_blocks, iter_inline_nodes, load_book, safe_asset_path
from run_ace import run_ace, ingest_ace_report
from accessibility_preflight import audit_epub as accessibility_preflight_audit
from run_epubcheck import run_epubcheck

URL_RE = re.compile(r"https?://|www\\.", re.I)
HTML_RE = re.compile(r"<\\s*/?\\s*[A-Za-z][^>]*>")
BOOKSELLER_DOMAINS = {"amazon.com","amazon.co.uk","amazon.ca","amazon.com.au","amazon.com.br","barnesandnoble.com","bn.com","kobo.com","books.apple.com","play.google.com","bookshop.org","lulu.com"}


def skill_root() -> Path: return Path(__file__).resolve().parents[1]
def load_profiles() -> dict[str, Any]: return json.loads((skill_root()/"config"/"distribution_profiles.json").read_text(encoding="utf-8"))
def normalize_isbn(value: str | None) -> str: return re.sub(r"[^0-9Xx]", "", str(value or ""))
def valid_isbn13(value: str | None) -> bool:
    s=normalize_isbn(value)
    if len(s)!=13 or not s.isdigit(): return False
    total=sum((1 if i%2==0 else 3)*int(ch) for i,ch in enumerate(s[:12])); check=(10-(total%10))%10
    return check==int(s[-1])

def section_text(section: dict[str, Any]) -> str:
    parts=[str(section.get('title',''))]
    for block in section.get('blocks',[]) or []:
        typ=block.get('type')
        if typ in {'paragraph','heading2','heading3','quote','callout'}: parts.append(inline_plain_text(block_inlines(block)))
        elif typ in {'bullet_list','numbered_list'}:
            for item in block.get('items',[]) or []: parts.append(inline_plain_text(item_inlines(item)))
        elif typ=='table':
            for cell in block.get('header',[]) or []: parts.append(inline_plain_text(item_inlines(cell)))
            for row in block.get('rows',[]) or []:
                for cell in row: parts.append(inline_plain_text(item_inlines(cell)))
    return '\n'.join(x for x in parts if x)

def find_section(book:dict[str,Any], role:str,*hints:str):
    for sec in all_sections(book):
        if sec.get('role')==role: return sec
    hs=tuple(h.lower() for h in hints)
    for sec in all_sections(book):
        if any(h in str(sec.get('title','')).lower() for h in hs): return sec
    return None

def add(report,group,code,message,location=''): report[group].append({'code':code,'message':message,'location':location})
def require(report,code,message,location=''): add(report,'required',code,message,location)
def inspect_cover(path:Path):
    stat=path.stat()
    with PILImage.open(path) as im: width,height=im.size; mode=im.mode; fmt=(im.format or path.suffix.lstrip('.')).lower()
    return {'path':str(path),'width':width,'height':height,'mode':mode,'format':fmt,'size_mb':stat.st_size/(1024*1024)}

def resolve_optional(base:Path,value:str|None)->Path|None:
    if not value: return None
    return safe_asset_path(base,value)

def validate_all_isbns(report:dict[str,Any], meta:dict[str,Any], *, activated:bool=False):
    vals={k:normalize_isbn(v) for k,v in dict(meta.get('format_isbns') or {}).items() if normalize_isbn(v)}
    legacy=normalize_isbn(meta.get('isbn'))
    for k,v in vals.items():
        if not valid_isbn13(v): add(report,'errors' if activated else 'warnings','INVALID_FORMAT_ISBN13' if activated else 'INACTIVE_INVALID_FORMAT_ISBN13',f'{k} ISBN {v!r} fails ISBN-13 checksum/length validation.',f'metadata.format_isbns.{k}')
    rev={}
    for k,v in vals.items(): rev.setdefault(v,[]).append(k)
    for value,keys in rev.items():
        if len(keys)>1: add(report,'errors' if activated else 'warnings','DUPLICATE_FORMAT_ISBN' if activated else 'INACTIVE_DUPLICATE_FORMAT_ISBN',f'ISBN {value} is reused across formats: {", ".join(sorted(keys))}. Each bibliographic format requiring an ISBN must use its own ISBN.','metadata.format_isbns')
    if legacy and not valid_isbn13(legacy): add(report,'errors' if activated else 'warnings','INVALID_ISBN13' if activated else 'INACTIVE_INVALID_ISBN13',f'Legacy active ISBN {legacy!r} fails ISBN-13 validation.','metadata.isbn')
    report['checks']['format_isbns']={'values':vals,'legacy':legacy or None}


def platform_release_qa(book_json:str|Path, *, epub:str|Path|None=None, pdf:str|Path|None=None,
                        distributor:str|None=None, release_stage:str|None=None, review_attested:bool=False,
                        epubcheck_result:dict|None=None, accessibility_result:dict|None=None,
                        ace_result:dict|None=None, ace_report_file:str|Path|None=None, distribution_channel:str|None=None)->dict[str,Any]:
    book,base=load_book(book_json,validate_schema=True); profiles=load_profiles(); dist=dict(book.get('distribution') or {})
    requested=distributor or dist.get('distributor')
    if requested not in (None,'lulu'): raise ValueError('lulu-ebooks v1.7.1 supports Lulu only')
    profile=profiles['profiles']['lulu']; stage=release_stage or dist.get('release_stage') or 'draft'; channel=distribution_channel or dist.get('channel') or profile.get('default_channel'); fmt=dist.get('publication_format') or 'epub'; strategy=dist.get('isbn_strategy') or profile.get('default_isbn_strategy')
    report={'distributor':'lulu','profile_label':profile.get('label','Lulu.com'),'channel':channel,'release_stage':stage,'publication_format':fmt,'isbn_strategy':strategy,'errors':[],'required':[],'warnings':[],'info':[],'checks':{},'sources':profile.get('sources',[])}
    if fmt!='epub':
        require(report,'EBOOK_ONLY_PROFILE','This installation delivers EPUB and DOCX eBooks only; print publication is outside the selected scope.')
        report['summary']={'status':'REQUIRED','errors':0,'required':1,'warnings':0,'info':0}; return report

    meta=book.get('metadata',{}); lang=str(meta.get('language',''))
    format_isbns=dict(meta.get('format_isbns') or {}); isbn=normalize_isbn(format_isbns.get(fmt) or meta.get('isbn') or (meta.get('identifier') if valid_isbn13(meta.get('identifier')) else ''))
    identifier_source=resolve_optional(base,dist.get('identifier_source_file'))
    identifier_activated=bool(identifier_source and identifier_source.exists())
    validate_all_isbns(report,meta,activated=identifier_activated)
    report['checks']['identifier_activation']={'status':'ACTIVATED' if identifier_activated else 'NOT_ACTIVATED','source':str(identifier_source) if identifier_source else None}

    cp=find_section(book,'copyright','copyright')
    if not cp: require(report,'COPYRIGHT_PAGE_REQUIRED','A semantic copyright/publication page is required before RTP status.')

    if fmt=='pdf_ebook' and channel=='global_distribution': add(report,'errors','PDF_EBOOK_LULU_ONLY','PDF ebooks are Lulu Bookstore/direct products and are not eligible for Lulu Global Distribution.')
    isbn_required=(fmt=='epub' and channel=='global_distribution')
    if isbn_required:
        if not lang.lower().startswith('en'): add(report,'errors','LULU_GLOBAL_ENGLISH_ONLY',f'Lulu ebook Global Distribution currently requires an English-language edition; found {lang!r}.')
        if not isbn: require(report,'LULU_ISBN_REQUIRED','Global Distribution requires an assigned EPUB ISBN for RTP. Its absence never blocks full editorial artifact delivery.')
        if not identifier_activated: require(report,'ISBN_SOURCE_FILE_REQUIRED_FOR_RTP','ISBN integration activates only after the user explicitly supplies the Lulu identifier/ISBN source file. Metadata alone does not activate this final-validation step.')
        if strategy=='lulu_free': add(report,'info','LULU_PUBLISHER_OF_RECORD','A free Lulu ISBN makes Lulu.com the publisher of record in bibliographic feeds.')
    if identifier_source and not identifier_source.exists(): add(report,'errors','IDENTIFIER_SOURCE_MISSING',f'Explicit identifier source file not found: {identifier_source}','distribution.identifier_source_file')
    if isbn:
        if not valid_isbn13(isbn): add(report,'errors' if identifier_activated else 'warnings','INVALID_ACTIVE_ISBN13' if identifier_activated else 'INACTIVE_INVALID_ACTIVE_ISBN13',f'Active ISBN {isbn!r} fails ISBN-13 validation.')
        elif cp and isbn not in normalize_isbn(section_text(cp)):
            # This becomes a defect only after explicit identifier activation; before that it is pending reconciliation.
            if identifier_activated: add(report,'errors','COPYRIGHT_ISBN_MISMATCH','The explicitly supplied/activated ISBN is not present as text on the copyright page.',cp.get('title',''))
            else: require(report,'COPYRIGHT_ISBN_RECONCILIATION','ISBN is present in metadata but final source-file activation has not occurred; copyright reconciliation remains pending.',cp.get('title',''))
        report['checks']['isbn']={'value':isbn,'valid_isbn13':valid_isbn13(isbn)}

    if fmt in {'epub','pdf_ebook'} and dist.get('barcode_asset'): add(report,'info','DIGITAL_BARCODE_ASSET_IGNORED','A supplied barcode asset is retained only in ISBN Barcode handoff folders and is never embedded in EPUB/PDF ebook artifacts.','distribution.barcode_asset')

    desc=str(meta.get('description','')).strip()
    if not desc: require(report,'DESCRIPTION_REQUIRED','Prepare a retailer description before RTP status.')
    if URL_RE.search(desc): add(report,'errors','LULU_DESCRIPTION_LINK','Lulu retail description must not contain hyperlinks/advertising URLs.','metadata.description')
    if HTML_RE.search(desc): add(report,'errors','LULU_DESCRIPTION_HTML','Lulu retail description must not contain HTML tags or formatting.','metadata.description')
    if channel=='global_distribution' and len(re.sub(r'\\s+','',desc))<50: require(report,'DESCRIPTION_TOO_SHORT','Global Distribution description should contain at least 50 non-whitespace characters.','metadata.description')
    for section,block,node in iter_inline_nodes(book):
        if node.get('type')!='link': continue
        href=str(node.get('href','')); host=(urlparse(href).hostname or '').lower().removeprefix('www.')
        if any(host==d or host.endswith('.'+d) for d in BOOKSELLER_DOMAINS): add(report,'errors','LULU_BOOKSELLER_LINK',f'Lulu guidance disallows ebook links to sites selling books: {href}',section.get('title',''))

    cover=(dist.get('global_distribution_cover_image') or dist.get('retail_cover_image')) if channel=='global_distribution' and fmt=='epub' else (dist.get('bookstore_cover_image') or dist.get('retail_cover_image'))
    if not cover: require(report,'RETAIL_COVER_REQUIRED','A separate eBook retail cover image is required before RTP status.')
    else:
        try:
            p=safe_asset_path(base,cover); c=inspect_cover(p); report['checks']['retail_cover']=c
            rules=profile['global_distribution_epub_cover'] if channel=='global_distribution' and fmt=='epub' else profile['bookstore_ebook_cover']
            ext=p.suffix.lower().lstrip('.'); allowed=set(rules.get('formats',[]))
            if ext not in allowed and c['format'] not in allowed: add(report,'errors','COVER_FORMAT',f'Retail cover format {ext or c["format"]} is not allowed; expected {sorted(allowed)}.')
            if c['mode']!=rules.get('color_mode','RGB'): add(report,'errors','COVER_COLOR_MODE',f'Retail cover must be RGB; found {c["mode"]}.')
            if c['size_mb']>float(rules.get('max_file_mb',1e9)): add(report,'errors','COVER_FILE_SIZE',f'Retail cover is {c["size_mb"]:.2f} MB, above the 5 MB profile limit.')
            if 'required_width_px' in rules:
                if c['width']!=int(rules['required_width_px']) or c['height']!=int(rules['required_height_px']): add(report,'errors','LULU_COVER_DIMENSIONS',f'Global Distribution EPUB cover must be {rules["required_width_px"]}x{rules["required_height_px"]} px; found {c["width"]}x{c["height"]}.')
            else:
                if c['width']<int(rules['min_width_px']) or c['height']<int(rules['min_height_px']) or c['width']>int(rules['max_width_px']) or c['height']>int(rules['max_height_px']): add(report,'errors','LULU_BOOKSTORE_COVER_DIMENSIONS',f'Lulu Bookstore ebook cover must be within {rules["min_width_px"]}x{rules["min_height_px"]} and {rules["max_width_px"]}x{rules["max_height_px"]}; found {c["width"]}x{c["height"]}.')
        except Exception as exc: add(report,'errors','RETAIL_COVER_INSPECT',str(exc),'distribution.global_distribution_cover_image/bookstore_cover_image')

    if not str(meta.get('author_bio_short','')).strip(): add(report,'warnings','AUTHOR_BIO_SHORT_MISSING','Prepare a short retailer author bio separately from the long About the Author section.')
    if not (meta.get('keywords') or []): add(report,'warnings','KEYWORDS_MISSING','Retail metadata keywords are not present.')
    if not (meta.get('bisac') or []): add(report,'warnings','BISAC_MISSING','No BISAC subject codes are present.')

    if fmt=='epub':
        if not meta.get('cover_image'): require(report,'INTERNAL_COVER_REQUIRED','The EPUB master must declare metadata.cover_image before RTP status.')
        limit=int(profile.get('internal_image_max_pixels',0) or 0); allowed=set(profile.get('internal_image_formats',[])); image_checks=[]
        for block in iter_image_blocks(book):
            src=str(block.get('src'))
            try:
                p=safe_asset_path(base,src)
                with PILImage.open(p) as im: w,h=im.size; f=(im.format or p.suffix.lstrip('.')).lower()
                px=w*h; image_checks.append({'src':src,'width':w,'height':h,'pixels':px,'format':f})
                if limit and px>limit: add(report,'errors','INTERIOR_IMAGE_TOO_LARGE',f'{src} is {px:,} pixels; house/profile gate is {limit:,}.')
                if allowed and f not in allowed: add(report,'warnings','INTERIOR_IMAGE_FORMAT',f'{src} uses {f}; preferred/allowed formats are {sorted(allowed)}.')
            except Exception as exc: add(report,'errors','INTERIOR_IMAGE_INSPECT',f'{src}: {exc}')
        report['checks']['interior_images']=image_checks
        if epub:
            ep=Path(epub).resolve()
            if not ep.exists(): add(report,'errors','EPUB_MISSING',f'EPUB not found: {ep}')
            else:
                size=ep.stat().st_size/(1024*1024); report['checks']['epub_size_mb']=round(size,3)
                if size>float(profile.get('epub_reject_risk_mb',500)): add(report,'errors','EPUB_FILE_SIZE_REJECT_RISK',f'EPUB is {size:.2f} MB; Lulu notes files over 500 MB may be rejected.')
                elif size>float(profile.get('epub_retail_warning_mb',100)): add(report,'warnings','EPUB_RETAIL_SIZE_WARNING',f'EPUB is {size:.2f} MB; general Lulu guidance warns about retailer rejection above 100 MB.')
                elif size>float(profile.get('epub_recommended_max_mb',50)): add(report,'warnings','EPUB_FILE_SIZE_RECOMMENDATION',f'EPUB is {size:.2f} MB; Lulu recommends keeping EPUB files below 50 MB.')
                if channel=='global_distribution':
                    try:
                        with zipfile.ZipFile(ep) as zf:
                            names=set(zf.namelist())
                            container=ET.fromstring(zf.read('META-INF/container.xml'))
                            opf=next(e.attrib['full-path'] for e in container.iter() if e.tag.endswith('rootfile'))
                            package=ET.fromstring(zf.read(opf)); ns={'o':'http://www.idpf.org/2007/opf'}
                            manifest={e.get('id'):e for e in package.findall('o:manifest/o:item',ns)}
                            spine=package.find('o:spine',ns)
                            item=manifest.get(spine.get('toc')) if spine is not None else None
                            if item is None or item.get('media-type')!='application/x-dtbncx+xml':
                                add(report,'errors','LULU_NCX_OPF','NCX must be declared in OPF and referenced by spine toc.')
                            else:
                                from posixpath import normpath,join,dirname
                                ncx=normpath(join(dirname(opf),item.get('href','')))
                                if ncx not in names:add(report,'errors','LULU_NCX_REQUIRED','Declared NCX file is missing.')
                                else:report['checks']['lulu_ncx']={'status':'PASS','files':[ncx]}
                    except Exception as exc: add(report,'errors','LULU_NCX_INSPECT',f'Could not inspect NCX packaging: {exc}')
                acc=accessibility_result or accessibility_preflight_audit(ep); report['checks']['accessibility_preflight']=acc
                if acc.get('status')=='FAIL': add(report,'errors','ACCESSIBILITY_PREFLIGHT_FAIL',f'Static accessibility preflight found {acc.get("blocking_issues",0)} blocking issue(s).')
                check=epubcheck_result or run_epubcheck(ep); report['checks']['epubcheck']=check
                if check.get('status')=='FAIL': add(report,'errors','EPUBCHECK_FAIL','Official EPUBCheck reported errors.')
                elif check.get('status')=='NOT_AVAILABLE': require(report,'EPUBCHECK_REQUIRED','EPUBCheck remains pending final technical confirmation; this never blocks complete editorial artifact delivery.')
                if check.get('status')=='PASS':
                    ver=str(check.get('version') or ''); m=re.match(r'(\\d+)',ver); min_major=int(profile.get('epubcheck_min_major',0) or 0)
                    if min_major and m and int(m.group(1))<min_major: add(report,'errors','EPUBCHECK_VERSION',f'Lulu release profile requires EPUBCheck {min_major}+; detected {ver}.')
                ace_source=ace_report_file or dist.get('ace_report_file')
                if ace_result is not None: ace=ace_result
                elif ace_source: ace=ingest_ace_report(ace_source,ep)
                else: ace=run_ace(ep)
                report['checks']['ace']=ace
                if ace.get('status')=='FAIL': add(report,'errors','ACE_FAIL','DAISY Ace failed on the exact release candidate.')
                elif ace.get('status')!='PASS': require(report,'ACE_FINAL_CONFIRMATION_REQUIRED','DAISY Ace PASS on the exact candidate is required alongside manual accessibility review. Pending/unavailable Ace never blocks complete editorial delivery.')
                claim=dist.get('accessibility_claim') or 'unspecified'
                if claim=='unspecified': require(report,'LULU_ACCESSIBILITY_DECLARATION','Choose a truthful accessibility declaration backed by automated and human review before RTP status.')
                elif claim=='accessible' and ace.get('status')!='PASS': require(report,'ACCESSIBLE_CLAIM_REQUIRES_ACE_PASS','An accessible claim requires DAISY Ace PASS on the exact candidate.')
        else: add(report,'info','EPUB_NOT_SUPPLIED','EPUB file-level release checks will run when a candidate is supplied.')
    elif fmt=='pdf_ebook':
        if pdf:
            pp=Path(pdf).resolve(); report['checks']['pdf_ebook']={'path':str(pp),'exists':pp.exists(),'size_mb':round(pp.stat().st_size/(1024*1024),3) if pp.exists() else None}
            if not pp.exists(): add(report,'errors','PDF_EBOOK_MISSING',f'PDF ebook candidate not found: {pp}')
        else: require(report,'PDF_EBOOK_REQUIRED','Supply the PDF ebook candidate before RTP status.')
        add(report,'info','PDF_EBOOK_VALIDATOR_SCOPE','EPUBCheck and DAISY Ace are not release gates for the PDF-ebook product. They may still be run on the companion EPUB artifact independently.')

    if review_attested: add(report,'info','PLATFORM_REVIEW_ATTESTED','Executing editor attested exact metadata matching and visual retail-cover review.')
    else:
        require(report,'HUMAN_METADATA_MATCH','Confirm title, subtitle, contributor name and applicable ISBN match exactly across artifacts and Lulu project metadata.')
        require(report,'HUMAN_COVER_REVIEW','Visually confirm the retail cover is a flat front-cover image and accurately represents the edition.')
    status='FAIL' if report['errors'] else ('REQUIRED' if report['required'] else 'PASS')
    report['summary']={'status':status,'errors':len(report['errors']),'required':len(report['required']),'warnings':len(report['warnings']),'info':len(report['info'])}
    return report


def main():
    ap=argparse.ArgumentParser(description='Lulu-specific digital release QA')
    ap.add_argument('book_json'); ap.add_argument('--epub'); ap.add_argument('--pdf'); ap.add_argument('--release-stage',choices=['draft','pre_isbn','final']); ap.add_argument('--platform-reviewed',action='store_true'); ap.add_argument('--ace-report-file'); ap.add_argument('--json-out')
    a=ap.parse_args(); r=platform_release_qa(a.book_json,epub=a.epub,pdf=a.pdf,release_stage=a.release_stage,review_attested=a.platform_reviewed,ace_report_file=a.ace_report_file)
    payload=json.dumps(r,indent=2,ensure_ascii=False)
    if a.json_out: Path(a.json_out).write_text(payload,encoding='utf-8')
    print(payload); st=r['summary']['status']; raise SystemExit(1 if st=='FAIL' else (2 if st=='REQUIRED' else 0))

if __name__=='__main__': main()

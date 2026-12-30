from pathlib import Path
import argparse,json
from build_epub import build as build_epub
from build_docx import build as build_docx
from common import load_book,slugify
from preflight import preflight
from editorial_language_qa import run as language_qa
from qa_report import build_report
from package_release import package_release

def main():
    ap=argparse.ArgumentParser(description='Build EN-US EPUB and editable DOCX only; channel-specific final organization uses package_delivery.py')
    ap.add_argument('book_json');ap.add_argument('--out-dir',required=True);ap.add_argument('--copyedit-attested',action='store_true'); ap.add_argument('--ace-report-file'); ap.add_argument('--run-ace',action='store_true'); ap.add_argument('--cover-layout',action='append',default=[]); ap.add_argument('--docx-profile',choices=['editable','lulu_conversion'],default='editable')
    a=ap.parse_args();book,_=load_book(a.book_json,validate_schema=True)
    if book['metadata']['language']!='en-US':raise ValueError('Lulu route requires en-US')
    if book.get('distribution',{}).get('publication_format','epub')!='epub':raise ValueError('This delivery profile requires EPUB, with DOCX as editable source')
    language=language_qa(a.book_json,locale='en-US',attested=a.copyedit_attested)
    if language['status']!='PASS':raise ValueError('Contextual editorial language QA is required before a full rebuild')
    pf=preflight(a.book_json)
    if pf['errors']:raise ValueError('Semantic preflight failed: '+str(pf['errors']))
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True);slug=slugify(book['metadata']['title'])
    epub=build_epub(a.book_json,out/(slug+'.epub'));docx=build_docx(a.book_json,out/(slug+'-kindle-source.docx'))
    qa=build_report(a.book_json,epub,docx,ace_report_file=a.ace_report_file,run_ace_authorized=a.run_ace,cover_layouts=a.cover_layout,docx_profile=a.docx_profile);qp=out/'qa-report.json';qp.write_text(json.dumps(qa,indent=2),encoding='utf-8')
    if qa['overall']['status']=='FAIL':raise SystemExit('QA failed; artifacts retained for correction, no package created')
    package=package_release(a.book_json,epub=epub,docx=docx,data_qa_files=[qp],out_dir=out,rtp_ready=False)
    print(epub);print(docx);print(package)
    if qa['overall']['status']=='FAIL':raise SystemExit(1)
if __name__=='__main__':main()

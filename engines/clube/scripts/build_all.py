"""Build the inherited PDF/EPUB/DOCX editorial package using Clube geometry."""
import argparse, json
from pathlib import Path
from common import load_book
from preflight import preflight
from build_pdf import build as build_pdf
from build_epub import build as build_epub
from build_docx import build as build_docx
from platform_profile import resolve_print, validate_channels
from clube_qa import build_report
from editorial_language_qa import run as language_qa
from validate_typography_profile import validate as typography

def build(book_path, out_dir, formats=('pdf','epub','docx'), print_interior=False, evidence=None):
    book,_=load_book(book_path); validate_channels(book)
    if book['metadata']['language']!='pt-BR': raise ValueError('This library profile requires pt-BR')
    pf=preflight(book_path)
    if pf['errors']: raise ValueError('Semantic preflight failed: '+json.dumps(pf['errors'],ensure_ascii=False))
    if print_interior: resolve_print(book)
    out=Path(out_dir).resolve(); out.mkdir(parents=True,exist_ok=True)
    artifacts={}; builders={'pdf':build_pdf,'epub':build_epub,'docx':build_docx}
    names={'pdf':'book-digital.pdf','epub':'book.epub','docx':'book-source.docx'}
    for kind in formats: artifacts[kind]=builders[kind](book_path,out/names[kind])
    if print_interior: artifacts['print']=build_pdf(book_path,out/'interior.pdf',print_mode=True)
    extra=[]
    language=language_qa(book_path,locale='pt-BR',attested=False)
    for name,payload in [('semantic-preflight.json',pf),('language-qa.json',language)]:
        path=out/name; path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); extra.append(path)
    report=build_report(book_path,artifacts,evidence,qa_dir=out/'qa')
    report['language_qa']=language
    if language['status']=='FAIL': report['structural_status']='FAIL'
    if all(k in artifacts for k in ('pdf','epub','docx')):
        result=typography(artifacts['pdf'],artifacts['docx'],artifacts['epub'],Path(__file__).resolve().parents[1]/'config/editorial_defaults.json',artifacts.get('print'))
        path=out/'typography-qa.json'; path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); extra.append(path)
        present={b.get('type') for section in book.get('chapters',[])+book.get('front_matter',[])+book.get('back_matter',[]) for b in section.get('blocks',[])}
        for level,kind in [('H2','heading2'),('H3','heading3')]:
            if kind not in present: result['errors']=[e for e in result['errors'] if 'does not contain configured '+level not in e]
        result['status']='FAIL' if result['errors'] else 'PASS'
        path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        report['typography']=result
        if result['status']=='FAIL': report['structural_status']='FAIL'
    path=out/'qa-report.json'; path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return artifacts, report, out

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('book_json'); ap.add_argument('--out-dir',required=True)
    ap.add_argument('--formats',nargs='+',choices=['pdf','epub','docx'],default=['pdf','epub','docx'])
    ap.add_argument('--print-interior',action='store_true'); ap.add_argument('--evidence')
    args=ap.parse_args(); artifacts,report,stage=build(args.book_json,args.out_dir,args.formats,args.print_interior,args.evidence)
    print(json.dumps({'artifacts':{k:str(v) for k,v in artifacts.items()},'staging_dir':str(stage),'structural_status':report['structural_status'],'RTP_READY':report['RTP_READY'],'delivery_archive_created':False},indent=2))
    raise SystemExit(1 if report['structural_status']=='FAIL' else 0)

if __name__=='__main__': main()

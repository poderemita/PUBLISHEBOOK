"""Intermediate eBook candidate builder; final layout uses package_delivery.py."""
from pathlib import Path
import argparse,json,zipfile,os,tempfile
from common import load_book,slugify,safe_asset_path

def package_release(book_json,*,epub,docx,out_dir,data_qa_files=(),rtp_ready=False,release_report=None,pdf=None,pdf_print=None):
    if pdf or pdf_print:raise ValueError('This eBook delivery accepts DOCX and EPUB only')
    if rtp_ready:raise ValueError('Use reconciled MASTER and package_delivery.py for final readiness')
    book,base=load_book(book_json,validate_schema=True);slug=slugify(book['metadata']['title']);out=Path(out_dir);out.mkdir(parents=True,exist_ok=True)
    target=out/(slug+'-lulu.zip');epub=Path(epub);docx=Path(docx);dist=book.get('distribution',{})
    entries={'Digital/Global Distribution/'+epub.name:epub,'Editable/'+docx.name:docx}
    for channel,key in [('Bookstore','bookstore_cover_image'),('Global Distribution','global_distribution_cover_image')]:
        value=dist.get(key)
        if value:
            source=safe_asset_path(base,value)
            if source.exists():entries['Digital/'+channel+'/'+source.name]=source
    # QA reports stay beside the intermediate candidate, outside user-facing ZIPs.
    for report in data_qa_files:
        if not Path(report).is_file():raise ValueError('Missing candidate QA report: '+str(report))
    fd,tmp=tempfile.mkstemp(prefix='candidate-',suffix='.zip',dir=out);os.close(fd);tmp=Path(tmp)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for name,source in entries.items():z.write(source,name)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():raise ValueError('Intermediate ZIP CRC failure')
        os.replace(tmp,target)
    finally:
        if tmp.exists():tmp.unlink()
    return target

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('book_json');ap.add_argument('--epub',required=True);ap.add_argument('--docx',required=True);ap.add_argument('--out-dir',required=True);a=ap.parse_args();print(package_release(a.book_json,epub=a.epub,docx=a.docx,out_dir=a.out_dir))
if __name__=='__main__':main()

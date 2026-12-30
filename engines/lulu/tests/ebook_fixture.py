"""Small valid delivery fixtures; not EPUBCheck publication samples."""
import json,zipfile
from pathlib import Path
from PIL import Image
from docx import Document

def create(project):
    title=Path(project)/'Lulu/EN-US/Example Book';title.mkdir(parents=True)
    source=Path(project)/'Work Files/Lulu/Technical/Example Book/book.json';source.parent.mkdir(parents=True);source.write_text(json.dumps({'metadata':{'title':'Example Book','author':'Example Author','edition':'1','language':'en-US'}}),encoding='utf-8')
    products=[];covers=[];epub_path=None
    for folder,size in [('Bookstore',(625,1000)),('Global Distribution',(612,792))]:
        base=title/'Images';base.mkdir(exist_ok=True)
        if folder=='Global Distribution':
            epub=title/'Example-Book.epub'
            with zipfile.ZipFile(epub,'w') as z:
                z.writestr('META-INF/container.xml','<container><rootfiles><rootfile full-path="EPUB/package.opf"/></rootfiles></container>')
                z.writestr('EPUB/package.opf','<package xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title>Example Book</dc:title><dc:creator>Example Author</dc:creator><dc:language>en-US</dc:language></metadata></package>')
            epub_path=epub
        image=base/('cover-'+folder+'.jpg');Image.new('RGB',size,'white').save(image)
        for path,role in ([(epub,'ebook')] if folder=='Global Distribution' else []):
            rel=path.relative_to(title).as_posix();products.append({'path':rel,'canonical_path':rel,'role':role})
        for path,role in [(image,'ebook_upload_cover')]:
            rel=path.relative_to(title).as_posix();products.append({'path':rel,'canonical_path':rel,'role':role})
        covers.append({'path':image.relative_to(title).as_posix(),'pixels':list(size),'mode':'RGB','channel':'bookstore' if folder=='Bookstore' else 'global_distribution'})
    docx=title/'Example-Book.docx';doc=Document();doc.core_properties.language='en-US';doc.core_properties.title='Example Book';doc.core_properties.author='Example Author';doc.save(docx)
    rel=docx.relative_to(title).as_posix();products.append({'path':rel,'canonical_path':rel,'role':'editable'})
    canonical=epub_path.relative_to(title).as_posix()
    data={'schema_version':1,'identity':{'platform':'Lulu','language':'en-US','title':'Example Book','author':'Example Author','edition':'1'},'covers':{'images':covers},'sources':{'semantic_master':'../../../Work Files/Lulu/Technical/Example Book/book.json','required_assets':[]},'approval':{'submission_ready':False,'RTP_READY':False},'products':products,'files':{},'delivery_contract':{'archive':{'canonical_filename':'example-book.zip'},'epub':{'canonical_path':canonical,'channels':['bookstore','global_distribution']}}}
    return title,source,epub_path,data

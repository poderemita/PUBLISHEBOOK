"""Validate a canonical title folder and write technical integrity evidence."""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
import argparse, hashlib, json, zipfile
import re
from xml.etree import ElementTree as ET

ROUTES = {'Clube de Autores': 'pt-BR'}

def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''): h.update(block)
    return h.hexdigest()

def local(title, value):
    if not isinstance(value, str) or not value or '\\' in value:
        raise ValueError('Expected portable relative path')
    rel = PurePosixPath(value)
    if rel.is_absolute() or '..' in rel.parts or ':' in value:
        raise ValueError('Path escapes title: '+value)
    path = title.joinpath(*rel.parts)
    if not path.resolve().is_relative_to(title.resolve()):
        raise ValueError('Linked path escapes title: '+value)
    return path

def project_file(title, value):
    """Resolve a semantic source or technical asset inside the Clube project root."""
    if not isinstance(value, str) or not value or '\\' in value or ':' in value:
        raise ValueError('Expected portable project-relative path')
    rel = PurePosixPath(value)
    if rel.is_absolute():
        raise ValueError('Path escapes Clube project: '+value)
    path = title.joinpath(*rel.parts).resolve(strict=True)
    if not (path.is_relative_to(title.resolve()) or path.is_relative_to((title.parent.parent/'Work Files'/'Clube de Autores').resolve())):
        raise ValueError('Path escapes Clube project: '+value)
    if path.is_symlink() or not path.is_file():
        raise ValueError('Missing regular project file: '+value)
    return path

def validate(title_dir):
    title = Path(title_dir).resolve(strict=True)
    platform = title.parent.name
    if platform not in ROUTES:
        raise ValueError('Title must be directly under Clube de Autores')
    data = json.loads((title/'MASTER.json').read_text(encoding='utf-8-sig'))
    required = ['schema_version','identity','print','covers','template','sources','approval','products','files']
    if any(k not in data for k in required) or data['schema_version'] != 1:
        raise ValueError('Incomplete or unsupported MASTER.json')
    identity = data['identity']
    if identity.get('platform') != platform or identity.get('language') != ROUTES[platform]:
        raise ValueError('Master platform/language mismatch')
    if any(not identity.get(k) for k in ['title','author','edition']):
        raise ValueError('Missing book identity')
    if not (title/'Images').is_dir():
        raise ValueError('The canonical title folder must contain Images/')
    for gate in ['submission_ready','RTP_READY','physical_proof_reviewed']:
        if not isinstance(data['approval'].get(gate), bool):
            raise ValueError('Gate must be boolean: '+gate)
    entries = {}
    for path in sorted(title.rglob('*')):
        if path.is_symlink() or (hasattr(path,'is_junction') and path.is_junction()):
            raise ValueError('Links are not portable')
        if path.is_file() and path.name != 'MASTER.json':
            entries[path.relative_to(title).as_posix()] = {'bytes':path.stat().st_size,'sha256':digest(path)}
    # The canonical title folder contains delivery products. The master may
    # also inventory semantic sources and technical evidence in Technical/<title>.
    for rel in data['files']:
        if rel in entries:
            continue
        external = project_file(title, rel)
        entries[rel] = {'bytes':external.stat().st_size,'sha256':digest(external)}
    if entries != data['files']:
        raise ValueError('Master file inventory/hashes differ from title and technical project')
    if not data['products']:
        raise ValueError('Missing deliverable products')
    for product in data['products']:
        if product.get('canonical_path',product.get('path'))!=product.get('path'):
            raise ValueError('Product path differs from its canonical_path')
        if product.get('path') not in entries or not product.get('role'):
            raise ValueError('Invalid product reference')
        role=product['role']; rel=PurePosixPath(product['path'])
        if role in {'reading_pdf','print_interior','epub','editable_docx'} and len(rel.parts)!=1:
            raise ValueError(f'{role} must be directly in the title folder')
        if role=='ebook_upload_cover' and (not rel.parts or rel.parts[0]!='Images'):
            raise ValueError('The upload cover must be stored under Images/')
        if re.search(r'(^|[-_. ])(final|revis[aã]o|revision|candidato|candidate|draft|rev)([-_. ]|$)',rel.stem,re.I):
            raise ValueError('Deliverable filenames cannot encode revision/final/candidate status: '+product['path'])
        artifact=local(title,product['path'])
        if artifact.suffix.lower()=='.epub':
            with zipfile.ZipFile(artifact) as z:
                container=ET.fromstring(z.read('META-INF/container.xml'))
                opf=next(e.attrib['full-path'] for e in container.iter() if e.tag.endswith('rootfile'))
                languages=[e.text for e in ET.fromstring(z.read(opf)).iter() if e.tag=='{http://purl.org/dc/elements/1.1/}language']
                if not languages or any(v.lower()!=identity['language'].lower() for v in languages):
                    raise ValueError('EPUB language differs from platform route')
        if artifact.suffix.lower()=='.docx':
            with zipfile.ZipFile(artifact) as z:
                core=ET.fromstring(z.read('docProps/core.xml'))
                languages=[e.text for e in core.iter() if e.tag=='{http://purl.org/dc/elements/1.1/}language']
                if languages and any(v.lower()!=identity['language'].lower() for v in languages):
                    raise ValueError('DOCX declared language differs from platform route')
    source = project_file(title, data['sources']['semantic_master'])
    book = json.loads(source.read_text(encoding='utf-8-sig'))
    meta = book['metadata']
    if meta['language'].lower() != identity['language'].lower() or meta['title'] != identity['title']:
        raise ValueError('Semantic source identity differs from delivery')
    for value in data['sources'].get('required_assets',[]):
        if not project_file(title,value).is_file(): raise ValueError('Missing source asset: '+value)
    # Deterministic file measurements are checked when the relevant library is present.
    physical = data['print']
    if physical.get('interior'):
        if not isinstance(physical.get('page_count'),int) or physical['page_count'] <= 0:
            raise ValueError('Invalid print pagination')
        interior = local(title,physical['interior'])
        if digest(interior) != physical.get('interior_sha256'):
            raise ValueError('Print interior hash mismatch')
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ValueError('pypdf required to verify print pagination/dimensions')
        reader = PdfReader(interior)
        if len(reader.pages) != physical['page_count']: raise ValueError('Print pagination mismatch')
        for page in reader.pages:
            measured = [float(page.mediabox.width)*25.4/72,float(page.mediabox.height)*25.4/72]
            if any(abs(a-b)>0.05 for a,b in zip(measured,physical['pdf_canvas_mm'])):
                raise ValueError('Print canvas mismatch')
    if data['covers'].get('images'):
        try: from PIL import Image
        except ImportError: raise ValueError('Pillow required to verify image measurements')
        for item in data['covers']['images']:
            with Image.open(local(title,item['path'])) as image:
                if list(image.size)!=item['pixels'] or image.mode!=item['mode']:
                    raise ValueError('Cover dimensions/color mismatch')
    return data,entries

def deliver(title_dir):
    title=Path(title_dir).resolve(strict=True)
    data,entries=validate(title)
    platform=title.parent
    technical=platform.parent/'Work Files'/'Clube de Autores'/'Technical'/title.name
    technical.mkdir(parents=True,exist_ok=True)
    report={'title':data['identity']['title'],'platform':'Clube de Autores',
            'language':data['identity']['language'],'files':entries,
            'master_sha256':digest(title/'MASTER.json'),
            'canonical_folder':str(title),'integrity_status':'PASS',
            'publication_readiness_checked':False,'delivery_archive_created':False}
    target=technical/'delivery-integrity.json'
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return target

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--title-dir',required=True);a=p.parse_args()
    print(deliver(a.title_dir))

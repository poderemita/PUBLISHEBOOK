"""Validate and package a title under its exclusive platform/language route."""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
import argparse, hashlib, json, os, shutil, tempfile, zipfile
from xml.etree import ElementTree as ET

ROUTES = {'Lulu': ('EN-US', 'en-US')}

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
    if not isinstance(value,str) or not value or '\\' in value or ':' in value:
        raise ValueError('Expected portable project-relative path')
    rel=PurePosixPath(value)
    if rel.is_absolute(): raise ValueError('Absolute source path prohibited')
    target=title.joinpath(*rel.parts).resolve(strict=True)
    protected=title.parents[2]/'Work Files'/'Lulu'
    if not (target.is_relative_to(title.resolve()) or target.is_relative_to(protected.resolve())):
        raise ValueError('Source outside title or designated Lulu maintenance subtree')
    if not target.is_file(): raise ValueError('Source is not a file')
    return target

def validate(title_dir):
    title = Path(title_dir).resolve(strict=True)
    platform = title.parent.parent.name
    if platform not in ROUTES or title.parent.name != ROUTES[platform][0]:
        raise ValueError('Required routes: Clube de Autores/PT-BR or Lulu/EN-US')
    data = json.loads((title/'MASTER.json').read_text(encoding='utf-8-sig'))
    required = ['schema_version','identity','covers','sources','approval','products','files']
    if any(k not in data for k in required) or data['schema_version'] != 1:
        raise ValueError('Incomplete or unsupported MASTER.json')
    identity = data['identity']
    if identity.get('platform') != platform or identity.get('language') != ROUTES[platform][1]:
        raise ValueError('Master platform/language mismatch')
    if any(not identity.get(k) for k in ['title','author','edition']):
        raise ValueError('Missing book identity')
    for gate in ['submission_ready','RTP_READY']:
        if not isinstance(data['approval'].get(gate), bool):
            raise ValueError('Gate must be boolean: '+gate)
    entries = {}
    for path in sorted(title.rglob('*')):
        if path.is_symlink() or (hasattr(path,'is_junction') and path.is_junction()):
            raise ValueError('Links are not portable')
        if path.is_file() and path.name != 'MASTER.json':
            entries[path.relative_to(title).as_posix()] = {'bytes':path.stat().st_size,'sha256':digest(path)}
    for rel in data['files']:
        if rel not in entries:
            external=project_file(title,rel)
            entries[rel]={'bytes':external.stat().st_size,'sha256':digest(external)}
    if entries != data['files']:
        raise ValueError('Master file inventory/hashes differ from title')
    if not data['products']:
        raise ValueError('Missing deliverable products')
    for product in data['products']:
        if product.get('canonical_path',product.get('path'))!=product.get('path'):
            raise ValueError('Product path differs from its canonical_path')
        if product.get('path') not in entries or not product.get('role'):
            raise ValueError('Invalid product reference')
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
    # This installation delivers eBooks only; no PDF/print products enter final ZIPs.
    for product in data['products']:
        if product['path'].lower().endswith('.pdf') or product.get('role') in {'print_interior','print_full_wrap','reading_pdf'}:
            raise ValueError('DOCX/EPUB-only delivery rejects PDF and print products')
    if any(name.lower().endswith('.pdf') for name in entries):
        raise ValueError('PDF files are excluded from the final eBook delivery')
    for replica in data.get('delivery_contract',{}).get('upload_replicas',[]):
        canonical=local(title,replica['canonical_path']); copy=local(title,replica['path'])
        if canonical.read_bytes()!=copy.read_bytes():
            raise ValueError('Channel EPUB replica differs from canonical EPUB')
    if data['covers'].get('images'):
        try: from PIL import Image
        except ImportError: raise ValueError('Pillow required to verify image measurements')
        for item in data['covers']['images']:
            with Image.open(local(title,item['path'])) as image:
                if list(image.size)!=item['pixels'] or image.mode!=item['mode']:
                    raise ValueError('Cover dimensions/color mismatch')
    from ebook_delivery_contract import enforce
    enforce(title, data)
    return data,entries

def package(title_dir,zip_name):
    title=Path(title_dir).resolve(strict=True)
    if Path(zip_name).name!=zip_name or '/' in zip_name or '\\' in zip_name or not zip_name.endswith('.zip'):
        raise ValueError('zip-name must be a plain .zip filename')
    data,entries=validate(title)
    if data.get('delivery_contract',{}).get('archive',{}).get('enabled',True) is False:
        raise ValueError('Loose-file delivery forbids a delivery ZIP')
    canonical_zip=data.get('delivery_contract',{}).get('archive',{}).get('canonical_filename')
    if canonical_zip and zip_name!=canonical_zip:
        raise ValueError('Archive path changed from its canonical filename')
    if '-RTP' in zip_name and not data['approval']['RTP_READY']:
        raise ValueError('RTP archive name requires verified readiness')
    entries={key:value for key,value in entries.items() if not key.startswith('../')}
    entries['MASTER.json']={'bytes':(title/'MASTER.json').stat().st_size,'sha256':digest(title/'MASTER.json')}
    language=title.parent; platform=language.parent; project=platform.parent
    work=project/'Work Files'/platform.name/language.name/title.name
    work.mkdir(parents=True,exist_ok=True)
    target=language/zip_name
    fd,tmp=tempfile.mkstemp(prefix='delivery-',suffix='.zip',dir=work);os.close(fd);tmp=Path(tmp)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for name in entries:z.write(title/name,name)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() or set(z.namelist())!=set(entries):raise ValueError('CRC or ZIP entries mismatch')
            for name,item in entries.items():
                raw=z.read(name)
                if len(raw)!=item['bytes'] or hashlib.sha256(raw).hexdigest()!=item['sha256']:
                    raise ValueError('ZIP entry hash mismatch')
        current={p.relative_to(title).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p)} for p in title.rglob('*') if p.is_file()}
        if current!=entries:raise ValueError('Folder changed during packaging')
        if target.exists():
            if not target.is_file() or target.is_symlink():raise ValueError('Existing ZIP must be a regular file')
            # Routine repackaging creates no history. Protect an actually recorded approval.
            old_sha=digest(target)
            approvals=data.get('release_history',{})
            recorded=[approvals.get(k) for k in ['current_approved','previous_approved']]
            if any(isinstance(r,dict) and r.get('package_sha256')==old_sha for r in recorded):
                retained=[]
                for history_root in [project/'Previous Versions',project/'Work Files'/'Previous Versions']:
                    if history_root.exists():
                        retained.extend(p for p in history_root.rglob('*.zip') if not p.is_symlink() and p.is_file() and digest(p)==old_sha)
                if not retained and digest(tmp)!=old_sha:
                    raise ValueError('Preserve the recorded approved ZIP once before replacing its only copy; do not create an extracted duplicate tree')
        os.replace(tmp,target)
        (work/'delivery-integrity.json').write_text(json.dumps({'zip_sha256':digest(target),'files':entries,'crc_and_folder_match':True,'publication_readiness_checked':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        return target
    finally:
        if tmp.exists():tmp.unlink()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--title-dir',required=True);p.add_argument('--zip-name',required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args()
    if a.validate_only:validate(a.title_dir);print('MASTER PASS')
    else:print(package(a.title_dir,a.zip_name))

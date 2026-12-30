"""Final eBook delivery contract and exact-artifact readiness evidence."""
import hashlib,json,zipfile
from xml.etree import ElementTree as ET
from docx import Document
from pathlib import Path
from PIL import Image
from jsonschema import Draft202012Validator

ROOT=Path(__file__).resolve().parents[1]
CHANNELS={'bookstore':'Bookstore','global_distribution':'Global Distribution'}
GATES=('epubcheck','ace','reading','typography','docx','editorial_parity','cover','human_reading','human_accessibility','metadata_review','lulu_preview','upload_profile')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def evidence_readiness(title,data):
    """Evidence paths are relative to project root; artifacts are relative to title.

    Automated and human reports use status PASS only when the stated check passed.
    Human reports also identify reviewer and reviewed_at. All current EPUB, DOCX
    and channel-cover hashes must be listed, so an artifact change invalidates a gate.
    """
    title=Path(title).resolve(); project=title.parents[2]
    artifacts={p['path']:sha(title/p['path']) for p in data['products'] if Path(p['path']).suffix.lower() in {'.epub','.docx','.jpg','.jpeg','.png'}}
    artifacts[data['sources']['semantic_master']]=sha(title/data['sources']['semantic_master'])
    def check(key):
        record=data.get('validation_evidence',{}).get(key)
        if not record:return False,'MISSING'
        try:
            path=(project/record['path']).resolve()
            if not path.is_relative_to(project) or sha(path)!=record['sha256']:return False,'REPORT_HASH_MISMATCH'
            report=json.loads(path.read_text(encoding='utf-8-sig'))
            if report.get('status')!='PASS':return False,report.get('status','MISSING_STATUS')
            if report.get('gate')!=key or report.get('result',{}).get('status')!='PASS':return False,'CHECK_RESULT_MISSING'
            if report.get('artifacts')!=artifacts:return False,'ARTIFACT_HASH_MISMATCH'
            if key in {'human_reading','human_accessibility','metadata_review','lulu_preview','upload_profile'} and not all(report.get(k) for k in ('reviewer','reviewed_at','review_notes')):return False,'REVIEW_PROVENANCE_MISSING'
            if key=='ace':
                from run_ace import ingest_ace_report
                epub=title/data['delivery_contract']['epub']['canonical_path']
                raw=(project/report['ace_report_file']).resolve()
                if not raw.is_relative_to(project) or ingest_ace_report(raw,epub).get('status')!='PASS':return False,'ACE_PROVENANCE_INVALID'
            return True,'PASS'
        except Exception as exc:return False,'INVALID: '+str(exc)
    checks={key:check(key) for key in GATES}
    result={}
    for channel in CHANNELS:
        gates=dict(checks)
        gates['platform']=check('platform_'+channel)
        if channel=='global_distribution':
            gates['isbn']=check('isbn')
            from platform_release_qa import valid_isbn13
            meta=json.loads((title/data['sources']['semantic_master']).read_text(encoding='utf-8-sig'))['metadata']
            if not valid_isbn13(meta.get('isbn')):gates['isbn']=(False,'VALID_EPUB_ISBN_REQUIRED')
        result[channel]={'ready':all(v[0] for v in gates.values()),'gates':{k:v[1] for k,v in gates.items()}}
    return result

def enforce(title,data):
    title=Path(title)
    errors=sorted(Draft202012Validator(json.loads((ROOT/'schemas/delivery-master.schema.json').read_text(encoding='utf-8'))).iter_errors(data),key=lambda e:str(e.path))
    if errors:raise ValueError('Delivery schema: '+errors[0].message)
    book=json.loads((title/data['sources']['semantic_master']).read_text(encoding='utf-8-sig'))['metadata']
    for key in ('title','author','edition','language'):
        if book.get(key)!=data['identity'].get(key):raise ValueError('Semantic metadata mismatch: '+key)
    for key in ('subtitle','publication_year','volume'):
        if key in data['identity'] and book.get(key)!=data['identity'][key]:raise ValueError('Semantic metadata mismatch: '+key)
    products=data['products']; paths=[p['path'] for p in products]
    if len(paths)!=len(set(paths)):raise ValueError('Duplicate product path')
    epubs={};covers={}
    epub_paths=[p for p in paths if Path(p).suffix.lower()=='.epub']
    canonical=contract=data.get('delivery_contract',{}).get('epub',{}).get('canonical_path')
    if len(epub_paths)!=1 or not canonical or epub_paths[0]!=canonical:
        raise ValueError('Delivery requires exactly one canonical EPUB shared by both channels')
    on_disk_epubs=[p.relative_to(title).as_posix() for p in title.rglob('*.epub') if p.is_file()]
    if sorted(on_disk_epubs)!=sorted(epub_paths):
        raise ValueError('Delivery tree contains an unregistered or duplicate EPUB')
    if len(Path(canonical).parts)!=1:
        raise ValueError('Canonical EPUB must be directly in title folder')
    if set(data.get('delivery_contract',{}).get('epub',{}).get('channels',[]))!=set(CHANNELS):
        raise ValueError('Canonical EPUB must declare both Bookstore and Global Distribution channels')
    if data.get('delivery_contract',{}).get('upload_replicas'):
        raise ValueError('EPUB upload replicas are prohibited')
    for channel,folder in CHANNELS.items():
        cs=[item['path'] for item in data['covers']['images'] if item.get('channel')==channel and item['path'].startswith('Images/')]
        if len(cs)!=1:raise ValueError('Required exactly one cover for channel: '+channel)
        epubs[channel]=canonical;covers[channel]=cs[0]
        with Image.open(title/cs[0]) as im:
            w,h=im.size
            if im.mode!='RGB' or im.format not in {'JPEG','PNG'}:raise ValueError('Channel cover must be RGB JPG/PNG')
            if channel=='global_distribution' and (w,h)!=(612,792):raise ValueError('Global cover profile requires 612x792; uploader confirmation remains separate')
            if channel=='bookstore' and not (625<=w<=10000 and 1000<=h<=10000):raise ValueError('Bookstore cover outside configured profile')
        if (title/cs[0]).stat().st_size>5*1024*1024:raise ValueError('Channel cover exceeds 5 MB')
    docxs=[p for p in paths if len(Path(p).parts)==1 and Path(p).suffix.lower()=='.docx']
    if len(docxs)!=1:raise ValueError('Required one canonical editable DOCX')
    if set(paths)!=set(epubs.values())|set(covers.values())|set(docxs):raise ValueError('Unsupported or duplicate final product; register unique sources under sources')
    docmeta=Document(title/docxs[0]).core_properties
    if docmeta.title!=book['title'] or docmeta.author!=book['author']:raise ValueError('DOCX core title/author mismatch')
    with zipfile.ZipFile(title/canonical) as archive:
        container=ET.fromstring(archive.read('META-INF/container.xml'))
        opf=next(e.attrib['full-path'] for e in container.iter() if e.tag.endswith('rootfile'))
        metadata=ET.fromstring(archive.read(opf));dc='{http://purl.org/dc/elements/1.1/}'
        for element,key in [('title','title'),('creator','author')]:
            found=metadata.find('.//'+dc+element)
            if found is None or found.text!=book[key]:raise ValueError('EPUB metadata mismatch: '+key)
    binding=data['covers'].get('editorial_binding')
    if binding:
        snapshot={k:book[k] for k in ('title','subtitle','author','edition','publication_year','volume') if book.get(k) is not None}
        if binding.get('metadata_snapshot')!=snapshot:raise ValueError('Cover editorial metadata binding is stale')
        if binding.get('renders')!={p:sha(title/p) for p in covers.values()}:raise ValueError('Cover render binding is stale')
    if data.get('identifier_record',{}).get('isbn',book.get('isbn'))!=book.get('isbn'):raise ValueError('Edition ISBN registry differs from semantic source')
    if any(p.get('canonical_path')!=p['path'] for p in products):raise ValueError('Every product requires its stable canonical_path')
    if data['approval']['submission_ready'] or data['approval']['RTP_READY']:
        if not binding or binding.get('open_issues'):raise ValueError('Readiness requires reconciled cover metadata and no open cover issue')
        readiness=evidence_readiness(title,data)
        if not all(r['ready'] for r in readiness.values()):raise ValueError('Readiness requires current hash-bound reports and external review evidence: '+json.dumps(readiness))

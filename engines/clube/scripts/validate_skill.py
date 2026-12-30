"""Validate package structure and local Markdown references, without network."""
from pathlib import Path
import json, re, subprocess, sys

try:
    import yaml
except ImportError:
    yaml = None

ROOT=Path(__file__).resolve().parents[1]

def validate(root=ROOT):
    root=Path(root); errors=[]
    text=(root/'profile.md').read_text(encoding='utf-8')
    match=re.match(r'^---\s*\n(.*?)\n---',text,re.S)
    if match and yaml:
        data=yaml.safe_load(match.group(1)) or {}
    elif match:
        # The native frontmatter contract uses simple scalar name/description fields.
        fields={}
        for key in ('name','description'):
            value=re.search(r'^'+key+r':\s*(.+?)\s*$',match.group(1),re.M)
            if value: fields[key]=value.group(1).strip('"\'')
        data=fields
    else:
        data={}
    if data.get('name')!='clube-ebooks' or not data.get('description'): errors.append('Invalid skill frontmatter')
    for path in root.rglob('*.json'):
        try: json.loads(path.read_text(encoding='utf-8'))
        except Exception as exc: errors.append(str(path)+': '+str(exc))
    for path in root.rglob('*.md'):
        content=path.read_text(encoding='utf-8')
        for dest in re.findall(r'\]\(([^)]+)\)',content):
            if dest.startswith(('https://','http://','#')): continue
            dest=dest.split('#')[0]
            if not (path.parent/dest).is_file(): errors.append(str(path.relative_to(root))+': missing '+dest)
    # Critical concrete resource dependencies must resolve.
    for required in ['scripts/build_all.py','scripts/preflight.py','scripts/clube_qa.py','scripts/clube.py','scripts/package_delivery.py',
                     'schemas/book.schema.json','config/platform-clube.json','config/quality-control.json','tests/test_clube.py']:
        if not (root/required).is_file(): errors.append('Missing required '+required)
    try:
        control=json.loads((root/'config/quality-control.json').read_text(encoding='utf-8'))
        if control.get('skill')!='clube-ebooks' or control.get('scope',{}).get('language')!='pt-BR':
            errors.append('Invalid quality-control scope')
    except Exception as exc:
        errors.append('Invalid quality-control JSON: '+str(exc))
    if subprocess.run([sys.executable,str(root/'scripts/clube.py'),'--help'],stdout=subprocess.DEVNULL).returncode:
        errors.append('Clube control CLI help failed')
    if subprocess.run([sys.executable,str(root/'tests/test_stable_delivery.py')]).returncode: errors.append('Stable-delivery regression failed')
    return {'status':'FAIL' if errors else 'PASS','errors':errors}

if __name__=='__main__':
    result=validate(); print(json.dumps(result,indent=2)); raise SystemExit(1 if result['errors'] else 0)

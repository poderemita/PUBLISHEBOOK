import ast
#!/usr/bin/env python3
from pathlib import Path
import json,py_compile,subprocess,sys
root=Path(__file__).resolve().parents[1]; errors=[]
required=['profile.md','README.md','config/event-loop.json','config/editorial_defaults.json','config/quality-control.json','references/sequential-event-loop.md','references/cover-specs.md','scripts/event_loop.py','scripts/lulu.py','scripts/run_event_loop_regression.py','scripts/new_project.py','scripts/build_all.py','scripts/preflight.py','scripts/package_release.py','scripts/validate_cover_layout.py','scripts/validate_typography_profile.py','templates/cover-layout.json','tests/test_cover_layout.py','tests/test_localized_edition_and_epubcheck.py','tests/test_typography_profile.py']
for rel in required:
 if not (root/rel).exists(): errors.append('Missing '+rel)
for p in (root/'scripts').glob('*.py'):
 try: ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
 except Exception as e: errors.append(f'Compile {p.name}: {e}')
try: json.loads((root/'config/event-loop.json').read_text(encoding='utf-8'))
except Exception as e: errors.append('Invalid event-loop config: '+str(e))
try:
 control=json.loads((root/'config/quality-control.json').read_text(encoding='utf-8'))
 if control.get('skill')!='lulu-ebooks' or not control.get('commands'): errors.append('Invalid quality-control config contract')
except Exception as e: errors.append('Invalid quality-control config: '+str(e))
if subprocess.run([sys.executable,str(root/'scripts/lulu.py'),'--help'],stdout=subprocess.DEVNULL).returncode: errors.append('Lulu control CLI help failed')
if subprocess.run([sys.executable,str(root/'scripts/run_event_loop_regression.py')]).returncode: errors.append('Event-loop regression failed')
if subprocess.run([sys.executable,str(root/'tests/test_cover_layout.py')]).returncode: errors.append('Cover-layout regression failed')
if subprocess.run([sys.executable,str(root/'tests/test_localized_edition_and_epubcheck.py')]).returncode: errors.append('Localized edition and EPUBCheck regression failed')
if subprocess.run([sys.executable,str(root/'tests/test_typography_profile.py')]).returncode: errors.append('Cross-format typography regression failed')
# __HARDENING_INTEGRATED__
for rel in ['config/hardening.json','scripts/hardening_core.py','scripts/prompt_lint.py','scripts/run_hardening_regression.py','templates/variation-contract.json','templates/decision-fingerprint.json','templates/delivery-dag.json']:
    if not (root/rel).exists(): errors.append('Missing hardening file: '+rel)
for sc in ['prompt_lint.py','run_hardening_regression.py']:
    if subprocess.run([sys.executable,str(root/'scripts'/sc)],stdout=subprocess.DEVNULL).returncode: errors.append('Hardening check failed: '+sc)

if subprocess.run([sys.executable,str(root/'tests/test_stable_delivery.py')]).returncode: errors.append('Stable-delivery regression failed')
if subprocess.run([sys.executable,str(root/'tests/test_ebook_contract.py')]).returncode: errors.append('eBook contract regression failed')
if subprocess.run([sys.executable,str(root/'tests/test_editorial_parity.py')]).returncode: errors.append('Editorial-parity regression failed')
if subprocess.run([sys.executable,str(root/'tests/test_docx_numbering.py')]).returncode: errors.append('DOCX numbering regression failed')
print('SKILL VALIDATION','PASSED' if not errors else 'FAILED')
for e in errors: print('ERROR:',e)
raise SystemExit(1 if errors else 0)

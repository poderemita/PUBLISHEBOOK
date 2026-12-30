"""Resolve Clube product geometry independently from editorial settings."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def resolve_print(book):
    profiles = json.loads((ROOT/'config/platform-clube.json').read_text(encoding='utf-8'))
    product = book.get('distribution', {}).get('print', {})
    name = product.get('format', 'A5')
    if name not in profiles['formats_mm']:
        raise ValueError('Unsupported Clube print format: ' + str(name))
    # Explicit old Lulu geometry is an error rather than a silent override.
    settings = book.get('design', {}).get('pdf', {})
    expected = profiles['formats_mm'][name]
    for key, mm in zip(('page_width_in', 'page_height_in'), expected):
        if key in settings and abs(float(settings[key])*25.4-mm) > .15:
            raise ValueError('Print geometry conflicts with selected Clube format: ' + key)
    return dict(profiles, trim_mm=expected, format=name, product=product)

def validate_channels(book):
    dist = book.get('distribution', {})
    product = dist.get('print', {})
    if dist.get('print_external_distribution') and product.get('binding') in ('hardcover','spiral_acetate'):
        raise ValueError('Clube partner distribution rejects hardcover and spiral with acetate')
    if dist.get('distributor', 'clube') != 'clube':
        raise ValueError('This build only supports the Clube platform profile')
    return dist

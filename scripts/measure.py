"""Check PDF media size in mm against a supplied template."""
import argparse
import math
from pypdf import PdfReader

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("pdf")
p.add_argument("width", type=float)
p.add_argument("height", type=float)
p.add_argument("--pages", type=int)
a = p.parse_args()
pdf = PdfReader(a.pdf)
if pdf.is_encrypted or not pdf.pages:
    p.error("Encrypted or empty PDF")
if a.pages is not None and len(pdf.pages) != a.pages:
    p.error(f"Expected {a.pages} pages, found {len(pdf.pages)}")
for n, page in enumerate(pdf.pages, 1):
    box = page.mediabox
    dims = [float(x)*float(page.user_unit)*25.4/72 for x in (box.width, box.height)]
    if page.rotation % 180:
        dims.reverse()
    if not all(y > 0 and math.isclose(x, y, abs_tol=0.1) for x,y in zip(dims,[a.width,a.height])):
        p.error(f"Page {n}: {dims} mm")
print(f"MediaBox OK: {len(pdf.pages)} pages, tolerance 0.1 mm")

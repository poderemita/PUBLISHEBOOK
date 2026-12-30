import sys
import unittest
import tempfile
import shutil
import json
from pathlib import Path
import jsonschema
from PIL import Image
import pymupdf as fitz
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from workflow import ROOT, read, route, digest, local
from publishebook import run, valid_isbn


class Routing(unittest.TestCase):
    pass


def case(row):
    def evaluate(self):
        want = row["expect"]
        if want.get("reject"):
            with self.assertRaises((jsonschema.ValidationError,ValueError)):
                route(row["project"])
            return
        result = route(row["project"])
        for k,v in want.items():
            if k=="expert":
                self.assertIn(v,result["experts"])
            elif k=="ask":
                self.assertEqual(bool(result["questions"]),v)
            elif k=="pending":
                self.assertIn(v,result["pending"])
            elif k=="issues":
                self.assertEqual(len(result["pending"]["retail_ebook"]),v)
            else:
                self.assertEqual(result[k],v)
    evaluate.__doc__ = row["request"]
    return evaluate


for i,row in enumerate(read(ROOT/"tests/routes.json")):
    setattr(Routing,f"test_route_{i:02}",case(row))


class Integration(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.file = self.base/"project.json"
        self.stage = self.base/"stage"
        self.out = self.base/"out"
        shutil.copy(ROOT/"templates/book.md",self.base/"book.md")
        self.p = read(ROOT/"templates/project.json")

    def build(self):
        self.file.write_text(json.dumps(self.p),encoding="utf8")
        return run("build",self.file,self.stage)

    def test_full(self):
        r = self.build()
        self.assertEqual(r["mechanical"],"PASS",r)
        self.assertFalse(r["artifacts"]["interior"]["details"]["margin_flags"])
        audit = run("audit",self.file,self.stage,self.out)
        self.assertFalse(audit["submission_ready"])
        delivery = run("deliver",self.file,self.stage,self.base/"book",self.out/"audit.json")
        self.assertEqual(delivery["audit_sha256"],digest(self.out/"audit.json"))
        for artifact in delivery["artifacts"].values():
            self.assertEqual(digest(self.base/"book"/artifact["canonical_path"]),artifact["sha256"])

    def test_tampered(self):
        self.p["products"]=["docx"]
        self.build()
        (self.stage/"docx.docx").write_bytes(b"changed")
        self.assertEqual(run("validate",self.file,self.stage)["mechanical"],"FAIL")
        with self.assertRaises(ValueError):
            run("deliver",self.file,self.stage,self.out)

    def test_source_change(self):
        self.p["products"]=["epub"]
        self.build()
        (self.base/"book.md").write_text("Edited")
        with self.assertRaises(ValueError):
            run("validate",self.file,self.stage)

    def test_nonempty(self):
        self.stage.mkdir()
        (self.stage/"keep").write_text("keep")
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual((self.stage/"keep").read_text(),"keep")

    def test_outside(self):
        with self.assertRaises(ValueError):
            local(self.base,"../unexpected")

    def test_external_image(self):
        (self.base/"book.md").write_text("![asset](https://example.org/cover.png)")
        with self.assertRaises((ValueError,FileNotFoundError)):
            self.build()

    def test_isbn(self):
        self.assertFalse(valid_isbn("9780000000000"))
        self.assertTrue(valid_isbn("9780306406157"))

    def test_bad_front(self):
        self.p.update(products=["front","docx"],cover="small.jpg")
        Image.new("RGB",(100,100)).save(self.base/"small.jpg")
        r = self.build()["artifacts"]
        self.assertEqual(r["front"]["mechanical"],"FAIL")
        self.assertEqual(r["docx"]["mechanical"],"PASS")

    def wrap(self,platform):
        self.p.update(products=["wrap"],platform=platform,wrap_art="art.jpg")
        self.p["print"].update(template="template.pdf",binding="paperback",paper="white",pages=120,
              wrap=dict(width=310,height=220,front=150,back=150,spine=10))
        with fitz.open() as doc:
            doc.new_page(width=310*72/25.4,height=220*72/25.4)
            doc.save(self.base/"template.pdf")
        Image.new("CMYK" if platform=="clube" else "RGB",(3661,2598)).save(self.base/"art.jpg",dpi=(300,300))
        r = self.build()
        self.assertEqual(r["mechanical"],"PASS",r)
        self.assertFalse(r["submission_ready"])

    def test_clube_wrap(self):
        self.wrap("clube")

    def test_lulu_wrap(self):
        self.wrap("lulu")

    def test_clube_minimum(self):
        self.p.update(platform="clube",products=["interior"],print=dict(width=148,height=210,margin=20))
        r = self.build()["artifacts"]["interior"]
        self.assertIn("Clube page count or file size",r["errors"])

    def test_bleed(self):
        self.p.update(products=["interior"])
        self.p["print"]["bleed"]=3.175
        r = self.build()
        self.assertEqual(r["mechanical"],"PASS",r)
        with fitz.open(self.stage/"interior.pdf") as doc:
            self.assertAlmostEqual(doc[0].trimbox.width,432,places=2)
            self.assertAlmostEqual(doc[0].bleedbox.width,450,places=2)


    def test_template_rejected(self):
        self.p.update(products=["wrap"],wrap_art="book.md")
        self.p["print"].update(template="book.md",binding="paperback",paper="white",pages=120,
            wrap=dict(width=310,height=220,front=150,back=150,spine=10))
        r = self.build()["artifacts"]["wrap"]
        self.assertEqual(r["mechanical"],"FAIL")
        self.assertIn("independent",r["errors"][0])

    def test_pending_wrap(self):
        self.p.update(products=["interior","wrap"])
        r = self.build()
        self.assertEqual(r["artifacts"]["wrap"]["mechanical"],"REQUIRED")
        self.assertEqual(r["artifacts"]["interior"]["mechanical"],"PASS")

    def test_creative_review(self):
        self.p.update(products=["front"],cover="art.jpg",review="review.json")
        Image.new("RGB",(800,1200)).save(self.base/"art.jpg",dpi=(96,96))
        review = read(ROOT/"templates/cover-review.json")
        review.update(asset_sha256=digest(self.base/"art.jpg"),reviewer="test",rationale="sample")
        review["scores"] = {k:8 for k in review["scores"]}
        (self.base/"review.json").write_text(json.dumps(review))
        self.assertEqual(self.build()["artifacts"]["front"]["creative_score_out_of_100"],80)

    def test_claims(self):
        self.p.update(products=["docx"],claims="claims.json")
        shutil.copy(ROOT/"templates/claims.json",self.base/"claims.json")
        self.assertEqual(self.build()["claims_pending"],["C01"])

    def test_parity(self):
        self.p.update(products=["docx","epub"])
        for r in self.build()["artifacts"].values():
            self.assertEqual(r["text_parity"]["status"],"PASS",r)

    def test_missing_artwork(self):
        self.p.update(products=["wrap","front"])
        self.p["print"].update(template="template.pdf",binding="paperback",paper="white",pages=120,
            wrap=dict(width=310,height=220,front=150,back=150,spine=10))
        with fitz.open() as doc:
            doc.new_page(width=310*72/25.4,height=220*72/25.4)
            doc.save(self.base/"template.pdf")
        r = self.build()
        self.assertEqual(r["mechanical"],"REQUIRED")
        for role,key in [("wrap","wrap_art"),("front","cover")]:
            self.assertEqual(r["artifacts"][role]["errors"],["Missing project input: "+key])

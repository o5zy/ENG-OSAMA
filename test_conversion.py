import os,sys,unittest,tempfile,zipfile,shutil
from pathlib import Path
from unittest.mock import patch
from conversion_worker import *
import conversion_engine as engine
try:
    from PIL import Image,ImageDraw,ImageFont
    from pypdf import PdfWriter,PdfReader
    HAVE=True
except ImportError:HAVE=False

@unittest.skipUnless(HAVE,"Install conversion dependencies to run actual conversion tests")
class ConversionTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def pdf(self,name,pages=1,width=100):
        p=self.root/name;w=PdfWriter()
        for i in range(pages):w.add_blank_page(width=width+i,height=200)
        with p.open("wb") as f:w.write(f)
        return p
    def image(self,name,color="white"):
        p=self.root/name
        with Image.new("RGB",(500,300),color) as im:im.save(p)
        return p
    def test_merge_and_order(self):
        a=self.pdf("input_01.pdf",2,100);b=self.pdf("input_02.pdf",1,500)
        out=convert("merge",[a,b],self.root)
        self.assertEqual([float(p.mediabox.width) for p in PdfReader(out).pages],[100,101,500])
    def test_split_range_and_zip(self):
        p=self.pdf("input_01.pdf",3,100)
        out=convert("split",[p],self.root,{"range":"2-3"})
        self.assertEqual([float(p.mediabox.width) for p in PdfReader(out).pages],[101,102])
        with self.assertRaisesRegex(ConversionError,"range"):convert("split",[p],self.root,{"range":"2-9"})
        out=convert("split",[p],self.root,{"range":"all"})
        with zipfile.ZipFile(out) as z:
            self.assertEqual(z.namelist(),["page_001.pdf","page_002.pdf","page_003.pdf"])
            self.assertTrue(z.read("page_001.pdf").startswith(b"%PDF-"))
    def test_lossless_size_and_pages(self):
        p=self.pdf("input_01.pdf",4)
        out=convert("compress",[p],self.root)
        self.assertLessEqual(out.stat().st_size,p.stat().st_size)
        self.assertEqual(len(PdfReader(out).pages),4)
    def test_images(self):
        p=self.image("input_01.jpg","red");q=self.image("input_02.png","blue")
        out=convert("images",[p,q],self.root)
        self.assertEqual(len(PdfReader(out).pages),2)
    def test_invalid_and_encrypted(self):
        p=self.root/"input_01.pdf";p.write_text("fake")
        with self.assertRaisesRegex(ConversionError,"invalid_pdf"):convert("compress",[p],self.root)
        w=PdfWriter();w.add_blank_page(100,100);w.encrypt("password")
        with p.open("wb") as f:w.write(f)
        with self.assertRaisesRegex(ConversionError,"encrypted"):convert("compress",[p],self.root)
        q=self.root/"input_02.docx";q.write_text("invalid")
        with self.assertRaises(ConversionError):validate_docx(q)
    def test_reject_external_relationship(self):
        p=self.root/"input_01.docx"
        with zipfile.ZipFile(p,"w") as z:
            z.writestr("[Content_Types].xml","<Types/>")
            z.writestr("word/document.xml","<document/>")
            z.writestr("word/_rels/document.xml.rels",'<Relationships><Relationship TargetMode="External" Target="https://example.org"/></Relationships>')
        with self.assertRaisesRegex(ConversionError,"unsafe_docx"):validate_docx(p)
    def test_real_worker_subprocess(self):
        p=self.image("input_01.png")
        with patch.object(engine,"worker_python",return_value=Path(sys.executable)):
            out=engine.invoke({"op":"images","files":[p.name],"options":{}},self.root)
            self.assertEqual(len(PdfReader(out).pages),1)
    @unittest.skipUnless(find_program("word"),"LibreOffice absent")
    def test_real_word(self):
        p=self.root/"input_01.docx"
        with zipfile.ZipFile(p,"w",compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml",'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr("_rels/.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
            z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>ENG OSAMA civil engineering</w:t></w:r></w:p><w:sectPr/></w:body></w:document>')
        out=convert("word",[p],self.root)
        self.assertIn("ENG OSAMA",PdfReader(out).pages[0].extract_text())
    @unittest.skipUnless("eng" in tesseract_langs(),"English OCR unavailable")
    def test_real_ocr(self):
        p=self.root/"input_01.png"
        with Image.new("RGB",(1400,320),"white") as im:
            try:font=ImageFont.truetype("DejaVuSans.ttf",64)
            except OSError:font=ImageFont.load_default(size=64)
            ImageDraw.Draw(im).text((40,80),"CIVIL ENGINEERING",font=font,fill="black")
            im.save(p)
        out=convert("ocr",[p],self.root,{"lang":"eng"})
        self.assertIn("ENGINEERING",out.read_text(encoding="utf-8").upper())
if __name__=="__main__":unittest.main()

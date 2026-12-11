"""Local file conversion worker. Only fixed operations and generated paths."""
import json,os,shutil,subprocess,sys,warnings,zipfile,re
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_SINGLE=15*1024**2
MAX_TOTAL=30*1024**2
MAX_OUTPUT=40*1024**2
MAX_FILES=10
MAX_PAGES=200
MAX_PIXELS=25_000_000
IMAGE_EXT={".jpg",".jpeg",".png",".webp"}
OPERATIONS={"word","images","merge","split","compress","ocr"}
class ConversionError(Exception): pass

def find_program(kind):
    override=os.environ.get({"word":"SOFFICE_PATH","ocr":"TESSERACT_PATH"}[kind])
    if override and Path(override).is_file(): return str(Path(override).resolve())
    options=["soffice","libreoffice"] if kind=="word" else ["tesseract"]
    for name in options:
        p=shutil.which(name)
        if p:return p
    if os.name=="nt":
        for env in ("ProgramFiles","ProgramFiles(x86)"):
            root=Path(os.environ.get(env,"C:/Program Files"))
            p=root/("LibreOffice/program/soffice.com" if kind=="word" else "Tesseract-OCR/tesseract.exe")
            if p.is_file():return str(p)
            if kind=="word" and p.with_suffix(".exe").is_file():return str(p.with_suffix(".exe"))
    return None

def run_command(args,timeout=90,env=None):
    try:
        return subprocess.run(args,capture_output=True,timeout=timeout,check=True,env=env,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired as e: raise ConversionError("timeout") from e
    except (OSError,subprocess.CalledProcessError) as e: raise ConversionError("external_failed") from e

def tesseract_langs():
    exe=find_program("ocr")
    if not exe:return set()
    args=[exe,"--list-langs"]
    if os.getenv("TESSDATA_DIR"):args+=["--tessdata-dir",os.environ["TESSDATA_DIR"]]
    try:
        text=run_command(args,timeout=10).stdout.decode("utf-8","replace")
        return {line.strip() for line in text.splitlines()[1:]}
    except ConversionError:return set()

def status():
    try:
        import PIL,pypdf
        core=True
    except ImportError:core=False
    langs=tesseract_langs()
    return {"core":core,"word":bool(find_program("word")),"ocr_en":"eng" in langs,"ocr_ar":"ara" in langs}

def validate_inputs(operation,paths):
    if operation not in OPERATIONS or not paths or len(paths)>MAX_FILES:raise ConversionError("invalid")
    if operation not in ("images","merge") and len(paths)!=1:raise ConversionError("invalid")
    if operation=="merge" and len(paths)<2:raise ConversionError("invalid")
    allowed={".docx"} if operation=="word" else IMAGE_EXT if operation in ("images","ocr") else {".pdf"}
    total=0
    for p in paths:
        if p.suffix.lower() not in allowed or not p.is_file():raise ConversionError("invalid")
        n=p.stat().st_size
        if not 0<n<=MAX_SINGLE:raise ConversionError("size")
        total+=n
    if total>MAX_TOTAL:raise ConversionError("size")

def validate_docx(path):
    # Reject macro-enabled content, external relationships, embedded active objects,
    # suspicious archive paths and extreme uncompressed size.
    try:
        with zipfile.ZipFile(path) as z:
            infos=z.infolist()
            if len(infos)>2500 or sum(i.file_size for i in infos)>100*1024**2:raise ConversionError("unsafe_docx")
            names=set(z.namelist())
            if not {"[Content_Types].xml","word/document.xml"}.issubset(names):raise ConversionError("invalid")
            for i in infos:
                n=i.filename.lower()
                if n.startswith(("/", "\\")) or ".." in n.replace("\\","/").split("/") or i.flag_bits&1:raise ConversionError("unsafe_docx")
                if any(x in n for x in ("vbaproject","/embeddings/","/activex/")):raise ConversionError("unsafe_docx")
                if n.endswith(".rels"):
                    if i.file_size>2*1024**2:raise ConversionError("unsafe_docx")
                    raw=z.read(i)
                    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ConversionError("unsafe_docx")
                    root=ET.fromstring(raw)
                    if any(r.attrib.get("TargetMode","").lower()=="external" for r in root):raise ConversionError("unsafe_docx")
            ct=z.read("[Content_Types].xml").lower()
            if b"macroenabled" in ct:raise ConversionError("unsafe_docx")
    except (zipfile.BadZipFile,ET.ParseError,RuntimeError,KeyError) as exc:raise ConversionError("invalid") from exc

def open_image(path):
    from PIL import Image,ImageOps
    Image.MAX_IMAGE_PIXELS=MAX_PIXELS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error",Image.DecompressionBombWarning)
            with Image.open(path) as im:
                if im.format not in ("JPEG","PNG","WEBP") or im.width*im.height>MAX_PIXELS:raise ConversionError("invalid_image")
                im=ImageOps.exif_transpose(im)
                im.thumbnail((3000,3000))
                rgba=im.convert("RGBA")
                bg=Image.new("RGB",rgba.size,"white")
                bg.paste(rgba,mask=rgba.getchannel("A"))
                rgba.close()
                return bg
    except (OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning) as exc:raise ConversionError("invalid_image") from exc

def pdf_reader(path):
    from pypdf import PdfReader
    try:
        with path.open("rb") as f:
            if f.read(5)!=b"%PDF-":raise ConversionError("invalid_pdf")
        r=PdfReader(path,strict=False)
        if r.is_encrypted:raise ConversionError("encrypted")
        if not 1<=len(r.pages)<=MAX_PAGES:raise ConversionError("pages")
        return r
    except ConversionError:raise
    except Exception as exc:raise ConversionError("invalid_pdf") from exc

def write_pdf(writer,path):
    with path.open("wb") as f:writer.write(f)
    pdf_reader(path)

def pdf_job(op,inputs,root,options):
    from pypdf import PdfWriter
    readers=[pdf_reader(p) for p in inputs]
    if sum(len(r.pages) for r in readers)>MAX_PAGES:raise ConversionError("pages")
    out=root/"result.pdf"
    if op=="merge":
        w=PdfWriter()
        for r in readers:w.append(r,import_outline=False)
        write_pdf(w,out)
    elif op=="split":
        r=readers[0]; n=len(r.pages)
        spec=options.get("range","")
        if spec=="all":
            if n>100:raise ConversionError("pages")
            out=root/"result.zip"
            with zipfile.ZipFile(out,"w",compression=zipfile.ZIP_DEFLATED) as z:
                for i in range(n):
                    w=PdfWriter();w.add_page(r.pages[i]);p=root/f"page_{i+1:03}.pdf"
                    write_pdf(w,p);z.write(p,p.name);p.unlink()
                    if out.stat().st_size>MAX_OUTPUT:raise ConversionError("size")
        else:
            match=re.fullmatch(r"(\d{1,3})(?:-(\d{1,3}))?",spec)
            if not match:raise ConversionError("range")
            a=int(match.group(1));b=int(match.group(2) or a)
            if not 1<=a<=b<=n:raise ConversionError("range")
            w=PdfWriter()
            for i in range(a-1,b):w.add_page(r.pages[i])
            write_pdf(w,out)
    elif op=="compress":
        w=PdfWriter(clone_from=readers[0])
        for page in w.pages:page.compress_content_streams()
        try:
            w.compress_identical_objects(remove_duplicates=True,remove_unreferenced=True)
        except TypeError as exc:
            # Older pypdf releases use different keyword names.
            if "remove_duplicates" not in str(exc):
                raise
            w.compress_identical_objects(remove_identicals=True,remove_orphans=True)
        write_pdf(w,out)
        if out.stat().st_size>=inputs[0].stat().st_size:
            shutil.copyfile(inputs[0],out)
    return out

def convert(op,inputs,root,options=None):
    options=options or {}
    validate_inputs(op,inputs)
    if op=="word":
        validate_docx(inputs[0])
        exe=find_program("word")
        if not exe:raise ConversionError("word_unavailable")
        profile=root/"lo_profile";profile.mkdir()
        # Explicit very-high macro security in a fresh per-job profile.
        user=profile/"user";user.mkdir()
        (user/"registrymodifications.xcu").write_text('<?xml version="1.0" encoding="UTF-8"?><oor:items xmlns:oor="http://openoffice.org/2001/registry"><item oor:path="/org.openoffice.Office.Common/Security/Scripting"><prop oor:name="MacroSecurityLevel" oor:op="fuse"><value>3</value></prop></item></oor:items>',encoding="utf-8")
        run_command([exe,"-env:UserInstallation="+profile.resolve().as_uri(),"--headless","--nologo","--nodefault","--norestore","--convert-to","pdf:writer_pdf_Export","--outdir",str(root),str(inputs[0])])
        generated=root/(inputs[0].stem+".pdf")
        if not generated.is_file():raise ConversionError("external_failed")
        out=root/"result.pdf";generated.replace(out);pdf_reader(out)
    elif op=="images":
        images=[]
        try:
            for p in inputs:images.append(open_image(p))
            out=root/"result.pdf"
            images[0].save(out,"PDF",save_all=True,append_images=images[1:],resolution=150,quality=90)
            pdf_reader(out)
        finally:
            for image in images:image.close()
    elif op=="ocr":
        lang=options.get("lang")
        if lang not in ("eng","ara","ara+eng"):raise ConversionError("invalid")
        exe=find_program("ocr")
        if not exe or not set(lang.split("+")).issubset(tesseract_langs()):raise ConversionError("ocr_unavailable")
        im=open_image(inputs[0]);pic=root/"ocr_input.png"
        try:im.save(pic,"PNG")
        finally:im.close()
        args=[exe,str(pic),str(root/"result"),"-l",lang,"--psm","3"]
        if os.getenv("TESSDATA_DIR"):args+=["--tessdata-dir",os.environ["TESSDATA_DIR"]]
        run_command(args)
        out=root/"result.txt"
        if not out.is_file() or not out.read_text(encoding="utf-8",errors="replace").strip():raise ConversionError("no_text")
    else:out=pdf_job(op,inputs,root,options)
    if not out.is_file() or not 0<out.stat().st_size<=MAX_OUTPUT:raise ConversionError("size")
    return out

def main():
    try:
        req=json.load(sys.stdin)
        if req.get("op")=="status":
            state=status();print(json.dumps(state));return 0 if state["core"] else 1
        root=Path.cwd().resolve()
        names=req["files"]
        if not isinstance(names,list) or any(not re.fullmatch(r"input_\d{2}\.(?:pdf|docx|jpg|jpeg|png|webp)",n) for n in names):raise ConversionError("invalid")
        paths=[root/n for n in names]
        out=convert(req["op"],paths,root,req.get("options"))
        print(json.dumps({"file":out.name,"bytes":out.stat().st_size}));return 0
    except ConversionError as exc:
        print(json.dumps({"error":str(exc)}));return 1
    except Exception:
        print(json.dumps({"error":"failed"}));return 1
if __name__=="__main__":raise SystemExit(main())

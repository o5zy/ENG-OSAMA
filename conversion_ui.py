"""Bilingual Telegram conversion UI. File IDs held in temporary FSM; data never enters the library."""
import asyncio,re,secrets,tempfile
from pathlib import Path
from aiogram import Router,F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State,StatesGroup
from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton,FSInputFile
from settings import get_language,BASE
from admin import owner_id
import conversion_engine as engine
from conversion_worker import MAX_SINGLE,MAX_TOTAL,MAX_FILES,IMAGE_EXT,ConversionError

router=Router()
router.message.filter(F.chat.type=="private")
router.callback_query.filter(F.message.chat.type=="private")
class Convert(StatesGroup):
    collect=State()
    range=State()

OPS={"word":("Word (DOCX) إلى PDF","Word (DOCX) to PDF"),"images":("الصور إلى PDF","Images to PDF"),"merge":("دمج PDF","Merge PDF"),"split":("استخراج / تقسيم صفحات PDF","Extract / split PDF"),"compress":("ضغط PDF بدون فقد مقصود للجودة","Lossless PDF optimization"),"ocr":("استخراج النص من الصور OCR","Image OCR")}
ERRORS={
 "core_unavailable":("الأدوات غير مثبتة. على المدير تشغيل Conversion_Setup.bat.","Tools not installed. Administrator: run the Linux setup script or Windows Conversion_Setup.bat."),
 "word_unavailable":("LibreOffice غير مثبت أو غير معروف المسار.","LibreOffice is missing or not detected."),
 "ocr_unavailable":("Tesseract أو لغة OCR المطلوبة غير مثبتة.","Tesseract or the requested OCR language is missing."),
 "unsafe_docx":("رفض المستند: روابط خارجية أو كائنات مضمّنة أو محتوى غير مدعوم.","DOCX rejected: external relationships, embedded objects or unsupported content."),
 "invalid_pdf":("ملف PDF غير صالح أو تالف.","Invalid or corrupted PDF."),
 "encrypted":("ملفات PDF المحمية بكلمة مرور غير مدعومة.","Password-protected PDF files are not supported."),
 "range":("مدى الصفحات غير صحيح. تحقق من عدد صفحات الملف.","Invalid page range. Check the PDF page count."),
 "pages":("عدد الصفحات يتجاوز الحد المسموح.","Page limit exceeded."),
 "size":("حجم الملفات يتجاوز الحد المسموح.","File size limit exceeded."),
 "timeout":("انتهت مهلة المعالجة. حاول ملفاً أصغر.","Processing timed out. Try smaller files."),
 "no_text":("لم يتعرف OCR على نص واضح.","OCR did not detect readable text."),
 "invalid_image":("الصورة غير صالحة أو كبيرة جداً.","Invalid or oversized image."),
 "invalid":("نوع الملف أو عدد الملفات غير مناسب.","Unsupported file type or count."),
 "external_failed":("فشل البرنامج الخارجي في التحويل. تحقق من الملف والتثبيت.","External conversion failed. Check the file and installation."),
}
def tr(lang,ar,en):return ar if lang=="ar" else en
def kb(rows):return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=a,callback_data=b)] for a,b in rows])
def back(lang):return [(tr(lang,"↩ أدوات الملفات","↩ File tools"),"page:convert"),(tr(lang,"↩ الرئيسية","↩ Home"),"page:home")]

def allowed(uid,base=BASE):
    if uid==owner_id():return True
    try:
        lines=(base/"conversion-users.txt").read_text(encoding="utf-8-sig").splitlines()
        return any(line.strip()==str(uid) for line in lines)
    except OSError:return False

async def deny(msg,uid):
    lang=get_language(uid)
    await msg.answer(tr(lang,"أدوات الملفات في الاختبار المحلي للمستخدمين الموثوقين فقط. تواصل مع الإدارة.","File tools are in trusted-user local testing. Contact the administrator."),reply_markup=kb([back(lang)[1]]))

async def menu(msg,uid,state):
    await state.clear()
    if not allowed(uid):return await deny(msg,uid)
    lang=get_language(uid)
    text=tr(lang,"📁 أدوات الملفات المحلية\nحتى 15 MB للملف الواحد و30 MB للمجموعة، وبحد 10 ملفات. يُحذف المجلد المؤقت بعد المعالجة؛ الملفات لا تضاف للمكتبة.","📁 Local file tools\nUp to 15 MB per file and 30 MB per job, max 10 files. Temporary files are removed after processing; nothing is added to the library.")
    if not engine.ready():text+="\n"+tr(lang,"الأدوات غير مثبتة بعد. على المدير تشغيل Conversion_Setup.bat.","Tools not installed. Administrator: run the Linux setup script or Windows Conversion_Setup.bat.")
    await msg.answer(text,reply_markup=kb([(v[0 if lang=="ar" else 1],"cv:op:"+k) for k,v in OPS.items()]+[(tr(lang,"حالة الأدوات","Tools status"),"cv:status"),back(lang)[1]]))

async def choose(msg,uid,state,op,ocr_lang=None):
    if op not in OPS:return
    lang=get_language(uid)
    if not engine.ready():return await msg.answer(ERRORS["core_unavailable"][0 if lang=="ar" else 1],reply_markup=kb(back(lang)))
    if op=="ocr" and not ocr_lang:
        await state.clear()
        return await msg.answer(tr(lang,"اختر لغة النص في الصورة:","Choose the image text language:"),reply_markup=kb([("العربية / Arabic","cv:ocr:ara"),("English / الإنكليزية","cv:ocr:eng"),("عربي + English","cv:ocr:ara+eng")]+back(lang)))
    await state.clear()
    d=dict(op=op,files=[],nonce=secrets.token_hex(4),options={"lang":ocr_lang} if ocr_lang else {})
    await state.set_data(d);await state.set_state(Convert.collect)
    hints={
      "word":("أرسل ملف DOCX فقط (بدون ماكرو أو روابط خارجية أو كائنات مضمّنة).","Send one DOCX file (no macros, external links or embedded objects)."),
      "images":("أرسل الصور منفردة بالترتيب المطلوب ثم اضغط تنفيذ. JPG/PNG/WEBP. أرسلها كمستند للحصول على جودة أعلى.","Send images individually in order, then Run. JPG/PNG/WEBP. Send as documents for higher quality."),
      "merge":("أرسل ملفين PDF أو أكثر بالترتيب المطلوب ثم اضغط تنفيذ.","Send at least two PDF files in order, then Run."),
      "split":("أرسل PDF واحداً، ثم اختر الصفحات المطلوبة.","Send one PDF, then choose the page range."),
      "compress":("أرسل PDF واحداً. الضغط دون إعادة ترميز الصور وقد لا يصغر الحجم.","Send one PDF. Lossless optimization may not reduce size."),
      "ocr":("أرسل صورة واحدة واضحة. النتيجة ملف نصي UTF-8. الخط اليدوي والمعادلات قد لا تُقرأ بدقة.","Send one clear image. Result is a UTF-8 text file. Handwriting and equations may be inaccurate.")
    }
    await msg.answer(OPS[op][0 if lang=="ar" else 1]+"\n"+hints[op][0 if lang=="ar" else 1],reply_markup=kb(back(lang)))

@router.message(Command("convert"))
async def cmd(message,state:FSMContext):await menu(message,message.from_user.id,state)

def file_info(message,op):
    if message.document:
        f=message.document
        ext=Path(f.file_name or "").suffix.lower()
    elif message.photo and op in ("images","ocr"):
        f=message.photo[-1];ext=".jpg"
    else:raise ConversionError("invalid")
    allowed={".docx"} if op=="word" else IMAGE_EXT if op in ("images","ocr") else {".pdf"}
    if ext not in allowed:raise ConversionError("invalid")
    if not isinstance(f.file_size,int) or not 0<f.file_size<=MAX_SINGLE:raise ConversionError("size")
    return {"id":f.file_id,"size":f.file_size,"ext":ext}

async def error(msg,lang,code):
    await msg.answer(ERRORS.get(code,("تعذر إكمال العملية. تحقق من الملف أو أخبر الإدارة.","Conversion failed. Check the file or contact the administrator."))[0 if lang=="ar" else 1],reply_markup=kb(back(lang)))

@router.message(Convert.collect,F.document | F.photo)
async def receive(message,state:FSMContext):
    uid=message.from_user.id;lang=get_language(uid);d=await state.get_data();op=d["op"]
    if not allowed(uid):
        await state.clear();return await deny(message,uid)
    try:
        item=file_info(message,op)
        files=d["files"]
        if len(files)>=MAX_FILES or sum(x["size"] for x in files)+item["size"]>MAX_TOTAL:raise ConversionError("size")
        if op not in ("images","merge") and files:raise ConversionError("invalid")
        files.append(item);await state.update_data(files=files)
    except ConversionError as exc:return await error(message,lang,str(exc))
    if op=="split":
        await state.set_state(Convert.range)
        return await message.answer(tr(lang,"أرسل رقم صفحة (مثلاً 3) أو مدى 2-5، أو اختر فصل جميع الصفحات إلى ZIP.","Enter a page number (e.g. 3) or range 2-5, or split every page into a ZIP."),reply_markup=kb([(tr(lang,"جميع الصفحات إلى ZIP","All pages into ZIP"),f"cv:all:{d['nonce']}")]+back(lang)))
    if op in ("images","merge"):
        return await message.answer(tr(lang,f"تم استلام الملف {len(files)}. أرسل المزيد بالترتيب أو اضغط تنفيذ.",f"Received file {len(files)}. Send more in order or press Run."),reply_markup=kb([(tr(lang,"▶ تنفيذ","▶ Run"),f"cv:run:{d['nonce']}")]+back(lang)))
    await message.answer(tr(lang,"تم استلام الملف. اضغط تنفيذ.","File received. Press Run."),reply_markup=kb([(tr(lang,"▶ تنفيذ","▶ Run"),f"cv:run:{d['nonce']}")]+back(lang)))

@router.message(Convert.range,F.text,~F.text.startswith("/"))
async def split_range(message,state:FSMContext):
    if not allowed(message.from_user.id):
        await state.clear();return await deny(message,message.from_user.id)
    lang=get_language(message.from_user.id);spec=message.text.strip().translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹","01234567890123456789")).replace(" ","")
    if not re.fullmatch(r"[0-9]{1,3}(?:-[0-9]{1,3})?",spec):
        return await message.answer(tr(lang,"اكتب 3 أو 2-5 مثلاً.","Enter e.g. 3 or 2-5."))
    d=await state.get_data();await state.update_data(options={"range":spec})
    await message.answer(tr(lang,"اضغط تنفيذ لاستخراج الصفحات.","Press Run to extract pages."),reply_markup=kb([(tr(lang,"▶ تنفيذ","▶ Run"),f"cv:run:{d['nonce']}")]+back(lang)))

async def download_file(bot,item,path):
    info=await bot.get_file(item["id"])
    if not info.file_path or not isinstance(info.file_size,int) or not 0<info.file_size<=MAX_SINGLE:raise ConversionError("size")
    await bot.download_file(info.file_path,destination=path,timeout=60)
    if not path.is_file() or not 0<path.stat().st_size<=MAX_SINGLE:raise ConversionError("size")
    return path.stat().st_size

async def run_job(msg,uid,state,bot):
    lang=get_language(uid);d=await state.get_data();op=d["op"];files=d["files"]
    if not files or (op=="merge" and len(files)<2):return await msg.answer(tr(lang,"أرسل العدد المطلوب من الملفات أولاً.","Send the required number of files first."))
    if op=="split" and "range" not in d["options"]:return await msg.answer(tr(lang,"اختر مدى الصفحات أولاً.","Choose the page range first."))
    if not engine.ready():return await error(msg,lang,"core_unavailable")
    if engine.lock.locked():return await msg.answer(tr(lang,"المعالجة مشغولة. أعد الضغط على تنفيذ لاحقاً.","Converter busy. Press Run again later."))
    async with engine.lock:
        await msg.answer(tr(lang,"⏳ جارٍ المعالجة محلياً...","⏳ Processing locally..."))
        try:
            with tempfile.TemporaryDirectory(prefix="eng_osama_convert_") as folder:
                root=Path(folder);names=[];total=0
                for i,item in enumerate(files,1):
                    name=f"input_{i:02}{item['ext']}"
                    total+=await download_file(bot,item,root/name)
                    if total>MAX_TOTAL:raise ConversionError("size")
                    names.append(name)
                out=await asyncio.to_thread(engine.invoke,{"op":op,"files":names,"options":d["options"]},root)
                caption=tr(lang,"تمت المعالجة.","Processing complete.")
                if op=="compress":
                    before=(root/names[0]).stat().st_size;after=out.stat().st_size
                    caption=tr(lang,f"قبل: {before/1024:.1f} KB | بعد: {after/1024:.1f} KB",f"Before: {before/1024:.1f} KB | After: {after/1024:.1f} KB")
                    if after>=before:caption+="\n"+tr(lang,"الملف محسن مسبقاً؛ أُعيد كما هو.","Already optimized; returned unchanged.")
                suffix=out.suffix
                await msg.answer_document(FSInputFile(out,filename=f"ENG_OSAMA_{op}{suffix}"),caption=caption)
            await state.clear()
            await msg.answer(tr(lang,"اختر عملية أخرى أو عد للرئيسية.","Choose another operation or return home."),reply_markup=kb(back(lang)))
        except ConversionError as exc:
            await error(msg,lang,str(exc))
        except Exception:
            # Do not expose token-containing request URLs or local paths.
            await error(msg,lang,"failed")

@router.callback_query((F.data=="page:convert") | F.data.startswith("item:convert:") | F.data.startswith("cv:"))
async def callbacks(callback,state:FSMContext,bot):
    uid=callback.from_user.id;msg=callback.message;lang=get_language(uid);data=callback.data
    await callback.answer()
    if not allowed(uid):
        await state.clear();return await deny(msg,uid)
    if data=="page:convert":return await menu(msg,uid,state)
    if data=="cv:status":
        if not engine.ready():return await error(msg,lang,"core_unavailable")
        try:
            status=await asyncio.to_thread(engine.invoke,{"op":"status"},BASE)
            lines=[tr(lang,"حالة الأدوات","Tools status")]
            for k,label in [("core","Pillow / pypdf"),("word","LibreOffice"),("ocr_ar","OCR Arabic"),("ocr_en","OCR English")]:
                lines.append(f"{'✅' if status.get(k) else '❌'} {label}")
            return await msg.answer("\n".join(lines),reply_markup=kb(back(lang)))
        except ConversionError as exc:return await error(msg,lang,str(exc))
    if data.startswith("item:convert:") or data.startswith("cv:op:"):return await choose(msg,uid,state,data.split(":")[-1])
    if data.startswith("cv:ocr:"):
        ocr_lang=data.split(":")[-1]
        if ocr_lang in ("ara","eng","ara+eng"):return await choose(msg,uid,state,"ocr",ocr_lang)
    if data.startswith(("cv:all:","cv:run:")):
        d=await state.get_data()
        if await state.get_state() not in (Convert.collect.state,Convert.range.state) or data.split(":")[-1]!=d.get("nonce"):
            return await msg.answer(tr(lang,"هذه العملية انتهت. افتح الأدوات مجدداً.","Operation expired. Open tools again."),reply_markup=kb(back(lang)))
        if data.startswith("cv:all:"):
            if d.get("op")!="split":return
            await state.update_data(options={"range":"all"})
        return await run_job(msg,uid,state,bot)

@router.message(Convert.collect,F.text,~F.text.startswith("/"))
async def reminder(message):
    lang=get_language(message.from_user.id)
    await message.answer(tr(lang,"أرسل الملف المطلوب أو اختر تنفيذ من الرسالة السابقة.","Send the requested file or press Run in the previous message."))

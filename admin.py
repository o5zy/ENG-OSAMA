"""Owner-only Telegram publishing wizard."""
import os
import sqlite3
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from moderation import submit
from settings import get_language
from settings import BASE
from catalog import KINDS,pair,valid_link,save_material,get_material,delete_material,admin_items

router=Router()
router.message.filter(F.chat.type=="private")

def owner_id():
    try:
        return int(os.getenv("ADMIN_ID") or (BASE/".admin-id").read_text(encoding="utf-8").strip())
    except (OSError,ValueError):
        return None

def is_owner(message):
    return bool(message.from_user and message.from_user.id==owner_id())

async def authorize(message,state=None):
    if is_owner(message): return True
    if state: await state.clear()
    await message.answer("هذه الخدمة للمسؤول فقط. / Administrator only.")
    return False

class Publish(StatesGroup):
    kind=State()
    university=State()
    year=State()
    term=State()
    subject=State()
    title=State()
    content=State()
    confirm=State()

def keyboard(rows):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=a,callback_data=b)] for a,b in rows])

async def permitted(message,state):
    if (await state.get_data()).get("contribution"):
        return bool(message.from_user)
    return await authorize(message,state)

async def prompt(message,state,ar,en=None,buttons=None):
    lang=get_language(message.from_user.id)
    text=en if lang=="en" and en else ar
    await message.answer(text,reply_markup=keyboard(buttons) if buttons else None)

kind_keys=list(KINDS)
kind_list="\n".join(f"{i}. {KINDS[k][1]} / {KINDS[k][2]}" for i,k in enumerate(kind_keys,1))

@router.message(Command("id"))
async def show_id(message):
    await message.answer(f"Telegram ID: {message.from_user.id}")

@router.message(Command("cancel"))
async def cancel(message,state:FSMContext):
    await state.clear()
    await message.answer("تم إلغاء العملية. / Cancelled. /menu")

@router.message(Command("admin"))
async def admin(message,state:FSMContext):
    if not await authorize(message,state): return
    await state.clear()
    from panel import dashboard
    await dashboard(message)

@router.message(Command("items"))
async def items(message,state:FSMContext):
    if not await authorize(message,state): return
    args=message.text.split()
    try:
        page=int(args[1])-1 if len(args)==2 else 0
        if not 0<=page<=100000: raise ValueError()
    except ValueError:
        return await message.answer("مثال: /items 2")
    rows=admin_items(page)
    if not rows: return await message.answer("لا توجد عناصر في هذه الصفحة.")
    await message.answer("\n\n".join(f"#{r['id']} — {r['ar']}\n{r['university']} / {r['subject']} / {r['year']}-{r['term']}" for r in rows)+f"\n\nالصفحة {page+1} | التالية: /items {page+2}")

@router.message(Command("delete"))
async def remove(message,state:FSMContext):
    if not await authorize(message,state): return
    args=message.text.split()
    try:
        mid=int(args[1])
        if len(args)!=3 or args[2]!="YES" or not 0<mid<2**63: raise ValueError()
    except (ValueError,IndexError):
        return await message.answer("للتأكيد اكتب /delete ID YES مثلاً /delete 1 YES. يحذف الإدراج من المكتبة ولا يحذف الرسائل القديمة.")
    await message.answer("تم الحذف." if delete_material(mid) else "العنصر غير موجود.")

@router.message(Command("add","edit"))
async def begin(message,state:FSMContext):
    if not await authorize(message,state): return
    args=message.text.split()
    edit_id=None
    if args[0].split("@")[0]=="/edit":
        try:
            edit_id=int(args[1])
            if not 0<edit_id<2**63 or not get_material(edit_id): raise ValueError()
        except (ValueError,IndexError):
            return await message.answer("اكتب /edit ID بعد معرفة الرقم من /items.")
    await start_wizard(message,state,edit_id)


async def start_wizard(message,state,edit_id=None,contribution=False):
    await state.clear()
    await state.update_data(edit_id=edit_id,contribution=contribution)
    await state.set_state(Publish.kind)
    lang=get_language(message.from_user.id)
    await prompt(message,state,"1/7 اختر نوع المحتوى:\n"+kind_list,
        "1/7 Select content type:",
        [(KINDS[k][1 if lang=="ar" else 2],f"wiz:k:{i}") for i,k in enumerate(kind_keys,1)]+[("Cancel / إلغاء","wiz:cancel")])

@router.message(Publish.kind)
async def kind(message,state:FSMContext):
    if not await permitted(message,state): return
    try:
        n=int(message.text or "")
        if not 1<=n<=len(kind_keys): raise ValueError()
    except ValueError: return await message.answer("أرسل رقماً من 1 إلى 7.")
    await state.update_data(kind=kind_keys[n-1])
    await state.set_state(Publish.university)
    await prompt(message,state,"2/7 الجامعة بالعربي والإنكليزي مفصولتان بـ |\nمثال: جامعة تكريت | University of Tikrit","2/7 University name: Arabic | English (e.g. جامعة تكريت | University of Tikrit)")

async def pair_step(message,state,key,next_state,ar,en,buttons=None):
    if not await permitted(message,state): return
    try: result=pair(message.text or "")
    except ValueError: return await message.answer("اكتب اسمين مفصولين بـ | (حتى 100 حرف لكل اسم).")
    await state.update_data(**{key:result})
    await state.set_state(next_state)
    await prompt(message,state,ar,en,buttons)

@router.message(Publish.university)
async def university(message,state:FSMContext):
    await pair_step(message,state,"university",Publish.year,"3/7 اختر المرحلة","3/7 Choose year",[(str(i),f"wiz:y:{i}") for i in range(1,5)])

@router.message(Publish.year)
async def year(message,state:FSMContext):
    if not await permitted(message,state): return
    if (message.text or "") not in ("1","2","3","4"): return await message.answer("اختر 1 أو 2 أو 3 أو 4.")
    await state.update_data(year=int(message.text))
    await state.set_state(Publish.term)
    await prompt(message,state,"4/7 اختر الفصل الدراسي","4/7 Choose semester",[(str(i),f"wiz:t:{i}") for i in (1,2)])

@router.message(Publish.term)
async def term(message,state:FSMContext):
    if not await permitted(message,state): return
    if (message.text or "") not in ("1","2"): return await message.answer("اختر 1 أو 2.")
    await state.update_data(term=int(message.text))
    await state.set_state(Publish.subject)
    await prompt(message,state,"5/7 اسم المادة بالعربي والإنكليزي\nمثال: تصميم المنشآت الفولاذية | Steel Design","5/7 Subject name: Arabic | English")

@router.message(Publish.subject)
async def subject(message,state:FSMContext):
    await pair_step(message,state,"subject",Publish.title,"6/7 عنوان الملف أو الرابط باللغتين\nمثال: المحاضرة الأولى | Lecture 1","6/7 Material title: Arabic | English")

@router.message(Publish.title)
async def title(message,state:FSMContext):
    await pair_step(message,state,"title",Publish.content,"7/7 أرسل المستند كملف Telegram أو رابط HTTPS موثوق. الفيديوهات روابط فقط.","7/7 Send a document or trusted HTTPS link. Videos must be links.")

@router.message(Publish.content)
async def content(message,state:FSMContext):
    if not await permitted(message,state): return
    data=await state.get_data()
    if message.document and data["kind"]!="video":
        medium,value="document",message.document.file_id
    elif message.text and valid_link(message.text.strip()):
        medium,value="link",message.text.strip()
    else: return await message.answer("أرسل مستنداً كملف أو رابط HTTPS صالحاً. الفيديوهات روابط فقط.")
    await state.update_data(medium=medium,value=value)
    await state.set_state(Publish.confirm)
    await prompt(message,state,f"معاينة قبل النشر:\n{data['university'][0]}\nالمرحلة {data['year']} — الفصل {data['term']}\n{data['subject'][0]}\n{KINDS[data['kind']][1]}: {data['title'][0]}\nأقر أن لدي إذناً بنشر المحتوى. أرسل YES للتأكيد أو /cancel للإلغاء.",f"Review: {data['university'][1]} | Year {data['year']} / Semester {data['term']} | {data['subject'][1]} | {data['title'][1]}\nI have permission to share this material. Confirm to submit.",[("تأكيد / Confirm","wiz:yes"),("إلغاء / Cancel","wiz:cancel")])

@router.message(Publish.confirm)
async def confirm(message,state:FSMContext):
    if not await permitted(message,state): return
    if message.text!="YES": return await message.answer("أرسل YES للتأكيد أو /cancel.")
    data=await state.get_data()
    if data.get("contribution"):
        try:
            sid=submit(message.from_user.id,data)
        except ValueError:
            await state.clear()
            return await prompt(message,state,"الطلب مكرر أو وصلت إلى حد 5 طلبات معلقة.","Duplicate or limit of 5 pending submissions reached.")
        await state.clear()
        return await prompt(message,state,f"تم استلام مساهمتك رقم {sid} للمراجعة. لن تنشر حتى الموافقة.",f"Submission #{sid} received. It will not be published until approved.")
    try:
        mid=save_material(data,data.get("edit_id"))
    except sqlite3.IntegrityError:
        await state.clear()
        return await message.answer("هذا المحتوى مكرر أو يتعارض مع عنصر موجود. /admin")
    except ValueError:
        await state.clear()
        return await message.answer("تعذر حفظ المحتوى. /admin")
    await state.clear()
    await message.answer(f"تم النشر بنجاح! رقم المحتوى: {mid}\n/items /menu")

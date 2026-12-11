"""Owner dashboard and student contribution UI."""
import sqlite3
from types import SimpleNamespace
from aiogram import Router,F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State,StatesGroup
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import LinkPreviewOptions
import admin
from catalog import get_material,delete_material,admin_items,KINDS,pair
from moderation import list_submissions,get_submission,review,stats,classifications,rename
from settings import get_language

router=Router()
router.message.filter(F.chat.type=="private")
router.callback_query.filter(F.message.chat.type=="private")
def kb(rows): return admin.keyboard(rows)
BACK=("↩ الإدارة","adm:home")
HOME=("↩ الرئيسية / Main menu","page:home")

async def dashboard(message):
    u,s,m,p=stats()
    await message.answer(f"⚙️ إدارة ENG OSAMA\nالجامعات: {u} | المواد: {s}\nالمحتوى المنشور: {m} | بانتظار المراجعة: {p}",
        reply_markup=kb([("➕ إضافة محتوى","adm:add"),("📂 إدارة المحتوى","adm:list:0"),("🏫 الجامعات","adm:classes:u:0"),("📚 المواد","adm:classes:s:0"),(f"📥 مراجعة المساهمات ({p})","adm:pending:0"),HOME]))

async def contribution_menu(message,uid):
    ar=get_language(uid)=="ar"
    await message.answer("📤 ساهم في المكتبة. أرسل فقط محتوى لديك إذن بمشاركته. سيُحفظ معرف حسابك لمتابعة الطلب. لن يظهر للطلاب قبل موافقة الإدارة." if ar else "📤 Contribute to the library. Share only authorized material. Your account ID is stored to track your submission. Nothing is public until approved.",
        reply_markup=kb([("إرسال مساهمة" if ar else "Submit material","con:start"),("طلباتي" if ar else "My submissions","con:mine:0"),HOME]))

@router.message(Command("contribute"))
async def contribute(message,state:FSMContext):
    await state.clear()
    await contribution_menu(message,message.from_user.id)

class Rename(StatesGroup):
    names=State()

@router.message(Rename.names, ~F.text.startswith("/"))
async def rename_input(message,state:FSMContext):
    if not await admin.authorize(message,state): return
    try: names=pair(message.text or "")
    except ValueError: return await message.answer("اكتب الاسم العربي | English")
    data=await state.get_data()
    try: result=rename(data["class_kind"],data["class_id"],names)
    except sqlite3.IntegrityError:
        return await message.answer("الاسم موجود مسبقاً. اختر اسماً مختلفاً أو /cancel.")
    await state.clear()
    await message.answer("تم تعديل الاسم لجميع المحتويات المرتبطة." if result else "التصنيف غير موجود.",reply_markup=kb([BACK]))

def positive(x):
    n=int(x)
    if not 0<n<2**63: raise ValueError()
    return n

def page_number(x):
    n=int(x)
    if not 0<=n<=100000: raise ValueError()
    return n

def pagination(rows,page,prefix,make,limit=8):
    result=[make(r) for r in rows[:limit]]
    if page: result.append(("◀ Previous / السابق",prefix+str(page-1)))
    if len(rows)>limit: result.append(("Next / التالي ▶",prefix+str(page+1)))
    return result

async def preview(message,data):
    if data["medium"]=="document":
        try:
            await message.answer_document(data["value"],caption="معاينة / Preview")
            return True
        except TelegramBadRequest:
            await message.answer("تعذر استرجاع الملف. لا توافق قبل التحقق منه.")
            return False
    await message.answer("رابط للمراجعة (لا تفتح روابط غير موثوقة):\n"+data["value"],link_preview_options=LinkPreviewOptions(is_disabled=True))
    return True

@router.callback_query(F.data.startswith("wiz:"))
async def wizard_button(callback,state:FSMContext):
    await callback.answer()
    if callback.data=="wiz:cancel":
        await state.clear()
        return await callback.message.answer("تم الإلغاء / Cancelled",reply_markup=kb([HOME]))
    routes={"k":(admin.Publish.kind,admin.kind),"y":(admin.Publish.year,admin.year),"t":(admin.Publish.term,admin.term),"yes":(admin.Publish.confirm,admin.confirm)}
    parts=callback.data.split(":")
    if len(parts)<2 or parts[1] not in routes: return
    expected,handler=routes[parts[1]]
    if await state.get_state()!=expected.state:
        return await callback.message.answer("هذا الزر قديم. استخدم أحدث رسالة. / Stale button.")
    text="YES" if parts[1]=="yes" else parts[2] if len(parts)==3 else ""
    proxy=SimpleNamespace(from_user=callback.from_user,text=text,answer=callback.message.answer,document=None)
    await handler(proxy,state)

@router.callback_query(F.data.startswith("con:") | (F.data=="page:contribute"))
async def contribution_buttons(callback,state:FSMContext):
    await callback.answer()
    uid=callback.from_user.id
    ar=get_language(uid)=="ar"
    text=callback.data
    msg=callback.message
    if text in ("con:menu","page:contribute"):
        await state.clear()
        return await contribution_menu(msg,uid)
    if text=="con:start":
        proxy=SimpleNamespace(from_user=callback.from_user,answer=msg.answer)
        return await admin.start_wizard(proxy,state,contribution=True)
    if text.startswith("con:mine:"):
        try: page=page_number(text.split(":")[2])
        except ValueError: return
        await state.clear()
        rows=list_submissions(page,uid)
        statuses={"pending":("قيد المراجعة","Pending"),"approved":("مقبولة","Approved"),"rejected":("مرفوضة","Rejected")}
        lines=[f"#{r['id']} • {r['data']['title'][0 if ar else 1]} — {statuses[r['status']][0 if ar else 1]}" for r in rows[:8]]
        buttons=pagination(rows,page,"con:mine:",lambda r:("", "")) # only page controls, not item buttons
        buttons=[b for b in buttons if b[1]]+[("رجوع" if ar else "Back","con:menu")]
        return await msg.answer(("طلباتي" if ar else "My submissions")+"\n\n"+("\n".join(lines) or ("لا توجد طلبات." if ar else "No submissions.")),reply_markup=kb(buttons))

@router.callback_query(F.data.startswith("adm:"))
async def admin_buttons(callback,state:FSMContext):
    if callback.from_user.id!=admin.owner_id():
        return await callback.answer("Administrator only",show_alert=True)
    await callback.answer()
    msg=callback.message
    proxy=SimpleNamespace(from_user=callback.from_user,answer=msg.answer)
    p=callback.data.split(":")
    try:
        action=p[1]
        await state.clear()
        if action=="home": return await dashboard(msg)
        if action=="add": return await admin.start_wizard(proxy,state)
        if action=="list":
            page=page_number(p[2])
            # admin_items returns 10 per page; keep consistent with text command.
            rows=admin_items(page)
            buttons=[(f"#{r['id']} {r['ar']} — {r['subject']}"[:120],f"adm:item:{r['id']}") for r in rows]
            if page: buttons.append(("السابق",f"adm:list:{page-1}"))
            if len(rows)==10: buttons.append(("التالي",f"adm:list:{page+1}"))
            return await msg.answer("المحتوى المنشور" if rows else "لا يوجد محتوى في هذه الصفحة.",reply_markup=kb(buttons+[BACK]))
        if action in ("item","edit","del","delok","preview"):
            mid=positive(p[2])
            r=get_material(mid)
            if not r: return await msg.answer("العنصر غير موجود.",reply_markup=kb([BACK]))
            if action=="edit": return await admin.start_wizard(proxy,state,edit_id=mid)
            if action=="preview": return await preview(msg,r)
            if action=="del":
                return await msg.answer(f"هل تريد حذف #{mid} — {r['ar']} من المكتبة؟",reply_markup=kb([("تأكيد الحذف",f"adm:delok:{mid}"),("إلغاء",f"adm:item:{mid}")]))
            if action=="delok":
                return await msg.answer("تم الحذف من المكتبة." if delete_material(mid) else "العنصر غير موجود.",reply_markup=kb([BACK]))
            return await msg.answer(f"#{mid} — {r['ar']}\n{r['en']}\n{KINDS[r['kind']][1]}",reply_markup=kb([("معاينة",f"adm:preview:{mid}"),("تعديل",f"adm:edit:{mid}"),("حذف",f"adm:del:{mid}"),BACK]))
        if action=="classes":
            kind,page=p[2],page_number(p[3])
            rows=classifications(kind,page)
            buttons=pagination(rows,page,f"adm:classes:{kind}:",lambda r:((r["ar"]+(f" — {r['university']} / {r['year']}-{r['term']}" if kind=="s" else ""))[:120],f"adm:rename:{kind}:{r['id']}"))
            return await msg.answer("اختر تصنيفاً لإعادة تسميته. تُنشأ التصنيفات الجديدة عند نشر المحتوى.",reply_markup=kb(buttons+[BACK]))
        if action=="rename":
            kind,rid=p[2],positive(p[3])
            if kind not in ("u","s"): raise ValueError()
            await state.update_data(class_kind=kind,class_id=rid)
            await state.set_state(Rename.names)
            return await msg.answer("أدخل الاسم الجديد بالعربية | English. سيظهر الاسم الجديد لكل الملفات المرتبطة. /cancel للإلغاء.")
        if action=="pending":
            page=page_number(p[2])
            rows=list_submissions(page)
            buttons=pagination(rows,page,"adm:pending:",lambda r:(f"#{r['id']} — {r['data']['title'][0]}",f"adm:review:{r['id']}"))
            return await msg.answer("المساهمات بانتظار المراجعة" if rows else "لا توجد مساهمات معلقة في هذه الصفحة.",reply_markup=kb(buttons+[BACK]))
        if action in ("review","accept","reject","rejectok"):
            sid=positive(p[2])
            r=get_submission(sid)
            if not r or r["status"]!="pending": return await msg.answer("تمت مراجعة الطلب سابقاً أو أنه غير موجود.",reply_markup=kb([BACK]))
            if action=="reject":
                return await msg.answer(f"تأكيد رفض الطلب #{sid}؟",reply_markup=kb([("رفض نهائي",f"adm:rejectok:{sid}"),("رجوع",f"adm:review:{sid}")]))
            if action=="review":
                d=r["data"]
                ok=await preview(msg,d)
                buttons=([("✅ موافقة ونشر",f"adm:accept:{sid}")] if ok else [])+[("❌ رفض",f"adm:reject:{sid}"),BACK]
                return await msg.answer(f"طلب #{sid}\n{d['university'][0]} | {d['year']}-{d['term']}\n{d['subject'][0]}\n{KINDS[d['kind']][1]}: {d['title'][0]} / {d['title'][1]}",reply_markup=kb(buttons))
            try: result=review(sid,action=="accept")
            except sqlite3.IntegrityError:
                return await msg.answer("محتوى مطابق موجود مسبقاً. لم ينشر الطلب؛ يمكنك رفضه.",reply_markup=kb([("رفض",f"adm:reject:{sid}"),BACK]))
            if result:
                status="تمت الموافقة والنشر" if action=="accept" else "تم رفض الطلب"
                return await msg.answer(status+f" #{sid}. الطالب يمكنه متابعة الحالة من طلباتي.",reply_markup=kb([BACK]))
            return await msg.answer("سبق مراجعة الطلب.",reply_markup=kb([BACK]))
    except (ValueError,IndexError,KeyError,OverflowError):
        return await msg.answer("طلب غير صالح.",reply_markup=kb([BACK]))

"""Private per-user search sessions and bilingual filter menus."""
import secrets
from aiogram import Router,F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State,StatesGroup
from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton
from settings import get_language
from catalog import KINDS
from library_search import search_library,query_terms,published_universities,university_name,PAGE_SIZE
from ui import YEARS

router=Router()
router.message.filter(F.chat.type=="private")
router.callback_query.filter(F.message.chat.type=="private")

class Search(StatesGroup):
    waiting=State()
    active=State()

def tr(lang,ar,en): return ar if lang=="ar" else en
def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=a,callback_data=b)] for a,b in rows])
def route(d,action): return "sr:"+d["nonce"]+":"+action

async def start_search(message,uid,state,query=None):
    lang=get_language(uid)
    await state.clear()
    d=dict(nonce=secrets.token_hex(4),query="",kind=None,university=None,year=None,term=None,page=0)
    await state.set_data(d)
    if query:
        try: query_terms(query)
        except ValueError:
            await state.set_state(Search.waiting)
            return await message.answer(tr(lang,"اكتب عبارة من 1 إلى 120 حرفاً (حتى 12 كلمة).","Enter a query of 1–120 characters (up to 12 words)."),reply_markup=kb([(tr(lang,"إلغاء","Cancel"),"page:home")]))
        d["query"]=query
        await state.set_data(d)
        await state.set_state(Search.active)
        return await results(message,uid,state)
    await state.set_state(Search.waiting)
    await ask(message,lang,d)

async def ask(message,lang,d):
    await message.answer(tr(lang,"🔍 البحث في المكتبة\nاكتب اسم المادة أو المحاضرة أو الجامعة أو كلمات من العنوان. يمكنك أيضاً تصفح الكل مع الفلاتر.\nمثال: ستيل، Steel Design، تكريت، الخرسانة محاضرة","🔍 Library search\nType a subject, title, university or keywords. You can also browse all published items with filters.\nExamples: Steel Design, Tikrit, concrete lecture"),
        reply_markup=kb([(tr(lang,"📚 تصفح الكل والفلاتر","📚 Browse all and filters"),route(d,"all")),(tr(lang,"↩ الرئيسية","↩ Home"),"page:home")]))

@router.message(Command("search"))
async def cmd(message,state:FSMContext):
    parts=(message.text or "").split(maxsplit=1)
    await start_search(message,message.from_user.id,state,parts[1].strip() if len(parts)>1 else None)

@router.message(Search.waiting,F.text,~F.text.startswith("/"))
@router.message(Search.active,F.text,~F.text.startswith("/"))
async def query_input(message,state:FSMContext):
    q=message.text.strip()
    lang=get_language(message.from_user.id)
    try:
        if not q: raise ValueError()
        query_terms(q)
    except ValueError:
        return await message.answer(tr(lang,"أدخل كلمات بحث فعلية (حتى 120 حرفاً و12 كلمة).","Enter searchable words (up to 120 characters and 12 words)."))
    d=await state.get_data()
    d.update(query=q,page=0,nonce=secrets.token_hex(4))
    await state.set_data(d)
    await state.set_state(Search.active)
    await results(message,message.from_user.id,state)

def filters_text(d,lang):
    parts=[]
    if d["kind"]: parts.append(KINDS[d["kind"]][1 if lang=="ar" else 2])
    if d["university"]: parts.append(university_name(d["university"],lang))
    if d["year"]: parts.append(YEARS[d["year"]-1][1 if lang=="ar" else 2])
    if d["term"]: parts.append(tr(lang,f"الفصل {d['term']}",f"Semester {d['term']}"))
    return " | ".join(parts) or tr(lang,"جميع التصنيفات","All categories")

async def results(message,uid,state):
    d=await state.get_data(); lang=get_language(uid); ar=lang=="ar"
    total,rows=search_library(d["query"],d["kind"],d["university"],d["year"],d["term"],d["page"])
    pages=max(1,(total+PAGE_SIZE-1)//PAGE_SIZE)
    if d["page"]>=pages:
        d["page"]=pages-1; await state.set_data(d)
        total,rows=search_library(d["query"],d["kind"],d["university"],d["year"],d["term"],d["page"])
    title=tr(lang,"🔍 نتائج البحث","🔍 Search results")
    query=d["query"] or tr(lang,"كل المحتوى","All content")
    lines=[title,f"{tr(lang,'البحث','Query')}: {query}",f"{tr(lang,'الفلاتر','Filters')}: {filters_text(d,lang)}",tr(lang,f"النتائج: {total} | الصفحة {d['page']+1}/{pages}",f"Results: {total} | Page {d['page']+1}/{pages}")]
    buttons=[]
    for i,r in enumerate(rows,1):
        n=d["page"]*PAGE_SIZE+i
        kind=KINDS[r["kind"]][1 if ar else 2]
        name=r[lang]
        icon="📄" if r["medium"]=="document" else "🔗"
        lines.append(f"\n{n}. {icon} {name}\n{kind} — {r['subject_'+lang]}\n{r['university_'+lang]} | "+tr(lang,f"مرحلة {r['year']} / فصل {r['term']}",f"Year {r['year']} / Semester {r['term']}"))
        buttons.append((f"{n}. {icon} {name}"[:100],f"get:{r['id']}"))
    if not rows: lines.append("\n"+tr(lang,"لا توجد نتائج. جرّب كلمات أقصر أو أزل الفلاتر.","No matches. Try shorter keywords or clear filters."))
    if d["page"]>0: buttons.append((tr(lang,"◀ السابق","◀ Previous"),route(d,f"p:{d['page']-1}")))
    if d["page"]+1<pages: buttons.append((tr(lang,"التالي ▶","Next ▶"),route(d,f"p:{d['page']+1}")))
    buttons.extend([(tr(lang,"⚙️ تصفية النتائج","⚙️ Filter results"),route(d,"filters")),(tr(lang,"🧹 مسح الفلاتر","🧹 Clear filters"),route(d,"clear")),(tr(lang,"🔍 بحث جديد","🔍 New search"),route(d,"new")),(tr(lang,"↩ الرئيسية","↩ Home"),"page:home")])
    await message.answer("\n".join(lines),reply_markup=kb(buttons))

async def filter_menu(message,lang,d):
    await message.answer(tr(lang,"اختر فلتر البحث:","Choose a search filter:")+"\n"+filters_text(d,lang),reply_markup=kb([
      (tr(lang,"نوع المحتوى","Content type"),route(d,"f:k")),(tr(lang,"الجامعة","University"),route(d,"f:u:0")),
      (tr(lang,"المرحلة","Year"),route(d,"f:y")),(tr(lang,"الفصل الدراسي","Semester"),route(d,"f:t")),
      (tr(lang,"مسح الفلاتر","Clear filters"),route(d,"clear")),(tr(lang,"عرض النتائج","Show results"),route(d,"show"))]))

@router.callback_query(F.data=="page:search")
async def home_search(callback,state:FSMContext):
    await callback.answer()
    await start_search(callback.message,callback.from_user.id,state)

@router.callback_query(F.data.startswith("sr:"))
async def search_callbacks(callback,state:FSMContext):
    uid=callback.from_user.id; lang=get_language(uid); msg=callback.message
    parts=callback.data.split(":")
    d=await state.get_data()
    if len(parts)<3 or await state.get_state() not in (Search.waiting.state,Search.active.state) or d.get("nonce")!=parts[1]:
        return await callback.answer(tr(lang,"البحث انتهى. افتح البحث مجدداً.","Search expired. Start a new search."),show_alert=True)
    await callback.answer()
    action=parts[2]
    try:
        if action=="new":
            return await start_search(msg,uid,state)
        if action=="all": d.update(query="",page=0)
        elif action=="clear": d.update(kind=None,university=None,year=None,term=None,page=0)
        elif action=="p":
            page=int(parts[3])
            if not 0<=page<=100000: raise ValueError()
            d["page"]=page
        elif action=="filters": return await filter_menu(msg,lang,d)
        elif action=="f":
            key=parts[3]; buttons=[]
            all_label=tr(lang,"الكل","All")
            if key=="k":
                buttons=[(all_label,route(d,"set:k:all"))]+[(v[1 if lang=="ar" else 2],route(d,"set:k:"+k)) for k,v in KINDS.items()]
            elif key=="y":
                buttons=[(all_label,route(d,"set:y:all"))]+[(v[1 if lang=="ar" else 2],route(d,f"set:y:{i}")) for i,v in enumerate(YEARS,1)]
            elif key=="t":
                buttons=[(all_label,route(d,"set:t:all"))]+[(tr(lang,f"الفصل {i}",f"Semester {i}"),route(d,f"set:t:{i}")) for i in (1,2)]
            elif key=="u":
                page=int(parts[4]); rows=published_universities(page)
                buttons=[(all_label,route(d,"set:u:all"))]+[(r[lang],route(d,f"set:u:{r['id']}")) for r in rows[:8]]
                if page: buttons.append((tr(lang,"السابق","Previous"),route(d,f"f:u:{page-1}")))
                if len(rows)>8: buttons.append((tr(lang,"التالي","Next"),route(d,f"f:u:{page+1}")))
            else: raise ValueError()
            buttons.append((tr(lang,"رجوع","Back"),route(d,"filters")))
            return await msg.answer(tr(lang,"اختر قيمة الفلتر:","Choose filter value:"),reply_markup=kb(buttons))
        elif action=="set":
            key,value=parts[3:5]
            field={"k":"kind","u":"university","y":"year","t":"term"}[key]
            if value=="all": value=None
            elif key=="k":
                if value not in KINDS: raise ValueError()
            else:
                value=int(value)
                if value<1 or (key=="y" and value>4) or (key=="t" and value>2) or value>=2**63: raise ValueError()
            d[field]=value; d["page"]=0
        elif action!="show": raise ValueError()
        await state.set_data(d);await state.set_state(Search.active)
        await results(msg,uid,state)
    except (ValueError,KeyError,IndexError,OverflowError):
        await msg.answer(tr(lang,"اختيار غير صالح. ابدأ بحثاً جديداً.","Invalid selection. Start a new search."),reply_markup=kb([(tr(lang,"بحث جديد","New search"),"page:search")]))

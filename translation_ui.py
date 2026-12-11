"""Arabic/English translation and independent engineering glossary."""
import secrets
from aiogram import Router,F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State,StatesGroup
from aiogram.types import InlineKeyboardMarkup,InlineKeyboardButton
from settings import get_language
from glossary import FIELDS,ENTRIES,lookup,exact,hints
from translation_engine import translate,ready,MAX_TEXT,TranslationUnavailable,TranslationFailed,TranslationBusy

router=Router()
router.message.filter(F.chat.type=="private")
router.callback_query.filter(F.message.chat.type=="private")
class Translation(StatesGroup):
    text=State()
    glossary=State()

def tr(lang,ar,en): return ar if lang=="ar" else en
def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=a,callback_data=b)] for a,b in rows])
def home(lang): return (tr(lang,"↩ الرئيسية","↩ Home"),"page:home")
def trans_menu(lang): return (tr(lang,"↩ الترجمة والقاموس","↩ Translation & glossary"),"page:translate")
def fmt(e,lang):
    return f"{e['en']} — {e['ar']}\n{FIELDS[e['field']][0 if lang=='ar' else 1]}"

async def menu(msg,uid,state):
    await state.clear()
    lang=get_language(uid)
    status=tr(lang,"محرك الترجمة جاهز.","Translation engine is ready.") if ready() else tr(lang,"المحرك غير مثبت بعد. القاموس متاح الآن.","Translation engine not installed yet. Glossary is available.")
    await msg.answer(tr(lang,"🌐 الترجمة الهندسية\nترجم النصوص أو ابحث عن مصطلح هندسي.","🌐 Engineering translation\nTranslate text or find an engineering term.")+"\n"+status,
        reply_markup=kb([(tr(lang,"العربية إلى الإنكليزية","Arabic to English"),"trn:dir:ar"),(tr(lang,"الإنكليزية إلى العربية","English to Arabic"),"trn:dir:en"),
            (tr(lang,"📖 القاموس الهندسي","📖 Engineering glossary"),"trn:gloss"),home(lang)]))

async def choose_direction(msg,uid,state,source):
    if source not in ("ar","en"): return
    await state.clear()
    await state.set_data({"source":source,"target":"en" if source=="ar" else "ar"})
    await state.set_state(Translation.text)
    lang=get_language(uid)
    await msg.answer(tr(lang,f"أرسل النص المطلوب ترجمته ({'عربي إلى إنكليزي' if source=='ar' else 'إنكليزي إلى عربي'}). الحد {MAX_TEXT} حرفاً.\nالنص لا يُحفظ في قاعدة البوت. تحقق من المصطلحات والوحدات بعد الترجمة.",f"Send the text ({'Arabic to English' if source=='ar' else 'English to Arabic'}), up to {MAX_TEXT} characters. Text is not stored in the bot database. Check technical terms and units."),
        reply_markup=kb([trans_menu(lang),home(lang)]))

async def glossary_menu(msg,uid,state):
    await state.clear()
    lang=get_language(uid)
    await state.set_state(Translation.glossary)
    await state.set_data({"nonce":secrets.token_hex(4),"query":"","field":None})
    await msg.answer(tr(lang,f"📖 القاموس الهندسي — {len(ENTRIES)} مصطلحاً\nاكتب مصطلحاً عربياً أو إنكليزياً، أو اختر اختصاصاً.",f"📖 Engineering glossary — {len(ENTRIES)} entries\nType an Arabic or English term, or choose a discipline."),reply_markup=kb([(v[0 if lang=="ar" else 1],"trn:field:"+k) for k,v in FIELDS.items()]+[trans_menu(lang),home(lang)]))

@router.message(Command("translate"))
async def translate_cmd(message,state:FSMContext):
    await menu(message,message.from_user.id,state)

@router.message(Command("glossary"))
async def glossary_cmd(message,state:FSMContext):
    await glossary_menu(message,message.from_user.id,state)

@router.callback_query((F.data=="page:translate") | F.data.startswith("item:translate:") | F.data.startswith("trn:"))
async def callbacks(callback,state:FSMContext):
    uid=callback.from_user.id; msg=callback.message; lang=get_language(uid); data=callback.data
    await callback.answer()
    if data=="page:translate": return await menu(msg,uid,state)
    if data in ("item:translate:ar_en","trn:dir:ar"): return await choose_direction(msg,uid,state,"ar")
    if data in ("item:translate:en_ar","trn:dir:en"): return await choose_direction(msg,uid,state,"en")
    if data=="trn:gloss": return await glossary_menu(msg,uid,state)
    if data.startswith("trn:field:"):
        f=data.split(":")[2]
        if f not in FIELDS: return
        await state.clear()
        await state.set_state(Translation.glossary)
        await state.set_data({"nonce":secrets.token_hex(4),"query":"","field":f})
        return await glossary_results(msg,uid,state,0)
    if data.startswith("trn:p:"):
        d=await state.get_data()
        try:
            _,_,nonce,p=data.split(":")
            page=int(p)
            if (await state.get_state())!=Translation.glossary.state or d.get("nonce")!=nonce or not 0<=page<=100: raise ValueError()
        except ValueError:
            return await msg.answer(tr(lang,"انتهت الجلسة. افتح القاموس مجدداً.","Session expired. Open the glossary again."),reply_markup=kb([(tr(lang,"القاموس","Glossary"),"trn:gloss")]))
        return await glossary_results(msg,uid,state,page)

async def glossary_results(msg,uid,state,page):
    lang=get_language(uid); d=await state.get_data()
    field=d.get("field"); q=d.get("query","")
    found=lookup(q,field) if q else sorted([e for e in ENTRIES if not field or e["field"]==field],key=lambda e:e["en"])
    size=8; pages=max(1,(len(found)+size-1)//size); page=min(page,pages-1)
    title=tr(lang,"نتائج القاموس","Glossary results")
    if field: title+=" — "+FIELDS[field][0 if lang=="ar" else 1]
    text=title+f"\n{len(found)} | {page+1}/{pages}"
    if q: text+="\n"+q
    if not found: text+="\n"+tr(lang,"لا توجد مطابقة. جرّب كلمة أقصر أو اختصاصاً آخر.","No match. Try a shorter word or another discipline.")
    else: text+="\n\n"+"\n\n".join(fmt(e,lang) for e in found[page*size:(page+1)*size])
    rows=[]
    if page: rows.append((tr(lang,"السابق","Previous"),f"trn:p:{d['nonce']}:{page-1}"))
    if page+1<pages: rows.append((tr(lang,"التالي","Next"),f"trn:p:{d['nonce']}:{page+1}"))
    rows.extend([(tr(lang,"جميع الاختصاصات / بحث جديد","All disciplines / new lookup"),"trn:gloss"),trans_menu(lang),home(lang)])
    await msg.answer(text,reply_markup=kb(rows))

@router.message(Translation.glossary,F.text,~F.text.startswith("/"))
async def glossary_input(message,state:FSMContext):
    q=message.text.strip(); lang=get_language(message.from_user.id)
    if not 1<=len(q)<=120: return await message.answer(tr(lang,"أرسل مصطلحاً حتى 120 حرفاً.","Enter a term of up to 120 characters."))
    await state.update_data(query=q,nonce=secrets.token_hex(4))
    await glossary_results(message,message.from_user.id,state,0)

@router.message(Translation.text,F.text,~F.text.startswith("/"))
async def translation_input(message,state:FSMContext):
    text=message.text.strip(); lang=get_language(message.from_user.id)
    if not 1<=len(text)<=MAX_TEXT:
        return await message.answer(tr(lang,f"أرسل نصاً حتى {MAX_TEXT} حرفاً.",f"Send text up to {MAX_TEXT} characters."))
    d=await state.get_data()
    source,target=d.get("source"),d.get("target")
    # Verified glossary entries are shown as such, never claimed as model output.
    found=exact(text)
    if found:
        return await message.answer(tr(lang,"📖 ترجمة المصطلح من القاموس (اختر المعنى حسب السياق):","📖 Glossary translation (choose the meaning in context):")+"\n\n"+"\n\n".join(fmt(e,lang) for e in found),reply_markup=kb([trans_menu(lang),home(lang)]))
    notes=hints(text)
    try:
        if not ready(): raise TranslationUnavailable()
        await message.answer(tr(lang,"⏳ جارٍ الترجمة محلياً...","⏳ Translating locally..."))
        result=await translate(text,source,target)
    except TranslationUnavailable:
        return await message.answer(tr(lang,"محرك النصوص غير مثبت. القاموس يعمل الآن. على المدير تشغيل Translation_Setup.bat.","Text translation is not set up. The glossary works now. Administrator: run Translation_Setup.bat."),reply_markup=kb([(tr(lang,"القاموس الهندسي","Engineering glossary"),"trn:gloss"),trans_menu(lang)]))
    except TranslationBusy:
        return await message.answer(tr(lang,"المحرك مشغول. حاول بعد انتهاء الطلب الحالي.","The engine is busy. Try again after the current request."))
    except TranslationFailed:
        return await message.answer(tr(lang,"تعذر إكمال الترجمة. جرّب نصاً أقصر؛ إن تكرر الخطأ أخبر الإدارة.","Translation failed. Try shorter text; contact the administrator if it persists."))
    heading=tr(lang,"🌐 الترجمة الآلية (Argos Translate)","🌐 Machine translation (Argos Translate)")
    warning=tr(lang,"راجع الأرقام والوحدات والمصطلحات؛ الترجمة آلية وقد تخطئ.","Review numbers, units and technical terms; machine translation may be inaccurate.")
    chunks=[result[i:i+1800] for i in range(0,len(result),1800)]
    for i,chunk in enumerate(chunks):
        await message.answer((heading+"\n\n" if i==0 else "")+chunk)
    summary=warning
    if notes:
        summary+="\n\n"+tr(lang,"📖 مصطلحات هندسية محتملة في النص (للمراجعة):","📖 Possible technical terms in the source (for review):")+"\n"+"\n".join(f"{e['en']} — {e['ar']}" for e in notes)
    await message.answer(summary,reply_markup=kb([trans_menu(lang),home(lang)]))

@router.message(Translation.text,~F.text)
@router.message(Translation.glossary,~F.text)
async def non_text(message):
    lang=get_language(message.from_user.id)
    await message.answer(tr(lang,"هذه الخدمة للنصوص فقط حالياً. أرسل نصاً أو مصطلحاً.","Text only for now. Send text or a glossary term."))

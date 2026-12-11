import asyncio
import logging
logging.disable(logging.CRITICAL)
from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, BotCommand, LinkPreviewOptions
from aiogram.exceptions import TelegramBadRequest, TelegramUnauthorizedError, TelegramConflictError
from settings import get_language, set_language, load_token
from ui import view
from catalog import SECTION, catalog_view, get_material, KINDS
from admin import router as admin_router, owner_id
from panel import router as panel_router
from search_ui import router as search_router
from translation_ui import router as translation_router
from conversion_ui import router as conversion_router

dp = Dispatcher(events_isolation=SimpleEventIsolation())
dp.message.filter(F.chat.type == "private")
dp.callback_query.filter(F.message.chat.type == "private")

def render(page, lang):
    if page in SECTION:
        page="lib:"+SECTION[page]+":u:0"
    text, buttons = catalog_view(page,lang) if page.startswith("lib:") else view(page,lang)
    return text, InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=label,callback_data=data)] for label,data in buttons])

async def show(message, user_id, page):
    text, keyboard = render(page,get_language(user_id))
    if page=="home" and user_id==owner_id():
        keyboard.inline_keyboard.append([InlineKeyboardButton(text="⚙️ الإدارة / Admin",callback_data="adm:home")])
    await message.answer(text,reply_markup=keyboard)

@dp.message(CommandStart())
@dp.message(Command("menu"))
async def start(message: Message,state:FSMContext):
    await state.clear()
    await show(message,message.from_user.id,"home")

@dp.message(Command("language"))
async def language(message: Message,state:FSMContext):
    await state.clear()
    await show(message,message.from_user.id,"language")

@dp.callback_query(~(F.data.startswith("adm:") | F.data.startswith("con:") | F.data.startswith("wiz:") | (F.data=="page:contribute") | F.data.startswith("sr:") | (F.data=="page:search") | F.data.startswith("trn:") | (F.data=="page:translate") | F.data.startswith("item:translate:") | F.data.startswith("cv:") | (F.data=="page:convert") | F.data.startswith("item:convert:")))
async def navigate(callback: CallbackQuery,state:FSMContext):
    data = callback.data or ""
    user_id = callback.from_user.id
    if data.startswith("get:"):
        await callback.answer()
        lang=get_language(user_id)
        try:
            mid=int(data[4:])
            material=get_material(mid) if 0<mid<2**63 else None
        except ValueError:
            material=None
        if not material:
            await callback.message.answer("المحتوى لم يعد متاحاً." if lang=="ar" else "Material is no longer available.")
            return
        title=material["ar" if lang=="ar" else "en"]
        try:
            if material["medium"]=="document":
                await callback.message.answer_document(material["value"],caption=title)
            else:
                await callback.message.answer(title+"\n"+material["value"],link_preview_options=LinkPreviewOptions(is_disabled=True))
        except TelegramBadRequest:
            await callback.message.answer("تعذر فتح الملف. يرجى إبلاغ الإدارة." if lang=="ar" else "File unavailable. Please contact the administrator.")
        return
    await state.clear()
    if data in ("lang:ar","lang:en"):
        set_language(user_id,data.split(":")[1])
        page = "home"
    elif data.startswith("page:"):
        page = data[5:]
    elif data.startswith("lib:"):
        page = data
    elif data.startswith("item:"):
        parts=data.split(":")
        page=parts[1] if len(parts)==3 and parts[1] in SECTION else data
    else:
        page = "home"
    await callback.answer()
    text, keyboard = render(page,get_language(user_id))
    if page=="home" and user_id==owner_id():
        keyboard.inline_keyboard.append([InlineKeyboardButton(text="⚙️ الإدارة / Admin",callback_data="adm:home")])
    try:
        await callback.message.edit_text(text,reply_markup=keyboard)
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            await callback.message.answer(text,reply_markup=keyboard)

dp.include_router(conversion_router)
dp.include_router(translation_router)
dp.include_router(search_router)
dp.include_router(panel_router)
dp.include_router(admin_router)
fallback_router=Router()
dp.include_router(fallback_router)

@fallback_router.message()
async def fallback(message: Message):
    await show(message,message.from_user.id,"home")

async def main():
    try:
        token = load_token()
        async with Bot(token=token) as bot:
            me = await bot.get_me()
            if (me.username or "").lower() != "eng_osama_iq_bot":
                print("Wrong bot token: this project requires @ENG_OSAMA_IQ_BOT.")
                return
            await bot.set_my_commands([BotCommand(command="start",description="Start ENG OSAMA"),BotCommand(command="menu",description="Main menu"),BotCommand(command="convert",description="File tools / تحويل الملفات"),BotCommand(command="translate",description="Translate text"),BotCommand(command="glossary",description="Engineering glossary"),BotCommand(command="search",description="Search library / بحث"),BotCommand(command="language",description="Change language / اللغة"),BotCommand(command="id",description="Your Telegram ID")])
            print("RUNNING: @"+me.username+" — ENG OSAMA V0.7 — open Telegram and send /start.")
            await dp.start_polling(bot,allowed_updates=dp.resolve_used_update_types(),close_bot_session=False)
    except FileNotFoundError:
        print("Token missing. Set BOT_TOKEN (Linux) or run Setup.bat (Windows).")
    except TelegramUnauthorizedError:
        print("Token rejected by Telegram. Check BOT_TOKEN or your Windows setup.")
    except TelegramConflictError:
        print("Another bot instance is running. Stop it and try again.")
    except Exception as exc:
        # Do not expose secrets through exception messages or request URLs.
        print("Startup error:",type(exc).__name__,". Check your internet and token configuration.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped.")

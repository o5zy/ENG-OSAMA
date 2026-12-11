"""Simulated Telegram transport; does not contact Telegram or need secrets."""
import tempfile
from contextlib import ExitStack
import unittest
from pathlib import Path
from unittest.mock import patch
from functools import partial
from datetime import datetime, timezone
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.types import Update
from aiogram.methods import SendMessage,SendDocument,EditMessageText
import bot as app
import admin,catalog,settings,panel,moderation

class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls=[]
    async def close(self): pass
    async def make_request(self,bot,method,timeout=None):
        self.calls.append(method)
        return True
    async def stream_content(self,*args,**kwargs):
        if False: yield b""

class TelegramFlowTest(unittest.IsolatedAsyncioTestCase):
    async def test_publish_browse_edit_delete(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"bot.db"
            session=FakeSession()
            # Syntactically valid fake token, never transmitted.
            bot=Bot("123456789:FAKE_TEST_TOKEN_00000000000000",session=session)
            seq=0
            async def message(uid,text=None,doc=None):
                nonlocal seq
                seq+=1
                msg={"message_id":seq,"date":int(datetime.now(timezone.utc).timestamp()),"chat":{"id":uid,"type":"private"},"from":{"id":uid,"is_bot":False,"first_name":"Test"}}
                if text is not None: msg["text"]=text
                if doc: msg["document"]={"file_id":doc,"file_unique_id":"unique","file_name":"sample.pdf"}
                await app.dp.feed_update(bot,Update.model_validate({"update_id":seq,"message":msg},context={"bot":bot}))
                return session.calls[-1]
            async def callback(uid,data):
                nonlocal seq
                seq+=1
                msg={"message_id":seq,"date":int(datetime.now(timezone.utc).timestamp()),"chat":{"id":uid,"type":"private"},"from":{"id":123456789,"is_bot":True,"first_name":"Bot"},"text":"menu"}
                cb={"id":str(seq),"from":{"id":uid,"is_bot":False,"first_name":"Test"},"chat_instance":"test","message":msg,"data":data}
                await app.dp.feed_update(bot,Update.model_validate({"update_id":seq,"callback_query":cb},context={"bot":bot}))
                return session.calls[-1]
            with ExitStack() as stack:
                for patcher in (patch.object(admin,"owner_id",return_value=1), patch.object(admin,"save_material",partial(catalog.save_material,db=db)), patch.object(admin,"get_material",partial(catalog.get_material,db=db)), patch.object(admin,"delete_material",partial(catalog.delete_material,db=db)), patch.object(admin,"admin_items",partial(catalog.admin_items,db=db)), patch.object(app,"get_material",partial(catalog.get_material,db=db)), patch.object(app,"catalog_view",partial(catalog.catalog_view,db=db)), patch.object(app,"get_language",partial(settings.get_language,db=db)),patch.object(app,"set_language",partial(settings.set_language,db=db)), patch.object(admin,"get_language",partial(settings.get_language,db=db)), patch.object(admin,"submit",partial(moderation.submit,db=db)), patch.object(panel,"get_language",partial(settings.get_language,db=db)), patch.object(panel,"list_submissions",partial(moderation.list_submissions,db=db)), patch.object(panel,"get_submission",partial(moderation.get_submission,db=db)), patch.object(panel,"review",partial(moderation.review,db=db)), patch.object(panel,"stats",partial(moderation.stats,db=db)), patch.object(panel,"classifications",partial(moderation.classifications,db=db)), patch.object(panel,"rename",partial(moderation.rename,db=db)), patch.object(panel,"get_material",partial(catalog.get_material,db=db)), patch.object(panel,"admin_items",partial(catalog.admin_items,db=db)), patch.object(panel,"delete_material",partial(catalog.delete_material,db=db)), patch.object(app,"owner_id",return_value=1),):
                    stack.enter_context(patcher)
                self.assertIn("Administrator only",(await message(2,"/add")).text)
                self.assertIn("1/7",(await message(1,"/add")).text)
                for txt in ["1","جامعة تكريت | University of Tikrit","4","1","ستيل | Steel","محاضرة 1 | Lecture 1"]:
                    await message(1,txt)
                await message(1,doc="fake_document_id")
                self.assertEqual(len(catalog.admin_items(db=db)),0)
                self.assertIn("تم النشر",(await message(1,"YES")).text)
                self.assertEqual(len(catalog.admin_items(db=db)),1)
                result=await callback(2,"page:library")
                self.assertIsInstance(result,EditMessageText)
                r=result.reply_markup.inline_keyboard[0][0].callback_data
                for index in (3,0,0,0):
                    result=await callback(2,r)
                    r=result.reply_markup.inline_keyboard[index][0].callback_data
                self.assertTrue(r.startswith("get:"))
                result=await callback(2,r)
                self.assertIsInstance(result,SendDocument)
                self.assertEqual(result.document,"fake_document_id")
                self.assertIn("Administrator only",(await message(2,"/delete 1 YES")).text)
                self.assertIn("للتأكيد",(await message(1,"/delete 1")).text)
                self.assertEqual(len(catalog.admin_items(db=db)),1)
                await message(1,"/delete 1 YES")
                self.assertEqual(len(catalog.admin_items(db=db)),0)

                # Student contribution via real callback handlers, then owner approval.
                self.assertIn("Administrator only",(await callback(2,"adm:home")).text)
                self.assertIn("إدارة ENG OSAMA",(await message(1,"/admin")).text)
                self.assertIn("ساهم",(await callback(2,"page:contribute")).text)
                await callback(2,"con:start")
                await callback(2,"wiz:k:1")
                await message(2,"جامعة تكريت | University of Tikrit")
                await callback(2,"wiz:y:4")
                await callback(2,"wiz:t:1")
                await message(2,"ستيل | Steel")
                await message(2,"مساهمة | Contribution")
                await message(2,doc="fake_document_2")
                result=await callback(2,"wiz:yes")
                self.assertIn("تم استلام",result.text)
                self.assertEqual(len(catalog.admin_items(db=db)),0)
                self.assertIn("قيد المراجعة",(await callback(2,"con:mine:0")).text)
                self.assertIn("لا توجد طلبات",(await callback(3,"con:mine:0")).text)
                self.assertIn("Administrator only",(await callback(2,"adm:accept:1")).text)
                self.assertIn("موافقة",(await callback(1,"adm:review:1")).reply_markup.inline_keyboard[0][0].text)
                self.assertIn("تمت الموافقة",(await callback(1,"adm:accept:1")).text)
                self.assertIn("مقبولة",(await callback(2,"con:mine:0")).text)
                self.assertEqual(len(catalog.admin_items(db=db)),1)
                await callback(1,"adm:accept:1")
                self.assertEqual(len(catalog.admin_items(db=db)),1)
                await callback(1,"adm:rename:u:1")
                await message(1,"تكريت | Tikrit")
                self.assertEqual(catalog.admin_items(db=db)[0]["university"],"تكريت")
                # Delete requires a second explicit click.
                mid=catalog.admin_items(db=db)[0]["id"]
                await callback(1,f"adm:del:{mid}")
                self.assertEqual(len(catalog.admin_items(db=db)),1)
                await callback(1,f"adm:delok:{mid}")
                self.assertEqual(len(catalog.admin_items(db=db)),0)

            await bot.session.close()
if __name__=="__main__": unittest.main()

"""Simulated Telegram search journey, no live token/network."""
import unittest,tempfile
from datetime import datetime,timezone
from functools import partial
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
from aiogram import Bot
from aiogram.types import Update
from aiogram.methods import SendDocument,AnswerCallbackQuery
from test_telegram import FakeSession
import bot as app,search_ui,library_search,settings,catalog

class SearchUITest(unittest.IsolatedAsyncioTestCase):
    async def test_student_search_filters_delivery(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db.sqlite"
            data=dict(kind="lecture",university=["جامعة تكريت","University of Tikrit"],year=4,term=1,subject=["الستيل","Steel Design"],title=["محاضرة 1","Lecture 1"],medium="document",value="fake-file-id")
            mid=catalog.save_material(data,db=db)
            catalog.save_material(dict(data,kind="exam",title=["امتحان","Exam"],medium="link",value="https://example.org/exam"),db=db)
            session=FakeSession(); bot=Bot("123456789:FAKE_TEST_TOKEN_00000000000000",session=session)
            seq=1000
            async def send(uid,text=None,callback=None):
                nonlocal seq
                seq+=1
                msg=dict(message_id=seq,date=int(datetime.now(timezone.utc).timestamp()),chat=dict(id=uid,type="private"),**{"from":dict(id=uid,is_bot=False,first_name="Student")},text=text or "menu")
                if callback is not None:
                    msg["from"]=dict(id=123456789,is_bot=True,first_name="Bot")
                    update={"update_id":seq,"callback_query":dict(id=str(seq),chat_instance="test",message=msg,data=callback,**{"from":dict(id=uid,is_bot=False,first_name="Student")})}
                else: update={"update_id":seq,"message":msg}
                await app.dp.feed_update(bot,Update.model_validate(update,context={"bot":bot}))
                return session.calls[-1]
            def button(result,suffix):
                return next(b.callback_data for row in result.reply_markup.inline_keyboard for b in row if b.callback_data.endswith(suffix))
            with ExitStack() as stack:
                for p in (patch.object(search_ui,"get_language",partial(settings.get_language,db=db)),patch.object(search_ui,"search_library",partial(library_search.search_library,db=db)),patch.object(search_ui,"published_universities",partial(library_search.published_universities,db=db)),patch.object(search_ui,"university_name",partial(library_search.university_name,db=db)),patch.object(app,"get_language",partial(settings.get_language,db=db)),patch.object(app,"get_material",partial(catalog.get_material,db=db)),patch.object(app,"owner_id",return_value=1)):
                    stack.enter_context(p)
                result=await send(201,callback="page:search")
                self.assertIn("البحث في المكتبة",result.text)
                result=await send(201,"Steel")
                self.assertIn("النتائج: 2",result.text)
                filter_btn=button(result,":filters")
                stale=await send(202,callback=filter_btn)
                self.assertIsInstance(stale,AnswerCallbackQuery)
                self.assertTrue(stale.show_alert)
                result=await send(201,callback=filter_btn)
                result=await send(201,callback=button(result,":f:k"))
                result=await send(201,callback=button(result,":set:k:lecture"))
                self.assertIn("النتائج: 1",result.text)
                self.assertIn("محاضرة 1",result.text)
                result=await send(201,callback=f"get:{mid}")
                self.assertIsInstance(result,SendDocument)
                self.assertEqual(result.document,"fake-file-id")
                result=await send(201,"nonexistent")
                self.assertIn("لا توجد نتائج",result.text)
                self.assertIsInstance(await send(201,callback=filter_btn),AnswerCallbackQuery)
                settings.set_language(202,"en",db)
                result=await send(202,"/search Tikrit")
                self.assertIn("Results: 2",result.text)
                self.assertIn("University of Tikrit",result.text)
                result=await send(202,callback=button(result,":filters"))
                result=await send(202,callback=button(result,":f:u:0"))
                uid=library_search.published_universities(db=db)[0]["id"]
                result=await send(202,callback=button(result,f":set:u:{uid}"))
                self.assertIn("Results: 2",result.text)
                await send(202,"/menu")
                self.assertIsInstance(await send(202,callback=button(result,":filters")),AnswerCallbackQuery)
            await bot.session.close()
if __name__=="__main__":unittest.main()

import unittest,tempfile
from pathlib import Path
from datetime import datetime,timezone
from functools import partial
from unittest.mock import patch,AsyncMock
from contextlib import ExitStack
from aiogram import Bot
from aiogram.types import Update
from test_telegram import FakeSession
import bot as app,translation_ui,settings
class TranslationUITest(unittest.IsolatedAsyncioTestCase):
    async def test_glossary_and_translation_flow(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db.sqlite"
            session=FakeSession(); bot=Bot("123456789:FAKE_TEST_TOKEN_00000000000000",session=session)
            seq=2000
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
            with ExitStack() as stack:
                for p in (patch.object(translation_ui,"get_language",partial(settings.get_language,db=db)),patch.object(app,"get_language",partial(settings.get_language,db=db)),patch.object(app,"owner_id",return_value=1),patch.object(translation_ui,"ready",return_value=False)):
                    stack.enter_context(p)
                r=await send(301,callback="page:translate")
                self.assertIn("القاموس متاح",r.text)
                await send(301,callback="trn:gloss")
                r=await send(301,"shear force")
                self.assertIn("قوة القص",r.text)
                await send(301,callback="trn:field:struct")
                r=await send(301,"steel")
                self.assertIn("Steel design",r.text)
                await send(301,callback="trn:dir:en")
                self.assertIn("القاموس",(await send(301,"shear force")).text)
                self.assertIn("غير مثبت",(await send(301,"The beam is loaded.")).text)
                settings.set_language(302,"en",db)
                await send(302,"/translate")
                await send(302,callback="trn:dir:ar")
                fake=AsyncMock(return_value="The beam is loaded.")
                with patch.object(translation_ui,"ready",return_value=True),patch.object(translation_ui,"translate",fake):
                    r=await send(302,"العارضة محملة.")
                    fake.assert_awaited_once_with("العارضة محملة.","ar","en")
                    self.assertIn("Review numbers",r.text)
                    self.assertTrue(any("The beam is loaded." in (getattr(c,"text","") or "") for c in session.calls))
                await send(302,"/menu")
                r=await send(302,"random new text")
                self.assertNotIn("Machine translation",r.text)
            await bot.session.close()
if __name__=="__main__":unittest.main()

import unittest,tempfile,sys
from pathlib import Path
from datetime import datetime,timezone
from functools import partial
from unittest.mock import patch
from contextlib import ExitStack
from aiogram import Bot
from aiogram.types import Update
from aiogram.methods import SendDocument
from test_telegram import FakeSession
import bot as app,conversion_ui as ui,conversion_engine as engine,settings
try:
    from PIL import Image
    from pypdf import PdfReader
    HAVE=True
except ImportError:HAVE=False

class CaptureSession(FakeSession):
    def __init__(self):
        super().__init__();self.page_counts=[];self.paths=[]
    async def make_request(self,bot,method,timeout=None):
        if isinstance(method,SendDocument) and hasattr(method.document,"path"):
            p=Path(method.document.path);self.paths.append(p)
            self.page_counts.append(len(PdfReader(p).pages))
        return await super().make_request(bot,method,timeout)

@unittest.skipUnless(HAVE,"Install image and PDF dependencies")
class ConversionUITest(unittest.IsolatedAsyncioTestCase):
    async def test_real_image_flow_authorization_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"db.sqlite";session=CaptureSession();bot=Bot("123456789:FAKE_TEST_TOKEN_00000000000000",session=session)
            seq=3000
            async def send(uid,text=None,callback=None,photo=False):
                nonlocal seq
                seq+=1
                msg=dict(message_id=seq,date=int(datetime.now(timezone.utc).timestamp()),chat=dict(id=uid,type="private"),**{"from":dict(id=uid,is_bot=False,first_name="Student")})
                if photo:msg["photo"]=[dict(file_id="fake-photo",file_unique_id="unique",width=100,height=100,file_size=200)]
                else:msg["text"]=text or "menu"
                if callback is not None:
                    msg["from"]=dict(id=123456789,is_bot=True,first_name="Bot")
                    update={"update_id":seq,"callback_query":dict(id=str(seq),chat_instance="test",message=msg,data=callback,**{"from":dict(id=uid,is_bot=False,first_name="Student")})}
                else:update={"update_id":seq,"message":msg}
                await app.dp.feed_update(bot,Update.model_validate(update,context={"bot":bot}))
                return session.calls[-1]
            async def download(bot,item,path):
                with Image.new("RGB",(100,100),"white") as im:im.save(path)
                return path.stat().st_size
            with ExitStack() as stack:
                for p in (patch.object(ui,"get_language",partial(settings.get_language,db=db)),patch.object(ui,"allowed",side_effect=lambda uid:uid==401),patch.object(engine,"worker_python",return_value=Path(sys.executable)),patch.object(ui,"download_file",download)):
                    stack.enter_context(p)
                r=await send(402,callback="page:convert")
                self.assertIn("الموثوقين فقط",r.text)
                r=await send(401,callback="page:convert")
                self.assertIn("أدوات الملفات",r.text)
                await send(401,callback="cv:op:images")
                r=await send(401,photo=True)
                self.assertIn("تم استلام الملف 1",r.text)
                r=await send(401,photo=True)
                self.assertIn("تم استلام الملف 2",r.text)
                cb=r.reply_markup.inline_keyboard[0][0].callback_data
                r=await send(401,callback=cb)
                self.assertEqual(session.page_counts,[2])
                self.assertTrue(all(not p.exists() for p in session.paths))
                r=await send(401,callback=cb)
                self.assertIn("انتهت",r.text)
            await bot.session.close()
if __name__=="__main__":unittest.main()

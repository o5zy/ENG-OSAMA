"""Optional translation subprocess, separate from bot dependencies."""
import asyncio,json,os,subprocess
from pathlib import Path
from settings import BASE

MAX_TEXT=1600
class TranslationUnavailable(Exception): pass
class TranslationBusy(Exception): pass
class TranslationFailed(Exception): pass

def worker_python(base=BASE):
    folder=base/".translation-venv"
    return folder/("Scripts/python.exe" if os.name=="nt" else "bin/python")

def ready(base=BASE):
    return worker_python(base).is_file() and (base/".translation-ready").is_file()

def env_for_worker(base=BASE):
    env=os.environ.copy()
    for k in ("BOT_TOKEN","ADMIN_ID"):
        env.pop(k,None)
    env.update(PYTHONUTF8="1",ARGOS_DEVICE_TYPE="cpu",ARGOS_PACKAGES_DIR=str(base/"translation_models"),ARGOS_INTER_THREADS="1",ARGOS_INTRA_THREADS="2")
    return env

def translate_sync(text,source,target,base=BASE):
    if (source,target) not in (("ar","en"),("en","ar")) or not 1<=len(text.strip())<=MAX_TEXT:
        raise ValueError("Invalid input")
    if not ready(base): raise TranslationUnavailable()
    try:
        p=subprocess.run([str(worker_python(base)),str(base/"translation_worker.py")],
            input=json.dumps({"text":text,"source":source,"target":target},ensure_ascii=False),
            text=True,encoding="utf-8",capture_output=True,timeout=120,cwd=base,env=env_for_worker(base),
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        data=json.loads(p.stdout)
        out=data.get("translation")
        if p.returncode!=0 or not isinstance(out,str) or not out.strip() or len(out)>20000:
            raise TranslationFailed()
        return out.strip()
    except (OSError,ValueError,subprocess.TimeoutExpired,AttributeError) as exc:
        raise TranslationFailed() from exc

_lock=asyncio.Lock()
async def translate(text,source,target):
    if not ready(): raise TranslationUnavailable()
    if _lock.locked(): raise TranslationBusy()
    async with _lock:
        return await asyncio.to_thread(translate_sync,text,source,target)

"""Orchestrates bounded local conversions; no user-supplied filesystem paths."""
import asyncio,json,os,subprocess
from settings import BASE
from conversion_worker import MAX_SINGLE,MAX_TOTAL,MAX_OUTPUT,MAX_FILES,IMAGE_EXT,OPERATIONS,ConversionError

def worker_python(base=BASE):
    return base/".conversion-venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")

def ready(base=BASE):return worker_python(base).is_file()

def invoke(request,root,base=BASE):
    if not ready(base):raise ConversionError("core_unavailable")
    env=os.environ.copy()
    for k in ("BOT_TOKEN","ADMIN_ID"):env.pop(k,None)
    env["PYTHONUTF8"]="1"
    try:
        p=subprocess.run([str(worker_python(base)),str(base/"conversion_worker.py")],input=json.dumps(request),text=True,encoding="utf-8",capture_output=True,timeout=125,cwd=root,env=env,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        data=json.loads(p.stdout)
        if p.returncode!=0:raise ConversionError(data.get("error","failed"))
        if request["op"]=="status":return data
        name=data.get("file")
        if name not in ("result.pdf","result.txt","result.zip"):raise ConversionError("failed")
        path=root/name
        if not path.is_file() or not 0<path.stat().st_size<=MAX_OUTPUT:raise ConversionError("size")
        return path
    except subprocess.TimeoutExpired as e:raise ConversionError("timeout") from e
    except (OSError,ValueError,TypeError,AttributeError) as e:raise ConversionError("failed") from e

lock=asyncio.Lock()

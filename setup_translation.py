"""Run only from the isolated translation venv, with explicit user setup."""
from pathlib import Path
import os,sys
BASE=Path(__file__).resolve().parent
os.environ["ARGOS_PACKAGES_DIR"]=str(BASE/"translation_models")
os.environ["ARGOS_DEVICE_TYPE"]="cpu"
os.environ["ARGOS_INTER_THREADS"]="1"
os.environ["ARGOS_INTRA_THREADS"]="2"
marker=BASE/".translation-ready"
marker.unlink(missing_ok=True)
def main():
    import argostranslate.package as pkg
    import argostranslate.translate as tr
    installed={(p.from_code,p.to_code) for p in pkg.get_installed_packages()}
    required=[("ar","en"),("en","ar")]
    if not set(required).issubset(installed):
        print("Downloading language model index...",flush=True)
        pkg.update_package_index()
        options=pkg.get_available_packages()
        for source,target in required:
            if (source,target) in installed: continue
            candidates=[p for p in options if p.from_code==source and p.to_code==target]
            if not candidates: raise RuntimeError(f"No {source} -> {target} model")
            print(f"Downloading model {source} -> {target} ...",flush=True)
            pkg.install_from_path(candidates[0].download())
    for source,target,text in [("en","ar","Civil engineering is important."),("ar","en","الهندسة المدنية مهمة.")]:
        print(f"Testing {source} -> {target} (first run may download sentence resources)...",flush=True)
        output=tr.translate(text,source,target)
        if not output or not output.strip() or output.strip()==text: raise RuntimeError("Model did not translate test text.")
    marker.write_text("ar-en,en-ar\n",encoding="utf-8")
    print("TRANSLATION READY: both directions tested successfully.")
try:
    main()
except Exception as exc:
    print("Translation setup failed:",type(exc).__name__)
    # Installation errors may contain useful package/connection diagnostics, but never a bot token.
    print(str(exc)[:700])
    sys.exit(1)

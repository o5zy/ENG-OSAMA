"""JSON stdin/stdout: never accepts keys or user text in command arguments."""
import contextlib,json,sys
def main():
    try:
        request=json.load(sys.stdin)
        text,source,target=request["text"],request["source"],request["target"]
        if (source,target) not in (("ar","en"),("en","ar")) or not isinstance(text,str) or not 1<=len(text.strip())<=1600:
            raise ValueError("bad request")
        with contextlib.redirect_stdout(sys.stderr):
            import argostranslate.translate
            result=argostranslate.translate.translate(text,source,target)
        if not isinstance(result,str) or not result.strip():
            raise ValueError("empty result")
        print(json.dumps({"translation":result},ensure_ascii=True))
        return 0
    except Exception:
        print(json.dumps({"error":"Translation model unavailable or failed"}))
        return 1
if __name__=="__main__":
    raise SystemExit(main())

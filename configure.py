from getpass import getpass
from pathlib import Path
import re
path = Path(__file__).resolve().parent / ".bot-token"
print("Paste your BotFather token below. Input will not be displayed.")
token = getpass("Bot token: ").strip()
if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]{20,}",token):
    print("Invalid token format. Please run Setup.bat again.")
    raise SystemExit(1)
path.write_text(token,encoding="utf-8")
print("Saved locally. Never share the .bot-token file.")

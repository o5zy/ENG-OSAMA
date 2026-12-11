from pathlib import Path
from settings import BASE
path=BASE/".admin-id"
print("Send /id to your Telegram bot to obtain your numeric account ID.")
value=input("Your Telegram ID: ").strip()
if not value.isascii() or not value.isdigit() or not 1<=int(value)<2**63:
    raise SystemExit("Invalid Telegram ID.")
path.write_text(value,encoding="utf-8")
print("Administrator configured. Restart Start.bat.")

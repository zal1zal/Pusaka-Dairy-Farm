"""Run the Pusaka Dairy Farm Telegram Bot locally via long polling.

No ngrok or public HTTPS URL required for local testing:
1. Create a bot via @BotFather on Telegram and copy the token.
2. Put TELEGRAM_BOT_TOKEN=<your-token> in backend/.env.
3. Run from backend/:
       python scripts/run_telegram_bot.py
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _load_dotenv() -> None:
    env_file = BACKEND_DIR / ".env"
    if not env_file.is_file():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def main() -> None:
    _load_dotenv()

    from app.schemas.telegram import TelegramUpdate  # noqa: E402
    from app.services.ai.telegram_service import TelegramService  # noqa: E402

    service = TelegramService()
    if not service.is_configured:
        print("ERROR: TELEGRAM_BOT_TOKEN belum diisi di backend/.env")
        sys.exit(1)

    base_url = f"https://api.telegram.org/bot{service.bot_token}"
    # Clear any old webhook so getUpdates polling works cleanly
    httpx.post(f"{base_url}/deleteWebhook", timeout=10.0)

    me = httpx.get(f"{base_url}/getMe", timeout=10.0).json()
    username = me.get("result", {}).get("username", "bot")
    print(f"Telegram Bot @{username} aktif! Silakan chat bot Anda di Telegram (Ctrl+C untuk berhenti).")

    offset = 0
    while True:
        try:
            resp = httpx.get(
                f"{base_url}/getUpdates",
                params={"timeout": 25, "offset": offset},
                timeout=35.0,
            )
            data = resp.json()
            for raw_update in data.get("result", []):
                offset = raw_update["update_id"] + 1
                update = TelegramUpdate.model_validate(raw_update)
                ack = service.handle_update(update)
                if ack.processed_messages:
                    msg_text = update.message.text if update.message else ""
                    print(f"[IN ] {msg_text}")
                    print(f"[OUT] sent={ack.sent_replies} | {ack.reply_preview}")
        except KeyboardInterrupt:
            print("\nBot dihentikan.")
            break
        except Exception as exc:
            print(f"[WARN] Polling error: {exc}")
            time.sleep(2.0)


if __name__ == "__main__":
    main()

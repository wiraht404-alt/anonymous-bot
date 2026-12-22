import os
import json
import time
from rubikabot import Bot

RUBIKA_BOT_TOKEN = os.environ.get("RUBIKA_BOT_TOKEN", "")

OWNER_IDS = [
    "b0C5JzC0ZUz03ff0b4cea6f37a9806c7",
    "u0C5JzC071d8a20b48b8056431e0cd06",
    "b0IskSg0ZUz09e1cd05d052e529e2894",
    "u0IskSg0c983e6795ee5f5c6ce34d362",
]

bot = Bot(RUBIKA_BOT_TOKEN)

try:
    with open("config.json", "r", encoding="utf-8") as f:
        cfg = json.load(f)
    ADMIN_CHATS = cfg.get("admin_chats", [])
except:
    ADMIN_CHATS = []

state = {}
last_update_id = None

def get_val(obj, key, default=None):
    """خوندن مقدار از دیکشنری یا شیء به صورت امن"""
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)

def is_owner(msg):
    sender = get_val(msg, "sender_id") or get_val(msg, "author_object_guid")
    return sender in OWNER_IDS

def send(chat_id, text):
    bot.send_message(chat_id, text)

def handle_owner(msg, chat_id):
    text = (get_val(msg, "text") or "").strip()
    text_clean = text.lstrip("/")

    if text_clean == "مخالف":
        send(chat_id, "👋 ربات متوقف شد.")
        return "STOP"

    if text_clean.lower() == "start":
        state[chat_id] = {"step": "waiting_text"}
        send(chat_id, "📝 متن پیام را وارد کنید:")
        return

    st = state.get(chat_id, {})

    if st.get("step") == "waiting_text":
        st["text"] = text
        st["step"] = "confirm"
        send(chat_id, f"📄 متن پیام:\n{text}\n\nتایید می‌کنی؟ (بله / خیر)")
        state[chat_id] = st
        return

    if st.get("step") == "confirm":
        if text in ("بله", "yes", "تایید"):
            if not ADMIN_CHATS:
                send(chat_id, "⚠️ لیست گروه/کانال‌ها خالیه!")
                state.pop(chat_id, None)
                return
            st["step"] = "choose_target"
            state[chat_id] = st
            lines = ["📍 کدام گروه/کانال؟"]
            for i, c in enumerate(ADMIN_CHATS):
                lines.append(f"{i+1}. {c['title']}")
            send(chat_id, "\n".join(lines))
        else:
            send(chat_id, "❌ لغو شد.")
            state.pop(chat_id, None)
        return

    if st.get("step") == "choose_target":
        try:
            idx = int(text) - 1
            target = ADMIN_CHATS[idx]
            bot.send_message(target["chat_id"], st["text"])
            send(chat_id, f"✅ پیام در «{target['title']}» ارسال شد.")
        except Exception as e:
            send(chat_id, f"❌ خطا: {e}")
        state.pop(chat_id, None)
        return

def main():
    global last_update_id
    print("🤖 ربات آنلاین شد. منتظر پیام مالک...")
    while True:
        try:
            page = bot.get_updates()
            items = page.updates
            if items:
                for u in items:
                    ud = u.__dict__ if hasattr(u, "__dict__") else u
                    upd_id = get_val(ud, "update_id")
                    # اگه update_id نبود، از message_id استفاده کن
                    if not upd_id:
                        nm = get_val(ud, "new_message")
                        upd_id = get_val(nm, "message_id") if nm else None

                    if last_update_id is not None and upd_id and str(upd_id) <= str(last_update_id):
                        continue
                    if upd_id:
                        last_update_id = upd_id

                    msg = get_val(ud, "new_message")
                    if not msg:
                        continue

                    if not is_owner(msg):
                        continue

                    chat_id = get_val(ud, "chat_id") or get_val(msg, "chat_id")
                    result = handle_owner(msg, chat_id)
                    if result == "STOP":
                        print("👋 ربات بسته شد.")
                        return
        except Exception as e:
            print(f"⚠️ خطا: {e}")
        time.sleep(2)

if __name__ == "__main__":
    main()

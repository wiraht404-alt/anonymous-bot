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

def to_dict(obj):
    """تبدیل شیء به دیکشنری برای دسترسی راحت"""
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "__dict__"):
        return obj.__dict__
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return {}

def is_owner(msg):
    d = to_dict(msg)
    sender = d.get("sender_id") or d.get("author_object_guid") or d.get("sender_guid")
    return sender in OWNER_IDS

def send(chat_id, text):
    bot.send_message(chat_id, text)

def handle_owner(msg):
    d = to_dict(msg)
    text = (d.get("text") or "").strip()
    chat_id = d.get("chat_id")

    if text == "مخالف":
        send(chat_id, "👋 ربات متوقف شد.")
        return "STOP"

    if text.lower() == "start":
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
            items = page.updates  # لیست آپدیت‌ها
            if items:
                for u in items:
                    ud = to_dict(u)
                    upd_id = ud.get("update_id")
                    if last_update_id is not None and upd_id and upd_id <= last_update_id:
                        continue
                    if upd_id:
                        last_update_id = upd_id

                    msg = ud.get("new_message") or ud.get("message")
                    if not msg:
                        continue

                    if not is_owner(msg):
                        continue

                    result = handle_owner(msg)
                    if result == "STOP":
                        print("👋 ربات بسته شد.")
                        return
        except Exception as e:
            print(f"⚠️ خطا: {e}")
        time.sleep(2)

if __name__ == "__main__":
    main()

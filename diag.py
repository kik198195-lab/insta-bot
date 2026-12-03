# -*- coding: utf-8 -*-
"""Диагностика: что Instagram отдаёт боту (свежесть директа и комментариев).
Ничего не отправляет. Запуск на GitHub: Run workflow → mode: diag
"""
import bot


def main():
    page = bot.call("GET", "me", {"fields": "id,name,instagram_business_account{id,username}"})
    ig = page["instagram_business_account"]
    print("Страница:", page.get("name"), page["id"], " Instagram: @" + ig["username"])
    print("Сейчас (UTC):", bot.NOW.strftime("%Y-%m-%d %H:%M"))

    try:
        perms = bot.call("GET", "me/permissions").get("data", [])
        print("Разрешения:", ", ".join(f"{p['permission']}={p['status']}" for p in perms) or "—")
    except RuntimeError as e:
        print("Разрешения: не удалось прочитать —", e)

    convs = bot.call("GET", f"{page['id']}/conversations", {
        "platform": "instagram", "fields": "id,updated_time,messages.limit(3){from,created_time}",
        "limit": 20}).get("data", [])
    print(f"\nДирект: {len(convs)} переписок (самые свежие сверху)")
    for cv in convs[:12]:
        msgs = cv.get("messages", {}).get("data", [])
        last = msgs[0] if msgs else {}
        who = "мы" if last.get("from", {}).get("id") == ig["id"] else "клиент"
        print(f"  обновлена {cv.get('updated_time', '')[:16]}  последнее сообщение "
              f"{last.get('created_time', '—')[:16]} ({who})")

    media = bot.call("GET", f"{ig['id']}/media", {"fields": "id,timestamp,comments_count", "limit": 5})["data"]
    print("\nПоследние публикации:")
    for m in media:
        cs = bot.call("GET", f"{m['id']}/comments", {"fields": "timestamp", "limit": 50}).get("data", [])
        newest = max((c["timestamp"] for c in cs), default="—")
        print(f"  пост {m['timestamp'][:16]}  комментариев по счётчику {m.get('comments_count')}, "
              f"отдано API {len(cs)}, самый свежий {newest[:16]}")


if __name__ == "__main__":
    main()

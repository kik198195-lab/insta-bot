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
        "platform": "instagram", "fields": "id,updated_time,messages.limit(4){id,from,created_time,message}",
        "limit": 20}).get("data", [])
    print("\nАктивные сторис:")
    try:
        for s in bot.call("GET", f"{ig['id']}/stories", {"fields": "id,timestamp,media_type"}).get("data", []):
            print(" ", s["timestamp"][:16], s.get("media_type"), "→", bot.story_topic(s["id"]) or "не поняла")
    except RuntimeError as e:
        print("  ошибка:", str(e)[:200])
    print(f"\nДирект: {len(convs)} переписок (самые свежие сверху)")
    for cv in convs[:12]:
        msgs = cv.get("messages", {}).get("data", [])
        last = msgs[0] if msgs else {}
        who = "мы" if last.get("from", {}).get("id") == ig["id"] else "клиент"
        print(f"  обновлена {cv.get('updated_time', '')[:16]}  последнее сообщение "
              f"{last.get('created_time', '—')[:16]} ({who})")
        for x in msgs:
            w = "МЫ    " if x.get("from", {}).get("id") == ig["id"] else "клиент"
            t = (x.get("message") or "[вложение]").replace("\n", " ")
            print(f"      {x['created_time'][5:16]} {w}: {t[:70]}")

    print("\nОтветы на сторис:")
    for cv in convs:
        for x in cv.get("messages", {}).get("data", []):
            if x.get("from", {}).get("id") != ig["id"] and bot.NOW - bot.ts(x["created_time"]) < bot.timedelta(hours=48):
                st = bot.replied_story(x["id"])
                t = (x.get("message") or "")[:40]
                print(f"  «{t}» —", "ответ на сторис: " + (bot.story_topic(*st) or "не поняла") if st else "не сторис")

    media = bot.call("GET", f"{ig['id']}/media", {"fields": "id,timestamp,comments_count", "limit": 5})["data"]
    print("\nПоследние публикации:")
    for m in media:
        cs = bot.call("GET", f"{m['id']}/comments", {"fields": "timestamp,text,username,replies{timestamp,text,username}", "limit": 50}).get("data", [])
        newest = max((c["timestamp"] for c in cs), default="—")
        print(f"  пост {m['timestamp'][:16]}  комментариев по счётчику {m.get('comments_count')}, "
              f"отдано API {len(cs)}, самый свежий {newest[:16]}")
        for c in sorted(cs, key=lambda c: c["timestamp"], reverse=True)[:3]:
            print(f"      {c['timestamp'][5:16]} @{c.get('username')}: {c.get('text','')[:40]}")
            for r in c.get("replies", {}).get("data", []):
                print(f"         ↳ {r['timestamp'][5:16]} @{r.get('username')}: {r.get('text','')[:60]}")


def scan_old_posts(ig):
    """Свежие комментарии под старыми публикациями (бот смотрит только последние POSTS)."""
    url, n, hits = f"{ig['id']}/media", 0, []
    params = {"fields": "id,timestamp,permalink,comments_count,comments.limit(50){timestamp,username,text,replies{username}}",
              "limit": 50}
    page = bot.call("GET", url, params)
    while True:
        for m in page.get("data", []):
            n += 1
            for c in m.get("comments", {}).get("data", []):
                if bot.NOW - bot.ts(c["timestamp"]) <= bot.timedelta(hours=48):
                    ans = any(r.get("username") == ig["username"] for r in c.get("replies", {}).get("data", []))
                    hits.append((n, m["timestamp"][:10], m.get("comments_count"), c, ans))
        nxt = page.get("paging", {}).get("next")
        if not nxt or n >= 200:
            break
        import json, urllib.request
        with urllib.request.urlopen(nxt, timeout=30) as r:
            page = json.loads(r.read().decode())
    print()
    print(f"Просмотрено публикаций: {n}. Комментарии за 48 ч (№ поста по свежести):")
    for n_, d, cc, c, ans in sorted(hits, key=lambda h: h[3]["timestamp"], reverse=True)[:60]:
        print(f"  пост №{n_:<3} от {d} (комм. {cc}) {c['timestamp'][5:16]} @{c.get('username')}: "
              f"{c.get('text','')[:40]!r} {'— ОТВЕЧЕН' if ans else '— БЕЗ ОТВЕТА'}")


def reading_posts(ig):
    """Публикации про технику чтения: ссылка, подпись, комментарии и ответы."""
    from replies import is_reading_post
    for m in bot.call("GET", f"{ig['id']}/media", {"fields": "id,timestamp,permalink,caption,comments.limit(50){timestamp,username,text,replies{username,text}}", "limit": 15})["data"]:
        cap = m.get("caption") or ""
        if "чтени" not in cap.lower():
            continue
        print("\nРИЛС", m["permalink"], m["timestamp"][:16], "узнан:", is_reading_post(m["permalink"], cap))
        print(cap)
        for c in m.get("comments", {}).get("data", []):
            ans = [r.get("text", "")[:70] for r in c.get("replies", {}).get("data", []) if r.get("username") == ig["username"]]
            print(f"   {c['timestamp'][5:16]} @{c.get('username')}: {c.get('text', '')[:50]!r} → {ans}")


if __name__ == "__main__":
    reading_posts(bot.call("GET", "me", {"fields": "instagram_business_account{id,username}"})["instagram_business_account"])
    raise SystemExit
    main()
    scan_old_posts(bot.call("GET", "me", {"fields": "instagram_business_account{id,username}"})["instagram_business_account"])

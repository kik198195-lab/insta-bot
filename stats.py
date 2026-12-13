# -*- coding: utf-8 -*-
"""Статистика рилсов и активности бота. Ничего не отправляет.
Запуск на GitHub: Run workflow → mode: stats
"""
from collections import Counter

import bot

NOINS = [1]
SKIP_REPLIES = True
METRICS = "views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time"


def ins(mid, metrics):
    try:
        d = bot.call("GET", f"{mid}/insights", {"metric": metrics}).get("data", [])
        return {x["name"]: x["values"][0]["value"] if x.get("values") else x.get("total_value", {}).get("value")
                for x in d}
    except RuntimeError as e:
        return {"err": str(e)[:160]}


def main():
    page = bot.call("GET", "me", {"fields": "instagram_business_account{id,username,followers_count,media_count}"})
    ig = page["instagram_business_account"]
    print(f"@{ig['username']}  подписчиков {ig.get('followers_count')}  публикаций {ig.get('media_count')}")
    print("Сейчас (UTC):", bot.NOW.strftime("%Y-%m-%d %H:%M"))

    media = bot.get_all(f"{ig['id']}/media", {
        "fields": "id,permalink,timestamp,media_type,media_product_type,like_count,comments_count,caption,is_shared_to_feed",
        "limit": 50}, limit_pages=4)[:200]

    print("\nДата        тип    просм  охват  лайк комм сохр репост  ср.просм(с)  подпись")
    for m in media:
        kind = m.get("media_product_type", "")
        met = METRICS if kind == "REELS" else "views,reach,saved,shares,total_interactions"
        s = ins(m["id"], met) if not NOINS else {}
        if "err" in s:
            NOINS.append(1)
            s = {}
        avg = s.get("ig_reels_avg_watch_time")
        avg = f"{avg / 1000:.1f}" if isinstance(avg, (int, float)) else "-"
        cap = (m.get("caption") or "").replace("\n", " ")
        tags = cap.count("#")
        print(f"{m['timestamp'][:10]}  {kind[:6]:6} {s.get('views', '-'):>6} {s.get('reach', '-'):>6} "
              f"{m.get('like_count', '-'):>4} {m.get('comments_count', '-'):>4} {s.get('saved', '-'):>4} "
              f"{s.get('shares', '-'):>6}  {avg:>10}   [{len(cap)} симв, #{tags}] {cap[:50]}  {(m.get('permalink') or '').rstrip('/').split('/')[-1]}")

    # Сколько ответов бот/аккаунт писал под комментариями по дням
    per_day, same = Counter(), Counter()
    for m in media[:30] if not SKIP_REPLIES else []:
        cs = bot.get_all(f"{m['id']}/comments",
                         {"fields": "timestamp,username,replies{timestamp,username,text}", "limit": 50}, limit_pages=4)
        for c in cs:
            for r in c.get("replies", {}).get("data", []):
                if r.get("username") == ig["username"]:
                    per_day[r["timestamp"][:10]] += 1
                    same[(r.get("text") or "")[:60]] += 1
    print("\nОтветы аккаунта под комментариями (последние 30 публикаций), по дням:")
    for d in sorted(per_day)[-35:]:
        print(f"  {d}  {per_day[d]}")
    print("\nСамые частые тексты ответов:")
    for t, n in same.most_common(6):
        print(f"  {n:4} × {t}")

    # Общий охват аккаунта по дням
    try:
        d = bot.call("GET", f"{ig['id']}/insights", {"metric": "reach", "period": "day"}).get("data", [])
        print("\nОхват аккаунта по дням:")
        for x in d:
            for v in x.get("values", []):
                print(f"  {v['end_time'][:10]}  {v['value']}")
    except RuntimeError as e:
        print("\nОхват аккаунта: ошибка", str(e)[:200])


if __name__ == "__main__":
    main()

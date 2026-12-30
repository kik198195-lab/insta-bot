# -*- coding: utf-8 -*-
"""Когда лучше выкладывать рилсы. Ничего не отправляет.
Запуск на GitHub: Run workflow → mode: time

Журнал запуска открыт для всех, поэтому печатаем только сводку: без имён, подписей и ссылок.
Просмотры ключу бота недоступны (нет права instagram_manage_insights), поэтому считаем по лайкам и комментариям.
Сила рилса = его лайки / обычные лайки соседних рилсов (так рост аккаунта не мешает сравнению). 1.0 — как обычно.
"""
from collections import defaultdict
from datetime import timedelta
from statistics import median

import bot

ZONE = timedelta(hours=5)  # Казахстан
DAYS = ("пн", "вт", "ср", "чт", "пт", "сб", "вс")
YOUNG = timedelta(days=3)  # свежие рилсы ещё набирают лайки
NEAR = 8                   # с каким числом соседей с каждой стороны сравниваем


def power(reels):
    """[(время UTC, лайки)] от старых к новым → [(время, сила)]"""
    out = []
    for i, (t, v) in enumerate(reels):
        around = [x for _, x in reels[max(0, i - NEAR):i] + reels[i + 1:i + 1 + NEAR]]
        if len(around) >= 4 and median(around):
            out.append((t, v / median(around)))
    return out


def table(title, rows, order):
    print(f"\n{title}\n  {'':14}{'рилсов':>7}{'сила':>7}{'лучше обычного':>16}")
    for k in order:
        if rows.get(k):
            r = rows[k]
            print(f"  {k:14}{len(r):>7}{median(r):>7.2f}{sum(x > 1 for x in r) / len(r):>15.0%}")


def report(reels, posted):
    """reels — рилсы старше трёх дней с числом лайков или комментариев; posted — время всех публикаций (для паузы между ними)"""
    rated = power(reels)
    print("Рилсов в расчёте:", len(rated), "| с", reels[0][0].date() if reels else "—", "по", reels[-1][0].date() if reels else "—")
    hour, day, gap = defaultdict(list), defaultdict(list), defaultdict(list)
    slots = [f"{h:02}–{h + 3:02} ч" for h in range(0, 24, 3)]
    gaps = ("до 3 ч", "3–12 ч", "12–36 ч", "больше 36 ч")
    for t, p in rated:
        local = t + ZONE
        hour[slots[local.hour // 3]].append(p)
        day[DAYS[local.weekday()]].append(p)
        for name, near in (("до", [t - x for x in posted if x < t]), ("после", [x - t for x in posted if x > t])):
            if near:
                h = min(near).total_seconds() / 3600
                gap[name, gaps[0 if h < 3 else 1 if h < 12 else 2 if h < 36 else 3]].append(p)
    table("Время публикации (Казахстан)", hour, slots)
    table("День недели", day, DAYS)
    table("Сколько прошло после прошлого рилса", {k[1]: v for k, v in gap.items() if k[0] == "до"}, gaps)
    table("Через сколько вышел следующий рилс", {k[1]: v for k, v in gap.items() if k[0] == "после"}, gaps)


def main():
    ig = bot.call("GET", "me", {"fields": "id,instagram_business_account{id}"})["instagram_business_account"]["id"]
    media = bot.get_all(f"{ig}/media", {"fields": "id,timestamp,media_product_type,like_count,comments_count", "limit": 50}, limit_pages=4)
    reels = sorted(((bot.ts(m["timestamp"]), m) for m in media if m.get("media_product_type") == "REELS"), key=lambda x: x[0])
    for title, field in (("ПО ЛАЙКАМ", "like_count"), ("ПО КОММЕНТАРИЯМ", "comments_count")):
        print(f"\n===== {title} =====")
        report([(t, m[field]) for t, m in reels if bot.NOW - t >= YOUNG and m.get(field) is not None], [t for t, _ in reels])


if __name__ == "__main__":
    main()

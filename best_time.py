# -*- coding: utf-8 -*-
"""Когда лучше выкладывать рилсы. Ничего не отправляет.
Запуск на GitHub: Run workflow → mode: time

Журнал запуска открыт для всех, поэтому печатаем только сводку: без имён, подписей, ссылок и числа просмотров.
Сила рилса = его просмотры / обычные просмотры соседних рилсов (так рост аккаунта не мешает сравнению). 1.0 — как обычно.
"""
from collections import defaultdict
from datetime import timedelta
from statistics import median

import bot

ZONE = timedelta(hours=5)  # Казахстан
DAYS = ("пн", "вт", "ср", "чт", "пт", "сб", "вс")
YOUNG = timedelta(days=3)  # свежие рилсы ещё набирают просмотры
NEAR = 8                   # с каким числом соседей с каждой стороны сравниваем


def power(reels):
    """[(время UTC, просмотры)] от старых к новым → [(время, сила)]"""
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
    """reels — рилсы старше трёх дней с просмотрами; posted — время всех публикаций (для паузы между ними)"""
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


def online(ig):
    """Когда подписчики в сети: доля от самого людного часа."""
    try:
        data = bot.call("GET", f"{ig}/insights", {"metric": "online_followers", "period": "lifetime"}).get("data", [])
    except RuntimeError as e:
        return print("\nКогда подписчики в сети: Instagram не отдал", str(e)[-160:])
    hours = defaultdict(list)
    for v in (data[0].get("values", []) if data else []):
        start = bot.ts(v["end_time"])  # конец суток отсчёта = начало следующих: из него узнаём сдвиг часов
        for h, n in (v.get("value") or {}).items():
            hours[(start + ZONE + timedelta(hours=int(h))).hour].append(n)
    if not hours:
        return print("\nКогда подписчики в сети: данных нет")
    top = max(median(x) for x in hours.values()) or 1
    print("\nПодписчики в сети (Казахстан, доля от пика):")
    for h in sorted(hours):
        print(f"  {h:02} ч {median(hours[h]) / top:>5.0%}")


def main():
    ig = bot.call("GET", "me", {"fields": "id,instagram_business_account{id}"})["instagram_business_account"]["id"]
    media = bot.get_all(f"{ig}/media", {"fields": "id,timestamp,media_product_type", "limit": 50}, limit_pages=3)
    reels = sorted((bot.ts(m["timestamp"]), m["id"]) for m in media if m.get("media_product_type") == "REELS")
    seen, lost = [], 0
    for t, i in reels:
        if bot.NOW - t < YOUNG:
            continue
        try:
            d = bot.call("GET", f"{i}/insights", {"metric": "views"}).get("data", [])
            seen.append((t, d[0]["values"][0]["value"]))
        except (RuntimeError, LookupError):
            lost += 1
    if lost:
        print("без статистики:", lost)
    report(seen, [t for t, _ in reels])
    online(ig)


if __name__ == "__main__":
    main()

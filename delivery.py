# -*- coding: utf-8 -*-
"""Отправка купленной игры в директе: вы пишете клиенту «+», бот присылает ссылку на игру и страницу, где её скачать.

  +                    — клиент прислал чек (картинку), и в переписке речь только об одной игре из списка KITS
  + Строение цветка    — отправить именно эту игру (так же: + Солнечная система)

Адрес сайта с играми лежит в скрытом секрете GitHub GAMES_SITE: репозиторий открытый, ссылки на игры сюда класть нельзя.
Instagram не принимает файлы HTML, поэтому отправляем страницу комплекта: на ней кнопки «Скачать».
"""
import os
import re

import replies

SITE = os.environ.get("GAMES_SITE", "").strip()
SITE = SITE.rstrip("/") + "/" if SITE.startswith("https://") else ""
DELIVERED = "✅ Оплату получила"
KITS = {"cvetok": {"название": "Строение цветка", "папка": "stroenie-cvetka", "страница": "komplekt.html", "лист": True},
        "solnce": {"название": "Солнечная система", "папка": "solnechnaya-sistema", "страница": "komplekt.html"}}


def is_command(text):
    """Похоже на команду «+» или «+ название» (а не «+7 700 …» и не длинное сообщение)."""
    t = (text or "").strip()
    return t.startswith("+") and len(t) <= 60 and not re.match(r"\+\s*\d", t)


def topics(text):
    """Про какие игры это сообщение: 'cvetok' — из списка KITS, 'другое' — остальные."""
    t = text or ""
    topic = replies.site_topic(t)
    if topic:
        return {topic if topic in KITS else "другое"}
    other = replies.keyword_reply(t) or replies.is_reading(t) or replies._has(replies._DOSKA, t) or replies._has(replies._COURSE, t)
    return {"другое"} if other else set()


def told(text):
    """О какой игре бот уже рассказал клиенту: в его сообщении есть «Рассказываю про игру «Название»»."""
    m = re.search(r"Рассказываю про (?:игру|тренажёр) «([^»]+)»", text or "")
    return (topics(m[1]) or {"другое"}) if m else set()


def plan(command, client_texts, has_receipt, our_texts=()):
    """→ (игра из KITS или None, почему не отправили). has_receipt() спрашивает Instagram только при необходимости."""
    name = command.strip().lstrip("+").strip()
    if name:
        found = topics(name) & set(KITS)
        return (found.pop(), "") if len(found) == 1 else (None, "в «+» не названа игра из списка комплектов")
    found = set().union(*map(topics, client_texts), *map(told, our_texts))
    if len(found) != 1 or not found <= set(KITS):
        return None, "непонятно, какая игра куплена"
    return (found.pop(), "") if has_receipt() else (None, "нет чека от клиента")


def message(game):
    kit = KITS[game]
    base = f"{SITE}{kit['папка']}/"
    sheet = kit.get("лист")  # к игре прилагается рабочий лист
    return (f"{DELIVERED}, спасибо! 💛\n\n"
            f"🎮 «{kit['название']}»\n"
            f"▶️ Открыть игру:\n{base}\n\n"
            f"{'📄 Скачать игру и рабочий лист' if sheet else '📥 Скачать игру'}:\n{base}{kit['страница']}\n\n"
            + ("Сохраните ссылки. Рабочий лист распечатайте: в нём задания для учеников и ответы для учителя.\n\n" if sheet else
               "Сохраните ссылки. Скачанный файл открывается в браузере и работает без интернета.\n\n")
            + replies.WARNING)

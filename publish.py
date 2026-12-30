# -*- coding: utf-8 -*-
"""Выложить готовый рилс в @dlya.urokov23. Запуск на GitHub: Run workflow → mode: publish, post: имя файла из папки posts.

posts/<имя>.json: {"video": ссылка на mp4, "cover": ссылка на jpg, "caption": подпись}
Один и тот же рилс второй раз не выкладывает: сначала ищет подпись среди последних публикаций.
"""
import json
import os
import re
import sys
import time

import bot

HERE = os.path.dirname(os.path.abspath(__file__))
WAIT = 15  # сек между проверками, готово ли видео


def load(name):
    if not re.fullmatch(r"[\w-]+", name or ""):
        sys.exit("Укажите имя поста из папки posts")
    with open(os.path.join(HERE, "posts", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def title(caption):
    return (caption or "").strip().split("\n")[0].strip()


def already(ig, caption):
    """Публикация с такой же первой строкой подписи — или None."""
    media = bot.call("GET", f"{ig}/media", {"fields": "id,permalink,caption", "limit": 30}).get("data", [])
    return next((m for m in media if title(m.get("caption")) == title(caption)), None)


def publish(post, tries=24):
    page = bot.call("GET", "me", {"fields": "id,instagram_business_account{id,username}"})
    ig = page["instagram_business_account"]["id"]
    old = already(ig, post["caption"])
    if old:
        print("Уже выложен:", old["permalink"])
        return old["permalink"]
    if bot.DRY:
        print("Пробный режим — не выкладываю")
        return None
    box = bot.call("POST", f"{ig}/media", body={"media_type": "REELS", "video_url": post["video"], "cover_url": post["cover"],
                                                "caption": post["caption"], "share_to_feed": True})["id"]
    for _ in range(tries):
        time.sleep(WAIT)
        st = bot.call("GET", box, {"fields": "status_code,status"})
        print("Instagram обрабатывает видео:", st.get("status_code"), flush=True)
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            sys.exit("Instagram не принял видео: " + str(st.get("status")))
    else:
        sys.exit("Instagram слишком долго обрабатывает видео, рилс не выложен")
    done = bot.call("POST", f"{ig}/media_publish", body={"creation_id": box})["id"]
    link = bot.call("GET", done, {"fields": "permalink"})["permalink"]
    print("Рилс выложен:", link)
    return link


if __name__ == "__main__":
    if not bot.TOKEN:
        sys.exit("Нет токена: задайте переменную IG_TOKEN")
    publish(load(os.environ.get("POST", "")))

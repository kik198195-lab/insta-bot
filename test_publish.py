# -*- coding: utf-8 -*-
"""Проверка публикации без Instagram: python -X utf8 test_publish.py"""
import glob
import os

import bot
import publish

publish.WAIT = 0
POST = {"video": "v", "cover": "c", "caption": "Заголовок 🌸\n\nтекст"}


def run(media=(), states=("IN_PROGRESS", "FINISHED"), dry=False):
    log, st = [], list(states)

    def call(method, path, params=None, body=None):
        log.append((method, path, body))
        if path == "me":
            return {"id": "1", "instagram_business_account": {"id": "IG", "username": "u"}}
        if (method, path) == ("GET", "IG/media"):
            return {"data": list(media)}
        if (method, path) == ("POST", "IG/media"):
            return {"id": "BOX"}
        if path == "BOX":
            return {"status_code": st.pop(0) if len(st) > 1 else st[0], "status": "x"}
        if path == "IG/media_publish":
            assert body == {"creation_id": "BOX"}
            return {"id": "NEW"}
        if path == "NEW":
            return {"permalink": "https://www.instagram.com/reel/NEW/"}
        raise AssertionError((method, path))
    bot.call, bot.DRY = call, dry
    try:
        return publish.publish(POST, tries=4), [x for x in log if x[0] == "POST"]
    except SystemExit as e:
        return "стоп: " + str(e), [x for x in log if x[0] == "POST"]


link, posts = run()
assert link.endswith("/NEW/") and [p[1] for p in posts] == ["IG/media", "IG/media_publish"]
assert posts[0][2]["media_type"] == "REELS" and posts[0][2]["caption"] == POST["caption"]
# такой рилс уже есть — второй раз не выкладываем
link, posts = run(media=[{"id": "7", "permalink": "old", "caption": "Заголовок 🌸\nдругое"}])
assert link == "old" and posts == []
# чужие и пустые подписи не мешают
assert run(media=[{"id": "8", "permalink": "p"}, {"id": "9", "permalink": "p", "caption": "Другое"}])[0].endswith("/NEW/")
# видео не принято или обрабатывается слишком долго — не публикуем
for bad in (("ERROR",), ("IN_PROGRESS",)):
    link, posts = run(states=bad)
    assert link.startswith("стоп") and [p[1] for p in posts] == ["IG/media"]
assert run(dry=True) == (None, [])
# готовые посты: ограничения Instagram и правила аккаунта (без цен)
for f in glob.glob(os.path.join(publish.HERE, "posts", "*.json")):
    p = publish.load(os.path.basename(f)[:-5])
    assert len(p["caption"]) <= 2200 and p["caption"].count("#") <= 30 and "₸" not in p["caption"] and "₽" not in p["caption"], f
    assert all(p[k].startswith("https://kik198195-lab.github.io/katalog-igr/video/") for k in ("video", "cover")), f  # ссылки на игры сюда класть нельзя
for bad in ("", "../x", "a/b"):
    try:
        publish.load(bad); raise AssertionError(bad)
    except SystemExit:
        pass
print("публикация: ok")

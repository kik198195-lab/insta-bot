# -*- coding: utf-8 -*-
"""Проверка: python test_replies.py — покажет, что бот ответит на примеры."""
from replies import classify_comment, classify_dm

COMMENTS = [
    "Фонетика", "Сколько стоит?", "Хочу!", "+", "Класс! 😍", "🔥🔥🔥", "❤️",
    "@aigul_88 @dana.k", "Что за программа?", "Как записаться на курс?",
    "Где можно взять эту игру?", "Для 2 класса есть?", "Спасибо большое",
]
DMS = [
    ("Здравствуйте, сколько стоит игра?", True), ("Хочу на курс", True),
    ("Привет", True), ("Привет", False), ("Скиньте каталог", False),
    ("В какой программе вы делаете?", True),
]

from replies import DM_DOSKA, is_doska_post

# Под постом про «Умную доску» — в директ уходит описание доски с ценой
assert is_doska_post("🎨 «УМНАЯ ДОСКА» — всё необходимое для урока", "")
assert is_doska_post("", "https://www.instagram.com/reel/DgC3MErNlMo/")
assert not is_doska_post("Тренажер «Части речи»", "https://www.instagram.com/reel/Df1maWeIcmz/")
for c in ["+", "Хочу", "Сколько стоит?", "Доска", "Можно мне?"]:
    r = classify_comment(c, doska=True)
    print(f"ДОСКА-КОММЕНТ «{c}» → {r[0]}  | ЛС: {'доска' if r[1] == DM_DOSKA else r[1] and 'другое'}")
    assert r[1] == DM_DOSKA and "₸" not in r[0]
assert classify_comment("Спасибо 😍", doska=True)[1] is None
assert classify_comment("Хочу умную доску")[1] == DM_DOSKA
assert classify_dm("Сколько стоит умная доска?", True) == DM_DOSKA
assert classify_dm("Сколько стоит игра?", True) != DM_DOSKA
assert classify_dm("Доска", True) == DM_DOSKA
assert classify_dm("Сколько стоит доска для склонения?", True) != DM_DOSKA
assert classify_dm("Работает на интерактивной доске?", True) != DM_DOSKA
assert classify_comment("Доска для склонения есть?")[1] != DM_DOSKA
assert "2700" in DM_DOSKA and "umnaya-doska" not in DM_DOSKA
from replies import DM_PRICES
assert "не входят тренажёры «Читай и догоняй!», «Техника чтения» и сайты по подписке" in DM_PRICES
assert "1 год — 5000 ₸" in DM_PRICES
print()

for c in COMMENTS:
    r = classify_comment(c)
    print(f"КОММЕНТ «{c}» →", "(пропуск)" if r is None else f"{r[0]}  | ЛС: {'да' if r[1] else 'нет'}")
    if r:
        assert "₸" not in r[0] and "₽" not in r[0], "цена в комментарии!"
print()
for t, first in DMS:
    r = classify_dm(t, first)
    print(f"ДИРЕКТ «{t}» (впервые={first}) →", "(пропуск)" if r is None else r.split("\n")[0] + " … " + r.split("\n")[2][:40])
print("\nOK")

from replies import DM_NO_WA
assert classify_dm('У меня нет ватсапа', False) == DM_NO_WA
assert classify_dm('Сколько стоит?', True) != DM_NO_WA

# Техника чтения: сайт и файл — разные товары
from replies import (COMMENT_REPLY_READING, DM_PRICES, DM_READING, DM_READING_FILE, DM_READING_SITE,
                     READING_MARK, is_reading, reading_choice, with_warning)
for q in ["Техника чтения", "Сколько стоит техника чтения?", "хочу тренажер скорочтения", "Читай и догоняй", "проверка скорости чтения"]:
    assert classify_dm(q, True) == DM_READING and classify_dm(q, False) == DM_READING, q
    assert classify_comment(q) == (COMMENT_REPLY_READING, DM_READING), q
for q in ["+", "Хочу", "Сколько стоит?"]:
    assert classify_comment(q, reading=True)[1] == DM_READING, q
assert classify_comment("Спасибо 😍", reading=True)[1] is None
assert not is_reading("Техника чтения не открывается") and not is_reading("Я оплатила технику чтения")
assert reading_choice("1") == reading_choice("Первый") == reading_choice("сайт") == DM_READING_SITE
assert reading_choice("2") == reading_choice("Второй") == reading_choice("файл") == DM_READING_FILE
assert reading_choice("1 или 2 лучше?") is None and reading_choice("здравствуйте") is None
assert READING_MARK in DM_READING and "₸" not in COMMENT_REPLY_READING
for m in (DM_READING, DM_READING_SITE, DM_READING_FILE):
    print("длина сообщения:", len(with_warning(m)))
    assert len(with_warning(m)) <= 1000
print("длина DM_PRICES:", len(with_warning(DM_PRICES)))
from replies import DM_TCH, DM_TCH_EMAIL, TCH_MARK, is_file_post, is_reading_post, tch_term
for q in ["+", "Хочу", "Сколько стоит?", "ЧТЕНИЕ", "Чтение", "техника", "Можно подробнее", "Цена", "Нужен"]:
    assert classify_comment(q, reading="site")[1] == DM_TCH, q
assert classify_comment("Спасибо 😍", reading="site")[1] is None and classify_comment("🔥🔥", reading="site")[1] is None
assert classify_comment("не открывается сайт", reading="site")[1] != DM_TCH
assert classify_dm("Чтение", True) == DM_READING
assert is_reading_post("x", "Сайт для отработки и проверки техники чтения 🤩") and not is_file_post("x", "Сайт для техники чтения")
assert not is_reading_post("x", "Классный час ко Дню Независимости") and not is_reading_post("x", "🎁 подарок к 16 декабря, техника чтения")
assert tch_term("3 месяца") and tch_term("На год") and tch_term("1") and not tch_term("а на год сколько?") and not tch_term("здравствуйте")
assert TCH_MARK in DM_TCH and "₸" not in COMMENT_REPLY_READING
print("длина DM_TCH:", len(with_warning(DM_TCH)))
assert len(with_warning(DM_TCH)) <= 1000 and len(with_warning(DM_TCH_EMAIL)) <= 1000
print("Техника чтения OK")

# Новогодняя бесплатная рассылка. Все вызовы Instagram и распознавания подменены.
from unittest.mock import patch
import bot
from replies import (DM_GIFT, DM_GIFT_COMMENT, DM_GIFT_REVIEW, DM_GIFT_STEPS, GIFT_LINK, GIFT_MARK,
                     gift_missing, is_gift_post, is_gift_done)

cap = ("🎁 БЕСПЛАТНАЯ РАССЫЛКА! 🎁\nПодпишитесь на @dlya.urokov23. Сделайте репост этого рилса "
       "или поделитесь им в сторис. Напишите в комментариях слово «ПОДАРОК». "
       "Напишите в Директ «ГОТОВО». Пусть новогоднее волшебство начинается уже с порога "
       "вашего кабинета! #бесплатнаярассылка #оформлениекабинета #новогоднееоформление #новыйгод2027")
assert is_gift_post(cap) and is_gift_post("Новогоднее оформление двери кабинета. Напишите «Подарок»!")
for other in ("Дарю подарок к 16 декабря", "Подарок. Новогодний квиз 2027",
              "Оформление двери кабинета к 16 декабря. Подарок!", "Новогодняя рассылка"):
    assert not is_gift_post(other)
assert classify_comment("🎁 ПОДАРОК!", gift=True)[1] == DM_GIFT_STEPS
assert is_gift_done("ГОТОВО ❤️") and not is_gift_done("ещё не готово")
assert not is_gift_done("Подарок") and not is_gift_done("+")
assert GIFT_LINK in DM_GIFT and GIFT_MARK in DM_GIFT
assert GIFT_MARK not in DM_GIFT_COMMENT
for m in (DM_GIFT_STEPS, gift_missing(False, False), gift_missing(True, False), gift_missing(False, True)):
    assert GIFT_MARK in m and GIFT_LINK not in m and len(with_warning(m)) <= 1000


def stamp(minutes):
    return (bot.NOW - bot.timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S%z")


sender = {"id": "u", "username": "Teacher"}
reel = bot.GiftReel()
reel.select([{"id": "reel", "timestamp": stamp(60), "caption": cap,
              "comments": {"data": [{"text": "ПОДАРОК", "username": "teacher", "replies": {"data": [{"username": "me"}]}},
                                    {"text": "Спасибо", "from": {"id": "other"}}]}}])
assert bot.gift_keys(sender) & reel.participants
assert not bot.gift_keys({"id": "other"}) & reel.participants


def gift_case(text="ГОТОВО", follows=True, kind="mention", shot=True, proof_age=5,
              ours=DM_GIFT_STEPS, age=1, who=sender):
    def fake(method, path, params=None, body=None):
        assert method == "GET"
        if path == who["id"]:
            return {"is_user_follow_business": follows} if follows is not None else {}
        if path != "proof":
            return {}
        if kind == "mention":
            return {"story": {"mention": {"id": "s"}}}
        return {"attachments": {"data": [{"image_data": {"url": "x"}}]}}
    c = {"id": "c", "created_time": stamp(age), "message": text, "from": who}
    o = [{"id": "o", "created_time": stamp(30), "message": with_warning(ours)}] if ours else []
    proof = [{"id": "proof", "created_time": stamp(proof_age), "from": who}] if kind else []
    with patch.object(bot, "call", fake), patch.object(bot, "shot_ok", return_value=shot):
        return bot.gift_reply([c] + proof + o, o, [c] + proof, text, who, reel)


# Как в рассылке к 16 декабря: подписка + отметка в сторис → ссылка сразу, без нейросети
with patch.object(bot, "shot_ok", side_effect=AssertionError("сторис не проверяем нейросетью")):
    assert gift_case() == DM_GIFT
    assert gift_case(text="") == DM_GIFT                      # отметка в сторис без слова «ГОТОВО»
    assert gift_case(text="", who={"id": "new"}, ours="") == DM_GIFT  # не нашли комментарий — сторис всё равно видна
    assert gift_case(ours=bot.PRIVATE_REPLY_CATALOG) == DM_GIFT
    assert gift_case(follows=False) == gift_missing(False, True)
assert gift_case(kind="photo") == DM_GIFT
assert gift_case(ours=DM_GIFT) is None                        # уже получил — обычный разговор
assert gift_case(follows=None) == ""
assert gift_case(kind=None) == gift_missing(True, False)
assert gift_case(follows=False, kind=None) == gift_missing(False, False)
assert gift_case(proof_age=90) == gift_missing(True, False)   # сторис до рилса не считается
assert gift_case(kind="photo", shot=False) == gift_missing(True, False)
assert gift_case(kind="photo", shot=None) == ""
assert gift_case(kind="photo", shot=None, age=20, proof_age=20) == bot.DM_GIFT_WAIT
assert gift_case("Сколько стоит умная доска?", kind=None) is None
assert gift_case("Репост сделала", kind=None) == gift_missing(True, False)
# Комментария не нашли: на «ГОТОВО»/«ПОДАРОК» — условия (а не отказ «напишите в комментариях»)
assert gift_case(who={"id": "other"}, ours="", kind=None) == DM_GIFT_STEPS
assert gift_case(text="Подарок", who={"id": "other"}, ours="", kind=None) == DM_GIFT_STEPS
assert gift_case(text="Привет", who={"id": "other"}, ours="", kind=None) is None
for other in ("+", "Хочу", "ГОТОВО", "Спасибо", "Квиз"):
    assert classify_comment(other, gift=True) is None
for msg in (DM_GIFT_STEPS, DM_GIFT_COMMENT, bot.DM_GIFT_READY, bot.DM_GIFT_WAIT, DM_GIFT,
            gift_missing(True, False), gift_missing(False, True), gift_missing(False, False)):
    outgoing = bot.gift_message(msg)
    assert bot.is_bot_text(outgoing) and bot._n(outgoing) <= bot.MAX_DM
    assert "каталог" not in outgoing.lower() and "WhatsApp" not in outgoing
    assert ("t.me/" in outgoing) == (msg == DM_GIFT)
for follows in (True, False, None):
    for proof in (True, False, None):
        result = gift_case("ГОТОВО", follows=follows, kind="photo", shot=proof)
        assert (GIFT_LINK in (result or "")) == (follows is True and proof is True)

# Перепроверка: прошлая версия бота ответила отказом, хотя отметка в сторис была.
me = {"id": "self", "username": "self", "page": "page"}
def stuck_thread(ours, proof="mention"):
    return [
        {"id": "out", "created_time": stamp(5), "from": me, "message": bot.gift_message(ours)},
        {"id": "ready", "created_time": stamp(6), "from": sender, "message": "ГОТОВО"},
        {"id": proof, "created_time": stamp(7), "from": sender, "message": ""},
        {"id": "steps", "created_time": stamp(30), "from": me, "message": bot.gift_message(DM_GIFT_STEPS)},
    ]
def retry_call(method, path, params=None, body=None):
    assert method == "GET"
    if path == "page/conversations":
        return {"data": [{"messages": {"data": thread}}]}
    if path == sender["id"]:
        return {"is_user_follow_business": subscribed}
    if path == "mention":
        return {"story": {"mention": {"id": "s"}}}
    if path == "shot":
        return {"attachments": {"data": [{"image_data": {"preview_url": "https://example.invalid/test"}}]}}
    return {}

for ours, proof, subscribed, full, sends in [
        (DM_GIFT_REVIEW, "mention", True, True, 1),
        (DM_GIFT_COMMENT, "mention", True, True, 1),
        (bot.DM_GIFT_WAIT, "mention", True, True, 1),
        (DM_GIFT_REVIEW, "mention", False, True, 0),   # не подписан — молчим, не напоминаем по кругу
        (DM_GIFT_REVIEW, "shot", True, True, 0),       # скриншоты повторно не гоняем через нейросеть
        (DM_GIFT_REVIEW, "mention", True, False, 0),   # перепроверка только в первом проходе запуска
        ("Ильмира: напишу позже", "mention", True, True, 0)]:
    thread = stuck_thread(ours, proof)
    with patch.object(bot, "call", retry_call), patch.object(bot, "send_dm") as send, \
            patch.object(bot, "shot_ok", return_value=True), patch.object(bot, "FULL", full):
        bot.handle_dms(me, reel)
        assert send.call_count == sends, (ours, proof, subscribed, full)
        if sends:
            assert GIFT_LINK in send.call_args.args[3]
            thread.insert(0, dict(thread[0], id="link", message=send.call_args.args[3]))
            bot.handle_dms(me, reel)
            assert send.call_count == 1
thread = stuck_thread(DM_GIFT_STEPS)  # обычный случай: клиент ответил последним
thread = thread[1:]
subscribed = True
with patch.object(bot, "call", retry_call), patch.object(bot, "send_dm") as send, patch.object(bot, "FULL", False):
    bot.handle_dms(me, reel)
    assert send.call_count == 1 and GIFT_LINK in send.call_args.args[3]

with patch.object(bot.ai, "_ask", side_effect=["ДА", "НЕТ", "НЕЯСНО", None]) as model:
    for expected in [True, False, None, None]:
        assert bot.ai.is_gift_story("image/jpeg", b"sample") is expected
    assert "публикации" in model.call_args.kwargs["system"]

with patch.object(bot.ai, "enabled", return_value=True), \
        patch.object(bot.urllib.request, "urlopen", side_effect=TimeoutError):
    assert bot.shot_ok("download-failed", retry_call("GET", "shot")) is None
    assert "download-failed" not in bot._shots

print("Новогодняя рассылка OK")

# сайты по подписке
from replies import DM_INVITE, DM_YOLKA, site_post
assert classify_comment("Хочу", site="invite")[1] is DM_INVITE
assert classify_comment("+", site="yolka")[1] is DM_YOLKA
assert classify_comment("Сколько стоит ёлка пожеланий?")[1] is DM_YOLKA
assert classify_dm("видеоприглашение", True) is DM_INVITE
assert site_post("https://www.instagram.com/reel/Dg5fOx0tYTJ/") == "invite"
assert "2 500 ₸" in DM_INVITE and "1 500 ₸" in DM_YOLKA
print("сайты по подписке: ok")

# «Формула счёта» — гонка на двоих
from replies import DM_RACE
assert site_post("", "🏁 «Формула счёта» — гонка на двоих") == "race"
for c in ["+", "Хочу", "Сколько стоит?", "Гонка", "Можно мне?"]:
    r = classify_comment(c, site="race")
    assert r[1] is DM_RACE and "₸" not in r[0], c
for c in ["ГОНКА", "Сколько стоит формула счета?", "Цена гонки на двоих", "хочу игру «Гонка»",
          "Сколько стоит гонка", "Хочу гонку", "гонки цена?", "Игра с машинами цена", "Здравствуйте!\nСколько стоит гонка?"]:
    assert classify_comment(c)[1] is DM_RACE and classify_dm(c, False) is DM_RACE, c
assert classify_comment("Спасибо 😍", site="race")[1] is None
assert classify_comment("Счёт", site="race")[1] is not DM_RACE  # «СЧЁТ» — это «Высыхающие примеры»
assert "1 990 ₸" in DM_RACE and "1990 ₸" in DM_PRICES
for c in ["слоговые гонки цена", "Гонки (усовершенствованная) сколько стоит"]:
    assert classify_dm(c, False) is not DM_RACE, c
print("гонка: ok")

# «Зима в Простоквашино» и «Снегири на ветке»
from replies import DM_PROSTO, DM_SNEG
assert site_post("", "❄️ «Зима в Простоквашино» — правописание") == "prosto"
assert site_post("", "🐦 «Снегири на ветке» — однородные члены") == "sneg"
for site, dm, words in [("prosto", DM_PROSTO, ["ПРОСТОКВАШИНО", "Сколько стоит Простоквашино?", "хочу игру зима в простоквашино", "Простоквашино цена"]),
                        ("sneg", DM_SNEG, ["СНЕГИРИ", "СНЕГЕРИ", "снигири", "снегири цена", "Сколько стоит игра про снегирей?", "однородные члены предложения есть?"])]:
    for c in ["+", "Хочу", "Сколько стоит?", "Можно мне?"]:
        r = classify_comment(c, site=site)
        assert r[1] is dm and "₸" not in r[0], c
    for c in words:
        assert classify_comment(c)[1] is dm and classify_dm(c, False) is dm, c
    assert classify_comment("Спасибо 😍", site=site)[1] is None
    assert "2 000 ₸" in dm
for c in ["Члены предложения цена", "игра про снеговика", "Зимняя копилка"]:
    assert classify_dm(c, False) not in (DM_PROSTO, DM_SNEG), c
print("Простоквашино и снегири: ok")

# «Звуковой экспресс» и «Фонетика: разбери слово» — две разные игры
from replies import DM_EXPRESS, DM_ZVUK
assert site_post("https://www.instagram.com/reel/DhinjIAotcu/", "Фонетический разбор превращается в поезд") == "express"
assert site_post("", "🚂 «Звуковой экспресс» — фонетический разбор") == "express" and site_post("", "Снежный экспресс") is None
for c in ["+", "Хочу", "Сколько стоит?", "Можно мне?"]:
    r = classify_comment(c, site="express")
    assert r[1] is DM_EXPRESS and "₸" not in r[0], c
for c in ["Звуковой экспресс", "хочу звуковой экспресс", "Сколько стоит Звуковой экспресс?"]:
    assert classify_comment(c)[1] is DM_EXPRESS and classify_dm(c, False) is DM_EXPRESS, c
assert classify_comment("Спасибо 😍", site="express")[1] is None
assert classify_dm("фонетика", False) is DM_ZVUK and "2 490 ₸" in DM_EXPRESS
print("Звуковой экспресс: ok")

# «Строение цветка»: рассказываем и про рабочий лист
from replies import DM_CVETOK
assert site_post("", "Цветок, который сам рассказывает о себе 🌸\n\nРебёнок нажимает на лепесток") == "cvetok"
assert site_post("", "Строение цветка: дети разбирают его сами 🌸") == "cvetok" and site_post("", "Красивый цветок к 8 марта") is None
for c in ["+", "Хочу", "Сколько стоит?", "Можно мне?"]:
    r = classify_comment(c, site="cvetok")
    assert r[1] is DM_CVETOK and "₸" not in r[0], c
for c in ["ЦВЕТОК", "цветок 🌸", "Сколько стоит строение цветка?", "есть про опыление?"]:
    assert classify_comment(c)[1] is DM_CVETOK and classify_dm(c, False) is DM_CVETOK, c
assert classify_comment("Спасибо 😍", site="cvetok")[1] is None
for c in ["Какие цвета у корон?", "короны 5 цветов", "цветная печать"]:
    assert classify_dm(c, False) is not DM_CVETOK, c
r = bot.dm_parts(with_warning(DM_CVETOK), single=True)[0]
assert all(x in r for x in ("рабочий лист", "2 000 ₸", "katalog-igr", "wa.me")), r
print("Строение цветка: ok")

# «Солнечная система»
from replies import DM_SOLNCE, SOLNCE_PRICE
assert site_post("https://www.instagram.com/reel/DhsitnBzAql/", "") == "solnce"
assert site_post("", "🪐 «Солнечная система»: одна игра для 1, 2, 3 и 4 класса") == "solnce"
for c in ["+", "Хочу", "Сколько стоит?", "Можно мне?", "Космос", "🚀 хочу такую игру"]:
    r = classify_comment(c, site="solnce")
    assert r[1] is DM_SOLNCE and "₸" not in r[0], c
for c in ["КОСМОС", "космос 🚀", "Сколько стоит солнечная система?", "есть игра про планеты?", "игра про космос", "солнечная буря", "фазы луны"]:
    assert classify_comment(c)[1] is DM_SOLNCE and classify_dm(c, False) is DM_SOLNCE, c
assert classify_comment("Спасибо 😍", site="solnce")[1] is None
for c in ["Солнечного вам дня!", "планетарий", "Игра на заказ: таблица умножения на 7, с космосом", "таблица умножения с ракетами", "ЦВЕТОК", "ГОНКА"]:
    assert classify_dm(c, False) is not DM_SOLNCE, c
r = bot.dm_parts(with_warning(DM_SOLNCE), single=True)[0]
assert all(x in r for x in ("2 000 ₸", SOLNCE_PRICE, "katalog-igr", "wa.me", "«Космос»")) and "абочий лист" not in r, r
print("Солнечная система: ok")

# «Доска по русскому языку»: рилс со словом РАЗБОР; не путаем с «Умной доской» и «Доской для склонения»
import json
from replies import DM_RUS, RUS_PRICE
with open("posts/doska-russkiy.json", encoding="utf-8") as f:
    cap = json.load(f)["caption"]
assert site_post("", cap) == "rus" and not is_doska_post(cap)
for c in ["+", "Хочу", "Сколько стоит?", "Можно мне?", "РАЗБОР", "Доска", "Хочу такую доску", "фонетический разбор есть?", "Морфологический разбор"]:
    r = classify_comment(c, site="rus")
    assert r[1] is DM_RUS and "₸" not in r[0], c
for c in ["РАЗБОР", "разбор 🙏", "Разбор пожалуйста", "Разбор, цена?", "«разбор»", "Сколько стоит доска по русскому языку?", "доска для русского языка"]:
    assert classify_comment(c)[1] is DM_RUS and classify_dm(c, False) is DM_RUS, c
assert classify_comment("Доска по русскому языку", doska=True)[1] is DM_RUS and classify_comment("Хочу", doska=True)[1] is DM_DOSKA
assert classify_comment("Умная доска", site="rus")[1] is DM_DOSKA and classify_comment("Спасибо 😍", site="rus")[1] is None
for c in ["Доска", "умная доска", "Доска для склонения", "Работает на интерактивной доске?", "фонетический разбор", "ЦВЕТОК"]:
    assert classify_dm(c, False) is not DM_RUS, c
r = bot.dm_parts(with_warning(DM_RUS), single=True)[0]
assert all(x in r for x in (RUS_PRICE, "1–11 класс", "katalog-igr", "wa.me", "«Разбор»")), r
r = bot.dm_parts(with_warning(DM_DOSKA), single=True)[0]
assert all(x in r for x in ("2700 ₸", "«Разбор»", "katalog-igr", "wa.me")), r
print("Доска по русскому языку: ok")

# «+» в директе: купленная игра, ссылка и рабочий лист вместе
import contextlib, io
import delivery
ME, CL = {"id": "me", "username": "me"}, {"id": "client", "username": "client"}
SITE = "https://user.github.io/sekret/"


def plus(*talk, files=("чек",), site=SITE, hours=0, again=False):
    """talk — (кто, текст) от старых к новым; «чек» — картинка без текста. → (что отправили, журнал)"""
    n = len(talk)
    th = [{"id": f"{t}{i}", "from": who, "message": "" if t in ("чек", "отметка") else t,
           "created_time": (bot.NOW - bot.timedelta(hours=hours, minutes=n - i)).strftime("%Y-%m-%dT%H:%M:%S+0000")}
          for i, (who, t) in enumerate(talk)][::-1]

    def fake(method, path, params=None, body=None):
        assert method == "GET", path
        if path == "page/conversations":
            return {"data": [{"messages": {"data": th}}]}
        pic = {"attachments": {"data": [{"image_data": {"url": "https://example.invalid/x"}}]}}
        return pic if path.startswith("чек") else pic | {"story": {"mention": {"id": "s"}}} if path.startswith("отметка") else {}
    if not again:
        bot._plus_done.clear()
    out = io.StringIO()
    with patch.object(bot, "call", fake), patch.object(bot, "send_dm", return_value=True) as send, \
            patch.object(delivery, "SITE", site), contextlib.redirect_stdout(out):
        bot.handle_dms({"id": "me", "username": "me", "page": "page"}, reel)
    assert "github.io" not in out.getvalue(), "адрес попал в открытый журнал"
    return [c.args for c in send.call_args_list], out.getvalue()


sent, _ = plus((CL, "ЦВЕТОК"), (ME, "Реквизиты: …"), (CL, "чек"), (ME, "+"))
assert len(sent) == 1 and sent[0][2] == {"id": "client"}, sent
text = sent[0][3]
assert text.startswith(delivery.DELIVERED) and f"{SITE}stroenie-cvetka/\n" in text and f"{SITE}stroenie-cvetka/komplekt.html" in text
assert "рабочий лист" in text and bot.WARNING_MARK in text and bot.dm_parts(text) == [text]
assert plus((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+"), again=True)[0], "другое «+» — новая команда"
assert not plus((CL, "ЦВЕТОК"), (ME, "Реквизиты: …"), (CL, "чек"), (ME, "+"), again=True)[0], "одно «+» — одна отправка за запуск"
assert plus((CL, "Хочу"), (ME, with_warning(DM_CVETOK)), (CL, "чек"), (ME, "+"))[0]           # о какой игре речь, видно из ответа бота
assert plus((CL, "чек"), (ME, "+ Строение цветка"))[0] and plus((CL, "здравствуйте"), (ME, "+цветок"))[0]
assert plus((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+"), (CL, "жду"))[0]                             # клиент успел написать ещё
ours = lambda *t, **k: [a[3] for a in plus(*t, **k)[0] if a[3].startswith(delivery.DELIVERED)]
for talk in [((CL, "ЦВЕТОК"), (ME, "+")), ((CL, "ЦВЕТОК"), (CL, "отметка"), (ME, "+")),              # чека нет
             ((CL, "ЦВЕТОК"), (CL, "а квиз сколько стоит?"), (CL, "чек"), (ME, "+")),               # две игры — не угадываем
             ((CL, "ЦВЕТОК"), (CL, "счёт"), (CL, "чек"), (ME, "+")), ((CL, "привет"), (CL, "чек"), (ME, "+")),
             ((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+7 776 785 05 25")), ((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+ да, конечно")),
             ((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+"), (ME, text)),                                      # уже отправлено
             ((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+"), (ME, text), (CL, "спасибо"), (ME, "+")),         # «+» после отправки, нового чека нет
             ((CL, "ЦВЕТОК"), (CL, "чек"), (CL, "+"))]:                                                 # «+» написал клиент
    assert not ours(*talk), talk
assert not ours((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+"), hours=30)                                  # сутки прошли
# «Солнечная система»: своя ссылка, про рабочий лист не пишем
for talk in [((CL, "КОСМОС"), (ME, "Реквизиты: …"), (CL, "чек"), (ME, "+")), ((CL, "Хочу"), (ME, with_warning(DM_SOLNCE)), (CL, "чек"), (ME, "+")),
             ((CL, "здравствуйте"), (ME, "+ Солнечная система")), ((CL, "чек"), (ME, "+космос"))]:
    got = ours(*talk)
    assert len(got) == 1 and f"{SITE}solnechnaya-sistema/\n" in got[0] and f"{SITE}solnechnaya-sistema/komplekt.html" in got[0], talk
    assert "абочий лист" not in got[0] and "cvetka" not in got[0] and bot.dm_parts(got[0]) == [got[0]], got
assert not ours((CL, "КОСМОС"), (ME, "+")), "чека нет"
assert not ours((CL, "КОСМОС"), (CL, "и ЦВЕТОК"), (CL, "чек"), (ME, "+")), "две игры — не угадываем"
res = plus((CL, "ЦВЕТОК"), (CL, "чек"), (ME, "+"), site="")
assert not res[0] and "GAMES_SITE" in res[1]
bot._plus_done.clear()
print("«+» в директе: ok")

# «Новогодний квиз 2027»
from replies import DM_QUIZ, is_quiz_post
assert site_post("", "🎅 НОВОГОДНИЙ КВИЗ для класса — напишите «КВИЗ»") == "quiz"
for c in ["+", "Хочу", "Сколько стоит?", "Квиз", "Можно мне?"]:
    r = classify_comment(c, site="quiz")
    assert r[1] is DM_QUIZ and "₸" not in r[0], c
assert classify_comment("Спасибо 😍", site="quiz")[1] is None
assert classify_comment("Сколько стоит квиз?")[1] is DM_QUIZ
assert classify_dm("КВИЗ", True) is DM_QUIZ
assert classify_dm("Новогодний квиз хочу", False) is DM_QUIZ
assert "2 700 ₸" in DM_QUIZ and not is_quiz_post("", "Умная доска")
print("квиз: ok")

# Instagram не принимает личное сообщение длиннее 1000 символов
import replies
for name in dir(replies):
    v = getattr(replies, name)
    if name.startswith(("DM_", "PRIVATE_")) and isinstance(v, str) and v:
        for single in (True, False):
            parts = bot.dm_parts(with_warning(v), single)
            assert all(bot._n(p) <= bot.MAX_DM for p in parts), name
            assert bot.WARNING_MARK in parts[-1], name
            assert not single or len(parts) == 1, name
for dm in (DM_PROSTO, DM_SNEG):
    r = bot.dm_parts(with_warning(dm), single=True)[0]
    assert replies.CATALOG in r and replies.WHATSAPP in r and "2 000" in r
r = bot.dm_parts(with_warning(DM_RACE), single=True)[0]
assert replies.CATALOG in r and replies.WHATSAPP in r and "1 990" in r
q = bot.dm_parts(with_warning(DM_QUIZ), single=True)[0]
assert replies.CATALOG in q and replies.WHATSAPP in q  # квиз не обрезается, укорачивается только предупреждение
long = "\n\n".join(f"Абзац {i}: " + "слово " * 60 for i in range(12))
parts = bot.dm_parts(with_warning(long))
assert len(parts) > 1 and all(bot._n(p) <= bot.MAX_DM for p in parts) and bot.WARNING_MARK in parts[-1]
assert "".join(parts).count("Абзац") == 12  # в обычном директе ничего не теряется
one = bot.dm_parts(with_warning(long), single=True)
assert len(one) == 1 and bot._n(one[0]) <= bot.MAX_DM and bot.WARNING_MARK in one[0]
assert bot.dm_parts(with_warning("Коротко")) == [with_warning("Коротко")]
print("длина личных сообщений: ok")

# Кодовые слова из рилсов (план 17–23 декабря)
from replies import DM_DRY, DM_ZVUK, DM_YOLKA, DM_COURSE, DM_READING, DM_QUIZ
for w, dm in [("СЧЁТ", DM_DRY), ("счет", DM_DRY), ("Счёт!", DM_DRY), ("ЗВУК", DM_ZVUK), ("Звук 🔥", DM_ZVUK),
              ("ЁЛКА", DM_YOLKA), ("елка", DM_YOLKA), ("ИИ", DM_COURSE), ("ии", DM_COURSE),
              ("ЧТЕНИЕ", DM_READING), ("КВИЗ", DM_QUIZ)]:
    r = classify_comment(w)
    assert r and r[1] is dm and "₸" not in r[0], (w, r)
    assert classify_dm(w, False) is dm, w
    if dm is not DM_READING:
        assert classify_comment(w, reading="site", site="invite")[1] is dm, w
assert classify_comment("звук не работает")[1] is not DM_ZVUK
assert classify_comment("Хочу фонетический тренажёр")[1] is DM_ZVUK
assert classify_comment("Спасибо")[1] is None
assert "1 600 ₸" in DM_DRY and "2 490 ₸" in DM_ZVUK

# Счётчик подарка
for msg, kind in [(DM_GIFT, "ссылка"), (DM_GIFT_STEPS, "условия"), (gift_missing(False, True), "нет подписки"),
                  (gift_missing(False, False), "нет подписки"), (gift_missing(True, False), "нет сторис/скриншота"),
                  (bot.DM_GIFT_WAIT, "другое")]:
    assert bot.gift_kind(bot.gift_message(msg)) == kind, (msg, kind)
assert "1️⃣ Подпишитесь на @dlya.urokov23" in DM_GIFT_STEPS and GIFT_MARK in DM_GIFT_STEPS
import stats
ig = {"id": "self", "username": "self"}
today = bot.NOW.strftime("%Y-%m-%dT%H:%M:%S+0000")
def conv(user, *texts):
    return {"messages": {"data": [{"from": {"id": user, "username": user}, "message": "ГОТОВО", "created_time": today}]
                         + [{"from": ig, "message": bot.gift_message(t), "created_time": today} for t in texts]}}
fake = {"data": [conv("anna", DM_GIFT, gift_missing(False, True)), conv("bob", gift_missing(False, True)),
                 conv("kate", DM_GIFT_STEPS)]}
import io, contextlib
out = io.StringIO()
with patch.object(bot, "call", return_value=fake), contextlib.redirect_stdout(out):
    stats.gift_report(ig, "page")
report = out.getvalue()
assert "ссылку получили (1): @anna" in report, report
assert "так и не получили (1): @bob" in report, report
print("счётчик подарка: ok")

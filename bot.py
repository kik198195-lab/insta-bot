# -*- coding: utf-8 -*-
"""Бесплатный автоответчик Instagram: комментарии + директ.

Работает через официальный Instagram Graph API (graph.facebook.com)
от имени Страницы Facebook, к которой привязан Instagram.
Запуск: python bot.py   (переменные окружения ниже)

  IG_TOKEN   — маркер доступа Страницы (бессрочный, обязательно)
  DRY_RUN    — "1": только показать, что бот ответил бы, ничего не отправлять
  POSTS      — сколько последних публикаций проверять (по умолчанию 100)
  MAX_AGE_H  — отвечать только на комментарии моложе N часов (по умолчанию 60 дней)

Бот сам понимает, что уже ответил: если под комментарием есть ответ от аккаунта
(бота, SMMBOT или Ильмиры) — пропускает. Поэтому база данных не нужна.
"""
from collections import Counter
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

import ai
import delivery
from replies import (DM_GIFT, DM_GIFT_REVIEW, DM_GIFT_STEPS, DM_GIFT_WAIT, DM_GIFT_COMMENT, GIFT_LINK, GIFT_MARK,
                     DM_GIFT_READY, gift_message, is_gift_progress, gift_missing, has_gift_word, is_gift_done, is_gift_post, is_old_gift_post, is_gift_request,
                     COMMENT_REPLY_NO_DM, COMPETITORS, DM_BUKVAR, DM_DOSKA, DM_READING, HIDE_MODE,
                     PRIVATE_REPLY_CATALOG, READING_MARK,
                     classify_comment, classify_dm, foreign_contact, is_buyer, is_doska_post, is_no_whatsapp, vary,
                     mentions_dm, needs_ai, with_warning,
                     DM_TCH, DM_TCH_EMAIL, TCH_MARK, is_file_post, tch_term,
                     DM_INVITE, DM_YOLKA, DM_QUIZ, DM_RACE, DM_PROSTO, DM_SNEG, DM_EXPRESS, DM_CVETOK, DM_SOLNCE, DM_DRY, DM_ZVUK, DM_COURSE, COMMENT_SIGN, site_post,
                     is_reading, is_reading_post, reading_choice, reading_specific,
                     wants)

API = "https://graph.facebook.com/v23.0"
TOKEN = os.environ.get("IG_TOKEN", "").strip()
DRY = os.environ.get("DRY_RUN", "0") == "1"
POSTS = int(os.environ.get("POSTS", "100"))
MAX_REPLIES = 10  # не больше 10 ответов за проверку — Instagram не любит пачки
MAX_AGE = timedelta(hours=int(os.environ.get("MAX_AGE_H", str(60 * 24))))  # 60 дней — отвечаем на все
REPEAT_WINDOW = timedelta(days=7)  # одному человеку публично отвечаем не чаще раза в 7 дней
PRIVATE_WINDOW = timedelta(days=7)  # личное сообщение на комментарий Instagram разрешает 7 дней
FULL = True  # первая проверка запуска читает ВСЕ комментарии, следующие — только 50 свежих
NOW = datetime.now(timezone.utc)
DM_WINDOW = timedelta(hours=24)  # Instagram разрешает писать только в течение 24 ч
WARNING_MARK = "Сама Ильмира отвечает в WhatsApp"  # есть в конце каждого сообщения бота
OLD_MARK = "Я пишу только с этого аккаунта"  # так бот подписывался до 16.12.2026


def is_bot_text(t):
    return any(m in (t or "") for m in (WARNING_MARK, OLD_MARK, "ИИ-ассистент Ильмиры"))
HIDE_AGE = timedelta(days=30)    # скрываем комментарии не старше 30 дней
HIDE_PER_RUN = 40                # не больше 40 скрытий за запуск (старые — постепенно)
hidden_count = 0


def call(method, path, params=None, body=None):
    params = dict(params or {})
    params["access_token"] = TOKEN
    url = f"{API}/{path.lstrip('/')}?{urllib.parse.urlencode(params)}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    return _open(req, f"{method} {path}")


def _open(req, what):
    """Запрос с повтором: тяжёлые запросы (публикации + комментарии) иногда не успевают."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            err = e.read().decode(errors="replace")
            raise RuntimeError(f"{what}: HTTP {e.code} {err}") from None
        except (TimeoutError, OSError) as e:
            if attempt == 2:
                raise RuntimeError(f"{what}: нет ответа ({e})") from None
            time.sleep(5)


def get_all(path, params, limit_pages=3):
    out, page = [], call("GET", path, params)
    for _ in range(limit_pages):
        out += page.get("data", [])
        nxt = page.get("paging", {}).get("next")
        if not nxt:
            break
        page = _open(nxt, "следующая страница")
    return out


def all_pages(first, max_pages=40):
    out, page = list(first.get("data", [])), first
    for _ in range(max_pages):
        nxt = page.get("paging", {}).get("next")
        if not nxt:
            break
        page = _open(nxt, "следующая страница")
        out += page.get("data", [])
    return out


def ts(s):
    # "2026-11-12T08:15:00+0000"
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")


def send(desc, method, path, params=None, body=None):
    print(("[ПРОБНО] " if DRY else "[ОТПРАВЛЕНО] ") + desc)
    if DRY:
        return True
    try:
        call(method, path, params, body)
        time.sleep(2)  # не спешим — меньше шансов на ограничения Instagram
        return True
    except RuntimeError as e:
        print("   ошибка:", e)
        return False


MAX_DM = 1000  # Instagram не принимает личное сообщение длиннее 1000 символов
WARNING_SHORT = "⚠️ Сама Ильмира отвечает в WhatsApp."


def _n(s):
    """Длина так, как её считает Instagram: эмодзи — 2 символа."""
    return len(s.encode("utf-16-le")) // 2


def _chunks(text, limit):
    """Разбить текст на куски не длиннее limit — по абзацам и строкам, а не посреди слова."""
    out, cur = [], ""
    for line in text.split("\n"):
        while _n(line) > limit:  # одна строка длиннее лимита — режем по последнему пробелу
            hard = limit * 2 // 3  # с запасом на эмодзи
            cut = line.rfind(" ", 0, hard)
            cut = cut if cut > hard // 2 else hard
            if cur:
                out.append(cur.rstrip())
                cur = ""
            out.append(line[:cut].rstrip())
            line = line[cut:].lstrip()
        if cur and _n(cur) + 1 + _n(line) > limit:
            out.append(cur.rstrip())
            cur = line
        else:
            cur = cur + "\n" + line if cur else line
    if cur.strip():
        out.append(cur.rstrip())
    return [p.strip("\n") for p in out if p.strip()]


def dm_parts(text, single=False):
    """Готовое сообщение (с предупреждением в конце) -> список частей по MAX_DM символов.
    single=True — ответ на комментарий: Instagram разрешает только одно сообщение,
    поэтому сокращаем предупреждение и, если надо, обрезаем текст по границе строки."""
    if _n(text) <= MAX_DM:
        return [text]
    body, _, warn = text.rpartition("\n\n")
    if WARNING_MARK not in warn:  # предупреждения нет — просто делим/режем текст
        body, warn = text, ""
    if single:
        short = body.rstrip() + "\n\n" + WARNING_SHORT
        if _n(short) <= MAX_DM:
            return [short]
        return [_chunks(body, MAX_DM - _n(WARNING_SHORT) - 2)[0] + "\n\n" + WARNING_SHORT]
    # обычный директ: несколько сообщений подряд, предупреждение — в конце последнего
    # (по нему бот узнаёт свои сообщения)
    parts = _chunks(body, MAX_DM)
    if warn:
        if _n(parts[-1]) + 2 + _n(warn) <= MAX_DM:
            parts[-1] += "\n\n" + warn
        else:
            parts.append(warn)
    return parts


def send_dm(desc, page, recipient, text, single=False):
    """Отправить личное сообщение, разбив его на части, если оно длиннее MAX_DM."""
    parts = dm_parts(text, single)
    ok = True
    for i, part in enumerate(parts):
        d = desc if len(parts) == 1 else f"{desc} (часть {i + 1}/{len(parts)})"
        ok = send(d, "POST", f"{page}/messages",
                  body={"recipient": recipient, "message": {"text": part}}) and ok
        if not ok:
            break
    return ok


def hide(c, user, why):
    """Скрыть комментарий: его будут видеть только автор и владелец аккаунта."""
    global hidden_count
    if hidden_count >= HIDE_PER_RUN:
        return  # остальные скроем при следующих запусках
    hidden_count += 1
    preview = c.get("text", "").replace("\n", " ")[:50]
    desc = f"скрыт коммент @{user} ({why}): «{preview}»"
    if HIDE_MODE != "on":
        print("[ПРОБНО-СКРЫТИЕ] " + desc)
        return
    send(desc, "POST", c["id"], {"hide": "true"})


def gift_keys(user):
    return {(key, str(user[key]).casefold()) for key in ("id", "username") if user.get(key)}


class GiftReel:
    """Запоминаем участников только выбранного рилса между проверками одного запуска."""
    def __init__(self):
        self.post_id = self.start = None
        self.participants = set()

    def select(self, media):
        matches = [m for m in media if is_gift_post(m.get("caption"))
                   and (not m.get("permalink") or "/reel/" in m["permalink"])]
        # При нескольких похожих подписях приоритет у опубликованного рилса.
        post = max(matches, key=lambda m: ("/DhCi6VQo3Af/" in (m.get("permalink") or ""),
                                           ts(m["timestamp"])), default=None)
        if not post:
            self.post_id = self.start = None
            self.participants.clear()
            return
        changed = self.post_id != post["id"]
        if changed or FULL:
            self.participants.clear()
        self.post_id, self.start = post["id"], ts(post["timestamp"])
        first = post.get("comments", {})
        # Учитываем и тех, кому успели ответить раньше, и тех, кто уже написал в директ.
        comments = all_pages(first) if changed or FULL else first.get("data", [])
        for c in comments:
            if not c.get("hidden") and has_gift_word(c.get("text")):
                self.participants.update(gift_keys(c.get("from") or {}))
                if c.get("username"):
                    self.participants.add(("username", c["username"].casefold()))
        # Уже прочитанные страницы не запрашиваем второй раз.
        post["comments"] = {"data": comments}
        if changed or FULL:
            print("Новогодний рилс найден, комментариев с кодовым словом:",
                  sum(has_gift_word(c.get("text")) and not c.get("hidden") for c in comments))


def handle_comments(me, reel):
    # Комментарии берём сразу вместе с публикациями (2 запроса на 100 постов вместо 100):
    # старые рилсы часто «выстреливают», и вопросы приходят под ними
    media = get_all(f"{me['id']}/media", {
        "fields": "id,caption,timestamp,permalink,comments_count,"
                  "comments.limit(50){id,text,timestamp,username,from,hidden,replies{id,username,timestamp}}",
        "limit": 25,
    }, limit_pages=max(1, -(-POSTS // 25)))[:POSTS]
    reel.select(media)
    media.sort(key=lambda m: m["id"] != reel.post_id)  # сначала отвечаем по рассылке
    done, dm_sent = 0, set()
    # Кому уже отвечали публично за последние 7 дней (под любой публикацией)
    answered = set()
    for m in media:
        for c in m.get("comments", {}).get("data", []):
            for r in c.get("replies", {}).get("data", []):
                if r.get("username") == me["username"] and r.get("timestamp")                         and NOW - ts(r["timestamp"]) <= REPEAT_WINDOW:
                    answered.add((c.get("username") or "").lower())
    for m in media:
        gift = m["id"] == reel.post_id
        inactive_gift = not gift and (is_old_gift_post(m.get("caption")) or is_gift_post(m.get("caption")))
        doska = is_doska_post(m.get("caption", ""), m.get("permalink", ""))
        reading = is_reading_post(m.get("permalink", ""), m.get("caption", ""))
        if reading and not is_file_post(m.get("permalink", ""), m.get("caption", "")):
            reading = "site"
        site = site_post(m.get("permalink", ""), m.get("caption", ""))
        if site:
            doska = reading = False
        first = m.get("comments", {})
        comments = first.get("data", [])
        if FULL and first.get("paging", {}).get("next") and (m.get("comments_count") or 0) > len(comments):
            comments = all_pages(first)  # под «выстрелившими» рилсами сотни комментариев
        for c in comments:
            if time.monotonic() - START > DEADLINE:
                return done  # остальное — в следующем запуске
            user = c.get("username") or c.get("from", {}).get("username", "")
            if user == me["username"]:
                continue
            text = c.get("text", "")
            age = NOW - ts(c["timestamp"])
            hidden = c.get("hidden", False)
            if HIDE_MODE != "off" and age <= HIDE_AGE:
                if user.lower() in COMPETITORS:
                    if not hidden:
                        hide(c, user, "конкурент")
                    continue
                if foreign_contact(text):
                    if not hidden:
                        hide(c, user, "чужой номер/ссылка")
                    continue
            replies = c.get("replies", {}).get("data", [])
            if any(r.get("username") == me["username"] for r in replies):
                # уже ответили — покупательский комментарий прячем от чужих глаз
                if HIDE_MODE != "off" and not hidden and age <= HIDE_AGE and is_buyer(text):
                    hide(c, user, "покупатель")
                continue
            if age > MAX_AGE or done >= MAX_REPLIES:
                continue  # остальным ответим при следующей проверке (через минуту)
            if inactive_gift and has_gift_word(text):
                continue  # под старым рилсом больше не выдаём инструкции или каталог за «ПОДАРОК»
            if gift and hidden and has_gift_word(text):
                continue
            decision = classify_comment(text, doska, reading, gift, site)
            if not decision:
                continue
            public, private = decision
            if private is not DM_GIFT_STEPS and ai.enabled() and needs_ai(text) and not is_no_whatsapp(text):
                about = ("[под рилсом про сайт «Техника чтения»] " if private is DM_TCH else
                         "[под рилсом про сайт-конструктор «Видеоприглашения»] " if private is DM_INVITE else
                         "[под рилсом про сайт «Ёлка пожеланий»] " if private is DM_YOLKA else
                         "[под рилсом про «Новогодний квиз 2027»] " if private is DM_QUIZ else
                         "[под рилсом про игру «Формула счёта»] " if private is DM_RACE else
                         "[под рилсом про игру «Зима в Простоквашино»] " if private is DM_PROSTO else
                         "[под рилсом про игру «Снегири на ветке»] " if private is DM_SNEG else
                         "[под рилсом про игру «Звуковой экспресс»] " if private is DM_EXPRESS else
                         "[под рилсом про игру «Строение цветка»] " if private is DM_CVETOK else
                         "[под рилсом про игру «Солнечная система»] " if private is DM_SOLNCE else "")
                r = ai.comment_reply(about + text)
                if r is None:
                    print(f"   пропуск (нейросеть: спам) @{user}: {text[:60]}")
                    continue
                if r:
                    public = r
                    if private in (DM_DOSKA, DM_BUKVAR, DM_READING, DM_TCH, DM_INVITE, DM_YOLKA, DM_QUIZ, DM_RACE, DM_PROSTO, DM_SNEG, DM_EXPRESS, DM_CVETOK, DM_SOLNCE, DM_DRY, DM_ZVUK, DM_COURSE, DM_GIFT_STEPS):
                        pass  # под постом про доску в директ всегда уходит описание доски с ценой
                    else:
                        p = ai.dm_reply(text)
                        private = None if p is None else (p or private or PRIVATE_REPLY_CATALOG)
            text_preview = text.replace("\n", " ")[:60]
            if not private and user.lower() in answered:
                # просто «спасибо/класс» от того, кому уже отвечали на неделе, — не отвечаем повторно
                print(f"   пропуск (уже отвечали на неделе) @{user}: {text_preview}")
                continue
            # Сначала личное сообщение: если оно не ушло, в комментарии не пишем «в директ»
            dm_ok = user in dm_sent
            if age > PRIVATE_WINDOW:
                private = None  # старше 7 дней в директ не написать — отвечаем только под комментарием
            if private and not dm_ok:
                dm_ok = send_dm(f"личное сообщение @{user}", me["page"], {"comment_id": c["id"]},
                                gift_message(private) if gift else with_warning(private), single=True)
                if dm_ok:
                    dm_sent.add(user)
                    if gift:
                        GIFT_STATS[gift_kind(private)] += 1
            if not dm_ok and mentions_dm(public):
                public = COMMENT_REPLY_NO_DM
            public = vary(public, c["id"])
            ok = send(f"коммент @{user}: «{text_preview}» → {public}",
                      "POST", f"{c['id']}/replies", {"message": f"@{user} {public}" + (f"\n{COMMENT_SIGN}" if COMMENT_SIGN else "")})
            if ok:
                answered.add(user.lower())
            if ok and HIDE_MODE != "off" and is_buyer(text):
                hide(c, user, "покупатель")
            done += 1
    return done


STORY_MAX = 12 * 1024 * 1024
_stories = {}


def story_topic(story_id, link=""):
    """Про какой товар сторис, на которую ответил клиент ('' — не поняли). Смотрим каждую один раз."""
    if story_id in _stories:
        return _stories[story_id]
    info, topic = {}, ""
    if story_id:
        try:
            info = call("GET", story_id, {"fields": "caption,media_type,media_url,thumbnail_url"})
        except RuntimeError as e:
            print("   сторис не открылась:", str(e)[:120])
    for url in (info.get("media_url"), info.get("thumbnail_url"), link):
        if not url or topic:
            continue
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                mime, data = r.headers.get_content_type(), r.read(STORY_MAX + 1)
        except Exception as e:
            print("   сторис не скачалась:", type(e).__name__)
            continue
        if len(data) <= STORY_MAX and mime in ("image/jpeg", "image/png", "image/webp", "video/mp4"):
            topic = ai.story_topic(mime, data, info.get("caption", ""))
    print(f"   сторис про: {topic or 'не поняла'}")
    _stories[story_id] = topic
    return topic


def replied_story(message_id):
    """Если сообщение — ответ на сторис: (id, ссылка), иначе None."""
    try:
        s = (call("GET", message_id, {"fields": "story"}).get("story") or {}).get("reply_to")
    except RuntimeError as e:
        print("   не проверила, ответ ли на сторис:", str(e)[:120])
        return None
    return (s.get("id", ""), s.get("link", "")) if s else None


_shots = {}


def proof_urls(info):
    attachments = info.get("attachments") or {}
    if isinstance(attachments, dict):
        attachments = attachments.get("data") or []
    for a in attachments[:3]:
        image = a.get("image_data") or {}
        if "image_data" in a or a.get("type") in ("image", "photo") or (a.get("mime_type") or "").startswith("image/"):
            yield from (image.get("url"), a.get("url"), image.get("preview_url"),
                        a.get("preview_url"), image.get("max_width_url"))
        if (info.get("story") or {}).get("mention"):
            yield (a.get("video_data") or {}).get("url")


def shot_ok(message_id, info):
    """False только при явном отказе. Недоступное вложение или модель — повод повторить проверку."""
    if message_id in _shots:
        return _shots[message_id]
    mention = (info.get("story") or {}).get("mention") or {}
    urls = [mention.get("link"), *proof_urls(info)]
    if mention.get("id") and not any(urls):
        try:
            story = call("GET", mention["id"], {"fields": "media_url,thumbnail_url"})
            urls.extend([story.get("media_url"), story.get("thumbnail_url")])
        except RuntimeError:
            pass
    if not ai.enabled():
        return None
    for url in dict.fromkeys(urls):
        if not url or not url.startswith("https://"):
            continue
        try:
            with urllib.request.urlopen(url, timeout=15) as r:
                mime, data = r.headers.get_content_type(), r.read(STORY_MAX + 1)
        except (OSError, ValueError):
            continue
        if not data or len(data) > STORY_MAX:
            continue
        if data.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif data.startswith(b"\x89PNG"):
            mime = "image/png"
        elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
            mime = "image/webp"
        if mime not in ("image/jpeg", "image/png", "image/webp", "video/mp4"):
            continue
        verdict = ai.is_gift_story(mime, data, mention=bool(mention))
        print("   Подарок: проверка публикации —", {True: "да", False: "нет", None: "повторить"}[verdict])
        if verdict is not None:
            _shots[message_id] = verdict
        return verdict
    print("   Подарок: вложение временно недоступно")
    return None


GIFT_STATS = Counter()  # итоги подарка за этот запуск — печатаем в конце журнала


def gift_kind(text):
    """Что за ответ по подарку ушёл — для счётчика в журнале и в stats.py."""
    if GIFT_LINK in text:
        return "ссылка"
    if "Подпишитесь на @dlya.urokov23" in text and GIFT_MARK in text and "Как получить" not in text:
        return "нет подписки"
    if text.startswith(gift_missing(True, False)[:40]):
        return "нет сторис/скриншота"
    if GIFT_MARK in text and ("Как получить" in text or "Вижу комментарий" in text):
        return "условия"
    return "другое"


def gift_reply(msgs, mine, fresh, text, sender, reel, mentions_only=False):
    """Подарок — как в рассылке «Подарок к 16 декабря».
    Ссылку даём тем, кто подписан и отметил нас в сторис (Instagram сам сообщает об отметке —
    нейросеть для этого не нужна) или прислал скриншот репоста/сторис.
    None — переписка не о подарке, "" — бот молчит, иначе текст ответа."""
    said = [x.get("message") or "" for x in mine]
    if any(GIFT_LINK in t and GIFT_MARK in t for t in said):
        return None  # уже получили — дальше отвечаем как обычно
    asked = any(GIFT_MARK in t for t in said) or bool(gift_keys(sender) & reel.participants)
    request, done = is_gift_request(text), is_gift_done(text)
    current = [x for x in msgs if x not in mine
               and (not reel.start or ts(x["created_time"]) >= reel.start)]
    new = {x["id"] for x in fresh}
    try:
        info = {x["id"]: call("GET", x["id"], {"fields": "story,attachments"}) for x in current}
    except RuntimeError as e:
        print("   подарок: проверка не удалась, повторим:", str(e)[:150])
        return ""
    mentions = {i for i, d in info.items() if (d.get("story") or {}).get("mention")}
    photos = [] if mentions_only else [
        i for i, d in info.items() if i not in mentions
        and not (d.get("story") or {}).get("reply_to") and any(proof_urls(d))]
    if not asked and not (mentions & new):
        # Условия ещё не отправляли: на «ПОДАРОК» или «ГОТОВО» присылаем их.
        return DM_GIFT_STEPS if request or done else None
    if not (done or mentions & new or new.intersection(photos)
            or is_gift_progress(text) and not request):
        return DM_GIFT_STEPS if request else None  # обычный вопрос — отвечаем как всегда
    try:
        follows = call("GET", sender["id"], {"fields": "is_user_follow_business"})["is_user_follow_business"]
    except (RuntimeError, KeyError) as e:
        print("   подарок: проверка не удалась, повторим:", str(e)[:150])
        return ""
    if not isinstance(follows, bool):
        return ""
    print(f"   подарок: подписка — {'да' if follows else 'нет'}, сторис — {'да' if mentions else 'нет'}")
    if follows and mentions:
        return DM_GIFT
    story = bool(mentions)
    for i in photos[:2]:
        if story:
            break
        ok = shot_ok(i, info[i])
        print("   подарок: скриншот —", {True: "сторис/репост с рилсом", False: "не подходит", None: "не проверен"}[ok])
        if ok is None and follows:
            # нейросеть занята — пробуем ещё 15 минут, потом отвечаем, что скриншот получен
            fresh_enough = NOW - ts(msgs[0]["created_time"]) < timedelta(minutes=15)
            return "" if fresh_enough else DM_GIFT_WAIT
        story = bool(ok)
    return DM_GIFT if follows and story else gift_missing(follows, story)


_plus_done = set()  # «+», которые в этом запуске уже разобрали


def is_receipt(message_id):
    """Клиент прислал картинку или файл — похоже на чек. Отметка в сторис — не чек."""
    try:
        info = call("GET", message_id, {"fields": "story,attachments"})
    except RuntimeError as e:
        print("   «+»: вложение не проверено:", str(e)[:120])
        return False
    files = info.get("attachments") or {}
    files = files.get("data") or [] if isinstance(files, dict) else files
    return not info.get("story") and (any(proof_urls(info)) or any(a.get("file_url") for a in files))


def deliver(me, msgs, mine):
    """Ваше «+» в переписке с клиентом: отправить купленную игру. True — отправили."""
    plus = mine[0]
    if plus["id"] in _plus_done or not delivery.is_command(plus.get("message")):
        return False
    _plus_done.add(plus["id"])
    client, said = [], []  # сообщения клиента и наши — после прошлой отправки
    for x in msgs:
        if x in mine and (x.get("message") or "").startswith(delivery.DELIVERED):
            break
        (said if x in mine else client).append(x)
    if not client or NOW - ts(client[0]["created_time"]) > DM_WINDOW:
        print("   «+»: не отправлено — клиент писал больше суток назад, Instagram уже не разрешает ответ")
        return False
    game, why = delivery.plan(plus["message"], [x.get("message") or "" for x in client],
                              lambda: any(is_receipt(x["id"]) for x in client if not (x.get("message") or "").strip()),
                              [x.get("message") or "" for x in said])
    if not game:
        print("   «+»: не отправлено —", why)
        return False
    if not delivery.SITE:
        print("   «+»: не отправлено — нет секрета GAMES_SITE")
        return False
    return send_dm("купленная игра по «+»", me["page"], {"id": client[0]["from"]["id"]}, delivery.message(game))


def handle_dms(me, reel):
    convs = call("GET", f"{me['page']}/conversations", {
        "platform": "instagram",
        # меньше данных за раз — иначе Instagram иногда отвечает HTTP 500 «reduce the amount of data»
        "fields": "id,updated_time,messages.limit(10){id,from,message,created_time}",
        "limit": 20,
    }).get("data", [])
    print(f"Переписок в директе проверено: {len(convs)}")
    # Ответы прошлой версии бота, после которых участники остались без подарка:
    # таким перепроверяем отметку в сторис и шлём только ссылку (без повторных напоминаний).
    stuck = {gift_message(t) for t in (DM_GIFT_COMMENT, DM_GIFT_READY, DM_GIFT_WAIT, DM_GIFT_REVIEW,
                                       DM_GIFT_STEPS, *(gift_missing(f, s) for f in (True, False)
                                                        for s in (True, False)))}
    done = 0
    for cv in convs:
        if time.monotonic() - START > DEADLINE:
            break
        msgs = cv.get("messages", {}).get("data", [])  # новые — первыми
        if not msgs:
            continue
        ours = [x for x in msgs if x.get("from", {}).get("id") == me["id"] or x.get("from", {}).get("username") == me["username"]]
        if ours and deliver(me, msgs, ours):
            done += 1
            continue
        author = msgs[0].get("from", {})
        recheck = author.get("id") == me["id"] or author.get("username") == me["username"]
        if recheck:
            if not (FULL and (msgs[0].get("message") or "") in stuck):
                continue  # последнее сообщение наше — ждём клиента
            msgs = msgs[1:]
            if not msgs:
                continue
        last = msgs[0]
        sender = last.get("from", {})
        if sender.get("id") == me["id"] or sender.get("username") == me["username"]:
            continue
        if NOW - ts(last["created_time"]) > DM_WINDOW:
            continue
        mine = [x for x in msgs if x.get("from", {}).get("id") == me["id"]
                or x.get("from", {}).get("username") == me["username"]]
        gift_chat = any(GIFT_MARK in (x.get("message") or "") for x in mine) or bool(gift_keys(sender) & reel.participants)
        recent_mine = [x for x in mine if NOW - ts(x["created_time"]) < DM_WINDOW]
        if recent_mine and not recheck:
            # Сегодня уже общались. Если последней писала Ильмира сама (без строки-предупреждения
            # бота) — не вмешиваемся. Если писал бот — отвечаем на уточняющий вопрос клиента,
            # но не больше 3 ответов бота за сутки, чтобы не зациклиться.
            if not is_bot_text(mine[0].get("message", "")) or len(recent_mine) >= (8 if gift_chat else 3):
                print(f"   ждёт ответа Ильмиры: @{sender.get('username', sender.get('id'))}: "
                      f"{last.get('message', '')[:60]}")
                continue
        # все непрочитанные сообщения клиента после нашего последнего
        client_text = []
        for x in msgs:
            if x in mine:
                break
            client_text.append(x.get("message") or "")
        text = "\n".join(reversed(client_text))
        fresh = msgs[:len(client_text)]
        gift = gift_reply(msgs, mine, fresh, text, sender, reel, mentions_only=recheck)
        if recheck:
            if gift == DM_GIFT:
                if send_dm(f"подарок (перепроверка сторис) @{sender.get('username', sender.get('id'))}",
                           me["page"], {"id": sender["id"]}, gift_message(gift)):
                    GIFT_STATS["ссылка"] += 1
                done += 1
            continue
        if gift is not None:
            if gift:
                if send_dm(f"подарок @{sender.get('username', sender.get('id'))} → {gift[:50]}…",
                           me["page"], {"id": sender["id"]}, gift_message(gift)):
                    GIFT_STATS[gift_kind(gift)] += 1
                done += 1
            continue
        reply = classify_dm(text, first_contact=not mine)
        topic = ""
        if ai.enabled():
            for x in msgs[:len(client_text)]:
                st = replied_story(x["id"])
                if st:
                    topic = story_topic(*st)
                    break
        about = f"[клиент ответил на твою сторис про «{topic}»] {text}" if topic else text
        explained = any(READING_MARK in x.get("message", "") or TCH_MARK in x.get("message", "") for x in mine)
        choice = reading_choice(text) if mine and READING_MARK in mine[0].get("message", "") else None
        if mine and TCH_MARK in mine[0].get("message", "") and tch_term(text):
            reply = DM_TCH_EMAIL  # выбрал срок подписки — просим почту
        elif choice:
            reply = choice  # клиент выбрал: 1 — сайт, 2 — файл
        elif is_reading(about if wants(text) else text) and not explained and not reading_specific(text):
            reply = DM_READING  # первый вопрос про чтение — готовый ответ с разницей двух тренажёров
        elif ai.enabled() and (needs_ai(text) or topic and wants(text)) and not is_no_whatsapp(text):
            history = "\n".join(
                ("Я: " if x in mine else "Клиент: ") + x.get("message", "")
                for x in reversed(msgs[len(client_text):len(client_text) + 8]))
            r = ai.dm_reply(about, history)
            if r is None:
                print(f"   пропуск (нейросеть: спам): {text[:60]}")
                continue
            reply = r or reply
        if not reply:
            continue
        preview = text.replace("\n", " ")[:60]
        send_dm(f"директ @{sender.get('username', sender.get('id'))}: «{preview}» → {reply[:50]}…",
                me["page"], {"id": sender["id"]}, with_warning(reply))
        done += 1
    return done


PASSES = int(os.environ.get("PASSES", "10"))  # проверок за один запуск
GAP = int(os.environ.get("GAP_SEC", "60"))    # пауза между проверками: 1 минута
DEADLINE = 7 * 60  # после 7 минут работы новых ответов не начинаем (обрыв — на 8-й)
START = time.monotonic()
LAST_START = 6.5 * 60  # GitHub обрывает запуск через 8 минут — позже 6,5 минуты не начинаем


def one_pass(me, reel, full=False):
    global NOW, FULL
    FULL = full
    NOW = datetime.now(timezone.utc)
    errors = 0
    for name, fn in (("Комментарии", handle_comments), ("Директ", handle_dms)):
        try:
            print(f"{name}: ответов — {fn(me, reel)}")
        except RuntimeError as e:
            errors += 1
            print(f"{name}: ошибка — {e}")
    return errors


def main():
    if not TOKEN:
        sys.exit("Нет токена: задайте переменную IG_TOKEN")
    page = call("GET", "me", {"fields": "id,name,instagram_business_account{id,username}"})
    ig = page.get("instagram_business_account")
    if not ig:
        sys.exit("К этой Странице Facebook не привязан профессиональный Instagram")
    me = {"id": ig["id"], "username": ig["username"], "page": page["id"]}
    print(f"Аккаунт @{me['username']}  {'(пробный режим)' if DRY else ''}"
          f"  нейросеть: {'вкл (' + ai.MODEL + ')' if ai.enabled() else 'выкл'}")
    start = time.monotonic()
    reel = GiftReel()
    errors = one_pass(me, reel, full=True)
    for n in range(2, PASSES + 1):
        if time.monotonic() - start + GAP > LAST_START:
            break  # не успеем до обрыва — следующую проверку сделает новый запуск
        print(f"--- пауза {GAP // 60} мин, затем проверка №{n} ---", flush=True)
        time.sleep(GAP)
        errors = one_pass(me, reel)
    if GIFT_STATS:
        print("Подарок за этот запуск: " + ", ".join(f"{k} — {v}" for k, v in GIFT_STATS.items()))
    sys.exit(1 if errors == 2 else 0)


if __name__ == "__main__":
    main()

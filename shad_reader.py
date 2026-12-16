#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Shad Reader — Final (AI fixed, redesigned UI + Unread Private Replies)
=======================================================================
Same as before, but now also:
- detects unread messages in private chats
- shows who sent them and exactly what they said
- lets you choose who to view/reply to
- generates a Persian reply with OpenRouter based on your prompt
- sends the confirmed reply back to that private chat
"""

from __future__ import annotations

import argparse
import html as html_mod
import json
import os
import re
import sys
import time
import urllib.error as urlerror
import urllib.request as urlrequest
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

# ============================================================
# CONFIG
# ============================================================

DEFAULT_PHONE = os.environ.get("SHAD_PHONE", "+989030640633")
DEFAULT_MODEL = "meta/muse-ember-1.1:free"

# Load secrets/settings from the private config file. Environment variables
# take precedence so the API key does not need to be written into source code.
try:
    from openrouter_config import OPENROUTER_API_KEY as _CFG_KEY
    from openrouter_config import OPENROUTER_MODEL as _CFG_MODEL
except Exception:
    _CFG_KEY = ""
    _CFG_MODEL = DEFAULT_MODEL

OPENROUTER_API_KEY = (
    os.environ.get("OPENROUTER_API_KEY", "").strip() or str(_CFG_KEY or "").strip()
)
DEFAULT_MODEL = (
    os.environ.get("OPENROUTER_MODEL", "").strip()
    or str(_CFG_MODEL or DEFAULT_MODEL).strip()
    or DEFAULT_MODEL
)

BASE_DIR = Path(__file__).resolve().parent
SESSION_NAME = str(BASE_DIR / "shad_session")
KEYWORDS_FILE = BASE_DIR / "deduplicated_words.txt"
REPORTS_DIR = BASE_DIR / "reports"

IRAN_TZ = ZoneInfo("Asia/Tehran")
PAGE_SIZE = 200
MAX_PAGES = 80
API_DELAY = 0.25
AI_CHAR_BUDGET = 180_000
MAX_MEDIA_ITEMS = 200

# ============================================================
# KEYWORDS
# ============================================================

DEFAULT_KEYWORDS = """
اشکال جلسه رفع آنلاین حضوری کلاس زنگ تفریح ورزش ناهار صبحانه
تعطیلی تعطیلات مناسبت مراسم جشن عزا تعطیل رسمی غیررسمی اداری
آموزشی پرورشی مالی بهداشتی ورزشی فرهنگی هنری علمی پژوهشی فناوری
رباتیک برنامه‌نویسی کامپیوتر ریاضی فیزیک شیمی زیست ادبیات عربی دینی
قرآن زبان انگلیسی فارسی اجتماعی تاریخ جغرافیا اقتصاد آمار هندسه جبر
حسابان دیفرانسیل زیست‌شناسی زمین‌شناسی روان‌شناسی فلسفه منطق نگارش
آرایه دستور معنی مفهوم حفظ تکلیف پروژه تحقیق ارائه امتحان آزمون کوییز
پرسش پاسخ نمره کارنامه نمرات نتایج اعلام اطلاعیه بخشنامه مدیریت معاون
مشاور امور بهداشت سلامت اردو بازدید نمایشگاه مسابقه المپیاد جشنواره
کنفرانس همایش سمینار کارگاه دوره آموزش یادگیری مطالعه تمرین حل سوال
جواب رفع اشکال اجتماع
"""

EXTRA_KEYWORDS = """
فردا امروز امشب ساعت دقیقه مهلت تحویل بفرستید ارسال انجام فراموش
حتما ضروری الزامی اجباری اختیاری توجه یادآوری فوری مهم قبل بعد هفته
ترم نیمسال حضور غیبت دفتر کتاب صفحه جزوه فایل لینک گروه پایه مدرسه
دبیر معلم دانش‌آموز کلاسی درس زنگ تفریح تست امتحان
"""

HIGH_WORDS = {
    "امتحان",
    "آزمون",
    "کوییز",
    "تست",
    "تکلیف",
    "پروژه",
    "تحقیق",
    "ارائه",
    "مهلت",
    "تحویل",
    "اطلاعیه",
    "فوری",
    "مهم",
    "یادآوری",
    "نمره",
    "کارنامه",
    "نتایج",
    "اعلام",
    "بخشنامه",
    "اردو",
    "بازدید",
    "مسابقه",
    "المپیاد",
    "جشنواره",
    "کارگاه",
    "دوره",
    "حضور",
    "غیبت",
    "بهداشت",
    "سلامت",
    "مراسم",
    "جشن",
    "عزا",
    "ضروری",
    "الزامی",
    "اجباری",
    "فراموش",
    "بفرستید",
    "توجه",
    "کلاسی",
    "رفع اشکال",
}

MEDIUM_WORDS = {
    "فردا",
    "امروز",
    "امشب",
    "ساعت",
    "دقیقه",
    "تعطیل",
    "تعطیلی",
    "جلسه",
    "کلاس",
    "زنگ",
    "دفتر",
    "کتاب",
    "صفحه",
    "تمرین",
    "سوال",
    "پرسش",
    "پاسخ",
    "جزوه",
    "فایل",
    "لینک",
    "مشاور",
    "مدیر",
    "معاون",
    "رسمی",
    "غیررسمی",
    "درس",
    "مدرسه",
    "گروه",
    "پایه",
    "معلم",
    "دبیر",
    "دانش‌آموز",
    "قبل",
    "بعد",
    "هفته",
    "ترم",
    "نیمسال",
    "اختیاری",
    "آنلاین",
    "حضوری",
    "ناهار",
    "صبحانه",
    "ورزش",
    "تفریح",
    "مناسبت",
}

PRIORITY_FA = {"high": "فوری", "medium": "مهم", "low": "اطلاع"}

MEDIA_LABELS = {
    "image": "📷 تصویر",
    "video": "🎬 ویدیو",
    "voice": "🎤 پیام صوتی",
    "audio": "🎵 صوت",
    "file": "📎 فایل",
    "gif": "🎞 گیف",
    "sticker": "🩵 استیکر",
    "poll": "📊 نظرسنجی",
    "location": "📍 موقعیت",
    "contact": "👤 مخاطب",
}

JALALI_MONTHS = [
    "فروردین",
    "اردیبهشت",
    "خرداد",
    "تیر",
    "مرداد",
    "شهریور",
    "مهر",
    "آبان",
    "آذر",
    "دی",
    "بهمن",
    "اسفند",
]

WEEKDAYS = [
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
    "پنجشنبه",
    "جمعه",
    "شنبه",
    "یکشنبه",
]

# ============================================================
# HELPERS
# ============================================================


def eprint(*args: Any) -> None:
    print(*args, file=sys.stderr)


def pick(obj: Any, *names: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        for name in names:
            if name in obj and obj[name] is not None:
                return obj[name]
    for name in names:
        try:
            if hasattr(obj, name):
                value = getattr(obj, name)
                if value is not None:
                    return value
        except Exception:
            pass
    return None


def normalize_fa(text: Any) -> str:
    if not isinstance(text, str):
        text = str(text)
    text = text.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")
    text = text.replace("\u200c", " ").replace("\u200d", " ")
    text = re.sub(r"[\u064B-\u065F\u0670\u06D6-\u06ED]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_code(raw: str) -> str:
    table = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
    raw = raw.translate(table)
    return re.sub(r"\D", "", raw)


def fa_num(n: Any) -> str:
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def esc(s: Any) -> str:
    return html_mod.escape(str(s), quote=True)


def gregorian_to_jalali(gy: int, gm: int, gd: int) -> tuple[int, int, int]:
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (
        355666
        + (365 * gy)
        + ((gy2 + 3) // 4)
        - ((gy2 + 99) // 100)
        + ((gy2 + 399) // 400)
        + gd
        + g_d_m[gm - 1]
    )
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


def jalali_date(dt: datetime) -> str:
    jy, jm, jd = gregorian_to_jalali(dt.year, dt.month, dt.day)
    return f"{fa_num(jd)} {JALALI_MONTHS[jm - 1]} {fa_num(jy)}"


def fmt_time(ts: int) -> str:
    if not ts:
        return ""
    try:
        return datetime.fromtimestamp(ts, IRAN_TZ).strftime("%H:%M")
    except Exception:
        return ""


# ============================================================
# MESSAGE FIELDS
# ============================================================


def message_id(msg: Any) -> str:
    for name in ("message_id", "id", "messageId", "message_guid"):
        value = pick(msg, name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def msg_time(msg: Any) -> int:
    value = pick(
        msg, "time", "timestamp", "date", "date_created", "created_at", "sent_at"
    )
    if value is None:
        return 0
    if isinstance(value, str):
        value = value.strip()
        if value.isdigit():
            value = int(value)
        else:
            return 0
    if isinstance(value, (int, float)):
        if value > 10**11:
            value = value / 1000.0
        return int(value)
    return 0


def sender_name(msg: Any) -> str:
    for name in (
        "author_title",
        "sender_title",
        "author_name",
        "sender_name",
        "from_name",
        "full_name",
        "name",
    ):
        value = pick(msg, name)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            inner = pick(value, "title", "name", "first_name", "full_name")
            if isinstance(inner, str) and inner.strip():
                return inner.strip()
    first = pick(msg, "first_name", "firstName")
    last = pick(msg, "last_name", "lastName")
    if first or last:
        return " ".join(str(x) for x in (first, last) if x).strip()
    username = pick(msg, "username")
    if username:
        return "@" + str(username)
    sid = pick(msg, "sender_id", "author_guid", "from_id", "user_id")
    return str(sid) if sid else "ناشناس"


def message_text(msg: Any) -> str:
    for name in ("text", "message", "caption", "body", "content"):
        value = pick(msg, name)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            inner = pick(value, "text", "value", "body", "caption")
            if isinstance(inner, str) and inner.strip():
                return inner.strip()
    return ""


def media_kind(msg: Any) -> str | None:
    if pick(msg, "sticker") is not None:
        return "sticker"
    if pick(msg, "poll") is not None:
        return "poll"
    if pick(msg, "location") is not None:
        return "location"
    if pick(msg, "contact") is not None:
        return "contact"

    parts: list[str] = []
    for name in (
        "type",
        "message_type",
        "file_type",
        "mime",
        "mime_type",
        "file_name",
        "filename",
    ):
        value = pick(msg, name)
        if value is not None:
            parts.append(str(value).lower())
    joined = " ".join(parts)

    for key, kind in (
        ("image", "image"),
        ("photo", "image"),
        ("picture", "image"),
        ("jpg", "image"),
        ("jpeg", "image"),
        ("png", "image"),
        ("webp", "image"),
        ("video", "video"),
        ("mp4", "video"),
        ("voice", "voice"),
        ("audio", "audio"),
        ("music", "audio"),
        ("mp3", "audio"),
        ("gif", "gif"),
        ("file", "file"),
        ("document", "file"),
        ("pdf", "file"),
        ("doc", "file"),
        ("zip", "file"),
    ):
        if key in joined:
            return kind

    if pick(msg, "file") is not None:
        return "file"
    return None


def normalize_message(msg: Any) -> dict:
    if isinstance(msg, str):
        return {
            "raw": msg,
            "id": "",
            "time": 0,
            "sender": "ناشناس",
            "text": msg,
            "media": None,
        }
    return {
        "raw": msg,
        "id": message_id(msg),
        "time": msg_time(msg),
        "sender": sender_name(msg),
        "text": message_text(msg),
        "media": media_kind(msg),
    }


def normalize_batch(result: Any) -> list:
    if result is None:
        return []
    if isinstance(result, list):
        return result
    for name in ("messages", "items", "data", "result"):
        value = pick(result, name)
        if isinstance(value, list):
            return value
    if message_id(result):
        return [result]
    return []


# ============================================================
# LOCAL IMPORTANCE MODEL
# ============================================================


class KeywordModel:
    def __init__(self, weights: dict[str, float]):
        self.weights = weights
        self.patterns: dict[str, re.Pattern] = {}
        for kw in weights:
            if len(kw) <= 2:
                self.patterns[kw] = re.compile(r"(?<!\w)" + re.escape(kw) + r"(?!\w)")

    def score(self, text: str) -> tuple[float, list[str]]:
        t = normalize_fa(text).lower()
        if not t:
            return 0.0, []
        total = 0.0
        matched: list[str] = []
        for kw, weight in self.weights.items():
            pattern = self.patterns.get(kw)
            hit = bool(pattern.search(t)) if pattern else (kw in t)
            if hit:
                total += weight
                matched.append(kw)
        if "?" in t or "؟" in t:
            total += 0.5
        if "!" in t:
            total += 0.5
        if len(t) > 100:
            total += 0.3
        return total, matched


def build_keyword_weights() -> dict[str, float]:
    raw_words: set[str] = set()
    for block in (DEFAULT_KEYWORDS, EXTRA_KEYWORDS):
        for line in block.splitlines():
            word = normalize_fa(line)
            if word:
                raw_words.add(word)

    if KEYWORDS_FILE.exists():
        try:
            for line in KEYWORDS_FILE.read_text(encoding="utf-8").splitlines():
                word = line.strip().strip(",").strip().strip('"').strip("'")
                word = normalize_fa(word)
                if word:
                    raw_words.add(word)
        except Exception as exc:
            eprint(f"⚠️ خواندن {KEYWORDS_FILE.name} ممکن نشد: {exc}")

    weights: dict[str, float] = {}
    for word in raw_words:
        if word in HIGH_WORDS:
            weights[word] = 3.0
        elif word in MEDIUM_WORDS:
            weights[word] = 2.0
        else:
            weights[word] = 1.0

    for word in HIGH_WORDS | MEDIUM_WORDS:
        normalized = normalize_fa(word)
        if normalized and normalized not in weights:
            weights[normalized] = 3.0 if word in HIGH_WORDS else 2.0

    return weights


# ============================================================
# LOGIN
# ============================================================


def ensure_login(app: Any, phone: str) -> Any:
    try:
        me = app.get_me()
        if me:
            print("✅ نشست قبلی معتبر است.")
            return me
    except Exception:
        pass

    print(f"📨 ارسال کد تأیید به {phone} ...")
    sent = app.send_code(phone)
    code_hash = pick(sent, "phone_code_hash", "phoneCodeHash", "hash", "code_hash")
    public_key = pick(sent, "public_key", "publicKey") or pick(
        app, "public_key", "publicKey"
    )
    if not code_hash:
        raise RuntimeError("هش کد برنگشت؛ دوباره اجرا کن.")

    raw = input("🔐 کد تأیید را وارد کن: ").strip()
    code = normalize_code(raw)
    if not code:
        raise RuntimeError("کد خالی است.")

    print("📝 ورود...")
    app.sign_in(
        phone_number=phone,
        phone_code=code,
        phone_code_hash=code_hash,
        public_key=public_key,
    )
    try:
        app.register_device()
    except Exception:
        pass
    me = app.get_me()
    print("✅ ورود موفق.")
    return me


# ============================================================
# CHATS
# ============================================================


def kind_from_guid(guid: str | None) -> str:
    if not guid:
        return "نامشخص"
    if guid.startswith("c0"):
        return "کانال"
    if guid.startswith("g0"):
        return "گروه"
    if guid.startswith("u0"):
        return "کاربر"
    if guid.startswith("b0"):
        return "ربات"
    return "نامشخص"


def chat_title_from_info(info: Any) -> str:
    for name in ("title", "name", "chat_title", "group_title", "channel_title"):
        value = pick(info, name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    first = pick(info, "first_name", "firstName")
    last = pick(info, "last_name", "lastName")
    if first or last:
        return " ".join(str(x) for x in (first, last) if x).strip()
    username = pick(info, "username")
    if username:
        return "@" + str(username)
    return "بدون عنوان"


def normalize_list(result: Any) -> list:
    if result is None:
        return []
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        for key in ("chats", "items", "data", "result"):
            value = result.get(key)
            if isinstance(value, list):
                return value
        values = list(result.values())
        if values and all(isinstance(v, (dict, object)) for v in values):
            return values
        return [result]
    for key in ("chats", "items", "data", "result"):
        value = pick(result, key)
        if isinstance(value, list):
            return value
    return [result]


def fetch_chat_infos(app: Any, guids: list[str]) -> list:
    out: list = []
    fn = getattr(app, "get_chats_info", None) or getattr(app, "get_abs_chats", None)
    if fn is None:
        return out
    for i in range(0, len(guids), 50):
        chunk = guids[i : i + 50]
        try:
            result = fn(chats=chunk)
        except TypeError:
            try:
                result = fn(chunk)
            except Exception:
                continue
        except Exception:
            continue
        out.extend(normalize_list(result))
    return out


def collect_chats(app: Any) -> list[dict]:
    raw = app.get_chats(show_chat_guids=True)

    guids: list[str] = []
    infos: list = []

    guids_value = pick(raw, "chat_guids", "guids")
    if isinstance(guids_value, list):
        guids = [str(x) for x in guids_value if x]

    chats_value = pick(raw, "chats", "items", "data")
    if isinstance(chats_value, list):
        infos = chats_value

    if isinstance(raw, list):
        infos = raw

    if not guids and infos:
        for info in infos:
            guid = pick(info, "object_guid", "chat_guid", "guid", "id")
            if guid:
                guids.append(str(guid))

    if guids and not infos:
        infos = fetch_chat_infos(app, guids)

    info_by_guid: dict[str, Any] = {}
    for info in infos:
        guid = pick(info, "object_guid", "chat_guid", "guid", "id")
        if guid:
            info_by_guid[str(guid)] = info

    chats: list[dict] = []
    for index, guid in enumerate(guids):
        info = info_by_guid.get(guid)
        if info is None and index < len(infos):
            info = infos[index]
        title = chat_title_from_info(info) if info else "بدون عنوان"
        chats.append({"guid": guid, "title": title, "kind": kind_from_guid(guid)})

    seen: set[str] = set()
    unique: list[dict] = []
    for chat in chats:
        if chat["guid"] in seen:
            continue
        seen.add(chat["guid"])
        unique.append(chat)

    order = {"گروه": 0, "کانال": 1, "کاربر": 2, "ربات": 3, "نامشخص": 4}
    unique.sort(key=lambda c: (order.get(c["kind"], 9), normalize_fa(c["title"])))
    return unique


# ============================================================
# MESSAGES (TODAY)
# ============================================================


def fetch_today_messages(app: Any, guid: str, since_ts: int) -> list:
    collected: dict[str, Any] = {}
    max_id: str | None = None
    pages = 0

    while pages < MAX_PAGES:
        pages += 1

        batch = None
        try:
            if hasattr(app, "get_chat_messages"):
                kwargs: dict[str, Any] = {"sort": "FromMax", "limit": PAGE_SIZE}
                if max_id:
                    kwargs["max_id"] = max_id
                try:
                    batch = app.get_chat_messages(guid, **kwargs)
                except TypeError:
                    kwargs.pop("limit", None)
                    batch = app.get_chat_messages(guid, **kwargs)
            else:
                batch = app.get_last_messages(guid, limit=500)
        except Exception as exc:
            eprint(f"   ⚠️ دریافت پیام‌های {guid} ناموفق: {exc}")
            break

        messages = normalize_batch(batch)
        if not messages:
            break

        messages.sort(key=msg_time, reverse=True)

        new_count = 0
        for msg in messages:
            mid = message_id(msg) or f"t{msg_time(msg)}-{len(collected)}"
            if mid in collected:
                continue
            collected[mid] = msg
            new_count += 1

        oldest = messages[-1]
        oldest_time = msg_time(oldest)
        oldest_id = message_id(oldest)

        if oldest_time and oldest_time < since_ts:
            break
        if len(messages) < PAGE_SIZE:
            break
        if not oldest_id or oldest_id == max_id:
            break
        if new_count == 0:
            break

        max_id = oldest_id
        time.sleep(API_DELAY)

    result = [msg for msg in collected.values() if msg_time(msg) >= since_ts]
    result.sort(key=msg_time)
    return result


# ============================================================
# UNREAD PRIVATE CHATS + PERSIAN REPLIES
# ============================================================


def extract_unread_count(obj: Any) -> int | None:
    if obj is None:
        return None

    for name in (
        "unread_count",
        "unread",
        "unread_messages",
        "unread_messages_count",
        "unreadCount",
        "new_messages",
        "new_messages_count",
        "missed_messages",
    ):
        value = pick(obj, name)
        if value is not None:
            try:
                return max(0, int(value))
            except (TypeError, ValueError):
                pass

    for nested_name in ("chat", "info", "details"):
        nested = pick(obj, nested_name)
        if nested is not None and nested is not obj:
            result = extract_unread_count(nested)
            if result is not None:
                return result

    return None


def self_identifiers(me: Any) -> set[str]:
    ids: set[str] = set()
    if me is None:
        return ids

    for name in (
        "id",
        "user_id",
        "user_guid",
        "object_guid",
        "guid",
        "chat_guid",
    ):
        value = pick(me, name)
        if value is not None and str(value).strip():
            ids.add(str(value).strip())

    return ids


def fetch_recent_messages(app: Any, guid: str, limit: int = 30) -> list:
    batch = None
    try:
        if hasattr(app, "get_chat_messages"):
            try:
                batch = app.get_chat_messages(guid, sort="FromMax", limit=limit)
            except TypeError:
                batch = app.get_chat_messages(guid, limit=limit)
        elif hasattr(app, "get_last_messages"):
            batch = app.get_last_messages(guid, limit=limit)
    except Exception as exc:
        eprint(f"   ⚠️ دریافت پیام‌های اخیر {guid} ناموفق: {exc}")
        return []

    messages = normalize_batch(batch)
    messages.sort(key=msg_time)
    return messages


def send_chat_message(app: Any, guid: str, text: str) -> Any:
    for fn_name in ("send_message", "send_text_message"):
        fn = getattr(app, fn_name, None)
        if fn is None:
            continue

        try:
            return fn(guid, text)
        except TypeError:
            pass
        except Exception:
            raise

        for kwargs in (
            {"chat_id": guid, "text": text},
            {"object_guid": guid, "text": text},
            {"guid": guid, "text": text},
        ):
            try:
                return fn(**kwargs)
            except TypeError:
                continue
            except Exception:
                raise

    raise RuntimeError("متد ارسال پیام در کتابخانه maxrubika پیدا نشد.")


def mark_chat_seen_safe(app: Any, guid: str) -> None:
    for fn_name in ("seen_chat", "mark_as_read", "seen_messages"):
        fn = getattr(app, fn_name, None)
        if fn is None:
            continue
        try:
            fn(guid)
            return
        except TypeError:
            try:
                fn(chat_id=guid)
                return
            except Exception:
                pass
        except Exception:
            pass


def find_unread_private_chats(app: Any, me: Any) -> list[dict]:
    raw = app.get_chats(show_chat_guids=True)

    guids: list[str] = []
    infos: list = []

    guids_value = pick(raw, "chat_guids", "guids")
    if isinstance(guids_value, list):
        guids = [str(x) for x in guids_value if x]

    chats_value = pick(raw, "chats", "items", "data")
    if isinstance(chats_value, list):
        infos = chats_value

    if isinstance(raw, list):
        infos = raw

    if not guids and infos:
        for info in infos:
            guid = pick(info, "object_guid", "chat_guid", "guid", "id")
            if guid:
                guids.append(str(guid))

    if guids and not infos:
        infos = fetch_chat_infos(app, guids)

    info_by_guid: dict[str, Any] = {}
    for info in infos:
        guid = pick(info, "object_guid", "chat_guid", "guid", "id")
        if guid:
            info_by_guid[str(guid)] = info

    me_ids = self_identifiers(me)
    unread_chats: list[dict] = []

    for index, guid in enumerate(guids):
        if not guid.startswith("u0"):
            continue
        if guid in me_ids:
            continue

        info = info_by_guid.get(guid)
        if info is None and index < len(infos):
            info = infos[index]

        unread = extract_unread_count(info)

        if unread is None:
            get_info = getattr(app, "get_chat_info", None)
            if get_info:
                try:
                    extra = get_info(guid)
                    unread = extract_unread_count(extra)
                    if info is None and extra is not None:
                        info = extra
                except Exception:
                    unread = None

        if not unread:
            continue

        title = chat_title_from_info(info) if info else "کاربر"
        unread_chats.append(
            {
                "guid": guid,
                "title": title,
                "kind": kind_from_guid(guid),
                "unread_count": unread,
            }
        )

    unread_chats.sort(key=lambda c: normalize_fa(c["title"]))
    return unread_chats


def select_unread_messages(messages: list, unread_count: int, me: Any) -> list:
    if not messages:
        return []
    me_ids = self_identifiers(me)

    if unread_count > 0:
        selected = messages[-unread_count:]
    else:
        selected = []

    if not selected:
        selected = [m for m in messages[-20:] if sender_name(m) not in me_ids]

    return selected


def format_unread_line(msg: Any) -> str:
    when = fmt_time(msg_time(msg))
    sender = sender_name(msg)
    text = message_text(msg)
    media = media_kind(msg)

    if media:
        label = MEDIA_LABELS.get(media, media)
        text = (text + " " if text else "") + f"({label})"

    if not text:
        text = "[بدون متن]"

    prefix = f"[{when}] " if when else ""
    return f"{prefix}{sender}: {text}"


def call_openrouter_text(
    system_prompt: str,
    user_prompt: str,
    api_key: str,
    model: str,
    timeout: int = 120,
    retries: int = 1,
) -> tuple[str | None, str | None, str | None]:
    if not api_key or not api_key.strip():
        return None, "کلید OpenRouter تنظیم نشده است.", None
    if not model or not model.strip():
        return None, "شناسه مدل خالی است.", None

    preferred_model = model.strip()
    candidates = [preferred_model]
    if preferred_model != "openrouter/free":
        candidates.append("openrouter/free")

    errors: list[str] = []

    for candidate_index, candidate in enumerate(candidates):
        payload: dict[str, Any] = {
            "model": candidate,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.4,
            "max_tokens": 2000,
        }

        if candidate == "meta/muse-ember-1.1:free":
            payload["reasoning"] = {"effort": "low"}

        should_try_fallback = False

        for attempt in range(retries + 1):
            status, body = _openrouter_post(payload, api_key, timeout)

            if status == 200:
                try:
                    obj = json.loads(body)
                except (TypeError, ValueError) as exc:
                    return (
                        None,
                        f"پاسخ ۲۰۰ ولی JSON نامعتبر بود: {exc}",
                        None,
                    )

                if isinstance(obj, dict) and obj.get("error"):
                    message, _ = _openrouter_error(body, status)
                    return None, f"خطای OpenRouter: {message}", None

                content = _extract_text(obj) if isinstance(obj, dict) else None
                if content:
                    cleaned = content.strip().strip('"').strip("'").strip()
                    return cleaned, None, candidate

                return None, "پاسخ مدل خالی بود.", None

            message, _ = _openrouter_error(body, status)
            formatted = _format_openrouter_error(status, message, candidate)

            if status in (401, 402, 403, 429):
                errors.append(f"{candidate}: {formatted}")
                return None, "\n".join(errors), None

            if (
                candidate_index == 0
                and len(candidates) > 1
                and _model_has_no_endpoint(status, message)
            ):
                errors.append(f"{candidate}: {formatted}")
                should_try_fallback = True
                break

            if status == 0 or status in (500, 502, 503, 504):
                if attempt < retries:
                    wait_seconds = min(2 ** (attempt + 1), 8)
                    print(f"   ⏳ خطای موقت؛ {wait_seconds} ثانیه بعد دوباره تلاش...")
                    time.sleep(wait_seconds)
                    continue
                errors.append(f"{candidate}: {formatted}")
                if candidate_index == 0 and len(candidates) > 1 and status >= 500:
                    should_try_fallback = True
                break

            errors.append(f"{candidate}: {formatted}")
            return None, "\n".join(errors), None

        if should_try_fallback:
            print("   ↪️ تلاش با openrouter/free...")
            continue

        if errors:
            break

    return None, "\n".join(errors) if errors else "خطای ناشناخته در AI.", None


PRIVATE_REPLY_SYSTEM_PROMPT = (
    "تو یک دستیار هوشمند برای نوشتن پاسخ پیام‌های خصوصی در پیام‌رسان شاد هستی. "
    "پیام‌های دریافتی از مخاطب و دستور یا سوال کاربر را می‌بینی. "
    "باید یک پاسخ فارسی، طبیعی، مؤدبانه و دقیق بنویسی که کاربر بتواند مستقیم برای مخاطب بفرستد. "
    "قواعد مهم:\n"
    "- پاسخ باید ۱۰۰٪ فارسی و مناسب چت باشد.\n"
    "- اگر کاربر در بخش «دستور/سوال کاربر» سوالی پرسیده یا خواسته‌ای دارد، همان را در پاسخ لحاظ کن و به آن پاسخ بده.\n"
    "- اگر کاربر خواسته چیزی به مخاطب بگویی، همان را با لحن مناسب بیان کن.\n"
    "- فقط متن نهایی پیام را برگردان؛ هیچ توضیح اضافه، عنوان، یا علامت نقل‌قول ننویس."
)


def generate_persian_reply(
    contact_name: str,
    unread_lines: list[str],
    user_prompt: str,
    api_key: str,
    model: str,
) -> tuple[str | None, str | None, str | None]:
    context = "\n".join(unread_lines)
    user_prompt_block = (
        f"نام مخاطب: {contact_name}\n\n"
        f"پیام‌های خوانده‌نشده مخاطب:\n{context}\n\n"
        f"دستور/سوال کاربر:\n{user_prompt}\n\n"
        "حالا فقط متن پاسخ فارسی نهایی را بنویس."
    )
    return call_openrouter_text(
        system_prompt=PRIVATE_REPLY_SYSTEM_PROMPT,
        user_prompt=user_prompt_block,
        api_key=api_key,
        model=model,
    )


def ask_yes_no(prompt_text: str, default: bool = False) -> bool:
    while True:
        raw = input(prompt_text).strip().lower()
        if raw == "":
            return default
        if raw in ("y", "yes", "بله", "ب", "اره", "آره"):
            return True
        if raw in ("n", "no", "خیر", "خ", "نه"):
            return False
        print("لطفاً بله یا خیر وارد کنید (y/n).")


def handle_unread_private_chats(
    app: Any,
    me: Any,
    api_key: str,
    model: str,
    no_ai: bool,
) -> None:
    unread_chats = find_unread_private_chats(app, me)

    if not unread_chats:
        print("\n📭 هیچ پیام خوانده‌نشده‌ای در چت‌های خصوصی ندارید.")
        return

    print("\n" + "=" * 70)
    print("📬 پیام‌های خوانده‌نشده در چت‌های خصوصی:")
    print("=" * 70)

    while unread_chats:
        for index, chat in enumerate(unread_chats, 1):
            print(
                f"  {index:>3}) {chat['title']} — "
                f"{fa_num(chat['unread_count'])} پیام خوانده‌نشده"
            )
        print("    0) رد شدن و ادامه به گزارش روزانه")

        raw = input("\nشماره فرد مورد نظر را وارد کنید: ").strip()
        if raw == "" or raw == "0":
            print("⏭️ از بخش پیام‌های خوانده‌نشده عبور شد.")
            return

        if not raw.isdigit():
            print("شماره نامعتبر است.")
            continue

        idx = int(raw)
        if idx < 1 or idx > len(unread_chats):
            print("شماره نامعتبر است.")
            continue

        chat = unread_chats.pop(idx - 1)
        guid = chat["guid"]
        title = chat["title"]
        unread_count = chat["unread_count"]

        limit = max(30, unread_count + 10)
        messages = fetch_recent_messages(app, guid, limit=limit)
        selected = select_unread_messages(messages, unread_count, me)

        if not selected:
            print(f"\n⚠️ پیامی برای «{title}» پیدا نشد.")
            continue

        mark_chat_seen_safe(app, guid)

        print("\n" + "-" * 70)
        print(f"💬 پیام‌های خوانده‌نشده از {title}:")
        print("-" * 70)

        unread_lines: list[str] = []
        for msg in selected:
            line = format_unread_line(msg)
            unread_lines.append(line)
            print(f"  • {line}")

        print("-" * 70)

        if not ask_yes_no("آیا می‌خواهید به این پیام‌ها پاسخ دهید؟ (y/n): "):
            print("باشه، بدون پاسخ ادامه می‌دهیم.")
            continue

        while True:
            prompt_text = input(
                "\n✍️ دستور یا متن پاسخ خود را وارد کنید "
                "(اگر سوالی از هوش مصنوعی دارید، بنویسید تا بر اساس آن جواب دهد): "
            ).strip()
            if prompt_text:
                break
            print("دستور خالی است. دوباره وارد کنید.")

        reply_text: str | None = None
        used_model = model

        if no_ai:
            print(
                "ℹ️ حالت --no-ai فعال است؛ متن دستور شما به‌عنوان پاسخ استفاده می‌شود."
            )
            reply_text = prompt_text
        elif not api_key:
            print(
                "⚠️ کلید OpenRouter تنظیم نشده؛ متن دستور شما به‌عنوان پاسخ استفاده می‌شود."
            )
            reply_text = prompt_text
        else:
            print(f"\n🤖 تولید پاسخ فارسی با هوش مصنوعی ({model})...")
            generated, error, used_model_ret = generate_persian_reply(
                contact_name=title,
                unread_lines=unread_lines,
                user_prompt=prompt_text,
                api_key=api_key,
                model=model,
            )

            if error:
                print(f"⚠️ خطا در تولید پاسخ AI:\n{error}")
                if ask_yes_no("آیا متن خام دستور شما به‌عنوان پاسخ ارسال شود؟ (y/n): "):
                    reply_text = prompt_text
                else:
                    print("ارسال پاسخ لغو شد.")
                    continue
            else:
                reply_text = generated
                used_model = used_model_ret or model

        if not reply_text:
            print("متنی برای ارسال تولید نشد.")
            continue

        print("\n" + "-" * 70)
        print(f"🤖 متن نهایی پاسخ (مدل: {used_model}):")
        print(reply_text)
        print("-" * 70)

        confirm = input("ارسال شود؟ [y=بله / n=خیر / e=ویرایش دستی]: ").strip().lower()

        if confirm in ("e", "edit", "ویرایش"):
            edited = input("متن نهایی را وارد کنید: ").strip()
            if not edited:
                print("متن خالی؛ ارسال لغو شد.")
                continue
            reply_text = edited
        elif confirm not in ("y", "yes", "بله", "ب", "اره", "آره"):
            print("ارسال لغو شد.")
            continue

        try:
            send_chat_message(app, guid, reply_text)
            print(f"✅ پاسخ با موفقیت برای «{title}» ارسال شد.")
        except Exception as exc:
            print(f"❌ ارسال پیام ناموفق بود: {type(exc).__name__}: {exc}")

        if not unread_chats:
            print("\n✅ دیگر پیام خوانده‌نشده‌ای در چت‌های خصوصی نمانده است.")
            return


# ============================================================
# AI (OpenRouter) — FIXED
# ============================================================

SYSTEM_PROMPT = (
    "تو یک دستیار دقیق و تیزبین برای تحلیل پیام‌های مدرسه در پیام‌رسان شاد هستی. "
    "فقط JSON معتبر برگردان و هیچ متن اضافه‌ای ننویس."
)

USER_PROMPT = """پیام‌های امروز ({date}) از چت‌های شاد در ادامه آمده است.
هر پیام با شناسه‌ای مثل [m12] مشخص شده است. بعضی پیام‌ها ممکن است رسانه (تصویر/ویدیو/صدا/فایل) باشند.

=== پیام‌ها ===
{messages}
=== پایان پیام‌ها ===

وظیفه:
1. مهم‌ترین پیام‌ها را پیدا کن: اعلان‌ها، امتحان/آزمون/تست، تکلیف و پروژه، تغییر ساعت یا مکان کلاس، تعطیلی، مهلت تحویل، درخواست معلم/مدیر، جلسه، اردو، مسابقه، و هر چیزی که نیاز به اقدام دارد.
2. برای هر مورد مهم بگو کاربر دقیقاً چه کاری باید انجام دهد و تا چه زمانی.
3. پیام‌های رسانه‌ای (تصویر، ویدیو، پیام صوتی، فایل) را جداگانه فهرست کن و بگو چه کسی و در چه چتی فرستاده.
4. پیام‌های بی‌اهمیت (سلام، تشکر، بحث‌های پراکنده، استیکر) را در important_messages نیاور.

خروجی را فقط به صورت یک JSON معتبر با این ساختار بده:
{{
  "summary": "خلاصه ۳ تا ۵ خطی از مهم‌ترین اتفاقات امروز",
  "overall_priority": "high یا medium یا low",
  "action_items": [
    {{"title": "عنوان کوتاه کار", "detail": "توضیح دقیق کار", "chat": "نام چت", "sender": "فرستنده", "priority": "high/medium/low", "deadline": "مهلت یا خالی", "source_ids": ["m12"]}}
  ],
  "important_messages": [
    {{"id": "m12", "chat": "نام چت", "sender": "فرستنده", "text": "متن دقیق پیام", "reason": "چرا مهم است", "priority": "high/medium/low", "media": "none/image/video/voice/file"}}
  ],
  "media_notes": [
    {{"id": "m20", "chat": "نام چت", "sender": "فرستنده", "media": "image/video/voice/file", "note": "توضیح کوتاه"}}
  ]
}}

قواعد مهم:
- متن پیام‌ها را عیناً همان‌طور که در ورودی آمده کپی کن.
- فقط JSON بده؛ هیچ توضیح یا ``` قبل و بعد نگذار.
- اگر موردی مهم نبود، لیست مربوطه را خالی بگذار.
- priority را بر اساس فوریت انتخاب کن: high = امروز/فردا اقدام لازم است، medium = این هفته، low = اطلاع‌رسانی.
- حداکثر ۴۰ پیام مهم و ۱۵ اقدام برگردان.
"""


def build_ai_messages(chat_results: list[dict], budget: int = AI_CHAR_BUDGET) -> str:
    def make_blocks(include_all: bool) -> str:
        blocks: list[str] = []
        for chat in chat_results:
            lines = [f'### چت: {chat["chat"]["title"]} ({chat["chat"]["kind"]})']
            for msg in chat["messages"]:
                if not include_all and msg["score"] < 1.0:
                    continue
                body = msg["text"]
                if msg["media"]:
                    label = MEDIA_LABELS.get(msg["media"], msg["media"])
                    body = (body + " " if body else "") + f"({label})"
                if not body:
                    body = "[بدون متن]"
                body = body.replace("\n", " ")[:600]
                lines.append(
                    f'[{msg["_id"]}] {fmt_time(msg["time"])} {msg["sender"]}: {body}'
                )
            blocks.append("\n".join(lines))
        return "\n\n".join(blocks)

    text = make_blocks(True)
    if len(text) <= budget:
        return text

    text = make_blocks(False)
    if len(text) <= budget:
        return text

    return text[-budget:]


def _openrouter_post(payload: dict, api_key: str, timeout: int) -> tuple[int, str]:
    """Send one OpenRouter request and return (HTTP status, response body).

    Network failures are converted to status 0 so the caller can show a useful
    error instead of crashing the whole Shad Reader report generation.
    """
    url = "https://openrouter.ai/api/v1/chat/completions"
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Authorization": "Bearer " + api_key.strip(),
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Title": "Shad Today Reader",
    }
    request = urlrequest.Request(url, data=data, headers=headers, method="POST")

    try:
        with urlrequest.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8", "replace")
    except urlerror.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return exc.code, body
    except urlerror.URLError as exc:
        reason = getattr(exc, "reason", exc)
        return 0, f"{type(reason).__name__}: {reason}"
    except (TimeoutError, OSError) as exc:
        return 0, f"{type(exc).__name__}: {exc}"
    except Exception as exc:
        return 0, f"{type(exc).__name__}: {exc}"


def _extract_text(obj: dict) -> str | None:
    choices = obj.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        return None

    message = choices[0].get("message") or {}
    if not isinstance(message, dict):
        return None

    content = message.get("content")
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict) and part.get("type") in ("text", "output_text"):
                value = part.get("text") or part.get("content") or ""
                if isinstance(value, str):
                    parts.append(value)
        content = "".join(parts)

    if isinstance(content, str) and content.strip():
        return content.strip()
    return None


def _openrouter_error(body: str, status: int) -> tuple[str, Any]:
    """Extract a readable provider error without assuming every response is JSON."""
    try:
        obj = json.loads(body) if body else {}
    except (TypeError, ValueError):
        obj = {}

    error = obj.get("error") if isinstance(obj, dict) else None
    if isinstance(error, dict):
        message = error.get("message") or error.get("detail") or ""
        code = error.get("code", status)
        metadata = error.get("metadata") or {}
        provider = metadata.get("provider_name") if isinstance(metadata, dict) else None
        if provider:
            message = f"{message} (provider: {provider})"
        if not message:
            message = json.dumps(error, ensure_ascii=False)[:700]
        return str(message), code

    if isinstance(error, str):
        return error, status
    return (body or f"HTTP {status}")[:700], status


def _model_has_no_endpoint(status: int, message: str) -> bool:
    text = message.lower()
    phrases = (
        "no endpoints found",
        "no available endpoints",
        "no provider found",
        "no providers found",
        "no available provider",
        "provider is not available",
        "model is not available",
    )
    return status == 404 or any(phrase in text for phrase in phrases)


def _format_openrouter_error(status: int, message: str, model: str) -> str:
    if status == 0:
        return (
            "خطای شبکه هنگام اتصال به OpenRouter؛ اینترنت، DNS، VPN/Proxy و "
            f"دسترسی HTTPS را بررسی کن. جزئیات: {message}"
        )
    if status == 401:
        return f"401 Unauthorized — کلید API نامعتبر، لغوشده یا اشتباه است. جزئیات: {message}"
    if status == 402:
        return f"402 Payment Required — حساب یا محدودیت اعتباری OpenRouter اجازه این درخواست را نداد. جزئیات: {message}"
    if status == 403:
        return f"403 Forbidden — دسترسی این کلید/حساب یا سیاست مسیریابی درخواست را رد کرد. جزئیات: {message}"
    if status == 404:
        return f"404 — برای مدل {model} در این لحظه endpoint قابل استفاده پیدا نشد. جزئیات: {message}"
    if status == 429:
        return (
            "429 Rate Limit — محدودیت نرخ، سهمیه روزانه یا ظرفیت ارائه‌دهنده پر شده است. "
            "برای مدل‌های رایگان OpenRouter معمولاً سقف ۲۰ درخواست در دقیقه و ۵۰ درخواست در روز است؛ "
            f"تلاش ناموفق هم ممکن است در سهمیه حساب شود. جزئیات: {message}"
        )
    if status >= 500:
        return f"{status} Server/Provider Error — سرویس OpenRouter یا ارائه‌دهنده مدل مشکل موقت دارد. جزئیات: {message}"
    return f"HTTP {status} — درخواست OpenRouter پذیرفته نشد. جزئیات: {message}"


def call_openrouter(
    prompt: str,
    api_key: str,
    model: str,
    timeout: int = 180,
    retries: int = 1,
) -> tuple[str | None, str | None, str | None]:
    """Return (content, error_message, model_used).

    The selected model is attempted first. If it has no usable endpoint,
    OpenRouter's free-model router is tried once as a fallback. Quota/auth
    errors are not retried, because repeated failed requests can consume quota.
    """
    if not api_key or not api_key.strip():
        return None, "کلید OpenRouter تنظیم نشده است.", None
    if not model or not model.strip():
        return None, "شناسه مدل خالی است.", None
    if not isinstance(prompt, str) or not prompt.strip():
        return None, "متن ورودی برای مدل خالی است.", None

    preferred_model = model.strip()
    candidates = [preferred_model]
    if preferred_model != "openrouter/free":
        candidates.append("openrouter/free")

    errors: list[str] = []

    for candidate_index, candidate in enumerate(candidates):
        payload: dict[str, Any] = {
            "model": candidate,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 8000,
            "response_format": {"type": "json_object"},
        }

        # Muse Ember 1.1 supports reasoning. Explicit low effort avoids clients
        # interpreting reasoning as disabled on providers that require it.
        if candidate == "meta/muse-ember-1.1:free":
            payload["reasoning"] = {"effort": "low"}

        should_try_fallback = False
        for attempt in range(retries + 1):
            status, body = _openrouter_post(payload, api_key, timeout)

            if status == 200:
                try:
                    obj = json.loads(body)
                except (TypeError, ValueError) as exc:
                    return (
                        None,
                        f"پاسخ HTTP 200 بود اما JSON پاسخ معتبر نیست: {exc}; body={body[:500]}",
                        None,
                    )

                if not isinstance(obj, dict):
                    return (
                        None,
                        "پاسخ OpenRouter ساختار JSON مورد انتظار را ندارد.",
                        None,
                    )

                if obj.get("error"):
                    message, _ = _openrouter_error(body, status)
                    return None, f"خطای OpenRouter در پاسخ موفق: {message}", None

                content = _extract_text(obj)
                if content:
                    return content, None, candidate

                finish_reason = None
                choices = obj.get("choices") or []
                if choices and isinstance(choices[0], dict):
                    finish_reason = choices[0].get("finish_reason")
                return (
                    None,
                    "پاسخ مدل متن قابل استفاده نداشت؛ "
                    f"finish_reason={finish_reason!r}. احتمالاً خروجی مدل فقط reasoning بوده یا سقف توکن کافی نبوده است.",
                    None,
                )

            message, _ = _openrouter_error(body, status)
            formatted = _format_openrouter_error(status, message, candidate)

            # Never loop on authentication, payment, or quota errors.
            if status in (401, 402, 403, 429):
                errors.append(f"{candidate}: {formatted}")
                return None, "\n".join(errors), None

            # A model-specific endpoint can disappear or be temporarily
            # unavailable. In that case, try the maintained free-model router.
            if (
                candidate_index == 0
                and len(candidates) > 1
                and _model_has_no_endpoint(status, message)
            ):
                errors.append(f"{candidate}: {formatted}")
                should_try_fallback = True
                break

            # Retry only network/server failures, with short exponential backoff.
            if status == 0 or status in (500, 502, 503, 504):
                if attempt < retries:
                    wait_seconds = min(2 ** (attempt + 1), 8)
                    print(
                        f"   ⏳ خطای موقت شبکه/سرور؛ {wait_seconds} ثانیه بعد دوباره تلاش می‌کنم..."
                    )
                    time.sleep(wait_seconds)
                    continue
                errors.append(f"{candidate}: {formatted}")
                if candidate_index == 0 and len(candidates) > 1 and status >= 500:
                    should_try_fallback = True
                break

            errors.append(f"{candidate}: {formatted}")
            return None, "\n".join(errors), None

        if should_try_fallback:
            print(
                "   ↪️ مدل اصلی endpoint قابل استفاده ندارد؛ تلاش با openrouter/free..."
            )
            continue

        # No retry/fallback condition was met; report the actual error.
        if errors:
            break

    return (
        None,
        "\n".join(errors) if errors else "خطای ناشناخته در اتصال به OpenRouter.",
        None,
    )


def check_openrouter_key(api_key: str, timeout: int = 20) -> tuple[bool, str]:
    """Check the key using GET /api/v1/key. This is diagnostic only."""
    if not api_key or not api_key.strip():
        return False, "کلید OpenRouter خالی است."

    url = "https://openrouter.ai/api/v1/key"
    headers = {
        "Authorization": "Bearer " + api_key.strip(),
        "Accept": "application/json",
    }
    request = urlrequest.Request(url, headers=headers, method="GET")

    try:
        with urlrequest.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", "replace")
        obj = json.loads(body)
        data = obj.get("data") if isinstance(obj, dict) else None
        if isinstance(data, dict):
            limit = data.get("limit")
            usage = data.get("usage")
            is_free = data.get("is_free_tier")
            parts = [f"usage={usage}"]
            if limit is not None:
                parts.append(f"limit={limit}")
            if is_free is not None:
                parts.append(f"free_tier={is_free}")
            return True, "کلید معتبر است — " + ", ".join(parts)
        return True, "کلید معتبر است؛ اطلاعات جزئی حساب در پاسخ نبود."
    except urlerror.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        if exc.code == 401:
            return False, "401 — کلید نامعتبر یا لغوشده است."
        if exc.code == 403:
            return False, f"403 — دسترسی کلید رد شد. {body[:300]}"
        return False, f"HTTP {exc.code} — {body[:300]}"
    except urlerror.URLError as exc:
        reason = getattr(exc, "reason", exc)
        return False, f"خطای شبکه در بررسی کلید: {type(reason).__name__}: {reason}"
    except (TimeoutError, OSError) as exc:
        return False, f"خطای اتصال در بررسی کلید: {type(exc).__name__}: {exc}"
    except (ValueError, TypeError) as exc:
        return False, f"پاسخ endpoint بررسی کلید قابل خواندن نبود: {exc}"


def test_ai(api_key: str, model: str) -> int:
    """Test the API key and a small chat-completion request without exposing it."""
    print("=" * 60)
    print("تست اتصال OpenRouter")
    print("=" * 60)
    print(f"مدل اصلی: {model}")
    if not api_key or not api_key.strip():
        print(
            "❌ کلید OpenRouter تنظیم نشده است. ابتدا OPENROUTER_API_KEY را تنظیم کن."
        )
        return 1

    ok, msg = check_openrouter_key(api_key)
    print(f"\n۱) بررسی کلید: {'✅' if ok else '❌'} {msg}")

    # A network failure on the diagnostic endpoint should not prevent the
    # actual chat request; the chat endpoint gives the definitive result.
    if not ok and (msg.startswith("401") or msg.startswith("403")):
        return 1

    print("\n۲) ارسال یک درخواست کوچک به مدل...")
    content, error, used_model = call_openrouter(
        prompt='فقط یک شیء JSON معتبر با این ساختار برگردان: {"reply":"سلام"}',
        api_key=api_key,
        model=model,
        timeout=120,
        retries=1,
    )

    if error:
        print(f"❌ خطا:\n{error}")
        return 1

    print(f"✅ پاسخ مدل ({used_model}):")
    print(content[:500] if content else "(خالی)")
    return 0


def extract_json(text: str | None) -> dict | None:
    if not text:
        return None

    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json|JSON)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s)

    try:
        value = json.loads(s)
        return value if isinstance(value, dict) else None
    except Exception:
        pass

    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = s[start : end + 1]
        try:
            value = json.loads(candidate)
            return value if isinstance(value, dict) else None
        except Exception:
            fixed = re.sub(r",\s*([}\]])", r"\1", candidate)
            try:
                value = json.loads(fixed)
                return value if isinstance(value, dict) else None
            except Exception:
                pass

    return None


# ============================================================
# REPORT DATA
# ============================================================


def account_name(me: Any) -> str:
    if not me:
        return "نامشخص"
    for name in ("first_name", "name", "username", "title"):
        value = pick(me, name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return "نامشخص"


def build_report_data(
    chat_results: list[dict],
    ai_data: dict | None,
    ai_error: str | None,
    me: Any,
    now_dt: datetime,
    model_name: str,
) -> dict:
    ai_important: dict[str, dict] = {}
    ai_media: dict[str, dict] = {}

    if isinstance(ai_data, dict):
        for item in ai_data.get("important_messages") or []:
            if isinstance(item, dict) and item.get("id"):
                ai_important[str(item["id"])] = item
        for item in ai_data.get("media_notes") or []:
            if isinstance(item, dict) and item.get("id"):
                ai_media[str(item["id"])] = item

    chats_out: list[dict] = []
    media_items: list[dict] = []
    total_messages = 0
    total_important = 0

    for chat in chat_results:
        title = chat["chat"]["title"]
        kind = chat["chat"]["kind"]
        messages_out: list[dict] = []

        for msg in chat["messages"]:
            mid = msg["_id"]
            info = ai_important.get(mid)
            local_score = msg["score"]
            is_important = bool(info) or local_score >= 3.0

            if isinstance(info, dict):
                priority = str(info.get("priority") or "").lower()
                if priority not in ("high", "medium", "low"):
                    priority = (
                        "high"
                        if local_score >= 6
                        else "medium" if local_score >= 3 else "low"
                    )
                reason = str(info.get("reason") or "")
            else:
                priority = (
                    "high"
                    if local_score >= 6
                    else "medium" if local_score >= 3 else "low"
                )
                reason = ""

            message = {
                "id": mid,
                "sender": msg["sender"],
                "time": fmt_time(msg["time"]),
                "text": msg["text"],
                "media": msg["media"],
                "score": local_score,
                "is_important": is_important,
                "priority": priority,
                "reason": reason,
                "chat": title,
            }
            messages_out.append(message)

            if msg["media"] and msg["media"] not in ("sticker", "gif"):
                note = ""
                if mid in ai_media:
                    note = str(ai_media[mid].get("note") or "")
                if not note and msg["text"]:
                    note = msg["text"][:120]
                media_items.append(
                    {
                        "chat": title,
                        "sender": msg["sender"],
                        "media": msg["media"],
                        "note": note,
                        "time": fmt_time(msg["time"]),
                    }
                )

        important_list = [m for m in messages_out if m["is_important"]]
        total_messages += len(messages_out)
        total_important += len(important_list)

        chats_out.append(
            {
                "title": title,
                "kind": kind,
                "guid": chat["chat"].get("guid"),
                "messages": messages_out,
                "important": important_list,
            }
        )

    if len(media_items) > MAX_MEDIA_ITEMS:
        media_items = media_items[:MAX_MEDIA_ITEMS]

    summary = ""
    overall = "low"
    actions: list[dict] = []

    if isinstance(ai_data, dict):
        summary = str(ai_data.get("summary") or "")
        overall = str(ai_data.get("overall_priority") or "low").lower()
        if overall not in ("high", "medium", "low"):
            overall = "low"
        for item in ai_data.get("action_items") or []:
            if isinstance(item, dict):
                priority = str(item.get("priority") or "medium").lower()
                if priority not in ("high", "medium", "low"):
                    priority = "medium"
                actions.append(
                    {
                        "title": str(item.get("title") or ""),
                        "detail": str(item.get("detail") or ""),
                        "chat": str(item.get("chat") or ""),
                        "sender": str(item.get("sender") or ""),
                        "priority": priority,
                        "deadline": str(item.get("deadline") or ""),
                    }
                )

    if not summary:
        if ai_error:
            summary = "تحلیل هوش مصنوعی در دسترس نبود؛ پیام‌های مهم بر اساس کلمات کلیدی انتخاب شده‌اند."
        else:
            summary = "خلاصه‌ای از هوش مصنوعی دریافت نشد."

    if not actions:
        all_important: list[tuple[float, dict]] = []
        for chat in chats_out:
            for message in chat["important"]:
                all_important.append((message["score"], message))
        all_important.sort(key=lambda x: -x[0])

        for score, message in all_important[:8]:
            detail = (
                message["text"][:220]
                if message["text"]
                else MEDIA_LABELS.get(message["media"], "رسانه")
            )
            actions.append(
                {
                    "title": f'پیام مهم از {message["sender"]}',
                    "detail": detail,
                    "chat": message["chat"],
                    "sender": message["sender"],
                    "priority": message["priority"],
                    "deadline": "",
                }
            )

    return {
        "generated_at": now_dt.strftime("%Y-%m-%d %H:%M"),
        "date_jalali": jalali_date(now_dt),
        "weekday": WEEKDAYS[now_dt.weekday()],
        "window_to": now_dt.strftime("%H:%M"),
        "account": account_name(me),
        "model": model_name,
        "ai": ai_data if isinstance(ai_data, dict) else None,
        "ai_error": ai_error,
        "summary": summary,
        "overall_priority": overall,
        "actions": actions,
        "media_items": media_items,
        "chats": chats_out,
        "stats": {
            "total_messages": total_messages,
            "important": total_important,
            "media": len(media_items),
            "chats": len(chats_out),
        },
    }


# ============================================================
# HTML RENDERING
# ============================================================

CSS = r"""
/* ============================================================
   RESET + TOKENS
   ============================================================ */
*{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%;text-size-adjust:100%}
:root{
  --bg:#05070f;
  --bg-2:#070a16;
  --surface:rgba(255,255,255,.04);
  --surface-2:rgba(255,255,255,.055);
  --surface-3:rgba(255,255,255,.09);
  --border:rgba(255,255,255,.08);
  --border-2:rgba(255,255,255,.12);
  --border-hover:rgba(108,140,255,.38);
  --text:#e9edf8;
  --text-2:#b6c0d6;
  --text-3:#8794ad;
  --text-4:#5f6b86;
  --primary:#6c8cff;
  --primary-2:#a56bff;
  --high:#ff5d7a;
  --medium:#ffb454;
  --low:#4fd1a5;
  --radius:22px;
  --radius-sm:14px;
  --radius-xs:10px;
  --ease:cubic-bezier(.2,.8,.2,1);
  --ease-out:cubic-bezier(.16,1,.3,1);
  --shadow-card:0 24px 60px -36px rgba(0,0,0,.9),inset 0 1px 0 rgba(255,255,255,.05);
  --shadow-card-hover:0 30px 70px -30px rgba(108,140,255,.45),inset 0 1px 0 rgba(255,255,255,.09);
}
body{
  margin:0;min-height:100vh;direction:rtl;
  font-family:"Vazirmatn","Sahel","Tahoma","Segoe UI",system-ui,sans-serif;
  background:var(--bg);color:var(--text);
  overflow-x:hidden;line-height:1.75;
  -webkit-font-smoothing:antialiased;
  -moz-osx-font-smoothing:grayscale;
  font-feature-settings:"kern","ss01";
  font-variant-numeric:proportional-nums;
}
::selection{background:rgba(108,140,255,.35);color:#fff}
a{color:#9fb1ff;text-decoration:none;transition:color .2s}
a:hover{color:#c79bff}
button{font-family:inherit}

/* Scrollbar */
::-webkit-scrollbar{width:11px;height:11px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{
  background:rgba(108,140,255,.22);border-radius:10px;
  border:2px solid transparent;background-clip:padding-box;
  transition:background .2s;
}
::-webkit-scrollbar-thumb:hover{background:rgba(108,140,255,.42);background-clip:padding-box}

/* ============================================================
   BACKGROUND
   ============================================================ */
.bg{
  position:fixed;inset:0;z-index:-1;overflow:hidden;
  background:
    radial-gradient(1200px 600px at 85% -10%,rgba(108,140,255,.2),transparent 60%),
    radial-gradient(900px 500px at 5% 10%,rgba(165,107,255,.16),transparent 60%),
    radial-gradient(700px 400px at 50% 100%,rgba(59,91,255,.09),transparent 65%),
    var(--bg);
}
.bg::before,.bg::after{
  content:"";position:absolute;border-radius:50%;
  filter:blur(90px);opacity:.55;
  animation:drift 18s ease-in-out infinite alternate;
  will-change:transform;
}
.bg::before{width:520px;height:520px;background:#3b5bff;top:-160px;right:-120px}
.bg::after{width:460px;height:460px;background:#8b3bff;bottom:-180px;left:-140px;animation-delay:-8s}
@keyframes drift{
  from{transform:translate3d(0,0,0) scale(1)}
  to{transform:translate3d(-60px,50px,0) scale(1.15)}
}

/* ============================================================
   HERO
   ============================================================ */
.hero{
  padding:clamp(48px,8vw,96px) 20px clamp(28px,4vw,44px);
  text-align:center;position:relative;
}
.kicker{
  display:inline-block;
  padding:7px 18px;border-radius:999px;
  background:linear-gradient(135deg,rgba(108,140,255,.14),rgba(165,107,255,.1));
  border:1px solid rgba(108,140,255,.3);
  color:#a8b8ff;font-size:13px;font-weight:600;letter-spacing:.4px;
  margin-bottom:20px;
  animation:rise .7s var(--ease) both;
}
.hero h1{
  margin:0 0 16px;
  font-size:clamp(2rem,6.5vw,3.6rem);
  font-weight:900;letter-spacing:-1.5px;line-height:1.15;
  background:linear-gradient(110deg,#fff 0%,#9fb1ff 40%,#c79bff 60%,#fff 100%);
  background-size:220% 100%;
  -webkit-background-clip:text;background-clip:text;
  color:transparent;
  animation:rise .7s var(--ease) .05s both, shine 7s linear infinite;
}
@keyframes shine{
  0%{background-position:220% 0}
  100%{background-position:-220% 0}
}
.date-line{
  display:flex;gap:10px;justify-content:center;align-items:center;
  color:var(--text-3);font-size:clamp(13px,1.6vw,15px);
  flex-wrap:wrap;
  animation:rise .7s var(--ease) .1s both;
}
.date-line .dot{opacity:.35;color:var(--text-4)}
.stats{
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(min(140px,100%),1fr));
  gap:14px;max-width:800px;margin:36px auto 0;
  animation:rise .7s var(--ease) .18s both;
}
.stat{
  position:relative;
  padding:22px 16px;border-radius:18px;
  background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.015));
  border:1px solid var(--border);
  transition:transform .35s var(--ease),border-color .3s,box-shadow .35s;
  overflow:hidden;
}
.stat::before{
  content:"";position:absolute;inset:0 0 auto 0;height:1px;
  background:linear-gradient(90deg,transparent,rgba(108,140,255,.5),transparent);
  opacity:0;transition:opacity .4s;
}
.stat:hover{
  transform:translateY(-6px);
  border-color:var(--border-hover);
  box-shadow:0 20px 50px -24px rgba(108,140,255,.55);
}
.stat:hover::before{opacity:1}
.stat-icon{
  font-size:22px;margin-bottom:10px;
  display:inline-flex;align-items:center;justify-content:center;
  width:44px;height:44px;border-radius:12px;
}
.stat:nth-child(1) .stat-icon{background:rgba(108,140,255,.15);box-shadow:inset 0 0 0 1px rgba(108,140,255,.25)}
.stat:nth-child(2) .stat-icon{background:rgba(255,93,122,.15);box-shadow:inset 0 0 0 1px rgba(255,93,122,.25)}
.stat:nth-child(3) .stat-icon{background:rgba(165,107,255,.15);box-shadow:inset 0 0 0 1px rgba(165,107,255,.25)}
.stat:nth-child(4) .stat-icon{background:rgba(79,209,165,.15);box-shadow:inset 0 0 0 1px rgba(79,209,165,.25)}
.stat-num{
  font-size:clamp(1.8rem,3.5vw,2.2rem);
  font-weight:800;line-height:1.1;color:#fff;
  letter-spacing:-.5px;
}
.stat-label{font-size:13px;color:var(--text-3);margin-top:4px;font-weight:500}

/* ============================================================
   LAYOUT
   ============================================================ */
.wrap{max-width:1060px;margin:0 auto;padding:0 18px 90px}

/* ============================================================
   CARDS
   ============================================================ */
.card{
  position:relative;
  background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.018));
  border:1px solid var(--border);
  border-radius:var(--radius);
  padding:clamp(18px,2.8vw,26px);
  margin:0 0 18px;
  box-shadow:var(--shadow-card);
  backdrop-filter:blur(10px);
  -webkit-backdrop-filter:blur(10px);
  animation:rise .7s var(--ease) both;
  animation-delay:calc(var(--i,0)*60ms);
  transition:border-color .35s,box-shadow .35s,transform .35s;
}
.card:hover{border-color:rgba(108,140,255,.22);box-shadow:var(--shadow-card-hover)}

@keyframes rise{
  from{opacity:0;transform:translateY(22px)}
  to{opacity:1;transform:none}
}

.card-head{
  display:flex;align-items:center;gap:10px;
  margin-bottom:16px;flex-wrap:wrap;
}
.card-head h2{
  margin:0;font-size:clamp(1.05rem,1.8vw,1.2rem);
  font-weight:800;letter-spacing:-.2px;
}
.dot{
  width:9px;height:9px;border-radius:50%;background:var(--primary);
  box-shadow:0 0 12px var(--primary);
  animation:pulse 2.2s infinite;flex-shrink:0;
}
.dot.green{background:var(--low);box-shadow:0 0 12px var(--low)}
.dot.purple{background:var(--primary-2);box-shadow:0 0 12px var(--primary-2)}
.dot.warn{background:var(--medium);box-shadow:0 0 12px var(--medium)}
@keyframes pulse{
  0%,100%{opacity:1;transform:scale(1)}
  50%{opacity:.55;transform:scale(.85)}
}

/* ============================================================
   PILLS + MISC
   ============================================================ */
.pill{
  display:inline-block;
  padding:4px 12px;border-radius:999px;
  font-size:12px;font-weight:700;white-space:nowrap;
  letter-spacing:.2px;
}
.pill.high{background:rgba(255,93,122,.15);color:#ff8fa3;border:1px solid rgba(255,93,122,.35)}
.pill.medium{background:rgba(255,180,84,.15);color:#ffc97a;border:1px solid rgba(255,180,84,.35)}
.pill.low{background:rgba(79,209,165,.15);color:#7be0c0;border:1px solid rgba(79,209,165,.35)}

.muted{color:var(--text-3)}
.small{font-size:13px}

/* ============================================================
   AI SUMMARY
   ============================================================ */
.summary p{
  margin:0 0 10px;
  font-size:clamp(14.5px,1.6vw,16px);
  line-height:2.1;color:#dfe5f5;
}
.summary p:last-child{margin-bottom:0}
.notice{border-color:rgba(255,180,84,.25)}
.notice .muted.small{
  background:rgba(255,180,84,.06);
  border:1px solid rgba(255,180,84,.18);
  border-radius:var(--radius-xs);
  padding:10px 14px;
  word-break:break-word;
  font-family:"Vazirmatn",monospace;
  direction:ltr;
  text-align:left;
}

/* ============================================================
   ACTIONS
   ============================================================ */
.action-grid{
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));
  gap:14px;
}
.action{
  padding:18px 18px 16px;
  border-radius:16px;
  background:rgba(255,255,255,.03);
  border:1px solid rgba(255,255,255,.07);
  transition:transform .3s var(--ease),background .25s,border-color .25s;
  position:relative;overflow:hidden;
}
.action::before{
  content:"";position:absolute;inset:0 auto 0 0;width:3px;
  background:var(--primary);transition:width .25s;
}
.action.p-high::before{background:var(--high)}
.action.p-medium::before{background:var(--medium)}
.action.p-low::before{background:var(--low)}
.action:hover{
  transform:translateY(-4px);
  background:rgba(255,255,255,.06);
  border-color:var(--border-2);
}
.action:hover::before{width:4px}
.action-top{display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap}
.deadline{
  font-size:12px;color:#ffc97a;
  background:rgba(255,180,84,.12);
  padding:3px 10px;border-radius:999px;
  border:1px solid rgba(255,180,84,.2);
}
.action h3{margin:0 0 6px;font-size:15.5px;font-weight:700;letter-spacing:-.1px}
.action p{margin:0;font-size:14px;color:#b9c3dc;line-height:1.95}
.action-meta{margin-top:12px;font-size:12px;color:var(--text-3);line-height:1.6}

/* ============================================================
   MEDIA
   ============================================================ */
.media-list{display:flex;flex-direction:column;gap:8px;margin:14px 0 16px}
.media-item{
  display:flex;gap:12px;align-items:center;flex-wrap:wrap;
  padding:11px 15px;border-radius:var(--radius-sm);
  background:rgba(255,255,255,.028);
  border:1px solid rgba(255,255,255,.06);
  transition:background .25s,transform .25s,border-color .25s;
}
.media-item:hover{
  background:rgba(255,255,255,.06);
  border-color:var(--border-2);
  transform:translateX(-3px);
}
.media-badge{
  display:inline-flex;align-items:center;gap:4px;
  padding:3px 10px;border-radius:999px;
  font-size:12px;font-weight:700;
  background:rgba(108,140,255,.14);color:#9fb1ff;
  border:1px solid rgba(108,140,255,.3);
  white-space:nowrap;
}
.media-badge.image{background:rgba(79,209,165,.14);color:#7be0c0;border-color:rgba(79,209,165,.3)}
.media-badge.video{background:rgba(255,93,122,.14);color:#ff8fa3;border-color:rgba(255,93,122,.3)}
.media-badge.voice,.media-badge.audio{background:rgba(165,107,255,.14);color:#c79bff;border-color:rgba(165,107,255,.3)}
.media-who{font-weight:700;font-size:13.5px;color:#d3dbf0}
.media-note{flex:1;min-width:140px;font-size:13px;color:var(--text-2);line-height:1.7}
.media-time{font-size:12px;color:var(--text-3);direction:ltr;white-space:nowrap}

/* ============================================================
   BUTTONS
   ============================================================ */
.btn{
  position:relative;overflow:hidden;
  display:inline-flex;align-items:center;gap:8px;
  padding:11px 22px;border-radius:var(--radius-sm);
  background:linear-gradient(135deg,#3b5bff,#8b3bff);
  color:#fff;text-decoration:none;font-weight:700;font-size:14px;
  transition:transform .25s var(--ease),box-shadow .3s;
  border:0;cursor:pointer;
  box-shadow:0 10px 24px -12px rgba(59,91,255,.65);
}
.btn::after{
  content:"";position:absolute;inset:0;
  background:linear-gradient(120deg,transparent 30%,rgba(255,255,255,.25) 50%,transparent 70%);
  transform:translateX(-100%);transition:transform .6s;
}
.btn:hover{transform:translateY(-2px);box-shadow:0 16px 34px -12px rgba(108,140,255,.75)}
.btn:hover::after{transform:translateX(100%)}
.btn:active{transform:translateY(0)}

/* ============================================================
   CHAT CARDS
   ============================================================ */
.chat.card{animation:none;padding-bottom:22px}
.chat.pre{opacity:0;transform:translateY(22px)}
.chat.in{opacity:1;transform:none;transition:opacity .55s var(--ease-out),transform .55s var(--ease-out)}

.chat-head{
  display:flex;justify-content:space-between;align-items:center;
  gap:12px;flex-wrap:wrap;margin-bottom:16px;
  padding-bottom:14px;border-bottom:1px solid rgba(255,255,255,.06);
}
.chat-title{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.chat-emoji{
  font-size:20px;display:inline-flex;align-items:center;justify-content:center;
  width:36px;height:36px;border-radius:10px;
  background:rgba(108,140,255,.12);
  border:1px solid rgba(108,140,255,.22);
}
.chat-title h2{
  margin:0;font-size:clamp(1rem,1.7vw,1.15rem);
  font-weight:800;letter-spacing:-.2px;
}
.kind{
  font-size:11px;font-weight:600;
  padding:3px 10px;border-radius:999px;
  background:rgba(255,255,255,.055);
  border:1px solid rgba(255,255,255,.1);
  color:#9aa7c4;
}
.chat-badges{display:flex;gap:8px;flex-wrap:wrap}
.stat-mini{
  font-size:12px;font-weight:600;
  padding:5px 12px;border-radius:999px;
  background:rgba(255,255,255,.05);
  border:1px solid rgba(255,255,255,.08);
  color:#93a0bd;white-space:nowrap;
}
.stat-mini.important{
  background:rgba(255,93,122,.12);
  border-color:rgba(255,93,122,.3);
  color:#ff8fa3;
}

/* ============================================================
   MESSAGES
   ============================================================ */
.important-list, .all-list{margin:0}

.msg{
  display:flex;gap:10px;align-items:flex-start;flex-wrap:wrap;
  padding:12px 15px;border-radius:var(--radius-sm);
  background:rgba(255,255,255,.028);
  border:1px solid rgba(255,255,255,.055);
  margin:7px 0;
  transition:background .25s,transform .25s,border-color .25s,box-shadow .25s;
  animation:fadeIn .45s var(--ease-out) both;
}
@keyframes fadeIn{
  from{opacity:0;transform:translateY(8px)}
  to{opacity:1;transform:none}
}
.msg:hover{
  background:rgba(255,255,255,.065);
  border-color:var(--border-2);
  transform:translateX(-4px);
  box-shadow:0 10px 24px -18px rgba(108,140,255,.5);
}
.msg.p-high{border-right:3px solid var(--high)}
.msg.p-medium{border-right:3px solid var(--medium)}
.msg.p-low{border-right:3px solid var(--low)}

.msg .sender{
  font-weight:800;color:#cfd8ff;white-space:nowrap;
  font-size:13.5px;flex-shrink:0;
  padding-top:2px;
}
.msg .text{
  flex:1;min-width:180px;
  font-size:clamp(14px,1.6vw,15px);
  line-height:2;word-break:break-word;white-space:pre-wrap;
}
.msg .time{
  font-size:12px;color:var(--text-3);
  direction:ltr;white-space:nowrap;
  padding-top:4px;font-variant-numeric:tabular-nums;
  flex-shrink:0;
}
.msg .reason{
  flex-basis:100%;
  font-size:12.5px;color:#a8b4cc;
  background:rgba(108,140,255,.08);
  border-right:2px solid rgba(108,140,255,.35);
  border-radius:8px;
  padding:7px 12px;margin-top:4px;
  line-height:1.7;
}

/* ============================================================
   EMPTY STATE
   ============================================================ */
.empty{
  padding:18px;
  border-radius:var(--radius-sm);
  background:rgba(255,255,255,.025);
  border:1px dashed rgba(255,255,255,.12);
  color:var(--text-3);
  font-size:14px;text-align:center;
  line-height:1.8;
}

/* ============================================================
   DETAILS
   ============================================================ */
.all-details{
  margin-top:14px;padding-top:12px;
  border-top:1px solid rgba(255,255,255,.07);
}
.all-details summary{
  cursor:pointer;color:#9fb1ff;
  font-size:14px;font-weight:700;
  padding:6px 0;list-style:none;
  transition:color .2s;user-select:none;
}
.all-details summary:hover{color:#c79bff}
.all-details summary::-webkit-details-marker{display:none}
.all-details summary::before{
  content:"▸ ";transition:transform .3s var(--ease);
  display:inline-block;margin-left:4px;
}
.all-details[open] summary::before{transform:rotate(90deg)}
.all-details[open] summary{color:#c79bff}
.all-list{margin-top:10px;animation:reveal .4s var(--ease-out) both}
@keyframes reveal{
  from{opacity:0;transform:translateY(-8px)}
  to{opacity:1;transform:none}
}

/* ============================================================
   TOOLBAR
   ============================================================ */
.toolbar{
  position:sticky;top:12px;z-index:20;
  display:flex;gap:10px;align-items:center;flex-wrap:wrap;
  justify-content:center;
  padding:10px 14px;margin:0 0 20px;
  border-radius:16px;
  background:rgba(10,14,26,.82);
  backdrop-filter:blur(18px) saturate(140%);
  -webkit-backdrop-filter:blur(18px) saturate(140%);
  border:1px solid rgba(255,255,255,.09);
  box-shadow:0 14px 44px -22px rgba(0,0,0,.95);
}
.toolbar input[type=text]{
  flex:1;min-width:200px;
  padding:11px 16px;
  border-radius:var(--radius-sm);
  border:1px solid rgba(255,255,255,.1);
  background:rgba(255,255,255,.045);
  color:var(--text);
  font-family:inherit;font-size:14px;
  outline:none;transition:border-color .25s,box-shadow .25s,background .25s;
}
.toolbar input[type=text]::placeholder{color:var(--text-4)}
.toolbar input[type=text]:focus{
  border-color:var(--primary);
  background:rgba(108,140,255,.06);
  box-shadow:0 0 0 3px rgba(108,140,255,.15);
}
.toolbar label{
  display:flex;align-items:center;gap:7px;
  font-size:13px;color:var(--text-2);
  cursor:pointer;user-select:none;
  padding:6px 4px;border-radius:8px;
  transition:color .2s;
}
.toolbar label:hover{color:var(--text)}
.toolbar input[type=checkbox]{
  accent-color:var(--primary);
  width:17px;height:17px;cursor:pointer;
  margin:0;
}

/* ============================================================
   FOOTER
   ============================================================ */
footer{
  text-align:center;
  padding:34px 20px 56px;
  color:var(--text-4);font-size:13px;
  line-height:1.8;
}

/* ============================================================
   UTIL
   ============================================================ */
.hidden{display:none!important}

/* ============================================================
   RESPONSIVE
   ============================================================ */
@media (max-width:760px){
  .wrap{padding:0 14px 70px}
  .toolbar{
    flex-direction:column;align-items:stretch;
    padding:12px;
  }
  .toolbar input[type=text]{width:100%;min-width:0}
  .toolbar label{justify-content:center}
  .card{padding:18px 16px}
  .chat-head{padding-bottom:12px}
  .msg{padding:11px 13px}
  .msg .text{font-size:14.5px}
  .action{padding:16px}
}
@media (max-width:480px){
  .hero{padding-top:44px}
  .kicker{font-size:12px;padding:6px 14px}
  .stats{grid-template-columns:repeat(2,1fr);gap:10px}
  .stat{padding:18px 12px}
  .stat-icon{width:38px;height:38px;font-size:19px;margin-bottom:8px}
  .chat-title h2{font-size:15px}
  .chat-emoji{width:32px;height:32px;font-size:18px}
  .stat-mini{font-size:11px;padding:4px 10px}
  .action-grid{grid-template-columns:1fr}
  .media-item{padding:10px 12px}
  .msg .sender{font-size:13px}
  .msg .text{font-size:14px;line-height:1.95}
}

/* ============================================================
   REDUCED MOTION
   ============================================================ */
@media (prefers-reduced-motion: reduce){
  *,*::before,*::after{
    animation-duration:.01ms!important;
    animation-iteration-count:1!important;
    transition-duration:.01ms!important;
    scroll-behavior:auto!important;
  }
  .hero h1{background-position:0 0}
}
"""

JS = r"""
(function(){
  var prefersReduced =
    window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function fa(n){
    return String(n).replace(/\d/g, function(d){ return '۰۱۲۳۴۵۶۷۸۹'[d]; });
  }

  /* ------------------------------------------------------------
     Number count-up with ease-out-cubic
     ------------------------------------------------------------ */
  function animateCount(el, target){
    if (target === 0 || prefersReduced) {
      el.textContent = fa(target);
      return;
    }
    var duration = 900;
    var start = performance.now();
    function ease(t){ return 1 - Math.pow(1 - t, 3); }
    function step(now){
      var p = Math.min((now - start) / duration, 1);
      var cur = Math.round(target * ease(p));
      el.textContent = fa(cur);
      if (p < 1) requestAnimationFrame(step);
      else el.textContent = fa(target);
    }
    requestAnimationFrame(step);
  }

  var counters = document.querySelectorAll('[data-count]');
  if (counters.length && 'IntersectionObserver' in window && !prefersReduced){
    var countIO = new IntersectionObserver(function(entries){
      entries.forEach(function(e){
        if (e.isIntersecting){
          var el = e.target;
          var target = parseInt(el.getAttribute('data-count'), 10) || 0;
          animateCount(el, target);
          countIO.unobserve(el);
        }
      });
    }, { threshold: 0.4 });
    counters.forEach(function(el){ countIO.observe(el); });
  } else {
    counters.forEach(function(el){
      var target = parseInt(el.getAttribute('data-count'), 10) || 0;
      el.textContent = fa(target);
    });
  }

  /* ------------------------------------------------------------
     Chat cards reveal on scroll
     ------------------------------------------------------------ */
  if ('IntersectionObserver' in window && !prefersReduced){
    var chatIO = new IntersectionObserver(function(entries){
      entries.forEach(function(e){
        if (e.isIntersecting){
          e.target.classList.add('in');
          chatIO.unobserve(e.target);
        }
      });
    }, { threshold: 0.04, rootMargin: '0px 0px -40px 0px' });
    document.querySelectorAll('.chat').forEach(function(c){
      c.classList.add('pre');
      chatIO.observe(c);
    });
  }

  /* ------------------------------------------------------------
     Details open animation (re-trigger)
     ------------------------------------------------------------ */
  document.querySelectorAll('.all-details').forEach(function(d){
    var list = d.querySelector('.all-list');
    if (!list) return;
    d.addEventListener('toggle', function(){
      if (d.open && !prefersReduced){
        list.style.animation = 'none';
        void list.offsetWidth;
        list.style.animation = '';
      }
    });
  });

  /* ------------------------------------------------------------
     Search + important filter
     ------------------------------------------------------------ */
  var search = document.getElementById('search');
  var onlyImp = document.getElementById('onlyImportant');

  var debounceTimer = null;
  function apply(){
    var q = ((search && search.value) || '').trim().toLowerCase();
    document.querySelectorAll('.msg').forEach(function(el){
      var hay = (el.getAttribute('data-search') || '').toLowerCase();
      var show = !q || hay.indexOf(q) !== -1;
      if (onlyImp && onlyImp.checked && !el.classList.contains('is-important')){
        show = false;
      }
      el.classList.toggle('hidden', !show);
    });
    document.querySelectorAll('.chat').forEach(function(c){
      var visible = c.querySelectorAll('.msg:not(.hidden)').length;
      c.classList.toggle('hidden', visible === 0);
    });
  }

  function scheduleApply(){
    if (debounceTimer) clearTimeout(debounceTimer);
    debounceTimer = setTimeout(apply, 80);
  }

  if (search){
    search.addEventListener('input', scheduleApply);
  }
  if (onlyImp){
    onlyImp.addEventListener('change', apply);
  }

  /* ------------------------------------------------------------
     Keyboard shortcut: "/" focuses the search box
     ------------------------------------------------------------ */
  document.addEventListener('keydown', function(e){
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey){
      var tag = (document.activeElement && document.activeElement.tagName) || '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (!search) return;
      e.preventDefault();
      search.focus();
      search.select();
    }
  });
})();
"""


def stat_card(icon: str, value: int, label: str) -> str:
    return (
        '<div class="stat">'
        f'<div class="stat-icon">{icon}</div>'
        f'<div class="stat-num" data-count="{int(value)}">{fa_num(value)}</div>'
        f'<div class="stat-label">{label}</div>'
        "</div>"
    )


def render_hero(report: dict) -> str:
    stats = report["stats"]
    return (
        '<header class="hero">'
        '<div class="kicker">گزارش روزانه شاد</div>'
        "<h1>امروز چه خبر؟</h1>"
        '<div class="date-line">'
        f'<span>{esc(report["date_jalali"])}</span>'
        '<span class="dot">•</span>'
        f'<span>{esc(report["weekday"])}</span>'
        '<span class="dot">•</span>'
        f'<span>از ۰۰:۰۰ تا {esc(report["window_to"])}</span>'
        "</div>"
        '<div class="stats">'
        + stat_card("💬", stats["total_messages"], "پیام امروز")
        + stat_card("🔥", stats["important"], "پیام مهم")
        + stat_card("🖼", stats["media"], "رسانه")
        + stat_card("🗂", stats["chats"], "چت")
        + "</div>"
        "</header>"
    )


def render_ai(report: dict) -> str:
    if report["ai_error"] and not report["ai"]:
        return (
            '<section class="card notice">'
            '<div class="card-head"><span class="dot warn"></span><h2>تحلیل هوش مصنوعی</h2></div>'
            f'<p>اتصال به مدل <b>{esc(report["model"])}</b> برقرار نشد.</p>'
            f'<p class="muted small">{esc(report["ai_error"])}</p>'
            '<p class="muted">گزارش بر اساس کلمات کلیدی محلی ساخته شده است.</p>'
            "</section>"
        )

    paragraphs = "".join(
        f"<p>{esc(part)}</p>" for part in report["summary"].split("\n") if part.strip()
    )
    if not paragraphs:
        paragraphs = '<p class="muted">خلاصه‌ای برنگشت.</p>'

    priority = report["overall_priority"]
    if priority not in ("high", "medium", "low"):
        priority = "low"

    return (
        '<section class="card ai-card">'
        '<div class="card-head">'
        '<span class="dot"></span><h2>تحلیل هوش مصنوعی</h2>'
        f'<span class="pill {priority}">{PRIORITY_FA.get(priority, priority)}</span>'
        "</div>"
        f'<div class="summary">{paragraphs}</div>'
        "</section>"
    )


def render_actions(report: dict) -> str:
    items = report.get("actions") or []
    if not items:
        return ""

    cards: list[str] = []
    for item in items:
        priority = item.get("priority") or "medium"
        if priority not in ("high", "medium", "low"):
            priority = "medium"
        deadline = item.get("deadline") or ""
        deadline_html = (
            f'<span class="deadline">⏰ {esc(deadline)}</span>' if deadline else ""
        )
        cards.append(
            f'<article class="action p-{priority}">'
            f'<div class="action-top"><span class="pill {priority}">{PRIORITY_FA.get(priority, priority)}</span>{deadline_html}</div>'
            f'<h3>{esc(item.get("title", ""))}</h3>'
            f'<p>{esc(item.get("detail", ""))}</p>'
            f'<div class="action-meta">در «{esc(item.get("chat", ""))}» از {esc(item.get("sender", ""))}</div>'
            "</article>"
        )

    return (
        '<section class="card actions-card">'
        '<div class="card-head"><span class="dot green"></span><h2>چه کار کنم؟</h2></div>'
        '<div class="action-grid">' + "".join(cards) + "</div>"
        "</section>"
    )


def render_media(report: dict) -> str:
    items = report.get("media_items") or []
    if not items:
        return ""

    rows: list[str] = []
    for item in items:
        media = item["media"]
        label = MEDIA_LABELS.get(media, media)
        note = item.get("note") or ""
        rows.append(
            '<div class="media-item">'
            f'<span class="media-badge {esc(media)}">{label}</span>'
            f'<span class="media-who">{esc(item["sender"])} در «{esc(item["chat"])}»</span>'
            f'<span class="media-note">{esc(note)}</span>'
            f'<span class="media-time">{esc(item["time"])}</span>'
            "</div>"
        )

    return (
        '<section class="card media-card">'
        '<div class="card-head"><span class="dot purple"></span><h2>پیام‌های رسانه‌ای</h2>'
        f'<span class="pill low">{fa_num(len(items))}</span></div>'
        '<p class="muted small">اگر خواستی ببینی، در شاد باز کن.</p>'
        '<div class="media-list">' + "".join(rows) + "</div>"
        '<a class="btn" href="https://my.shad.ir/" target="_blank" rel="noopener">باز کردن شاد</a>'
        "</section>"
    )


def render_msg(message: dict, chat_title: str) -> str:
    sender = esc(message["sender"])
    text = esc(message["text"]) if message["text"] else ""
    media = message.get("media")
    media_html = ""
    if media:
        media_html = (
            f'<span class="media-badge {esc(media)}">'
            f"{MEDIA_LABELS.get(media, media)}</span>"
        )

    priority = message.get("priority") or "low"
    if priority not in ("high", "medium", "low"):
        priority = "low"

    important_class = "is-important" if message.get("is_important") else ""
    reason = message.get("reason") or ""
    reason_html = f'<div class="reason">💡 {esc(reason)}</div>' if reason else ""
    search_value = esc(
        f'{message["sender"]} {message["text"]} {chat_title}'.replace("\n", " ")
    )
    body = text or '<span class="muted">[بدون متن]</span>'

    return (
        f'<div class="msg p-{priority} {important_class}" data-search="{search_value}">'
        f'<span class="sender">{sender}</span>'
        f'<span class="text">{body} {media_html}</span>'
        f'<span class="time">{esc(message.get("time", ""))}</span>'
        f"{reason_html}"
        "</div>"
    )


def render_chats(report: dict) -> str:
    chats = report.get("chats") or []
    if not chats:
        return '<section class="card"><div class="empty">هیچ چتی بررسی نشد.</div></section>'

    blocks: list[str] = []
    for index, chat in enumerate(chats):
        emoji = "📚" if chat["kind"] in ("گروه", "کانال") else "💬"

        important_html = "".join(
            render_msg(message, chat["title"]) for message in chat["important"]
        )
        if not important_html:
            important_html = '<div class="empty">پیام مهمی در این چت نبود.</div>'

        all_html = "".join(
            render_msg(message, chat["title"]) for message in chat["messages"]
        )

        details = ""
        if chat["messages"]:
            details = (
                '<details class="all-details">'
                f'<summary>نمایش همه پیام‌های امروز ({fa_num(len(chat["messages"]))})</summary>'
                f'<div class="all-list">{all_html}</div>'
                "</details>"
            )

        blocks.append(
            f'<section class="chat card" style="--i:{min(index, 10)}">'
            '<div class="chat-head">'
            '<div class="chat-title">'
            f'<span class="chat-emoji">{emoji}</span>'
            f'<h2>{esc(chat["title"])}</h2>'
            f'<span class="kind">{esc(chat["kind"])}</span>'
            "</div>"
            '<div class="chat-badges">'
            f'<span class="stat-mini">{fa_num(len(chat["messages"]))} پیام</span>'
            f'<span class="stat-mini important">{fa_num(len(chat["important"]))} مهم</span>'
            "</div>"
            "</div>"
            f'<div class="important-list">{important_html}</div>'
            f"{details}"
            "</section>"
        )

    return "".join(blocks)


def render_html(report: dict) -> str:
    body = (
        '<div class="bg"></div>'
        + render_hero(report)
        + '<main class="wrap">'
        + render_ai(report)
        + render_actions(report)
        + render_media(report)
        + '<div class="toolbar">'
        + '<input type="text" id="search" placeholder="جستجو در پیام‌ها...  ( / )" autocomplete="off">'
        + '<label><input type="checkbox" id="onlyImportant"> فقط مهم‌ها</label>'
        + "</div>"
        + render_chats(report)
        + "</main>"
        + f'<footer>گزارش محلی شاد • ساخته‌شده در {esc(report["generated_at"])}</footer>'
    )

    favicon = (
        '<link rel="icon" href="data:image/svg+xml,'
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>"
        "<text y='.9em' font-size='90'>📚</text></svg>\">"
    )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="fa" dir="rtl">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="dark">\n'
        '<meta name="theme-color" content="#05070f">\n' + favicon + "\n"
        '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>\n'
        '<link rel="stylesheet" '
        'href="https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css">\n'
        f"<title>گزارش شاد — {esc(report['date_jalali'])}</title>\n"
        "<style>" + CSS + "</style>\n"
        "</head>\n<body>\n" + body + "\n<script>" + JS + "</script>\n</body>\n</html>\n"
    )


# ============================================================
# MENU
# ============================================================


def choose_chats(chats: list[dict]) -> list[dict]:
    print("\n" + "=" * 70)
    print("📋 چت‌های موجود:")
    print("=" * 70)
    for index, chat in enumerate(chats, 1):
        print(f"  {index:>3}) [{chat['kind']}] {chat['title']}")
    print("=" * 70)
    print("   0) همه چت‌ها")

    while True:
        raw = input(
            "\nشماره چت (یا چند شماره با کاما، 0=همه، یا بخشی از نام): "
        ).strip()
        if raw == "" or raw == "0":
            return chats
        if raw.isdigit():
            index = int(raw)
            if 1 <= index <= len(chats):
                return [chats[index - 1]]
            print("شماره نامعتبر.")
            continue
        parts = [p.strip() for p in raw.replace("،", ",").split(",") if p.strip()]
        if parts and all(p.isdigit() for p in parts):
            chosen: list[dict] = []
            for part in parts:
                index = int(part)
                if 1 <= index <= len(chats):
                    chosen.append(chats[index - 1])
            if chosen:
                return chosen
            print("شماره‌ها نامعتبر.")
            continue
        query = normalize_fa(raw).lower()
        matches = [
            chat for chat in chats if query in normalize_fa(chat["title"]).lower()
        ]
        if not matches:
            print("چتی با این نام پیدا نشد.")
            continue
        print("\nنتایج:")
        for chat in matches:
            print(f"  - [{chat['kind']}] {chat['title']}")
        print("دوباره شماره یا نام را وارد کن.")


def filter_chats(chats: list[dict], queries: list[str]) -> list[dict]:
    out: list[dict] = []
    for query in queries:
        normalized = normalize_fa(query).lower()
        for chat in chats:
            if (
                normalized in normalize_fa(chat["title"]).lower()
                or query == chat["guid"]
            ):
                out.append(chat)
    seen: set[str] = set()
    result: list[dict] = []
    for chat in out:
        if chat["guid"] in seen:
            continue
        seen.add(chat["guid"])
        result.append(chat)
    return result


# ============================================================
# MAIN
# ============================================================


def print_summary(report: dict, html_path: Path) -> None:
    stats = report["stats"]
    print("\n" + "=" * 60)
    print("✅ گزارش آماده شد")
    print("=" * 60)
    print(f"💬 پیام امروز: {stats['total_messages']}")
    print(f"🔥 مهم: {stats['important']}")
    print(f"🖼 رسانه: {stats['media']}")
    print(f"🗂 چت: {stats['chats']}")
    if report["ai_error"]:
        print(f"⚠️ AI: {report['ai_error']}")
    print(f"\n📄 {html_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="گزارش هوشمند پیام‌های امروز شاد")
    parser.add_argument("--phone", default=DEFAULT_PHONE, help="شماره تلفن با کد کشور")
    parser.add_argument(
        "--chat", action="append", default=[], help="بخشی از نام یا GUID چت"
    )
    parser.add_argument("--all-chats", action="store_true", help="همه چت‌ها بدون منو")
    parser.add_argument(
        "--no-ai", action="store_true", help="فقط مدل محلی، بدون OpenRouter"
    )
    parser.add_argument("--model", default=DEFAULT_MODEL, help="مدل OpenRouter")
    parser.add_argument(
        "--api-key",
        default="",
        help="کلید OpenRouter؛ بهتر است از متغیر محیطی استفاده شود",
    )
    parser.add_argument(
        "--test-ai", action="store_true", help="فقط تست اتصال OpenRouter و خروج"
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="باز نکردن my.shad.ir"
    )
    parser.add_argument("--no-open", action="store_true", help="باز نکردن گزارش HTML")
    args = parser.parse_args()

    api_key = args.api_key or OPENROUTER_API_KEY
    model = args.model or DEFAULT_MODEL

    if args.test_ai:
        return test_ai(api_key, model)

    print("=" * 70)
    print("Shad Reader — گزارش هوشمند پیام‌های امروز")
    print("=" * 70)

    if not args.no_browser:
        print("\n🌐 باز کردن https://my.shad.ir/ ...")
        try:
            webbrowser.open_new_tab("https://my.shad.ir/")
        except Exception:
            pass

    try:
        from maxrubika import Shad
    except ImportError:
        try:
            from maxrubika import Messenger as Shad
        except ImportError:
            eprint("\n❌ کتابخانه maxrubika نصب نیست.")
            eprint("   اجرا کن: pip install -U maxrubika")
            return 1

    model_obj = KeywordModel(build_keyword_weights())

    now_iran = datetime.now(IRAN_TZ)
    since_iran = now_iran.replace(hour=0, minute=0, second=0, microsecond=0)
    since_ts = int(since_iran.timestamp())

    print(
        f"\n📅 امروز (وقت ایران): {jalali_date(now_iran)} — {WEEKDAYS[now_iran.weekday()]}"
    )
    print(f"⏱ بازه: ۰۰:۰۰ تا {now_iran.strftime('%H:%M')}")

    try:
        with Shad(SESSION_NAME, platform="shad_pwa") as app:
            me = ensure_login(app, args.phone)
            print(f"👤 حساب: {account_name(me)}")

            try:
                handle_unread_private_chats(app, me, api_key, model, args.no_ai)
            except KeyboardInterrupt:
                raise
            except Exception as exc:
                eprint(
                    f"⚠️ خطا در بخش پیام‌های خوانده‌نشده خصوصی: "
                    f"{type(exc).__name__}: {exc}"
                )

            print("\n📥 دریافت فهرست چت‌ها...")
            chats = collect_chats(app)
            if not chats:
                print("هیچ چتی پیدا نشد.")
                return 0
            print(f"✅ {len(chats)} چت پیدا شد.")

            if args.all_chats:
                selected = chats
            elif args.chat:
                selected = filter_chats(chats, args.chat)
                if not selected:
                    print("⚠️ چتی با این نام/GUID پیدا نشد.")
                    return 0
            else:
                selected = choose_chats(chats)

            if not selected:
                print("چتی انتخاب نشد.")
                return 0

            chat_results: list[dict] = []

            for index, chat in enumerate(selected, 1):
                title = chat["title"]
                guid = chat["guid"]
                print(f"\n[{index}/{len(selected)}] {title} ({chat['kind']})")
                messages: list = []
                error: str | None = None
                try:
                    messages = fetch_today_messages(app, guid, since_ts)
                except Exception as exc:
                    error = f"{type(exc).__name__}: {exc}"
                print(
                    f"   {len(messages)} پیام امروز"
                    + (f" — ⚠️ {error}" if error else "")
                )

                normalized: list[dict] = []
                for raw_message in messages:
                    message = normalize_message(raw_message)
                    if message["text"]:
                        score, matched = model_obj.score(message["text"])
                    else:
                        score, matched = 0.0, []
                    message["score"] = score
                    message["matched"] = matched
                    message["chat"] = title
                    normalized.append(message)

                chat_results.append(
                    {
                        "chat": chat,
                        "messages": normalized,
                        "error": error,
                    }
                )
                time.sleep(API_DELAY)

            counter = 0
            for chat_result in chat_results:
                for message in chat_result["messages"]:
                    counter += 1
                    message["_id"] = f"m{counter}"

            ai_data: dict | None = None
            ai_error: str | None = None
            model_used = model

            if not args.no_ai:
                if not api_key:
                    ai_error = "کلید OpenRouter تنظیم نشده است. متغیر OPENROUTER_API_KEY را تنظیم کن."
                    print(f"⚠️ {ai_error}")
                else:
                    print(f"\n🤖 تحلیل پیام‌ها با هوش مصنوعی ({model})...")
                    messages_text = build_ai_messages(chat_results)
                    prompt = USER_PROMPT.format(
                        date=jalali_date(now_iran),
                        messages=messages_text,
                    )
                    content, error, used_model = call_openrouter(prompt, api_key, model)
                    if error:
                        ai_error = error
                        print(f"⚠️ AI:\n{error}")
                    else:
                        model_used = used_model or model
                        ai_data = extract_json(content)
                        if ai_data is None:
                            ai_error = "پاسخ AI دریافت شد، اما JSON قابل تجزیه نبود."
                            print(f"⚠️ {ai_error}")
                        else:
                            print(
                                f"✅ تحلیل AI آماده شد. مدل استفاده‌شده: {model_used}"
                            )

            report = build_report_data(
                chat_results, ai_data, ai_error, me, now_iran, model_used
            )

            REPORTS_DIR.mkdir(parents=True, exist_ok=True)
            stamp = now_iran.strftime("%Y-%m-%d_%H-%M")
            html_path = REPORTS_DIR / f"shad_report_{stamp}.html"
            json_path = REPORTS_DIR / f"shad_report_{stamp}.json"

            html_path.write_text(render_html(report), encoding="utf-8")
            json_path.write_text(
                json.dumps(report, ensure_ascii=False, indent=2, default=str),
                encoding="utf-8",
            )

            print_summary(report, html_path)

            if not args.no_open:
                try:
                    webbrowser.open_new_tab(html_path.as_uri())
                except Exception:
                    pass

    except KeyboardInterrupt:
        print("\n⛔ اجرا توسط کاربر متوقف شد.")
        return 130
    except Exception as exc:
        eprint(f"\n❌ خطا: {type(exc).__name__}: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

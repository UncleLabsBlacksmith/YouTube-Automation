"""Persistent project state, generation queue and local publication timer."""

import hashlib
import json
import secrets
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path

import media
import providers as services

DATA = services.DATA
LOCK = threading.RLock()
BUSY = {"queued", "rendering", "uploading", "upload_queue"}
FROZEN = BUSY | {"uploaded", "unknown"}
VISUAL = ("model", "seed", "bible", "resolution", "ratio", "match_frame", "reference")
TEXT = (
    "title",
    "description",
    "idea",
    "bible",
    "text_model",
    "model",
    "resolution",
    "ratio",
    "privacy",
    "audience",
    "voice_id",
)
SCENE_TEXT = ("title", "prompt", "narration")
CATALOG = services.models()


def uid():
    return uuid.uuid4().hex


def defaults():
    cfg = services.settings()
    return {
        "model": services.DEFAULT_VIDEO,
        "text_model": cfg.get("OPENROUTER_MODEL") or services.DEFAULT_MODEL,
        "ratio": "9:16",
        "resolution": "768p",
        "duration": 7,
        "count": 4,
        "voice": False,
        "voice_id": services.voice_name(cfg.get("ELEVENLABS_VOICE_ID")),
        "seed": secrets.randbelow(2147483647),
        "match_frame": False,
        "reference": False,
        "idea": "",
        "bible": "",
        "title": "",
        "description": "",
        "privacy": "private",
        "audience": "default",
        "publish_at": None,
        "scenes": [],
    }


def connection():
    return sqlite3.connect(DATA / "studio.sqlite3", timeout=10)


def character_text(value):
    """Keep structured character notes editable and usable in the video prompt."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return json.dumps(value, ensure_ascii=False, indent=2)


def read_project(body):
    project = json.loads(body)
    project["bible"] = character_text(project.get("bible"))
    project["voice_id"] = services.voice_name(project.get("voice_id"))
    return project


def projects():
    with closing(connection()) as db:
        return [
            read_project(row[0])
            for row in db.execute("SELECT body FROM projects ORDER BY updated DESC")
        ]


def get(pid):
    with closing(connection()) as db:
        row = db.execute("SELECT body FROM projects WHERE id=?", (pid,)).fetchone()
    if not row:
        raise ValueError("ไม่พบโปรเจกต์")
    return read_project(row[0])


def save(p):
    p["updated"] = time.time()
    p["revision"] = p.get("revision", 0) + 1
    with closing(connection()) as db, db:
        db.execute(
            "INSERT OR REPLACE INTO projects VALUES(?,?,?)",
            (p["id"], p["updated"], json.dumps(p)),
        )
    return p


def checksum(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lookup_upload(path):
    digest = checksum(path)
    legacy = services.LEGACY / ".youtube_uploads.sqlite3"
    if legacy.is_file():
        with closing(sqlite3.connect(legacy.as_uri() + "?mode=ro", uri=True)) as db:
            row = db.execute(
                "SELECT video_id FROM uploads WHERE digest=?", (digest,)
            ).fetchone()
            if row:
                return row[0]
    return next(
        (
            p["youtube"]
            for p in projects()
            if p.get("digest") == digest and p.get("youtube")
        ),
        None,
    )


def initialize():
    with closing(connection()) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,updated REAL,body TEXT)"
        )
    for p in projects():
        if p["state"] == "rendering":
            save(dict(p, state="queued"))
        elif p["state"] == "uploading":
            save(
                dict(
                    p,
                    state="unknown",
                    note="การส่งขาดช่วง ตรวจสอบใน YouTube Studio ก่อนส่งใหม่",
                )
            )
    for root in [services.BASE.parent, services.LEGACY]:
        source = root / "series_studio_data/episodes.json"
        if not source.is_file():
            continue
        for ep in json.loads(source.read_text(encoding="utf8")):
            if any(p["id"] == ep["uid"] for p in projects()):
                continue
            cfg = ep["settings"]
            p = defaults()
            p.update(
                id=ep["uid"],
                state="draft",
                title=f"{ep['series']} · EP {ep['number']}",
                idea=ep["idea"],
                bible=character_text(ep.get("bible")),
                model=cfg["model"],
                ratio=cfg.get("aspect_ratio") or "",
                resolution=cfg.get("resolution") or "",
                duration=cfg["duration"],
                count=len(ep["scenes"]),
                text_model=ep.get("think_model") or p["text_model"],
                created=time.time(),
            )
            for s in ep["scenes"]:
                scene = {
                    "id": s["id"],
                    "title": s["title"],
                    "duration": s["duration"],
                    "prompt": s["prompt"],
                    "narration": "",
                }
                if s.get("file") and Path(s["file"]).is_file():
                    scene.update(file=s["file"], thumb=s.get("anchor_frame"))
                p["scenes"].append(scene)
            if ep.get("final") and Path(ep["final"]).is_file():
                p["final"] = ep["final"]
                uploaded = lookup_upload(p["final"])
                p.update(
                    state="uploaded" if uploaded else "ready",
                    youtube=uploaded,
                    privacy="unknown" if uploaded else "private",
                )
            save(p)


def clean(data, key, max_size=12000):
    value = data.get(key, "")
    if key == "bible":
        return character_text(value)
    if not isinstance(value, str):
        raise TypeError(f"ข้อมูล {key} ต้องเป็นข้อความ")
    if len(value) > max_size:
        raise ValueError(f"ข้อมูล {key} ยาวเกิน {max_size:,} ตัวอักษร")
    return value.strip()


def check_options(data):
    model = CATALOG["video"].get(data["model"])
    if not model or not data["text_model"]:
        raise ValueError("เลือกโมเดลให้ครบ")
    for field in ("ratio", "resolution", "duration"):
        if model[field] and data[field] not in model[field]:
            raise ValueError("โมเดลไม่รองรับค่า " + field)
    if (
        not 1 <= data["count"] <= 30
        or not 1 <= data["duration"] <= 120
        or not 0 <= data["seed"] <= 2147483647
    ):
        raise ValueError("จำนวนซีน ระยะเวลา หรือ seed ไม่ถูกต้อง")
    if not data["idea"]:
        raise ValueError("กรอกไอเดียก่อนสร้างพรอมป์ต์")
    if data["privacy"] not in {"private", "unlisted", "public", "scheduled"} or data[
        "audience"
    ] not in {"default", "yes", "no"}:
        raise ValueError("ตรวจสอบตัวเลือกการเผยแพร่")
    if data["privacy"] == "scheduled":
        if not data["publish_at"] or data["publish_at"] <= time.time():
            raise ValueError("เลือกวันและเวลาในอนาคต")
    else:
        data["publish_at"] = None
    if not model["first"]:
        data["match_frame"] = False
    if not model["reference"] or data["match_frame"]:
        data["reference"] = False
    return model


def update(p, data, planning=False):
    new = p.copy()
    for key in TEXT:
        if key in data:
            new[key] = clean(data, key)
    for key in ("duration", "count", "seed"):
        if key in data:
            new[key] = int(data[key])
    for key in ("voice", "match_frame", "reference"):
        if key in data:
            new[key] = data[key] is True
    new["publish_at"] = int(data["publish_at"]) if data.get("publish_at") else None
    model = check_options(new)
    if planning:
        return new
    if (
        not new["title"]
        or len(new["title"]) > 100
        or len(new["description"].encode()) > 5000
        or any(x in new["title"] + new["description"] for x in "<>")
    ):
        raise ValueError("ชื่อ 1–100 ตัวอักษร คำอธิบายไม่เกิน 5,000 ไบต์ ห้ามใช้ < หรือ >")
    invalidate = any(p.get(k, False) != new.get(k, False) for k in VISUAL)
    old = {s["id"]: s for s in p["scenes"]}
    new["scenes"] = []
    raw = data.get("scenes", [])
    if not isinstance(raw, list) or not 1 <= len(raw) <= 30:
        raise ValueError("ต้องมี 1–30 ซีน")
    dirty = (
        invalidate
        or new["voice"] != p["voice"]
        or (new["voice"] and p["voice_id"] != new["voice_id"])
    )
    for item in raw:
        before = old.get(item.get("id"), {})
        s = before.copy()
        s["id"] = before.get("id") or uid()
        for key in SCENE_TEXT:
            s[key] = clean(item, key)
        s["duration"] = int(item["duration"])
        if (
            not s["prompt"]
            or not 1 <= s["duration"] <= 120
            or (model["duration"] and s["duration"] not in model["duration"])
        ):
            raise ValueError("ตรวจสอบพรอมป์ต์และความยาวแต่ละซีน")
        if (
            invalidate
            or any(s[k] != before.get(k) for k in ("duration", "prompt"))
            or item.get("regenerate")
        ):
            for key in ("file", "thumb", "poll", "request_id", "dub", "dub_id"):
                s.pop(key, None)
            if s["prompt"] != before.get("prompt") and s["narration"] == before.get(
                "narration"
            ):
                s["narration"] = ""
            dirty = True
        if (
            s["narration"] != before.get("narration")
            or new["voice_id"] != p["voice_id"]
        ):
            s.pop("dub", None)
            s.pop("dub_id", None)
            dirty |= new["voice"]
        new["scenes"].append(s)
    ids = [s["id"] for s in new["scenes"]]
    if len(set(ids)) != len(ids):
        raise ValueError("ซีนซ้ำ")
    new["count"] = len(ids)
    if dirty or ids != list(old):
        new.pop("final", None)
    new.update(state="ready" if new.get("final") else "draft", note="")
    return new


def plan(data):
    p = update(defaults(), data, planning=True)
    result = services.plan(p)
    p["bible"] = character_text(result.get("bible", result.get("character_bible")))
    for key in ("title", "description"):
        p[key] = clean(result, key)
    p["title"] = p["title"][:100]
    p.update(id=uid(), created=time.time(), state="draft")
    for s in result["scenes"]:
        if not clean(s, "prompt"):
            raise ValueError("โมเดลส่งพรอมป์ต์ไม่ครบ")
        p["scenes"].append(
            dict(
                id=uid(), duration=p["duration"], **{k: clean(s, k) for k in SCENE_TEXT}
            )
        )
    with LOCK:
        return save(p)


def action(pid, data):
    with LOCK:
        p = get(pid)
        act = data["action"]
        if act == "copy":
            for field in ("youtube", "digest", "stop_upload", "auto_upload", "note"):
                p.pop(field, None)
            return save(
                dict(
                    p,
                    id=uid(),
                    created=time.time(),
                    privacy="private",
                    publish_at=None,
                    state="ready" if p.get("final") else "draft",
                )
            )
        if act == "cancel" and p["state"] == "uploading":
            return save(dict(p, stop_upload=True, note="กำลังหยุดเมื่อส่งส่วนปัจจุบันเสร็จ"))
        if act == "cancel" and p["state"] not in ("uploaded", "unknown"):
            if p["privacy"] == "scheduled":
                p.update(privacy="private", publish_at=None)
            return save(
                dict(
                    p,
                    state="cancelled",
                    auto_upload=False,
                    note="ยกเลิกการส่งแล้ว เก็บซีนที่สร้างเสร็จไว้",
                )
            )
        if p["state"] in FROZEN or p["revision"] != data.get("revision"):
            raise ValueError("สถานะงานเปลี่ยนแล้ว กรุณาเปิดโปรเจกต์อีกครั้ง")
        if act not in {"save", "generate", "generate_upload", "publish"}:
            raise ValueError("คำสั่งไม่ถูกต้อง")
        p = update(p, data)
        p["auto_upload"] = act == "generate_upload"
        if p["auto_upload"] and p["privacy"] == "scheduled":
            raise ValueError("เลือกการมองเห็นก่อนอัปโหลดทันที หรือลงคิวสร้างตามกำหนดเดิม")
        if act in {"generate", "generate_upload"}:
            if p["voice"] and not services.settings().get("OPENROUTER_API_KEY"):
                raise ValueError("เพิ่ม OpenRouter API key ในการตั้งค่าก่อนเปิดเสียงพากย์")
            media.ff_tools()
            p.update(state="queued", queued=time.time(), note="รอคิวสร้างวิดีโอ")
        elif act == "publish":
            if not p.get("final"):
                raise ValueError("สร้างหรือรวมซีนที่แก้ไขก่อนส่ง")
            p.update(
                state="scheduled" if p["privacy"] == "scheduled" else "upload_queue",
                queued=time.time(),
            )
        needs_channel = act in {"publish", "generate_upload"} or (
            act == "generate" and p["privacy"] == "scheduled"
        )
        if needs_channel and not services.TOKEN.is_file():
            raise ValueError("เชื่อมต่อช่อง YouTube ก่อนตั้งเวลาหรือส่งคลิป")
        return save(p)


class Cancelled(Exception):
    pass


def checkpoint(p, note):
    with LOCK:
        current = get(p["id"])
        if current["state"] != p["state"]:
            raise Cancelled()
        if current.get("stop_upload"):
            save(
                dict(
                    p,
                    state="cancelled",
                    privacy="private",
                    publish_at=None,
                    note="หยุดอัปโหลดแล้ว",
                )
            )
            raise Cancelled()
        p["note"] = note
        save(p)


def render(p):
    model = CATALOG["video"][p["model"]]
    folder = DATA / p["id"]
    folder.mkdir(exist_ok=True)
    client = services.api()
    paths = []
    previous = None
    for index, s in enumerate(p["scenes"], 1):
        label = f"ซีน {index}/{len(p['scenes'])}"
        checkpoint(p, label)
        if not s.get("file"):
            if not s.get("poll"):
                s.setdefault("request_id", uid())
                anchor = p["scenes"][0].get("thumb") if index > 1 else None
                body = services.payload(p, s, model, previous, anchor)
                checkpoint(p, "เริ่มสร้าง " + label)
                receipt = client.call(
                    "/api/v1/videos", body, {"Idempotency-Key": s["request_id"]}
                )
                s["poll"] = receipt["polling_url"]
                checkpoint(p, "กำลังสร้าง " + label)
            for attempt in range(720):
                if get(p["id"])["state"] != "rendering":
                    raise Cancelled()
                status = client.call(s["poll"], video=True)
                state = status["status"]
                if state in ("failed", "expired", "cancelled", "canceled"):
                    s.pop("poll", None)
                    s.pop("request_id", None)
                    raise ValueError(label + " · OpenRouter " + state)
                if state == "completed":
                    source = folder / (s["request_id"] + ".mp4")
                    client.download(status["unsigned_urls"][0], source)
                    media.probe(source)
                    s.update(
                        file=str(source),
                        thumb=media.extract_frame(
                            source, source.with_suffix(".jpg"), False
                        ),
                    )
                    s.pop("poll", None)
                    checkpoint(p, label + " เสร็จแล้ว")
                    break
                time.sleep(5)
            else:
                raise ValueError("หมดเวลารอ OpenRouter กด Generate เพื่อติดตามต่อ")
        previous = s["file"]
        if p["voice"] and not s.get("dub"):
            checkpoint(p, "เขียนบทพากย์ " + label)
            if not s["narration"]:
                s["narration"] = services.narrate(p, s)
            s.setdefault("dub_id", uid())
            target = folder / (s["dub_id"] + ".mp4")
            checkpoint(p, "ElevenLabs · " + label)
            services.voiceover(previous, target, s["narration"], p["voice_id"])
            s["dub"] = str(target)
            checkpoint(p, "พากย์แล้ว " + label)
        paths.append(s["dub"] if p["voice"] else previous)
    if not p.get("final"):
        p["final"] = media.combine_videos(
            paths, folder / (uid() + ".mp4"), lambda note: checkpoint(p, note)
        )
    with LOCK:
        checkpoint(p, "")
        scheduled = p["privacy"] == "scheduled"
        if scheduled and p["publish_at"] <= time.time():
            return save(dict(p, state="ready", note="เลยเวลาที่ตั้งไว้ กรุณาเลือกเวลาใหม่"))
        if not scheduled and p.get("auto_upload"):
            return save(
                dict(p, state="upload_queue", auto_upload=False, queued=time.time())
            )
        return save(dict(p, state="scheduled" if scheduled else "ready"))


def publish(p):
    prior = lookup_upload(p["final"])
    if prior:
        raise ValueError("ไฟล์เดียวกันเคยอัปโหลดแล้ว โปรดตรวจสอบใน YouTube Studio")
    p["digest"] = checksum(p["final"])
    checkpoint(p, "กำลังส่งวิดีโอไปยัง YouTube")
    video_id, privacy = services.upload(p, lambda text: checkpoint(p, text))
    with LOCK:
        save(dict(p, state="uploaded", note="", youtube=video_id, privacy=privacy))


def work_once(kind):
    now = time.time()
    with LOCK:
        if kind == "render":
            queue = [p for p in projects() if p["state"] == "queued"]
        else:
            queue = [
                p
                for p in projects()
                if p["state"] == "upload_queue"
                or (p["state"] == "scheduled" and p["publish_at"] <= now)
            ]
        if not queue:
            return False
        p = min(queue, key=lambda row: row["queued"])
        if p["state"] == "scheduled" and now - p["publish_at"] > 300:
            save(dict(p, state="ready", note="พลาดเวลาที่ตั้งไว้ กรุณาตั้งเวลาอีกครั้ง"))
            return True
        p["state"] = "rendering" if kind == "render" else "uploading"
        save(p)
    try:
        if kind == "render":
            render(p)
        else:
            publish(p)
    except Cancelled:
        pass
    except Exception as error:  # noqa: BLE001 - record failures and keep processing other jobs
        with LOCK:
            if get(p["id"])["state"] == p["state"]:
                uncertain = kind == "upload" and not isinstance(
                    error, (ValueError, services.HttpError)
                )
                note = services.message(error)
                if uncertain:
                    note += " · ตรวจสอบใน YouTube Studio ก่อนส่งซ้ำ"
                save(dict(p, state="unknown" if uncertain else "error", note=note))
    return True


def worker(kind):
    while True:
        if not work_once(kind):
            time.sleep(1)

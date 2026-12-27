"""Provider adapters. Credentials and media paths stay on the local server."""

import json
import os
import re
import threading
from pathlib import Path

import requests
from dotenv import dotenv_values
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

import media

BASE = Path(__file__).resolve().parent
LEGACY = BASE.parent / "apikey2"
DATA = Path(os.getenv("STUDIO_DATA", BASE / "studio_data")).resolve()
DATA.mkdir(parents=True, exist_ok=True)
TOKEN = DATA / "youtube.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube." + name for name in ("upload", "readonly")
]
DEFAULT_MODEL = "google/gemini-2.5-flash-lite"
DEFAULT_VIDEO = "heygen/heygen-video-1"
DEFAULT_VOICE = "george"
SPEECH_MODEL = "elevenlabs/eleven-v3"
# Published voice names from /api/v1/audio/speech/models/elevenlabs/eleven-v3.
VOICES = {
    name.lower(): name
    for name in [
        "Adam",
        "Alice",
        "Bella",
        "Bill",
        "Brian",
        "Callum",
        "Charlie",
        "Chris",
        "Daniel",
        "Eric",
        "George",
        "Harry",
        "Jessica",
        "Laura",
        "Liam",
        "Lily",
        "Matilda",
        "River",
        "Roger",
        "Sarah",
        "Will",
    ]
}
auth_lock = threading.Lock()


def voice_name(value):
    if not value or value == "JBFqnCBsd6RMkjVDRZzb":
        return DEFAULT_VOICE
    # Legacy projects can contain case-sensitive custom voice IDs.
    return value.lower() if value.lower() in VOICES else value


def settings():
    values = {}
    for path in [BASE.parent / ".env", LEGACY / ".env", BASE / ".env"]:
        if path.exists():
            values.update(dotenv_values(path, interpolate=False))
    return {**values, **os.environ}


def youtube_dir():
    return LEGACY if list(LEGACY.glob("client_secret*.json")) else BASE


def api():
    cfg = settings()
    return media.API(
        cfg.get("OPENROUTER_API_KEY"),
        cfg.get("OPENROUTER_API_ORIGIN", "https://openrouter.ai").rstrip("/"),
    )


def models(refresh=False):
    cache = DATA / "models.json"
    source = next(
        (
            p
            for p in [
                cache,
                LEGACY / "series_studio_data/models.json",
                BASE.parent / "series_studio_data/models.json",
            ]
            if p.is_file()
        ),
        None,
    )
    if refresh:
        client = api()
        records = {
            "video": client.call("/api/v1/videos/models")["data"],
            "text": client.call("/api/v1/models?output_modalities=text")["data"],
        }
        tmp = cache.with_suffix(".tmp")
        tmp.write_text(json.dumps(records), encoding="utf8")
        tmp.replace(cache)
    elif source:
        records = json.loads(source.read_text(encoding="utf8"))
    else:
        records = {
            "text": [{"id": DEFAULT_MODEL}],
            "video": [
                {
                    "id": DEFAULT_VIDEO,
                    "seed": True,
                    "supported_durations": list(range(5, 31)),
                    "supported_resolutions": ["480p", "768p", "1080p", "2K"],
                    "supported_aspect_ratios": ["9:16", "16:9", "1:1"],
                    "supported_frame_images": ["first_frame"],
                }
            ],
        }
    videos = {}
    for m in records["video"]:
        if not media.text_video(m):
            continue
        params = media.params(m)
        videos[m["id"]] = {
            "duration": [
                x for x in media.support(m, "duration", "supported_durations") if x > 0
            ],
            "ratio": media.support(m, "aspect_ratio", "supported_aspect_ratios"),
            "resolution": media.support(m, "resolution", "supported_resolutions"),
            "first": "first_frame" in (m.get("supported_frame_images") or []),
            "reference": any(
                x == "image" or isinstance(x, dict) and x.get("type") == "image"
                for x in m.get("input_modalities") or []
            ),
            "seed": bool(m.get("seed") or "seed" in params),
            "audio": "generate_audio" in params,
            "prices": m.get("pricing_skus") or {},
        }
    return {"video": videos, "text": sorted(m["id"] for m in records["text"])}


def chat(model, instructions, data):
    result = api().call(
        "/api/v1/chat/completions",
        {
            "model": model,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": 16000,
        },
    )
    try:
        return json.loads(result["choices"][0]["message"]["content"])
    except (KeyError, IndexError, TypeError, ValueError):
        raise ValueError(
            "โมเดลตอบกลับไม่ครบ ลองสร้างพรอมป์ต์ใหม่หรือเปลี่ยนโมเดลข้อความ"
        ) from None


def plan(options):
    count = options["count"]
    seconds = options["duration"]
    instructions = f"""Direct a short, coherent visual story, exactly {count} shots of {seconds} seconds each,
    aspect ratio {options["ratio"]}. Return one JSON object with title (specific YouTube title under 90 characters),
    description (two relevant sentences), bible (one concise plain text string in English describing
    recurring character appearance and art direction, up to 1500 characters),
    scenes (array of objects with title, prompt, narration). Use the idea's language for title, description, scene titles and narration.
    Every field except scenes must be a string, including all fields inside each scene. Use an empty string for absent details.
    Each prompt must be in English. Describe an independent composition, camera, action and setting.
    Repeat the exact face, age, hair, clothing and visual style for recurring characters.
    Use only ambient effects. No dialogue, music, logos or captions. Narration is a separate concise voiceover
    derived from that scene's visual prompt, short enough to speak naturally within {seconds} seconds."""
    result = chat(options["text_model"], instructions, options["idea"])
    if (
        not isinstance(result, dict)
        or not isinstance(result.get("scenes"), list)
        or len(result["scenes"]) != count
    ):
        raise ValueError("จำนวนซีนที่ได้รับไม่ตรงกับที่ขอ ลองสร้างอีกครั้ง")
    return result


def narrate(p, scene):
    response = chat(
        p["text_model"],
        "Write a natural spoken line based on this visual prompt in the language of the idea. Fit within the supplied seconds. Return JSON with a single narration string.",
        {"idea": p["idea"], "prompt": scene["prompt"], "seconds": scene["duration"]},
    )
    line = response.get("narration")
    if not isinstance(line, str) or not line.strip():
        raise ValueError("ไม่พบบทพากย์ กรุณาใส่บทในซีน")
    return line.strip()


def payload(p, scene, model, previous, anchor=None):
    prompt = scene["prompt"] + "\nCharacter continuity: " + p["bible"]
    prompt += "\nKeep the same face, proportions, hair and clothing. Ambient sound only. No music or voices."
    body = {"model": p["model"], "prompt": prompt, "duration": scene["duration"]}
    if model["ratio"]:
        body["aspect_ratio"] = p["ratio"]
    if model["resolution"]:
        body["resolution"] = p["resolution"]
    if model["seed"]:
        body["seed"] = p["seed"]
    if model["audio"]:
        body["generate_audio"] = True
    if previous and p["match_frame"] and model["first"]:
        frame = Path(previous).with_suffix(".last.jpg")
        if not frame.exists():
            # Imported source directories may be read-only.
            frame = DATA / (Path(previous).stem + ".last.jpg")
            if not frame.exists():
                media.extract_frame(previous, frame, last=True)
        body["frame_images"] = [
            {
                "type": "image_url",
                "frame_type": "first_frame",
                "image_url": {"url": media.image_data(frame)},
            }
        ]
    elif anchor and p.get("reference") and model["reference"]:
        body["prompt"] += (
            "\nUse the reference only for character identity. Compose a new shot."
        )
        body["input_references"] = [
            {"type": "image_url", "image_url": {"url": media.image_data(anchor)}}
        ]
    return body


def voiceover(source, target, text, voice_id):
    if not re.fullmatch(r"[\w-]{1,100}", voice_id):
        raise ValueError("กรุณาเลือกชื่อผู้พากย์")
    audio = target.with_suffix(".mp3")
    if not audio.is_file():
        if not text.strip() or len(text) > 5000:
            raise ValueError("บทพากย์ต่อซีนต้องมี 1–5,000 ตัวอักษร")
        payload = {
            "model": SPEECH_MODEL,
            "input": text,
            "voice": voice_name(voice_id),
            "response_format": "mp3",
        }
        with api().request(
            "/api/v1/audio/speech", payload, {"Accept": "audio/mpeg"}
        ) as response:
            content_type = response.headers.get("Content-Type", "").split(";")[0]
            if content_type not in {
                "audio/mpeg",
                "audio/mp3",
                "application/octet-stream",
            }:
                raise ValueError("OpenRouter ไม่ได้ส่งไฟล์เสียง MP3")
            content = response.read()
        if not content:
            raise ValueError("ไฟล์เสียงจาก OpenRouter ว่างเปล่า")
        temp = audio.with_suffix(".part")
        temp.write_bytes(content)
        temp.replace(audio)
    ff, probe = media.ff_tools()
    _, _, duration, has_audio = media.probe(source)
    spoken = float(
        media.run_process(
            [
                probe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                audio,
            ]
        )
    )
    rate = max(1, spoken / duration)
    if rate > 1.45:
        raise ValueError("บทพากย์ยาวเกินซีน กรุณาย่อบทพากย์")
    filters = f"[1:a]atempo={rate:.6f},apad[voice]"
    output = "[voice]"
    if has_audio:
        filters += (
            ";[0:a]volume=0.18,apad[bed];[bed][voice]amix=inputs=2,volume=1.65[mix]"
        )
        output = "[mix]"
    temp = target.with_suffix(".tmp.mp4")
    media.run_process(
        [
            ff,
            "-y",
            "-v",
            "error",
            "-i",
            source,
            "-i",
            audio,
            "-filter_complex",
            filters,
            "-map",
            "0:v:0",
            "-map",
            output,
            "-t",
            duration,
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-strict",
            "experimental",
            "-ar",
            48000,
            temp,
        ]
    )
    temp.replace(target)


def youtube_key():
    path = youtube_dir() / "youtube-apikey.txt"
    return settings().get("YOUTUBE_API_KEY") or (
        path.read_text(encoding="utf-8-sig").strip() if path.is_file() else ""
    )


def credentials(connect=False):
    with auth_lock:
        if not connect:
            if not TOKEN.is_file():
                raise ValueError("เชื่อมต่อช่อง YouTube ก่อนอัปโหลด")
            cred = Credentials.from_authorized_user_file(TOKEN)
            if not cred.valid:
                cred.refresh(Request())
        else:
            paths = list(youtube_dir().glob("client_secret*.json"))
            if len(paths) != 1:
                raise ValueError("ต้องมี client_secret*.json หนึ่งไฟล์ในโฟลเดอร์บัญชี")
            flow = InstalledAppFlow.from_client_secrets_file(
                str(paths[0]), SCOPES, autogenerate_code_verifier=True
            )
            cred = flow.run_local_server(
                host="127.0.0.1",
                port=0,
                prompt="select_account consent",
                timeout_seconds=240,
                authorization_prompt_message=None,
            )
            if (
                not cred.refresh_token
                or not cred.has_scopes(SCOPES)
                or (
                    cred.granted_scopes
                    and not set(SCOPES).issubset(cred.granted_scopes)
                )
            ):
                raise ValueError("กรุณาให้สิทธิ์อ่านและอัปโหลดวิดีโอทั้งสองสิทธิ์")
        tmp = TOKEN.with_suffix(".tmp")
        tmp.write_text(cred.to_json(), encoding="utf8")
        tmp.replace(TOKEN)
        return cred


def channel_page(page):
    key = youtube_key()
    headers = {}
    if key:
        headers["X-Goog-Api-Key"] = key
    own = TOKEN.is_file()
    if own:
        headers["Authorization"] = "Bearer " + credentials().token
    channel_id = settings().get("YOUTUBE_CHANNEL_ID", "").strip()
    if not own and not (key and channel_id):
        raise ValueError("เชื่อมต่อ YouTube หรือระบุ Channel ID และ API key เพื่อดูข้อมูลสาธารณะ")

    def fetch(endpoint, **params):
        r = requests.get(
            "https://youtube.googleapis.com/youtube/v3/" + endpoint,
            headers=headers,
            params=params,
            timeout=25,
            allow_redirects=False,
        )
        if r.status_code != 200:
            raise ValueError(f"YouTube HTTP {r.status_code} ตรวจสอบคีย์และสิทธิ์ของช่อง")
        return r.json()

    selector = {"mine": "true"} if own else {"id": channel_id}
    channels = fetch("channels", part="contentDetails,snippet,statistics", **selector)[
        "items"
    ]
    if not channels:
        raise ValueError("ไม่พบช่อง YouTube")
    channel = channels[0]
    uploads = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    listing = fetch(
        "playlistItems",
        part="contentDetails",
        playlistId=uploads,
        maxResults=50,
        pageToken=page or None,
    )
    ids = [item["contentDetails"]["videoId"] for item in listing["items"]]
    items = []
    if ids:
        for v in fetch("videos", part="snippet,status,statistics", id=",".join(ids))[
            "items"
        ]:
            snippet = v["snippet"]
            status = v["status"]
            items.append(
                {
                    "id": v["id"],
                    "title": snippet["title"],
                    "privacy": status["privacyStatus"],
                    "date": status.get("publishAt", snippet["publishedAt"]),
                    "scheduled": bool(status.get("publishAt")),
                    "status": status["uploadStatus"],
                    "views": v.get("statistics", {}).get("viewCount", 0),
                    "image": snippet.get("thumbnails", {})
                    .get("medium", {})
                    .get("url", ""),
                }
            )
    return {
        "channel": channel["snippet"]["title"],
        "stats": channel["statistics"],
        "own": own,
        "videos": items,
        "next": listing.get("nextPageToken"),
    }


def upload(p, progress):
    # Resumable upload, adapted from upload_auto.py.
    cred = credentials()
    snippet = {"title": p["title"], "description": p["description"]}
    status = {
        "privacyStatus": "public" if p["privacy"] == "scheduled" else p["privacy"]
    }
    if p["audience"] != "default":
        status["selfDeclaredMadeForKids"] = p["audience"] == "yes"
    media_file = MediaFileUpload(
        p["final"], mimetype="video/mp4", chunksize=2 * 1024 * 1024, resumable=True
    )
    try:
        with build("youtube", "v3", credentials=cred, cache_discovery=False) as client:
            request = client.videos().insert(
                part="snippet,status",
                body={"snippet": snippet, "status": status},
                media_body=media_file,
                notifySubscribers=False,
            )
            response = None
            progress("เริ่มอัปโหลด")
            while response is None:
                info, response = request.next_chunk(num_retries=4)
                if info:
                    progress(f"กำลังอัปโหลด {info.progress():.0%}")
            return response["id"], response.get("status", {}).get(
                "privacyStatus", status["privacyStatus"]
            )
    finally:
        media_file.stream().close()


def message(error):
    if isinstance(error, HttpError):
        return f"YouTube HTTP {error.resp.status} ตรวจสอบสิทธิ์และโควตาใน Google Cloud"
    if isinstance(error, media.APIError):
        return f"OpenRouter {error.code or ''} {str(error)[:240]}"
    if isinstance(error, TypeError) and str(error).startswith("ข้อมูล "):
        return str(error)
    if isinstance(error, (ValueError, RuntimeError)) and not isinstance(
        error, requests.RequestException
    ):
        return str(error)[:300]
    return f"ดำเนินการไม่สำเร็จ ({type(error).__name__}) ตรวจสอบการเชื่อมต่อและสิทธิ์"

"""Media tools and OpenRouter client adapted from OpenRouter Series Studio."""

import base64
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = Path(__file__).resolve().parent
ORIGINS = {
    "https://openrouter.ai",
    "https://us.openrouter.ai",
    "https://eu.openrouter.ai",
}


def num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) and x >= 0 else None
    except (TypeError, ValueError):
        return None


class APIError(Exception):
    def __init__(self, msg, code=None):
        super().__init__(msg)
        self.code = code


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class API:
    def __init__(self, key, origin):
        self.key, self.origin = key, origin
        self.opener = build_opener(NoRedirect())

    def request(self, endpoint, payload=None, headers=None, video=False):
        if not self.key:
            raise APIError("ไม่พบ API Key กรุณาเลือกไฟล์ .env")
        url = self.origin + endpoint if endpoint.startswith("/") else endpoint
        p, o = urlsplit(url), urlsplit(self.origin)
        if (
            self.origin not in ORIGINS
            or (p.scheme, p.netloc) != (o.scheme, o.netloc)
            or not p.path.startswith("/api/v1/")
        ):
            raise APIError("ปฏิเสธ URL ที่ไม่ใช่ OpenRouter")
        if video and not p.path.startswith("/api/v1/videos/"):
            raise APIError("URL ของ video job ไม่ถูกต้อง")
        h = {
            "Authorization": "Bearer " + self.key,
            "Content-Type": "application/json",
            "X-Title": "YouTube Automation Studio",
        }
        h.update(headers or {})
        req = Request(
            url,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers=h,
        )
        try:
            return self.opener.open(req, timeout=150 if video else 90)
        except HTTPError as exc:
            try:
                e = json.loads(exc.read(12000)).get("error", {})
                msg = e.get("message", str(e)) if isinstance(e, dict) else str(e)
            except (ValueError, AttributeError, OSError):
                msg = str(exc.reason)
            raise APIError(
                f"HTTP {exc.code}: " + msg.replace(self.key, "[REDACTED]")[:1000],
                exc.code,
            ) from None
        except (URLError, OSError, TimeoutError) as exc:
            raise APIError(str(exc).replace(self.key, "[REDACTED]")[:500]) from None

    def call(self, endpoint, payload=None, headers=None, video=False):
        with self.request(endpoint, payload, headers, video) as r:
            return json.load(r)

    def download(self, url, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        try:
            with (
                self.request(
                    url,
                    headers={"Accept": "video/*, application/octet-stream"},
                    video=True,
                ) as response,
                part.open("wb") as f,
            ):
                if "json" in response.headers.get("Content-Type", ""):
                    raise APIError("API ไม่ได้ส่งไฟล์วิดีโอ")
                for chunk in iter(lambda: response.read(1024 * 1024), b""):
                    f.write(chunk)
            if part.stat().st_size < 32:
                raise APIError("ไฟล์วิดีโอไม่สมบูรณ์")
            os.replace(part, path)
        finally:
            if part.exists():
                part.unlink()


def params(m):
    return next(
        (
            v.get("supported_parameters") or {}
            for v in m.get("output_modalities") or []
            if isinstance(v, dict) and v.get("type") == "video"
        ),
        {},
    )


def support(m, field, flat):
    v = m.get(flat) or (params(m).get(field) or {}).get("values", [])
    return v if isinstance(v, list) else []


def text_video(m):
    if any(x != "text" for x in m.get("required_input_modalities") or []):
        return False
    inputs = m.get("input_modalities") or []
    if inputs and not any(
        v == "text" or (isinstance(v, dict) and v.get("type") == "text") for v in inputs
    ):
        return False
    return not m.get("supported_tasks") or "generate" in m["supported_tasks"]


def ff_tools():
    def locate(name):
        explicit = os.getenv(name.upper() + "_PATH")
        p = (
            Path(explicit)
            if explicit
            else BASE / (name + (".exe" if sys.platform == "win32" else ""))
        )
        return str(p.resolve()) if p.is_file() else shutil.which(name)

    ff, fp = locate("ffmpeg"), locate("ffprobe")
    if not ff or not fp:
        raise RuntimeError(
            "ต้องติดตั้ง FFmpeg และ FFprobe ใน PATH หรือวาง ffmpeg.exe / ffprobe.exe ข้างโปรแกรม"
        )
    return ff, fp


def run_process(args, cwd=None):
    p = subprocess.run(
        [str(x) for x in args],
        capture_output=True,
        check=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        cwd=cwd,
    )
    if p.returncode:
        raise RuntimeError("FFmpeg: " + p.stderr.decode(errors="replace")[-1300:])
    return p.stdout


def probe(path):
    _, ffprobe = ff_tools()
    obj = json.loads(
        run_process(
            [
                ffprobe,
                "-v",
                "error",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                path,
            ]
        )
    )
    video = next(
        (s for s in obj.get("streams", []) if s.get("codec_type") == "video"), None
    )
    if not video:
        raise RuntimeError("ไฟล์ไม่มีภาพวิดีโอ: " + str(path))
    duration = num(video.get("duration")) or num(obj.get("format", {}).get("duration"))
    if not duration:
        raise RuntimeError("อ่านระยะเวลาวิดีโอไม่ได้: " + str(path))
    return (
        int(video["width"]),
        int(video["height"]),
        duration,
        any(s.get("codec_type") == "audio" for s in obj["streams"]),
    )


def extract_frame(video, target, last=True):
    ff, _ = ff_tools()
    w, h, d, _ = probe(video)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Use a frame just before the end (or the midpoint as a fallback).
    max_dimension = 960
    scale = min(1, max_dimension / max(w, h))
    outw = max(2, int(w * scale) // 2 * 2)
    outh = max(2, int(h * scale) // 2 * 2)
    for pos in [max(0, d - 0.15), d / 2, 0] if last else [d / 2, 0]:
        try:
            target.unlink(missing_ok=True)
            run_process(
                [
                    ff,
                    "-y",
                    "-loglevel",
                    "error",
                    "-ss",
                    str(pos),
                    "-i",
                    video,
                    "-frames:v",
                    "1",
                    "-vf",
                    f"scale={outw}:{outh}",
                    "-q:v",
                    "3",
                    target,
                ]
            )
            if target.is_file() and target.stat().st_size > 100:
                return str(target)
        except RuntimeError:
            pass
    raise RuntimeError("ไม่สามารถดึงภาพอ้างอิงจากวิดีโอได้")


def combine_videos(paths, target, on_step=lambda _: None):
    """Normalize image dimensions, FPS, codecs and audio before ordered concat."""
    ff, _ = ff_tools()
    if not paths or any(not Path(p).is_file() for p in paths):
        raise RuntimeError("ไม่พบไฟล์ซีนครบทุกซีน")
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    w, h, _, _ = probe(paths[0])
    w = w // 2 * 2
    h = h // 2 * 2
    with tempfile.TemporaryDirectory(prefix="combine_", dir=target.parent) as tmp:
        td = Path(tmp)
        entries = []
        for i, path in enumerate(paths):
            on_step(f"กำลังปรับรูปแบบซีน {i + 1}/{len(paths)}")
            sw, sh, d, audio = probe(path)
            scale = min(w / sw, h / sh)
            nw = max(2, int(sw * scale) // 2 * 2)
            nh = max(2, int(sh * scale) // 2 * 2)
            vf = f"scale={nw}:{nh},pad={w}:{h}:{(w - nw) // 2}:{(h - nh) // 2}:black,setsar=1,fps=30"
            name = f"clip_{i:04d}.mp4"
            out = td / name
            cmd = [ff, "-y", "-loglevel", "error", "-i", path]
            if not audio:
                cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            cmd += [
                "-map",
                "0:v:0",
                "-map",
                "0:a:0" if audio else "1:a:0",
                "-vf",
                vf,
                "-t",
                f"{d:.6f}",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-strict",
                "experimental",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-b:a",
                "160k",
            ]
            if audio:
                cmd += ["-af", "apad"]
            cmd += [out]
            run_process(cmd)
            entries.append("file '" + name + "'")
        listing = td / "concat.txt"
        listing.write_text("\n".join(entries) + "\n", encoding="ascii")
        final = td / "result.mp4"
        on_step("กำลังรวมวิดีโอทุกซีนตามลำดับ")
        run_process(
            [
                ff,
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-i",
                "concat.txt",
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                final,
            ],
            cwd=td,
        )
        _, _, d, _ = probe(final)
        if d <= 0:
            raise RuntimeError("ไฟล์รวมไม่มีความยาว")
        os.replace(final, target)
    return str(target)


def image_data(path):
    path = Path(path)
    mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }.get(path.suffix.lower())
    if not mime:
        raise RuntimeError("ภาพอ้างอิงต้องเป็น JPG, PNG หรือ WEBP")
    if path.stat().st_size > 8 * 1024 * 1024:
        raise RuntimeError("ภาพอ้างอิงเกิน 8 MB กรุณาลดขนาดก่อน")
    return (
        "data:"
        + mime
        + ";base64,"
        + base64.b64encode(path.read_bytes()).decode("ascii")
    )

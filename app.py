"""YouTube Automation Studio. Flask application for a trusted network."""

import os
import re
import socket
import threading
from pathlib import Path

from dotenv import set_key
from flask import Flask, abort, jsonify, render_template, request, send_file

import providers
import studio


def network_addresses():
    try:
        entries = socket.getaddrinfo(
            socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM
        )
    except socket.gaierror:
        return []
    return sorted({entry[4][0] for entry in entries})


addresses = network_addresses()
app = Flask(__name__)
app.config.update(
    TRUSTED_HOSTS=["127.0.0.1", "localhost", *addresses], MAX_CONTENT_LENGTH=1_000_000
)
auth = {"pending": False, "error": ""}


@app.before_request
def protect_local_service():
    if request.method == "POST" and (
        not request.is_json or request.headers.get("X-Studio") != "1"
    ):
        abort(403)


@app.errorhandler(Exception)
def failure(error):
    from werkzeug.exceptions import HTTPException

    if isinstance(error, HTTPException):
        return jsonify(error=error.name), error.code
    return jsonify(error=providers.message(error)), 400


@app.get("/")
def index():
    return render_template("index.html")


def view(p):
    data = {k: v for k, v in p.items() if k not in {"scenes", "final", "digest"}}

    def url(field, scene):
        path = scene.get(field)
        if not path:
            return ""
        return f"/media/{p['id']}/{scene['id']}/{field}?v={Path(path).stem}"

    data["final"] = url("final", p)
    data["scenes"] = []
    for s in p["scenes"]:
        item = {k: s[k] for k in ("id", "title", "duration", "prompt", "narration")}
        item.update(
            thumb=url("thumb", s),
            file=url("dub" if p["voice"] and s.get("dub") else "file", s),
        )
        data["scenes"].append(item)
    return data


@app.get("/media/<pid>/<sid>/<field>")
def stream(pid, sid, field):
    p = studio.get(pid)
    if field == "final":
        path = p.get("final")
    elif field in ("file", "thumb", "dub"):
        path = next((s.get(field) for s in p["scenes"] if s["id"] == sid), None)
    else:
        abort(404)
    if (
        not path
        or not Path(path).is_file()
        or Path(path).suffix.lower() not in {".jpg", ".mp4", ".png", ".webp"}
    ):
        abort(404)
    return send_file(path, conditional=True)


@app.get("/api/state")
def state():
    cfg = providers.settings()
    return jsonify(
        projects=[view(p) for p in studio.projects()],
        connected=providers.TOKEN.is_file(),
        auth=auth,
        openrouter=bool(cfg.get("OPENROUTER_API_KEY")),
        api_key=bool(providers.youtube_key()),
        channel_id=cfg.get("YOUTUBE_CHANNEL_ID", ""),
    )


@app.route("/api/options", methods=["GET", "POST"])
def options():
    if request.method == "POST":
        studio.CATALOG = providers.models(refresh=True)
    return jsonify(
        defaults=studio.defaults(), models=studio.CATALOG, voices=providers.VOICES
    )


@app.post("/api/settings")
def settings():
    with studio.LOCK:
        for key in (
            "OPENROUTER_API_KEY",
            "YOUTUBE_CHANNEL_ID",
            "YOUTUBE_API_KEY",
            "ELEVENLABS_VOICE_ID",
            "OPENROUTER_MODEL",
        ):
            value = studio.clean(request.json, key, 300)
            if value:
                if not re.fullmatch(r"[\w./:@+-]+", value):
                    raise ValueError("ตรวจสอบค่า " + key)
                set_key(providers.BASE / ".env", key, value)
    return jsonify(ok=True)


@app.post("/api/plan")
def plan():
    return jsonify(view(studio.plan(request.json)))


@app.post("/api/project/<pid>")
def project(pid):
    with studio.LOCK:
        if auth["pending"] and request.json.get("action") in (
            "publish",
            "generate",
            "generate_upload",
        ):
            raise ValueError("รอการเลือกช่อง YouTube ให้เสร็จก่อนเข้าคิว")
        return jsonify(view(studio.action(pid, request.json)))


@app.post("/api/connect")
def connect():
    def authorize():
        try:
            providers.credentials(connect=True)
        except Exception as error:  # noqa: BLE001 - pass thread failures to the browser
            auth["error"] = providers.message(error)
        finally:
            auth["pending"] = False

    with studio.LOCK:
        if auth["pending"]:
            raise ValueError("กำลังรอ Google")
        if any(
            p["state"] in {"scheduled", "upload_queue", "uploading"}
            or (
                p["state"] in studio.BUSY
                and (p["privacy"] == "scheduled" or p.get("auto_upload"))
            )
            for p in studio.projects()
        ):
            raise ValueError("ยกเลิกคิวเผยแพร่ก่อนเปลี่ยนช่อง")
        auth.update(pending=True, error="")
        threading.Thread(target=authorize, daemon=True).start()
    return jsonify(ok=True)


@app.get("/api/channel")
def channel():
    return jsonify(providers.channel_page(request.args.get("page")))


if __name__ == "__main__":
    port = int(os.getenv("STUDIO_PORT", "5077"))
    # Bind before starting workers so a second launch cannot process the same queue.
    from waitress import create_server

    server = create_server(app, host="0.0.0.0", port=port, threads=8)
    studio.initialize()
    for kind in ("render", "upload"):
        threading.Thread(target=studio.worker, args=(kind,), daemon=True).start()
    for address in ["127.0.0.1", *addresses]:
        print(f"YouTube Automation Studio  http://{address}:{port}", flush=True)
    server.run()

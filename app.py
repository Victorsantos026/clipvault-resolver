import os
from urllib.parse import urlparse
from flask import Flask, jsonify, request
import yt_dlp

app = Flask(__name__)

ALLOWED_HOSTS = (
    "tiktok.com",
    "vm.tiktok.com",
    "vt.tiktok.com",
    "instagram.com",
    "www.instagram.com",
)


def _is_supported_url(raw_url: str) -> bool:
    try:
        parsed = urlparse(raw_url.strip())
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    return any(host == h or host.endswith(f".{h}") for h in ALLOWED_HOSTS)


@app.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.post("/resolve")
def resolve():
    payload = request.get_json(silent=True) or {}
    url = str(payload.get("url", "")).strip()

    if not _is_supported_url(url):
        return jsonify({"error": "URL do TikTok ou Instagram inválida."}), 400

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "format": "best[ext=mp4]/best",
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:
        return jsonify({"error": f"Falha ao resolver mídia: {exc}"}), 502

    download_url = info.get("url")
    if not download_url and isinstance(info.get("entries"), list) and info["entries"]:
        download_url = info["entries"][0].get("url")

    if not download_url:
        return jsonify({"error": "Não foi possível obter downloadUrl."}), 404

    return jsonify(
        {
            "downloadUrl": download_url,
            "title": info.get("title"),
            "ext": info.get("ext", "mp4"),
        }
    ), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
import json
from pathlib import Path
import yt_dlp

def get_video_urls(url: str) -> list[str]:
    ydl_opts = {
        "extract_flat": True,
        "quiet": True,
        "ignoreerrors": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    if "entries" in info:
        return [
            f"https://www.youtube.com/watch?v={entry['id']}"
            for entry in info["entries"]
            if entry and entry.get("id")
        ]
    return [url]

def download_audio(url: str, output_dir: str = "data") -> dict:
    out_path = Path(output_dir)
    out_path.mkdir(exist_ok=True)

    ydl_opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "outtmpl": str(out_path / "%(id)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "64",
            }
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

    video_id = info["id"]
    metadata = {
        "video_id": video_id,
        "title": info.get("title", "Unknown Title"),
        "audio_path": str(out_path / f"{video_id}.mp3"),
    }

    (out_path / f"{video_id}_info.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    return metadata
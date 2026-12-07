import json
from pathlib import Path
from downloader import get_video_urls, download_audio
from transcriber import transcribe_audio
from chunker import create_time_chunks
from vector_db import upsert_chunks
from rag import ask_question
import static_ffmpeg
static_ffmpeg.add_paths()

TRACKER_FILE = Path("data/processed.json")

def load_processed() -> set:
    if TRACKER_FILE.exists():
        return set(json.loads(TRACKER_FILE.read_text(encoding="utf-8")))
    return set()

def save_processed(processed: set):
    TRACKER_FILE.parent.mkdir(exist_ok=True)
    TRACKER_FILE.write_text(json.dumps(list(processed), indent=2), encoding="utf-8")

def ingest_playlist_or_video(url: str):
    video_urls = get_video_urls(url)
    processed = load_processed()
    print(f"\nTotal videos found: {len(video_urls)}")

    for idx, v_url in enumerate(video_urls, start=1):
        try:
            print(f"\n--- [{idx}/{len(video_urls)}] Processing: {v_url} ---")
            metadata = download_audio(v_url)
            vid = metadata["video_id"]

            if vid in processed:
                print(f"Skipping (already indexed): {metadata['title']}")
                continue

            print("Transcribing with Groq Whisper...")
            segments = transcribe_audio(metadata)

            print("Chunking into 75-second windows...")
            chunks = create_time_chunks(segments, metadata)

            print("Embedding & saving to Qdrant...")
            upsert_chunks(chunks)

            processed.add(vid)
            save_processed(processed)
            print(f"Done: {metadata['title']}")

        except Exception as e:
            print(f"Failed on {v_url}: {e} (moving to next video)")

if __name__ == "__main__":
    while True:
        choice = input("\n[1] Ingest Playlist/Video URL  [2] Ask Question  [q] Quit: ").strip().lower()
        if choice == "1":
            url = input("Paste YouTube Playlist or Video URL: ").strip()
            ingest_playlist_or_video(url)
        elif choice == "2":
            q = input("Your question: ").strip()
            res = ask_question(q)
            print("\nSummary:", res["summary"])
            for s in res["sources"]:
                print(f"- {s['title']} -> {s['url']}")
        elif choice == "q":
            break
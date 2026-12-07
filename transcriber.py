import json
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def transcribe_audio(metadata: dict, output_dir: str = "data") -> list[dict]:
    video_id = metadata["video_id"]
    transcript_file = Path(output_dir) / f"{video_id}_transcript.json"

    # Agar pehle se transcribed hai toh skip karega
    if transcript_file.exists():
        return json.loads(transcript_file.read_text(encoding="utf-8"))

    # Step 1: Pehle YouTube captions try karega (Free, Instant, No RAM/API load)
    try:
        ytt_api = YouTubeTranscriptApi()
        fetched = ytt_api.fetch(video_id, languages=["hi", "en"])
        segments = [
            {
                "start": int(snippet.start),
                "end": int(snippet.start + snippet.duration),
                "text": snippet.text.strip(),
            }
            for snippet in fetched
        ]
        print(f"Fetched YouTube captions ({len(segments)} segments) — 0 Groq limit used!")
    except Exception as e:
        # Step 2: Sirf captions na milne par Groq Whisper fallback chalega
        print(f"Captions not found ({e}). Falling back to Groq Whisper...")
        audio_path = Path(metadata["audio_path"])
        with open(audio_path, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=(audio_path.name, file.read()),
                model="whisper-large-v3-turbo",
                response_format="verbose_json",
                timestamp_granularities=["segment"],
            )
        segments = [
            {
                "start": int(seg["start"]),
                "end": int(seg["end"]),
                "text": seg["text"].strip(),
            }
            for seg in transcription.segments
        ]

    transcript_file.write_text(
        json.dumps(segments, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return segments
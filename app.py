import threading
import webbrowser
import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from main import ingest_playlist_or_video
from rag import ask_question
from vector_db import qdrant, COLLECTION_NAME, init_collection

app = FastAPI()

class IngestRequest(BaseModel):
    url: str

class QueryRequest(BaseModel):
    question: str

@app.get("/status")
def status():
    init_collection()
    count = qdrant.count(collection_name=COLLECTION_NAME).count
    return {"chunks_in_db": count}

@app.post("/ingest")
def ingest_endpoint(req: IngestRequest):
    ingest_playlist_or_video(req.url)
    count = qdrant.count(collection_name=COLLECTION_NAME).count
    return {"message": "Indexing complete!", "chunks_in_db": count}

@app.post("/ask")
def ask_endpoint(req: QueryRequest):
    return ask_question(req.question)

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>YT Playlist RAG</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 820px; margin: 30px auto; background: #111; color: #eee; padding: 0 20px; }
            .badge { display: inline-block; background: #1f2937; padding: 6px 12px; border-radius: 6px; font-size: 14px; margin-bottom: 20px; color: #34d399; }
            .box { display: flex; gap: 10px; margin-bottom: 20px; }
            input { flex: 1; padding: 12px; font-size: 15px; border-radius: 6px; border: 1px solid #444; background: #1e1e1e; color: #fff; }
            button { padding: 12px 20px; font-size: 15px; border: none; border-radius: 6px; background: #2563eb; color: #fff; cursor: pointer; }
            button:hover { background: #1d4ed8; }
            .btn-green { background: #059669; }
            .btn-green:hover { background: #047857; }
            .card { background: #1e1e1e; padding: 20px; border-radius: 8px; margin-bottom: 20px; line-height: 1.6; }
            iframe { width: 100%; height: 420px; border: none; border-radius: 8px; margin-top: 12px; }
            a { color: #60a5fa; }
        </style>
    </head>
    <body>
        <h2>YouTube Playlist RAG</h2>
        <div id="db-status" class="badge">Checking Qdrant DB...</div>

        <h4>1. Add YouTube Video or Playlist to Qdrant</h4>
        <div class="box">
            <input id="url" type="text" placeholder="Paste YouTube video or playlist link here..." />
            <button class="btn-green" onclick="ingest()">Index Video</button>
        </div>
        <div id="ingest-msg"></div>

        <h4>2. Ask Anything from Indexed Videos</h4>
        <div class="box">
            <input id="q" type="text" placeholder="e.g., What is embedding?" />
            <button onclick="ask()">Ask</button>
        </div>
        <div id="result"></div>

        <script>
            async function loadStatus() {
                const res = await fetch("/status");
                const data = await res.json();
                document.getElementById("db-status").innerText = `Qdrant DB: ${data.chunks_in_db} chunks stored`;
            }

            async function ingest() {
                const url = document.getElementById("url").value.trim();
                if (!url) return;
                const msg = document.getElementById("ingest-msg");
                msg.innerHTML = "<p>Downloading, transcribing & indexing... (terminal mein progress dikhegi, thoda wait karo)</p>";

                const res = await fetch("/ingest", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ url })
                });
                const data = await res.json();
                msg.innerHTML = `<p style="color:#34d399;">${data.message} Total chunks: ${data.chunks_in_db}</p>`;
                loadStatus();
            }

            async function ask() {
                const question = document.getElementById("q").value.trim();
                if (!question) return;
                const resultDiv = document.getElementById("result");
                resultDiv.innerHTML = "<p>Searching videos...</p>";

                const res = await fetch("/ask", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ question })
                });
                const data = await res.json();

                let html = `<div class="card"><strong>Summary:</strong><p>${data.summary}</p></div>`;
                if (data.found && data.sources.length > 0) {
                    const top = data.sources[0];
                    const mins = Math.floor(top.start_time / 60);
                    const secs = String(top.start_time % 60).padStart(2, "0");
                    html += `
                        <div class="card">
                            <strong>${top.title}</strong> — Jump to <b>${mins}:${secs}</b>
                            (<a href="${top.url}" target="_blank">Open on YouTube</a>)
                            <iframe src="https://www.youtube.com/embed/${top.video_id}?start=${top.start_time}" allowfullscreen></iframe>
                        </div>
                    `;
                }
                resultDiv.innerHTML = html;
            }

            document.getElementById("q").addEventListener("keypress", (e) => {
                if (e.key === "Enter") ask();
            });

            loadStatus();
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
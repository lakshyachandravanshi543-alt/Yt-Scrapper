import os
from dotenv import load_dotenv
from groq import Groq
from vector_db import search_chunks

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def ask_question(query: str) -> dict:
    hits = search_chunks(query, top_k=5)

    # Guardrail: refuse if nothing is relevant
    if not hits or hits[0]["score"] < 0.30:
        return {
            "found": False,
            "summary": "This topic was not covered in the indexed videos.",
            "sources": [],
        }

    context = "\n\n".join(
        f"[Video: {h['title']} | Start: {h['start_time']}s]\n{h['text']}"
        for h in hits
    )

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a concise study assistant. Using ONLY the provided YouTube transcript excerpts, "
                    "write a short, clear summary (3-5 lines) answering the user's question. "
                    "If the answer is not in the excerpts, reply ONLY with: NOT_COVERED"
                ),
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {query}",
            },
        ],
    )

    answer = response.choices[0].message.content.strip()
    if "NOT_COVERED" in answer:
        return {
            "found": False,
            "summary": "This topic was not covered in the indexed videos.",
            "sources": [],
        }

    # Return top 2 unique video timestamps so the UI can embed the best match
    sources = [
        {
            "video_id": h["video_id"],
            "title": h["title"],
            "start_time": h["start_time"],
            "url": h["url"],
        }
        for h in hits[:2]
    ]

    return {
        "found": True,
        "summary": answer,
        "sources": sources,
    }
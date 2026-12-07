import uuid
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

COLLECTION_NAME = "yt_rag"
embedder = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
qdrant = QdrantClient(path="./qdrant_db")

def init_collection():
    existing = [c.name for c in qdrant.get_collections().collections]
    if COLLECTION_NAME not in existing:
        qdrant.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=384, distance=Distance.COSINE),
        )

def upsert_chunks(chunks: list[dict]):
    init_collection()
    texts = [c["text"] for c in chunks]
    vectors = embedder.encode(texts, show_progress_bar=True).tolist()

    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vec,
            payload=chunk,
        )
        for vec, chunk in zip(vectors, chunks)
    ]

    qdrant.upsert(collection_name=COLLECTION_NAME, points=points)
    print(f"Indexed {len(points)} chunks into Qdrant.")

def search_chunks(query: str, top_k: int = 5) -> list[dict]:
    init_collection()
    query_vec = embedder.encode(query).tolist()
    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vec,
        limit=top_k,
    )
    return [
        {**hit.payload, "score": round(hit.score, 3)}
        for hit in results.points
    ]
def create_time_chunks(
    segments: list[dict],
    metadata: dict,
    window_sec: int = 75,
    overlap_sec: int = 10,
) -> list[dict]:
    chunks = []
    i = 0
    n = len(segments)

    while i < n:
        start_time = segments[i]["start"]
        texts = []
        j = i

        while j < n and (segments[j]["end"] - start_time) <= window_sec:
            texts.append(segments[j]["text"])
            j += 1

        # Guarantee progress if a single segment exceeds window_sec
        if j == i:
            texts.append(segments[j]["text"])
            j += 1

        chunks.append({
            "video_id": metadata["video_id"],
            "title": metadata["title"],
            "start_time": start_time,
            "url": f"https://youtu.be/{metadata['video_id']}?t={start_time}",
            "text": " ".join(texts),
        })

        if j >= n:
            break

        # Move i back slightly for overlap
        next_start = segments[j]["start"] - overlap_sec
        while i < j and segments[i]["start"] < next_start:
            i += 1

    return chunks

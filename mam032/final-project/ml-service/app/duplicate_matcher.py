import os
import re
import threading

import torch

from .embedding import encode

_INDEX_PATH = os.getenv("INDEX_PATH", "/data/index.pt")
_DUP_THRESHOLD = float(os.getenv("DUPLICATE_THRESHOLD", "0.55"))
_SIM_THRESHOLD = float(os.getenv("SIMILAR_THRESHOLD", "0.28"))

_lock = threading.Lock()

# Short queries like "light" or "wifi" have a low cosine score against a full
# sentence, which used to make single-word searches return nothing. Words this
# short are ignored, everything else is checked as a literal match and treated
# as a strong signal (hybrid lexical + vector search).
_STOPWORDS = {
    "the", "and", "for", "are", "was", "were", "with", "from", "this", "that",
    "not", "you", "our", "has", "have", "its", "his", "her", "any", "all",
    "but", "can", "cannot", "there", "here", "when", "what", "why", "how",
    "room", "please", "help",
}
_LEXICAL_SCORE = 0.60


# ticket_id -> {"emb": tensor, "text": str, "campus": str|None,
#               "apartment": str|None, "building_no": int|None}
_index: dict = {}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _norm(value):
    """Lower-case / trim so 'Chenggong' and 'chenggong' compare equal."""
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def _save():
    """Persist the index. Best effort: never break a request because of disk IO."""
    try:
        os.makedirs(os.path.dirname(_INDEX_PATH) or ".", exist_ok=True)
        torch.save(_index, _INDEX_PATH)
    except Exception as err:  # noqa: BLE001
        print("[index] save skipped:", err, flush=True)


def _load():
    global _index
    try:
        if os.path.exists(_INDEX_PATH):
            loaded = torch.load(_INDEX_PATH, map_location="cpu", weights_only=False)
            if isinstance(loaded, dict):
                _index = loaded
                print(f"[index] restored {len(_index)} tickets from disk", flush=True)
    except Exception as err:  # noqa: BLE001
        print("[index] restore skipped:", err, flush=True)


# --------------------------------------------------------------------------- #
# public API
# --------------------------------------------------------------------------- #
def add_ticket_to_index(text: str, campus, apartment, building_no, ticket_id: int):
    try:
        emb = encode(text).squeeze(0).cpu()
        with _lock:
            _index[int(ticket_id)] = {
                "emb": emb,
                "text": text,
                "campus": _norm(campus),
                "apartment": _norm(apartment),
                "building_no": building_no,
            }
            _save()
    except Exception as err:  # noqa: BLE001
        print("[index] add error:", err, flush=True)


def bulk_index(tickets):
    """Replace the whole index. Used to rebuild it from the database."""
    global _index
    if not tickets:
        with _lock:
            _index = {}
            _save()
        return 0

    texts = [t["text"] for t in tickets]
    try:
        embeddings = encode(texts).cpu()
    except Exception as err:  # noqa: BLE001
        print("[index] bulk encode error:", err, flush=True)
        return 0

    new_index = {}
    for item, emb in zip(tickets, embeddings):
        new_index[int(item["ticket_id"])] = {
            "emb": emb,
            "text": item["text"],
            "campus": _norm(item.get("campus")),
            "apartment": _norm(item.get("apartment")),
            "building_no": item.get("building_no"),
        }

    with _lock:
        _index = new_index
        _save()
    print(f"[index] bulk indexed {len(new_index)} tickets", flush=True)
    return len(new_index)


def _query_tokens(query: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", (query or "").lower())
    return [w for w in words if len(w) >= 3 and w not in _STOPWORDS]


def search_similar_tickets(query_text: str, threshold=None, top_k=None):
    """Global semantic search over every indexed ticket, no location filter."""
    threshold = _SIM_THRESHOLD if threshold is None else threshold
    try:
        with _lock:
            snapshot = list(_index.items())
        if not snapshot:
            return []

        query_emb = encode(query_text).squeeze(0)
        mat = torch.stack([entry["emb"] for _, entry in snapshot])
        scores = mat @ query_emb  # cosine similarity, both sides L2-normalised
        tokens = _query_tokens(query_text)

        results = []
        for (ticket_id, entry), score in zip(snapshot, scores.tolist()):
            score = float(score)
            text_lower = (entry.get("text") or "").lower()

            # Hybrid: an exact keyword hit counts as a strong match, so short
            # queries ("light", "wifi", "leak") behave as users expect.
            if tokens and all(token in text_lower for token in tokens):
                score = max(score, _LEXICAL_SCORE)

            if score >= threshold:
                results.append({
                    "ticket_id": ticket_id,
                    "similarity": round(score, 4),
                    "text": entry.get("text"),
                    "campus": entry.get("campus"),
                    "apartment": entry.get("apartment"),
                    "building_no": entry.get("building_no"),
                })

        results.sort(key=lambda item: item["similarity"], reverse=True)
        if top_k:
            results = results[:top_k]
        return results
    except Exception as err:  # noqa: BLE001
        print("[index] search error:", err, flush=True)
        return []


def find_duplicates(text: str, campus=None, apartment=None, building_no=None,
                    threshold=None):
    """Near-duplicate detection, scoped to the same campus when one is given."""
    threshold = _DUP_THRESHOLD if threshold is None else threshold
    try:
        with _lock:
            snapshot = list(_index.items())
        if not snapshot:
            return []

        target_campus = _norm(campus)
        query_emb = encode(text).squeeze(0)
        mat = torch.stack([entry["emb"] for _, entry in snapshot])
        scores = mat @ query_emb

        duplicates = []
        for (ticket_id, entry), score in zip(snapshot, scores.tolist()):
            # Only compare inside the same campus, when a campus is provided.
            if target_campus and entry.get("campus") != target_campus:
                continue
            if score >= threshold:
                duplicates.append({
                    "ticket_id": ticket_id,
                    "similarity": round(float(score), 4),
                    "campus": entry.get("campus"),
                    "apartment": entry.get("apartment"),
                    "building_no": entry.get("building_no"),
                    "text": entry.get("text"),
                })

        duplicates.sort(key=lambda item: item["similarity"], reverse=True)
        return duplicates
    except Exception as err:  # noqa: BLE001
        print("[index] duplicate search error:", err, flush=True)
        return []


def get_indexed_ids():
    with _lock:
        return sorted(_index.keys())


def index_size() -> int:
    return len(_index)


_load()

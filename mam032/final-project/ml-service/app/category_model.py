import re

from .embedding import encode

CATEGORY_LIST = [
    {"main": "Electrical", "sub": "socket", "priority": "high"},
    {"main": "Electrical", "sub": "light", "priority": "medium"},
    {"main": "Network", "sub": "wifi", "priority": "medium"},
    {"main": "Plumbing", "sub": "water leak", "priority": "urgent"},
    {"main": "Furniture", "sub": "desk/chair damage", "priority": "low"},
    {"main": "Sanitation", "sub": "trash/cleaning", "priority": "low"},
    {"main": "Building", "sub": "wall/window damage", "priority": "medium"},
    {"main": "Classroom Equipment", "sub": "projector/mic", "priority": "medium"},
]

# Extra phrases help a small model separate similar topics.
CATEGORY_HINTS = {
    ("Electrical", "socket"): "power socket plug broken spark no electricity short circuit",
    ("Electrical", "light"): "lamp light bulb dark flickering tube not working",
    ("Network", "wifi"): "wifi internet slow disconnected cable router network down",
    ("Plumbing", "water leak"): "water leaking pipe tap shower toilet blocked drain flood",
    ("Furniture", "desk/chair damage"): "desk chair bed door locker broken damaged",
    ("Sanitation", "trash/cleaning"): "garbage trash dirty rubbish smell cleaning",
    ("Building", "wall/window damage"): "wall crack window glass ceiling roof hole",
    ("Classroom Equipment", "projector/mic"): "projector screen microphone speaker classroom computer",
}

URGENT_WORDS = [
    "leak", "leaking", "flood", "flooding", "fire", "smoke", "burning", "gas",
    "short circuit", "spark", "electric shock", "no water", "burst", "collapse",
    "danger", "dangerous", "emergency",
    # added after the evaluation run: hazards that were being under-rated
    "fell", "falling", "extinguisher", "live wire", "exposed", "torn",
    "burnt", "exploded",
]
HIGH_WORDS = [
    "no power", "no electricity", "power cut", "blackout", "broken", "not working",
    "cannot open", "stuck", "blocked", "smell", "unsafe",
]

_PRIORITY_ORDER = {"low": 0, "medium": 1, "high": 2, "urgent": 3}

_ref_embeddings = None


def _build_reference_embeddings():
    global _ref_embeddings
    if _ref_embeddings is None:
        texts = []
        for item in CATEGORY_LIST:
            hint = CATEGORY_HINTS.get((item["main"], item["sub"]), "")
            texts.append(f"{item['main']} {item['sub']} {hint}".strip())
        _ref_embeddings = encode(texts)
    return _ref_embeddings


def _make_summary(text: str, limit: int = 120) -> str:
    """Cheap extractive summary: first clean sentence, hard capped."""
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    if not clean:
        return ""
    if len(clean) <= limit:
        return clean
    first = re.split(r"(?<=[.!?])\s", clean)[0]
    if len(first) > limit:
        first = first[:limit].rsplit(" ", 1)[0] + "..."
    return first


def _escalate_priority(base: str, text: str) -> str:
    low = text.lower()
    level = base if base in _PRIORITY_ORDER else "medium"

    if any(w in low for w in URGENT_WORDS):
        if _PRIORITY_ORDER[level] < _PRIORITY_ORDER["urgent"]:
            level = "urgent"
    elif any(w in low for w in HIGH_WORDS):
        if _PRIORITY_ORDER[level] < _PRIORITY_ORDER["high"]:
            level = "high"
    return level


def predict_category(text: str):
    text = (text or "").strip()
    if not text:
        return {
            "main_category": "Uncategorized",
            "sub_category": "-",
            "suggested_priority": "medium",
            "summary": "",
            "confidence": 0.0,
        }

    query_emb = encode(text)
    if query_emb.dim() > 1:  # encode() of a single string returns (dim,)
        query_emb = query_emb.squeeze(0)
    ref = _build_reference_embeddings()

    # Both sides are L2-normalised, so a dot product equals the cosine similarity.
    # ref: (n_categories, dim), query_emb: (dim,) -> scores: (n_categories,)
    scores = ref @ query_emb
    best_index = int(scores.argmax())
    confidence = float(scores[best_index])
    best = CATEGORY_LIST[best_index]

    # Do not pretend to know a category when the text matches nothing.
    if confidence < 0.22:
        main, sub = "Other", "general"
    else:
        main, sub = best["main"], best["sub"]

    return {
        "main_category": main,
        "sub_category": sub,
        "suggested_priority": _escalate_priority(best["priority"], text),
        "summary": _make_summary(text),
        "confidence": round(confidence, 3),
    }

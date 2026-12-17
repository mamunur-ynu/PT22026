from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"

_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        print(f"[embedding] loading {MODEL_NAME} ...", flush=True)
        _model = SentenceTransformer(MODEL_NAME)
        print("[embedding] model loaded", flush=True)
    return _model


def encode(text_or_texts, normalize: bool = True):
    """Encode text (or a list of texts) into L2-normalised tensors."""
    return get_model().encode(
        text_or_texts,
        convert_to_tensor=True,
        normalize_embeddings=normalize,
    )

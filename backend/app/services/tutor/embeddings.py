"""Text -> vector, computed locally with fastembed (no API key, no network).

An embedding is a list of 384 numbers that captures the meaning of a text. Two
texts about the same thing get vectors that point in nearly the same direction,
which is what cosine similarity measures.

The model (BAAI/bge-small-en-v1.5) is downloaded into the Docker image at build
time, so retrieval keeps working when the laptop is offline.
"""

from functools import lru_cache

from fastembed import TextEmbedding

from app.config import get_settings


class Embedder:
    def __init__(self, model_name: str, cache_dir: str) -> None:
        self._model = TextEmbedding(model_name=model_name, cache_dir=cache_dir)

    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Embed lesson chunks (done once, when a lesson is loaded)."""
        return [vector.tolist() for vector in self._model.passage_embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        """Embed a student's question (done on every tutor request)."""
        return next(iter(self._model.query_embed(text))).tolist()


@lru_cache
def get_embedder() -> Embedder:
    """One shared model per process. Loading it takes a second or two."""
    settings = get_settings()
    return Embedder(settings.embedding_model, settings.embedding_cache_dir)

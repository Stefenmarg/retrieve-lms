from core.config import settings
from services.llm import OpenRouterProvider


def embed_all(
    chunks: list[str], batch_size: int = settings.embedding_batch_size
) -> list[list[float]]:
    provider = OpenRouterProvider()
    vectors = []
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        vectors.extend(provider.embed(batch))
    return vectors

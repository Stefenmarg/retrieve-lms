import logging

import httpx
from core.config import settings

logger = logging.getLogger(__name__)


class OpenRouterProvider:
    name = "openrouter"

    def __init__(self):
        self.timeout = settings.request_timeout_seconds

        # Whilst you can have both models in the same
        # platform, I think it is a better implementation to allow
        # for diffrent providers between embedding and llm models
        # since you could technically self-host an embedding model
        # in the docker-compose.yml with Ollama.
        self.llm_model = settings.llm_model
        self.llm_api_endpoint = settings.llm_api_endpoint
        self.llm_api_key = settings.llm_api_key

        self.embedding_model = settings.embedding_model
        self.embeddings_api_endpoint = settings.embedding_api_endpoint
        self.embeddings_api_key = settings.embedding_api_key

    def complete_json(self, system: str, user: str):
        resp = httpx.post(
            self.llm_api_endpoint,
            headers={
                "Authorization": f"Bearer {self.llm_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.llm_model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "response_format": {"type": "json_object"},
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"]

        # Return the JSON schema
        return text

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = httpx.post(
            self.embeddings_api_endpoint,
            headers={
                "Authorization": f"Bearer {self.embeddings_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.embedding_model,
                "input": texts,
                "encoding_format": "float",
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        data = resp.json()

        # Sort the output by index to guarantee order matches the input
        items = sorted(data["data"], key=lambda d: d["index"])
        return [item["embedding"] for item in items]

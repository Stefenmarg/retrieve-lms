from pathlib import Path

from pydantic import computed_field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Debug handles print statements in the code
    app_debug: bool = False
    app_demo: bool = False

    # JWT settings
    jwt_secret: str = ""

    @field_validator("jwt_secret")
    @classmethod
    def is_valid_secret(cls, value: str):
        if not value:
            raise ValueError("JWT Secret must be defined in the .env file")
        elif len(value) < 32:
            print("Please consider using a stronger secret for the JWT Secret")

        return value

    jwt_access_token_expiration_minutes: int = 15
    jwt_refresh_token_expiration_minutes: int = 60

    # Database settings
    db_user: str = "retrieve"
    db_password: str
    db_host: str
    db_port: int = 5432
    db_name: str = "retrieve_app"

    @property
    def database_url(self) -> str:
        return f"postgresql+psycopg2://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    # S3 / S3 compatible settings
    bucket_name: str = "retrieve-lms"
    bucket_region: str = "us-east-1"
    bucket_endpoint: str = "http://retrieve-lms-rustfs:9000"
    bucket_access_key: str
    bucket_secret_key: str

    # The directory the TEMP files get saved when they are queued for
    # ingestion (MUST be the same with the docker container contents)
    ingest_workdir: str = "/var/tmp/ingest"

    # Server upload limits
    max_file_upload: int = 50

    @property
    def max_file_upload_bytes(self) -> int:
        return self.max_file_upload * 1024 * 1024

    # Redis/cache
    redis_hostname: str = "retrieve-lms-redis"
    redis_password: str = ""
    redis_port: int = 6379

    redis_broker_db: int = 0
    redis_backend_db: int = 1

    @property
    def redis_broker_url(self) -> str:
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_hostname}:{self.redis_port}/{self.redis_broker_db}"

    @property
    def redis_backend_url(self) -> str:
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_hostname}:{self.redis_port}/{self.redis_backend_db}"

    # General LLM config
    enable_external_calls: bool = False
    request_timeout_seconds: int = 30

    # LLM config
    llm_model: str = "google/gemma-4-26b-a4b-it"
    llm_api_endpoint: str = "https://openrouter.ai/api/v1/chat/completions"
    llm_api_key: str = ""

    # Embedding config
    embedding_model: str = "perplexity/pplx-embed-v1-0.6b"
    embedding_api_endpoint: str = "https://openrouter.ai/api/v1/embeddings"
    embedding_api_key: str = ""
    embedding_batch_size: int = 48

    # RAG config - Embedding
    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 120
    rag_embedding_dimensions: int = 1024

    # RAG config - Retrieval
    max_context_chunks: int = 6
    min_similarity: float = 0.05

    model_config = {
        "env_file": Path(__file__).resolve().parents[2] / ".env",
        "case_sensitive": False,
        "extra": "ignore",
    }


settings = Settings()

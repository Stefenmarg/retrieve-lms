import hashlib
import logging

from celery.exceptions import SoftTimeLimitExceeded
from core.database import SessionLocal
from core.security import audit
from models.database import Course, File, IngestionStatus, KnowledgeChunk, User
from services.rag.chunk import chunk_document
from services.rag.embed import embed_all
from services.rag.extract import extract_content
from services.s3 import downloaded_tempfile
from tasks.app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    soft_time_limit=600,
    time_limit=660,
    rate_limit="15/m",
)
def ingest_document(self, file_id: int, course_id: int, user_id: int):
    logger.info(
        "Processing document %s (course=%s, user=%s)", file_id, course_id, user_id
    )
    db = SessionLocal()
    try:
        course = db.get(Course, course_id)
        if course is None or not course.is_active:
            return {"course": course_id, "skipped": "course not found"}

        user = db.get(User, user_id)
        if user is None or not user.is_active:
            return {"user": user_id, "skipped": "user not found"}

        file = db.get(File, file_id)
        if file is None:
            return {"file": file_id, "skipped": "file not found"}

        try:
            with downloaded_tempfile(file.s3_key) as path:
                text = extract_content(
                    content_type=file.content_type,
                    file_path=path,
                )
                chunks = chunk_document(text)
                embedding_vectors = embed_all(chunks)

                db.add_all(
                    KnowledgeChunk(
                        file_id=file.id,
                        course_id=course_id,
                        chunk_index=i,
                        content=chunk,
                        embedding_vector=vector,
                        content_hash=hashlib.sha256(
                            chunk.strip().encode("utf-8")
                        ).hexdigest(),
                    )
                    for i, (chunk, vector) in enumerate(
                        zip(chunks, embedding_vectors, strict=True)
                    )
                )

                file.ingestion_status = IngestionStatus.INGESTION_SUCCESS

                db.commit()
        except SoftTimeLimitExceeded:
            file.ingestion_status = IngestionStatus.INGESTION_FAIL
            db.commit()
            raise
        except Exception as exc:
            file.ingestion_status = IngestionStatus.INGESTION_FAIL
            db.commit()
            logger.exception("ingestion failed for file %s", file.id)
            raise self.retry(exc=exc)

        audit(
            db,
            actor_id=user_id,
            action="couse file ingestion finished",
            entity_type="file",
            entity_id=file_id,
            details={
                "course_id": course_id,
                "user_id": user_id,
                "file_id": file_id,
            },
        )

    finally:
        db.close()

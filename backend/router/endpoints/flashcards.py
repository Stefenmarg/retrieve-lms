import asyncio
import io
import logging
from typing import Annotated
from urllib.parse import quote

import magic
from botocore.exceptions import ClientError
from core.config import settings
from core.database import get_db
from core.exceptions import FeedbackError
from core.security import audit, require_role
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import StreamingResponse
from models.database import (
    File,
    Flashcard,
    GeneratedStatus,
    IngestionStatus,
    Member,
    MemberRole,
    User,
)
from schemas.api import Feedback, FileOut, Flashcards, GenerationRequest
from services.rag.rag import INGESTABLE_CONTENT_TYPES
from services.s3 import (
    compute_md5,
    create_key,
    delete_file,
    file_exists,
    stream_file,
    upload_file,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from tasks.ingest import ingest_document

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/flashcards")


@router.post("", response_model=Feedback, status_code=201)
@router.post("/{course_id}", response_model=Feedback, status_code=201)
def create_flashcard(
    course_id: int | None,
    payload: Flashcards,
    user: User = Depends(require_role("*")),
    db: Session = Depends(get_db),
):
    if course_id:
        is_member = (
            db.query(Member.id)
            .filter(
                Member.user_id == user.id,
                Member.course_id == course_id,
            )
            .first()
        )

        if is_member is None:
            raise FeedbackError("Insufficient permissions", status_code=403)

    flashcard_contents = payload.model_dump()

    flashcard_set = Flashcard(
        title=flashcard_contents["title"],
        user_id=user.id,
        course_id=course_id,
        cards=flashcard_contents["cards"],
    )
    try:
        db.add(flashcard_set)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise FeedbackError("There was an creating the flashcard", status_code=500)

    audit(
        db,
        actor_id=user.id,
        action="flashcard create",
        entity_type="flashcard",
        entity_id=flashcard_set.id,
        details={
            "course_id": course_id,
            "user_id": user.id,
            "title": flashcard_contents["title"],
            "cards": flashcard_contents["cards"],
        },
    )

    return {
        "status": "ok",
        "message": "Flashcard created successfully",
    }


@router.post("/{course_id}/generate", response_model=Feedback, status_code=201)
def generate_flashcard(
    course_id: int,
    payload: GenerationRequest,
    user: User = Depends(require_role("*")),
    db: Session = Depends(get_db),
):

    flashcard_contents = payload.model_dump()

    flashcard_request = Flashcard(
        user_id=user.id,
        course_id=course_id,
        title=payload.title,
        status=GeneratedStatus.LLM_PENDING,
        prompt=payload.prompt,
        file_ids=payload.file_ids,
    )

    import logging

    logger = logging.getLogger(__name__)

    try:
        db.add(flashcard_request)
        db.commit()
    except IntegrityError as e:
        db.rollback()
        logger.exception("INSERT failed: %s", e.orig)  # <-- this is what you need
        raise FeedbackError("Error generating flashcard", status_code=500)
    except SQLAlchemyError as e:
        db.rollback()
        logger.exception("INSERT failed: %s", e)
        raise FeedbackError("Error generating flashcard", status_code=500)
    audit(
        db,
        actor_id=user.id,
        action="flashcard generate",
        entity_type="flashcard",
        entity_id=flashcard_request.id,
        details={
            "course_id": course_id,
            "user_id": user.id,
            "title": payload.title,
            "prompt": payload.prompt,
            "file_ids": payload.file_ids,
        },
    )

    # Call generation with flashcard id
    print(flashcard_contents)

    return {
        "status": "ok",
        "message": "Flashcard queued up for generation successfully",
    }

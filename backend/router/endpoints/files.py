import asyncio
import io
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
from models.database import File, IngestionStatus, Member, MemberRole, User
from schemas.api import Feedback, FileOut
from services.rag.rag import INGESTABLE_CONTENT_TYPES
from services.s3 import (
    compute_md5,
    create_key,
    delete_file,
    file_exists,
    stream_file,
    upload_file,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from tasks.ingest import ingest_document

router = APIRouter(prefix="/course/files")


# Get the extension (if is valid) from a filename else None
def extension_from_filename(filename: str) -> str | None:
    if not filename:
        return None
    _, dot, ext = filename.rpartition(".")
    if not dot or not ext:
        return None
    if not ext.isalnum() or len(ext) > 10:
        return None
    return ext.lower()


@router.post("/{course_id}", response_model=Feedback, status_code=202)
def upload_course_file(
    course_id: int,
    file: UploadFile,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    # Check if it is the course's owner uploading the document
    is_teacher = (
        db.query(Member)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
            Member.user_role == MemberRole.TEACHER,
        )
        .first()
    )

    # if not, too bad
    if is_teacher is None:
        raise FeedbackError("Insufficient permissions", status_code=403)

    # Get the first 8KB of the files uploaded and get the
    # magic bytes (aka file signature) for the file detection
    file.file.seek(0)
    head = file.file.read(8192)
    file.file.seek(0)

    # Why upload an empty file? You can't even edit it!
    if not head:
        raise FeedbackError("The file uploaded is empty", status_code=400)

    # Get the true file type and the md5 hash
    file_type = magic.from_buffer(head, mime=True)
    md5_hash = compute_md5(file.file)

    # Get the file size
    file.file.seek(0, 2)
    size = file.file.tell()
    file.file.seek(0)

    # If it exceeds the allowed amount, reject upload
    if size > settings.max_file_upload_bytes:
        raise FeedbackError(
            f"The file uploaded exceeds the allowed upload file size "
            f"of {settings.max_file_upload} MB",
            status_code=400,
        )

    # Get the true extension based on MIME, the uploaded document's
    # original extension if it is valid else set .bin as a fallback
    ingestable = file_type in INGESTABLE_CONTENT_TYPES

    extension = (
        INGESTABLE_CONTENT_TYPES.get(file_type)
        or extension_from_filename(file.filename)
        or "bin"
    )

    # Generate the S3 for the storage location
    s3_key = create_key(course_id=course_id, md5_hash=md5_hash, extension=extension)

    # Check if the file exists in the bucket
    if file_exists(s3_key):
        raise FeedbackError(
            "This file is already uploaded in this course", status_code=409
        )

    # Uplaod the file
    upload_file(
        key=s3_key,
        file_obj=file.file,
        content_type=file_type,
        metadata={"course_id": str(course_id), "user_id": str(user.id)},
    )

    # Save in the database the file entry
    new_file = File(
        owner_id=user.id,
        course_id=course_id,
        filename=quote(file.filename),
        md5_hash=md5_hash,
        s3_key=s3_key,
        size=size,
        content_type=file_type,
        ingestion_status=(
            IngestionStatus.INGESTION_PENDING
            if ingestable
            else IngestionStatus.UNABLE_TO_INGEST
        ),  # Why ingest .exe, we dont even support it
    )

    # Save the file record
    try:
        db.add(new_file)
        db.commit()
        db.refresh(new_file)
    except IntegrityError:
        db.rollback()
        raise FeedbackError(
            "This file is already uploaded in this course", status_code=409
        )

    if ingestable:
        ingest_document.apply_async(
            args=[new_file.id, is_teacher.course_id, is_teacher.user_id]
        )

    message = "File uploaded successfully"
    if ingestable:
        message += ",  its in queue to be processed"

    audit(
        db,
        actor_id=is_teacher.id,
        action="couse file upload",
        entity_type="file",
        entity_id=new_file.id,
        details={
            "course_id": course_id,
            "user_id": is_teacher.user_id,
            "file_id": new_file.id,
            "file_md5": new_file.md5_hash,
            "file_s3_key": new_file.s3_key,
            "file_size": new_file.size,
            "file_content_type": new_file.content_type,
            "file_name": quote(new_file.filename),
            "file_ingestion_status": new_file.ingestion_status,
        },
    )

    return {
        "status": "ok",
        "message": message,
    }


@router.get("/{course_id}", response_model=list[FileOut], status_code=200)
async def list_course_files(
    course_id: int,
    user: User = Depends(require_role("*")),
    db: Session = Depends(get_db),
):
    # Check if the user is a member of the course
    is_member = (
        db.query(Member.id)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
        )
        .first()
    )

    # if not, too bad, no file list for you
    if is_member is None:
        raise FeedbackError("Insufficient permissions", status_code=403)

    return db.query(File).filter(File.course_id == course_id).all()


@router.delete("/{course_id}/{file_id}", response_model=Feedback, status_code=200)
async def delete_course_file(
    course_id: int,
    file_id: int,
    user: User = Depends(require_role("teacher")),
    db: Session = Depends(get_db),
):
    # Check if it is the course's owner deleting the document
    is_teacher = (
        db.query(Member)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
            Member.user_role == MemberRole.TEACHER,
        )
        .first()
    )

    # if not, too bad
    if is_teacher is None:
        raise FeedbackError("Insufficient permissions", status_code=403)

    # Since th Knowledge Chunks havce file_id cascade, they will be deleted
    # once the file gets deleted, thus we only need to touch the file and its record.
    file = (
        db.query(File)
        .filter(
            File.id == file_id,
            File.owner_id == is_teacher.user_id,
            File.course_id == course_id,
        )
        .first()
    )

    if file is None:
        raise FeedbackError("File does not exist", status_code=404)

    # Delete the file from the S3 storage
    delete_file(file.s3_key)

    # Write an audit about the deletion
    audit(
        db,
        actor_id=is_teacher.id,
        action="couse file delete",
        entity_type="file",
        entity_id=file.id,
        details={
            "course_id": course_id,
            "user_id": is_teacher.user_id,
            "file_id": file.id,
            "file_md5": file.md5_hash,
            "file_s3_key": file.s3_key,
            "file_name": file.filename,
            "file_ingestion_status": file.ingestion_status,
        },
    )

    # Delete file and cascade to chunks
    try:
        db.delete(file)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise FeedbackError("There was an error deleting this file", status_code=500)

    # Removed!
    return {
        "status": "ok",
        "message": "File deleted successfully",
    }


@router.get("/{course_id}/{file_id}", status_code=200)
def download_course_file(
    course_id: int,
    file_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("*")),
):

    # Check if the user is a member of the course
    is_member = (
        db.query(Member.id)
        .filter(
            Member.user_id == user.id,
            Member.course_id == course_id,
        )
        .first()
    )

    # if not, too bad, no file list for you
    if is_member is None:
        raise FeedbackError("Insufficient permissions", status_code=403)

    file = (
        db.query(File).filter(File.course_id == course_id, File.id == file_id).first()
    )

    if file is None:
        raise FeedbackError("File does not exist", status_code=404)

    try:
        chunks, meta = stream_file(file.s3_key)
    except ClientError as e:
        raise FeedbackError("Download of the file failed")

    return StreamingResponse(
        chunks,
        media_type=file.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{file.filename}",
            "Content-Length": str(file.size) if meta["content_length"] else "",
        },
    )

# https://fastapi.tiangolo.com/tutorial/request-files/
from typing import Annotated

from core.exceptions import FeedbackError
from fastapi import APIRouter, Depends, File, UploadFile
from schemas.api import Feedback

router = APIRouter(prefix="/files")


@router.post("/upload", response_model=Feedback, status_code=200)
def create_file(file: UploadFile):
    return {"status": "ok", "message": f"file_name: {file.filename}"}

from fastapi import Request
from fastapi.responses import JSONResponse
from schemas.api import Feedback


class FeedbackError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


async def feedback_error_handler(request: Request, exc: FeedbackError):
    return JSONResponse(
        status_code=exc.status_code,
        content=Feedback(status="error", message=exc.message).model_dump(),
    )
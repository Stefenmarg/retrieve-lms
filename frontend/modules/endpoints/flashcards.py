from typing import Literal

from modules.api import clear_session, make_api_call
from modules.uilib import COURSE_JOIN_TYPES, COURSE_LLM_TYPES


async def submit_created_flashcard(
    flashcards: dict,
    course_id: int | None = None,
):
    return await make_api_call("POST", f"/flashcards/{course_id}", flashcards)


async def submit_flashcard_generation(
    course_id: int, file_ids: list[int], title: str, prompt: str
):
    return await make_api_call(
        "POST",
        f"/flashcards/{course_id}/generate",
        {"title": title, "file_ids": file_ids, "prompt": prompt},
    )

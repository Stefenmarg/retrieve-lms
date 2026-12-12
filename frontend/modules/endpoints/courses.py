from typing import Literal

from modules.api import clear_session, make_api_call
from modules.uilib import COURSE_JOIN_TYPES, COURSE_LLM_TYPES
from nicegui import app


async def list_available():
    response = await make_api_call("GET", "/course/list/available")
    if response.status_code != 200:
        return None
    return response.json()


async def list_joined():
    response = await make_api_call("GET", "/course/list")
    if response.status_code != 200:
        return None
    return response.json()


async def get_course_info(course_id: int):
    return await make_api_call("GET", f"/course/info/{course_id}")


async def create_course(
    name: str, description: str, restriction_status: str, llm_enabled: str
):
    return await make_api_call(
        "POST",
        "/course/create",
        {
            "name": name,
            "description": description,
            "llm_enabled": llm_enabled is COURSE_LLM_TYPES[1],
            "restriction_status": restriction_status,
        },
    )


async def join_course_by_id(course_id: int, message: str):
    return await make_api_call(
        "POST",
        "/course/join",
        {
            "course_id": course_id,
            "message": message,
        },
    )


async def get_course_requests(course_id: int):
    return await make_api_call("GET", f"/course/requests/{course_id}")


async def send_request_action_by_id(
    course_id: int, user_id: int, action: Literal["approve", "reject"] = "approve"
):
    return await make_api_call(
        "POST", f"/course/requests/{course_id}/{user_id}/{action}"
    )


async def upload_course_file(course_id: int, file):
    return await make_api_call("POST", f"/course/files/{course_id}", files=file)


async def get_course_files(course_id: int):
    return await make_api_call("GET", f"/course/files/{course_id}")


async def delete_course_file(course_id: int, file_id: int):
    return await make_api_call("DELETE", f"/course/files/{course_id}/{file_id}")

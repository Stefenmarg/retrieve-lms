from modules.api import clear_session, make_api_call
from nicegui import app

from modules.data import COURSE_JOIN_TYPES, COURSE_LLM_TYPES

def list_available():
    response = make_api_call("GET", "/course/list/available")
    if response.status_code != 200:
        return None
    return response.json()


def list_joined():
    response = make_api_call("GET", "/course/list")
    if response.status_code != 200:
        return None
    return response.json()

def create_course(name: str, description: str, restriction_status: str, llm_enabled: str):
    response = make_api_call(
        "POST",
        "/course/create", 
        {
            "name": name,
            "description": description,
            "llm_enabled": llm_enabled is COURSE_LLM_TYPES[1],
            "restriction_status": restriction_status
        },
    )
    if response.status_code != 201:
        return None
    return response.json()


def join_course_by_id(course_id: int, message: str | None = None):
    response = make_api_call(
        "POST",
        "/course/join",
        {
            "course_id": course_id,
            "message": message if message else "No message was provided",
        },
    )

    if response.status_code != 201:
        return None
    
    return response.json()

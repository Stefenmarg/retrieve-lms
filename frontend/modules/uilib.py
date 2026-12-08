import re

import httpx
from modules.api import get_token_payload
from nicegui import ui

COURSE_CREATE_ALLOW = ["teacher", "admin"]
COURSE_JOIN_TYPES = ["closed", "request", "open"]
COURSE_LLM_TYPES = ["disabled", "enabled"]

SIGNUP_ROLES = ["student", "teacher"]
SIGNUP_ROLES_DEMO = ["student", "teacher", "admin"]

PAGINATION_SIZE = 7

COURSE_COLUMNS = [
    {"name": "name", "label": "Course name", "field": "name", "sortable": True},
    {
        "name": "description",
        "label": "Course description",
        "field": "description",
        "sortable": False,
    },
    {
        "name": "restriction_status",
        "label": "Join type",
        "field": "restriction_status",
        "sortable": False,
    },
]

REQUESTS_COLUMNS = [
    {"name": "id", "label": "User ID", "field": "id", "sortable": False},
    {"name": "full_name", "label": "Full Name", "field": "full_name", "sortable": True},
    {
        "name": "message",
        "label": "Request Message",
        "field": "message",
        "sortable": False,
    },
    {"name": "actions", "label": "Actions", "field": "actions", "align": "center"},
]


def announce(response: httpx.Response, notify_success: bool = True):
    try:
        data = response.json()
    except ValueError:
        data = {}

    is_error = data.get("status", "ok" if response.is_success else "error") == "error"
    message = data.get("message") or f"Unexpected error ({response.status_code})"

    if notify_success:
        ui.notify(message, color="negative" if is_error else None)


def course_nav(course_id: int, nav_slot):
    role = get_token_payload()["role"]

    links = [
        ("Course files", f"/course/{course_id}/files", ["*"]),
        ("Course quizzes", f"/course/{course_id}/quizzes", ["*"]),
        ("Course flashcards", f"/course/{course_id}/flashcards", ["*"]),
        ("Course requests", f"/course/{course_id}/requests", ["teacher", "admin"]),
    ]

    nav_slot.clear()
    with nav_slot:
        with ui.expansion("Course", icon="school", group="group", value=True).classes(
            "w-full"
        ):
            with ui.column().classes("gap-1"):
                for label, target, permission in links:
                    if "*" in permission or role in permission:
                        ui.link(label, target).classes("no-underline")

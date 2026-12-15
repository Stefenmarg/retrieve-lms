from modules.api import get_token_payload
from nicegui import ui


def course_nav(course_id: int, nav_slot):
    role = get_token_payload()["role"]

    links = [
        ("Course home", f"/course/{course_id}", ["*"]),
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

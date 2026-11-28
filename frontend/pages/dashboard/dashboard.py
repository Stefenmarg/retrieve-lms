from modules.api import get_token_payload
from modules.uilib import COURSE_CREATE_ALLOW
from modules.endpoints.courses import list_available, list_joined
from modules.security import needs_authentication
from modules.uilib import announce
from nicegui import ui
from pages.dashboard.available_courses import available_courses
from pages.dashboard.joined_courses import joined_courses
from pages.dashboard.managerial.create_course import create_course

course_columns = [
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


@needs_authentication("/dashboard")
def dashboard_page(drawer_slot, main_slot):
    ui.page_title("Retrieve - Dashboard")

    main_slot.clear()

    with main_slot:
        ui.label(f"Welcome, {get_token_payload()['full_name']}!").classes(
            "text-2xl font-large"
        )

        with ui.tabs().classes("w-full") as tabs:
            joined_tab = ui.tab("joined", label="Courses Joined", icon="auto_stories")
            available_tab = ui.tab("available", label="Available Courses", icon="book")
            if get_token_payload()["role"] in COURSE_CREATE_ALLOW:
                create_tab = ui.tab("create", label="Create Courses", icon="book")

        with ui.tab_panels(tabs, value="joined").classes("w-full") as panels:
            with ui.tab_panel("joined"):
                joined_courses(ui.column().classes("w-full"), course_columns)

            with ui.tab_panel("available"):
                available_container = ui.column().classes("w-full")

            if get_token_payload()["role"] in COURSE_CREATE_ALLOW:
                with ui.tab_panel("create"):
                    with ui.column().classes("w-full items-center"):
                        create_course()

        def on_tab_change(e):
            if e.value == "available":
                available_container.clear()
                available_courses(available_container, course_columns)

        panels.on_value_change(on_tab_change)

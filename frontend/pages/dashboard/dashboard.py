from modules.api import get_token_payload
from modules.endpoints.courses import list_available, list_joined
from modules.security import needs_authentication
from modules.uilib import COURSE_CREATE_ALLOW, announce
from nicegui import ui
from pages.dashboard.available_courses import available_courses
from pages.dashboard.joined_courses import joined_courses
from pages.dashboard.managerial.create_course import create_course


@needs_authentication("/dashboard")
async def dashboard_page(drawer_slot, main_slot):
    ui.page_title("Dashboard | Retrieve LMS")

    main_slot.clear()

    with main_slot:
        ui.label(f"Welcome, {get_token_payload()['full_name']}!").classes(
            "text-2xl font-large"
        )

        ui.separator()

        with ui.tabs().classes("w-full") as tabs:
            ui.tab("joined", label="Courses Joined", icon="auto_stories")
            ui.tab("available", label="Available Courses", icon="book")

            # Additional role-guarded tab
            if get_token_payload()["role"] in COURSE_CREATE_ALLOW:
                ui.tab("create", label="Create Courses", icon="book")

        with ui.tab_panels(tabs, value="joined").classes("w-full") as panels:
            with ui.tab_panel("joined"):
                await joined_courses(ui.column().classes("w-full"))

            with ui.tab_panel("available"):
                available_container = ui.column().classes("w-full")

            if get_token_payload()["role"] in COURSE_CREATE_ALLOW:
                with ui.tab_panel("create"):  # noqa: SIM117 Multiple withs complaints again
                    with ui.column().classes("w-full items-center"):
                        create_course()

        async def on_tab_change(e):
            if e.value == "available":
                available_container.clear()
                await available_courses(available_container)

        panels.on_value_change(on_tab_change)

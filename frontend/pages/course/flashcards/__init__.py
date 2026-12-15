from modules.api import get_token_payload
from modules.endpoints.courses import get_course_info
from modules.security import needs_authentication
from modules.uilib import announce, course_nav
from modules.uilib.columns import (
    FILE_COLUMNS,
    PAGINATION_SIZE,
    file_type_fields,
    status_fields,
    toggle_column,
)
from nicegui import ui
from pages.course.flashcards.create import create_flashcard
from pages.course.flashcards.generate import generate_flashcard


@needs_authentication("/dashboard")
async def course_flashcards_page(main_slot, nav_slot, course_id: int):
    response = await get_course_info(course_id)

    if not response.is_success:
        nav_slot.clear()
        announce(response)
        return

    course_info = response.json()

    user_flashcards = []
    user_selected_flashcard = {}

    ui.page_title(f"{course_info['name']} · Flashcards | Retrieve LMS")

    course_nav(course_id, nav_slot)

    main_slot.clear()

    with (
        ui.dialog() as dialog,
        ui.card().classes("w-full items-center justify-between"),
    ):
        with ui.tabs() as tabs:
            one = ui.tab("Create", icon="edit")
            two = ui.tab("Generate", icon="smart_toy")

        with ui.tab_panels(tabs, value=one):
            with ui.tab_panel(one).classes("w-full"):
                create_flashcard(dialog=dialog, course_id=course_id)

            with ui.tab_panel(two).classes("w-full"):
                if not course_info["llm_enabled"]:
                    ui.label("Unable to create flashcards here.")
                    ui.separator()
                    ui.label(
                        "This course does not have generative features enabled. You can go to your dashboard and create a custom set there."
                    )
                    ui.button("Close", on_click=dialog.close)
                else:
                    await generate_flashcard(dialog=dialog, course_id=course_id)

    with main_slot:  # noqa: SIM117 Multiple withs complaints, again; No, I won't flatten
        if user_selected_flashcard:
            with ui.card().classes("w-full items-center p-6 my-8"):
                ui.label("Flashcards about: Something Something Here")
                ui.separator()
                with ui.list().props("bordered"):
                    with ui.slide_item() as slide_item:
                        ui.item("What is the powerhouse of the cell?")
                        ui.separator()
                        ui.tooltip("I like this").classes("bg-green")
                        with slide_item.right(color="purple"):
                            ui.item("Right")

                ui.button("Reset", on_click=slide_item.reset)

        with ui.card().classes("w-full items-center p-6 my-8"):
            with ui.row().classes("w-full border"):
                ui.label("Your flashcards")
                ui.space()
                ui.button("Create a flashcard", on_click=dialog.open)
            ui.separator()
            columns = [
                {
                    "name": "name",
                    "label": "Name",
                    "field": "name",
                    "required": True,
                    "align": "left",
                },
                {"name": "age", "label": "Age", "field": "age", "sortable": True},
                {"name": "action", "label": "Action", "align": "center"},
            ]
            rows = [
                {"name": "Alice", "age": 18},
                {"name": "Bob", "age": 21},
                {"name": "Carol"},
            ]
            table = ui.table(columns=columns, rows=rows, row_key="name")

            with table.add_slot("body-cell-action"):
                with table.cell("action"):
                    ui.button("Notify").props("flat").on(
                        "click",
                        js_handler="() => emit(props.row.name)",
                        handler=lambda e: ui.notify(e.args),
                    )

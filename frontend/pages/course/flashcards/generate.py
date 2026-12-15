from modules.endpoints.courses import get_course_files
from modules.endpoints.flashcards import submit_flashcard_generation
from modules.uilib.columns import toggle_column
from modules.uilib.modifications import shorten
from modules.uilib.notice import announce
from nicegui import ui

FILE_COLUMNS = [
    {
        "name": "id",
        "label": "File ID",
        "field": "id",
        "sortable": False,
        "align": "left",
    },
    {
        "name": "filename",
        "label": "Filename",
        "field": "filename",
        "sortable": True,
        "align": "left",
    },
]


async def generate_flashcard(dialog, course_id):
    async def submit():
        selected_ids = [row["id"] for row in table.selected]

        if not title.value:
            ui.notify("You need a title", type="warning")
            return

        if not selected_ids:
            ui.notify("Select at least one file", type="warning")
            return

        if not prompt.value:
            ui.notify("Please insert a prompt", type="warning")
            return

        response = await submit_flashcard_generation(
            course_id=course_id,
            file_ids=selected_ids,
            title=title.value,
            prompt=prompt.value,
        )

        if response.is_success:
            ui.navigate.reload()
            dialog.close()

        announce(response)

    with ui.column().classes("w-full"):
        title = ui.input(placeholder="Your title").props("rounded outlined dense")

        prompt = (
            ui.textarea(
                label="Instructrions for the LLM",
                placeholder="Create me a set of flashcards regarding ",
            )
            .classes("w-full")
            .props("clearable")
        )

        response = await get_course_files(course_id)
        rows = response.json() if response.is_success else []

        rows = [
            {
                **r,
                "full_filename": r["filename"],
                "filename": shorten(r["filename"]),
            }
            for r in rows
        ]

        table = ui.table(
            columns=FILE_COLUMNS, rows=rows, row_key="id", selection="multiple"
        ).classes("w-full")

        toggle_column(table.columns[0])

        with ui.row().classes("w-full items-center justify-between"):
            ui.button("Close", on_click=dialog.close)
            ui.space()
            ui.button("Generate", on_click=submit)

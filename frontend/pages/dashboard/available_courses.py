from modules.endpoints.courses import join_course_by_id, list_available
from modules.uilib import COURSE_COLUMNS, PAGINATION_SIZE, announce
from nicegui import ui


async def handle_join(course, message: str):
    response = await join_course_by_id(int(course["id"]), message=message)
    if response.is_success:
        ui.navigate.reload()
    announce(response)


def join_course(course: dict):
    course_closed = course["restriction_status"] == "closed"
    course_request = course["restriction_status"] == "request"

    if course_closed:
        ui.notify("You cannot join closed courses", color="negative")
        return

    with ui.dialog() as dialog, ui.card():
        ui.label(f"Join course '{course['name']}'?")

        join_message = None

        if course_request:
            join_message = ui.textarea(
                label="Your request reason",
                placeholder="Your message",
            )

        async def on_join_click():
            message = join_message.value if join_message else None
            dialog.close()
            await handle_join(course, message)

        with ui.row():
            ui.button("Join", on_click=on_join_click)

            ui.button("Cancel", on_click=dialog.close).props("flat")
    dialog.open()


async def available_courses(
    slot,
):
    with slot:
        courses = await list_available() or []

        ui.label("Courses that are available for you to join").classes("text-xl mt-2")

        table = ui.table(
            columns=COURSE_COLUMNS,
            rows=courses,
            row_key="name",
            pagination=PAGINATION_SIZE,
        ).classes("w-full")

        table.on("rowClick", lambda e: join_course(e.args[1]))

        table.add_slot(
            "body-cell-restriction_status",
            """
            <q-td :props="props">
                <q-badge :color="props.value === 'closed' ? 'red' : props.value === 'open' ? 'green' : 'blue'">
                    {{ props.value.toUpperCase() }}
                </q-badge>
            </q-td>
            """,
        )

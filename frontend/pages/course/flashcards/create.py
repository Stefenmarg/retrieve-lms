from modules.endpoints.flashcards import submit_created_flashcard
from modules.uilib.notice import announce
from nicegui import ui


def create_flashcard(dialog, course_id: int | None):
    with ui.column().classes("w-full items-center"):
        title = ui.input(placeholder="Your title").props("rounded outlined dense")
        ui.separator()

        pairs = []  # keeps track of every (question, answer) input pair

        def add_pair():
            with pairs_container:  # noqa: SIM117
                with ui.row().classes("w-full items-center justify-center") as row:
                    ui.label("Q:")
                    q = ui.input(placeholder="Your Question").props(
                        "rounded outlined dense"
                    )
                    ui.label("A:")
                    a = ui.input(placeholder="Your Answer").props(
                        "rounded outlined dense"
                    )
                    ui.button(
                        icon="delete", on_click=lambda: remove_pair(row, pair)
                    ).props("flat round dense")
            pair = (q, a)
            pairs.append(pair)

        def remove_pair(row, pair):
            pairs.remove(pair)
            row.delete()

        async def submit():
            cards = [
                {"question": q.value, "answer": a.value}
                for q, a in pairs
                if q.value or a.value
            ]
            flashcard_object = {"title": title.value, "cards": cards}
            response = await submit_created_flashcard(
                flashcards=flashcard_object, course_id=course_id
            )
            if response.is_success:
                ui.navigate.reload()
                dialog.close()

            announce(response)

        with ui.column().classes("w-full"):
            pairs_container = ui.column().classes("w-full")

            # Start with one set already showingm it is
            # more clear to the user.
            add_pair()

            with ui.row().classes("w-full items-center justify-between"):
                ui.button("Close", on_click=dialog.close)
                ui.space()
                ui.button(icon="add", on_click=add_pair)
                ui.button("Submit", on_click=submit)

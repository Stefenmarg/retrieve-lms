from modules.endpoints.courses import create_course as create_course_api
from modules.forms.course_create_rules import field_validation_rules
from modules.uilib import COURSE_JOIN_TYPES, COURSE_LLM_TYPES, announce
from nicegui import ui


def create_course():
    async def try_create():
        valid = all([name.validate(), description.validate()])
        if not valid:
            return
        response = await create_course_api(
            name.value, description.value, restriction_status.value, llm_enabled.value
        )
        announce(response)

        ui.navigate.reload()

    def clear_form():
        # Reset form content
        name.value = ""
        description.value = ""
        restriction_status.value = COURSE_JOIN_TYPES[0]
        llm_enabled.value = COURSE_LLM_TYPES[0]

        # Reset validation state
        name.run_method("resetValidation")
        description.run_method("resetValidation")

        ui.notify("Form was cleared")

    with ui.card().classes("w-full max-w-xl gap-4"):
        ui.label("Create a course").classes("text-xl self-center")

        name = (
            ui.input(label="Course title", validation=field_validation_rules)
            .props("clearable")
            .classes("w-full")
            .on("keydown.enter", lambda: description.run_method("focus"))
        )

        description = (
            ui.textarea(
                label="Course description",
                placeholder="Describe the course",
                validation=field_validation_rules,
            )
            .props("clearable")
            .classes("w-full")
        )

        ui.label("Who can join?")
        restriction_status = ui.toggle(COURSE_JOIN_TYPES, value=COURSE_JOIN_TYPES[0])

        ui.label("LLM features")
        llm_enabled = ui.toggle(COURSE_LLM_TYPES, value=COURSE_LLM_TYPES[0])

        with ui.row().classes("w-full justify-end"):
            ui.button("Cancel", on_click=clear_form).props("color=secondary")
            ui.button("Create", on_click=try_create).props("color=primary")

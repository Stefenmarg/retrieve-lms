from nicegui import ui


def course_page(drawer_slot, main_slot, course_id: int):
    with main_slot:
        main_slot.clear()

        ui.label(f"Course {course_id}")


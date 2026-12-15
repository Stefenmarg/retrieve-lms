from nicegui import ui

carousel_images = [
    {"url": "https://placehold.co/600x400", "width": "600"},
    {"url": "https://placehold.co/600x400", "width": "600"},
    {"url": "https://placehold.co/600x400", "width": "600"},
]


def main_page(drawer_slot, main_slot):
    ui.page_title("Home | Retrieve LMS")

    main_slot.clear()
    with main_slot:
        with ui.element("div").classes("grid grid-cols-1 md:grid-cols-2 gap-4 w-full"):
            with ui.card().props("flat").classes("w-full"):
                ui.label("Retrieve LMS")

                ui.label("A free ")

            with (
                ui.carousel(animated=True, arrows=True, navigation=True)
                .props("height=400px")
                .classes("w-full")
            ):
                for image in carousel_images:
                    with ui.carousel_slide().classes("p-0"):
                        ui.image(f"{image['url']}").props("fit=contain").classes(
                            "w-full h-full"
                        )

        ui.separator()

        ui.button("Go to the dashboard", on_click=lambda: ui.navigate.to("/dashboard"))

        ui.separator()

        with ui.stepper().props("vertical").classes("w-full") as stepper:
            with ui.step("Preheat"):
                ui.label("Preheat the oven to 350 degrees")
                with ui.stepper_navigation():
                    ui.button("Next", on_click=stepper.next)
            with ui.step("Ingredients"):
                ui.label("Mix the ingredients")
                with ui.stepper_navigation():
                    ui.button("Next", on_click=stepper.next)
                    ui.button("Back", on_click=stepper.previous).props("flat")
            with ui.step("Bake"):
                ui.label("Bake for 20 minutes")
                with ui.stepper_navigation():
                    ui.button(
                        "Done", on_click=lambda: ui.notify("Yay!", type="positive")
                    )
                    ui.button("Back", on_click=stepper.previous).props("flat")

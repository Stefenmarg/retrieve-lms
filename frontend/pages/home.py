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
        ui.label("Welcome home")

        with ui.element("div").classes("flex items-center justify-center"):  # noqa: SIM117 Multiple withs complaints
            with ui.column().classes("w-full items-center justify-center gap-2"):
                ui.label("Above the carousel").classes("text-xl mb-2")

                with ui.carousel(animated=True, arrows=True, navigation=True).props(
                    "height=400px"
                ):
                    for image in carousel_images:
                        with ui.carousel_slide().classes("p-0"):
                            ui.image(f"{image['url']}").classes(
                                f"w-[{image['width']}px]"
                            )

                ui.label("Between the carousel").classes("text-xl mt-2")

                ui.button(
                    "Go to the dashboard", on_click=lambda: ui.navigate.to("/dashboard")
                )
